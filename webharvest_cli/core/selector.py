"""
模糊CSS选择器引擎

核心特性：
- CSS选择器模糊匹配：当精确选择器失效时，自动通过结构相似度搜索替代元素
- 多策略回退：精确匹配 → 属性模糊匹配 → 文本内容匹配 → 结构位置匹配
- 选择器健康度评分：评估选择器在页面改版后的存活概率
"""

import re
import logging
from typing import Optional, List, Any, Tuple
from difflib import SequenceMatcher
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag, NavigableString, ResultSet

logger = logging.getLogger(__name__)


@dataclass
class SelectorResult:
    """选择器匹配结果"""
    element: Any
    score: float  # 匹配置信度 0-1
    strategy: str  # 使用的匹配策略
    selector_used: str  # 实际使用的选择器


@dataclass
class SelectorHealth:
    """选择器健康度报告"""
    selector: str
    total_selectors: int
    matched_count: int
    health_score: float  # 0-1
    fallback_used: bool
    details: List[str]


class FuzzySelector:
    """
    模糊CSS选择器引擎

    当精确CSS选择器无法匹配到元素时，自动通过多种策略搜索
    结构相似的替代元素，实现网站改版后的自动容错。
    """

    def __init__(self, html: str, parser: str = "lxml"):
        self.soup = BeautifulSoup(html, parser)
        self._cache: dict = {}

    def select_one(
        self,
        selector: str,
        fuzzy: bool = True,
        min_score: float = 0.3,
    ) -> Optional[SelectorResult]:
        """
        智能选择单个元素

        Args:
            selector: CSS选择器
            fuzzy: 是否启用模糊匹配回退
            min_score: 模糊匹配最低置信度

        Returns:
            SelectorResult 或 None
        """
        # 策略1：精确CSS选择器匹配
        element = self.soup.select_one(selector)
        if element:
            return SelectorResult(
                element=element,
                score=1.0,
                strategy="exact",
                selector_used=selector,
            )

        if not fuzzy:
            return None

        # 策略2：属性模糊匹配
        result = self._match_by_attributes(selector, min_score)
        if result:
            return result

        # 策略3：文本内容匹配
        result = self._match_by_text_content(selector, min_score)
        if result:
            return result

        # 策略4：结构位置匹配
        result = self._match_by_structure(selector, min_score)
        if result:
            return result

        logger.debug(f"所有匹配策略均失败: {selector}")
        return None

    def select_all(
        self,
        selector: str,
        fuzzy: bool = True,
        min_score: float = 0.3,
    ) -> List[SelectorResult]:
        """
        智能选择所有匹配元素

        Args:
            selector: CSS选择器
            fuzzy: 是否启用模糊匹配回退
            min_score: 模糊匹配最低置信度

        Returns:
            SelectorResult列表
        """
        # 精确匹配
        elements = self.soup.select(selector)
        if elements:
            return [
                SelectorResult(
                    element=el,
                    score=1.0,
                    strategy="exact",
                    selector_used=selector,
                )
                for el in elements
            ]

        if not fuzzy:
            return []

        # 模糊匹配：返回所有置信度超过阈值的元素
        results = []
        seen = set()

        for strategy_fn in [
            self._match_by_attributes,
            self._match_by_text_content,
            self._match_by_structure,
        ]:
            result = strategy_fn(selector, min_score)
            if result and id(result.element) not in seen:
                results.append(result)
                seen.add(id(result.element))

        return results

    def _match_by_attributes(
        self, selector: str, min_score: float
    ) -> Optional[SelectorResult]:
        """
        策略2：通过属性模糊匹配

        解析CSS选择器中的标签名和属性，尝试用部分属性匹配
        """
        parsed = self._parse_simple_selector(selector)
        if not parsed:
            return None

        tag_name = parsed.get("tag")
        attrs = parsed.get("attrs", {})
        classes = parsed.get("classes", [])
        element_id = parsed.get("id")

        best_match = None
        best_score = 0.0

        candidates = self.soup.find_all(tag_name) if tag_name else self.soup.find_all(True)

        for el in candidates:
            if not isinstance(el, Tag):
                continue

            score = 0.0
            total_checks = 0

            # ID匹配
            if element_id:
                total_checks += 1
                el_id = el.get("id", "")
                if el_id == element_id:
                    score += 1.0
                elif element_id in el_id or el_id in element_id:
                    score += 0.5

            # Class匹配
            if classes:
                el_classes = el.get("class", [])
                total_checks += 1
                matched_classes = sum(
                    1 for c in classes if any(c in ec or ec in c for ec in el_classes)
                )
                if matched_classes > 0:
                    score += matched_classes / len(classes)

            # 属性匹配
            if attrs:
                total_checks += 1
                matched_attrs = 0
                for attr_name, attr_val in attrs.items():
                    el_attr = el.get(attr_name)
                    if el_attr is not None:
                        if attr_val is None or attr_val in str(el_attr):
                            matched_attrs += 1
                        elif SequenceMatcher(None, str(attr_val), str(el_attr)).ratio() > 0.6:
                            matched_attrs += 0.7
                if matched_attrs > 0:
                    score += matched_attrs / len(attrs)

            if total_checks > 0:
                final_score = score / total_checks
                if final_score > best_score and final_score >= min_score:
                    best_score = final_score
                    best_match = el

        if best_match:
            return SelectorResult(
                element=best_match,
                score=round(best_score, 3),
                strategy="attribute_fuzzy",
                selector_used=selector,
            )
        return None

    def _match_by_text_content(
        self, selector: str, min_score: float
    ) -> Optional[SelectorResult]:
        """
        策略3：通过文本内容模糊匹配

        对于包含文本内容的选择器（如 h1.title），尝试匹配文本相似的元素
        """
        parsed = self._parse_simple_selector(selector)
        if not parsed:
            return None

        tag_name = parsed.get("tag")
        classes = parsed.get("classes", [])

        # 从选择器中提取可能的文本提示（如 .title 暗示标题文本）
        text_hints = []
        for cls in classes:
            # 将class名转换为可能的文本提示
            hint = cls.replace("-", " ").replace("_", " ").strip()
            if hint:
                text_hints.append(hint.lower())

        if not text_hints:
            return None

        candidates = self.soup.find_all(tag_name) if tag_name else self.soup.find_all(True)
        best_match = None
        best_score = 0.0

        for el in candidates:
            if not isinstance(el, Tag):
                continue

            text = el.get_text(strip=True).lower()
            if not text:
                continue

            max_similarity = 0.0
            for hint in text_hints:
                similarity = SequenceMatcher(None, hint, text).ratio()
                # 也检查是否包含关系
                if hint in text:
                    similarity = max(similarity, 0.7)
                if text in hint:
                    similarity = max(similarity, 0.6)
                max_similarity = max(max_similarity, similarity)

            if max_similarity > best_score and max_similarity >= min_score:
                best_score = max_similarity
                best_match = el

        if best_match:
            return SelectorResult(
                element=best_match,
                score=round(best_score, 3),
                strategy="text_fuzzy",
                selector_used=selector,
            )
        return None

    def _match_by_structure(
        self, selector: str, min_score: float
    ) -> Optional[SelectorResult]:
        """
        策略4：通过DOM结构位置匹配

        当选择器完全失效时，根据标签层级关系和位置来推测最可能的元素
        """
        parsed = self._parse_simple_selector(selector)
        if not parsed:
            return None

        tag_name = parsed.get("tag")
        if not tag_name:
            return None

        # 查找同类型标签中位置最合理的元素
        elements = self.soup.find_all(tag_name)
        if not elements:
            return None

        # 选择文本内容最丰富的元素（通常是最重要的内容元素）
        best_match = None
        best_text_len = 0

        for el in elements:
            text = el.get_text(strip=True)
            if len(text) > best_text_len:
                best_text_len = len(text)
                best_match = el

        if best_match and best_text_len > 0:
            # 结构匹配的置信度较低
            score = max(min_score, 0.3)
            return SelectorResult(
                element=best_match,
                score=round(score, 3),
                strategy="structure_position",
                selector_used=selector,
            )
        return None

    def _parse_simple_selector(self, selector: str) -> Optional[dict]:
        """
        解析简单的CSS选择器

        支持：tag, .class, #id, [attr], [attr=val], tag.class#id[attr=val]
        """
        result = {"tag": None, "id": None, "classes": [], "attrs": {}}

        # 移除伪选择器和伪类
        selector = re.sub(r":[\w-]+(\([^)]*\))?", "", selector).strip()
        if not selector:
            return None

        # 提取属性选择器 [attr=val]
        attr_pattern = r"\[([\w-]+)(?:([~|^$*]?=)([^\]]*))?\]"
        for match in re.finditer(attr_pattern, selector):
            attr_name = match.group(1)
            operator = match.group(2)
            attr_val = match.group(3)
            if operator:
                result["attrs"][attr_name] = attr_val.strip("\"'")
            else:
                result["attrs"][attr_name] = None
        selector = re.sub(attr_pattern, "", selector).strip()

        # 提取ID
        id_match = re.search(r"#([\w-]+)", selector)
        if id_match:
            result["id"] = id_match.group(1)
            selector = selector.replace(f"#{id_match.group(1)}", "")

        # 提取Class
        classes = re.findall(r"\.([\w-]+)", selector)
        result["classes"] = classes
        selector = re.sub(r"\.[\w-]+", "", selector).strip()

        # 剩余的是标签名
        if selector:
            result["tag"] = selector.lower()

        # 至少要有标签名、ID、class或属性之一
        if not any([result["tag"], result["id"], result["classes"], result["attrs"]]):
            return None

        return result

    def check_health(self, selectors: List[str]) -> List[SelectorHealth]:
        """
        检查一组选择器的健康度

        Args:
            selectors: CSS选择器列表

        Returns:
            SelectorHealth列表
        """
        results = []
        for selector in selectors:
            exact_match = self.soup.select_one(selector)
            fuzzy_result = self.select_one(selector, fuzzy=True)

            matched = 1 if exact_match else (1 if fuzzy_result else 0)
            fallback = fuzzy_result is not None and exact_match is None
            health = 1.0 if exact_match else (fuzzy_result.score if fuzzy_result else 0.0)

            details = []
            if exact_match:
                details.append("精确匹配成功")
            elif fuzzy_result:
                details.append(f"精确匹配失败，模糊匹配成功 (策略: {fuzzy_result.strategy}, 置信度: {fuzzy_result.score})")
            else:
                details.append("所有匹配策略均失败")

            results.append(SelectorHealth(
                selector=selector,
                total_selectors=len(selectors),
                matched_count=matched,
                health_score=round(health, 3),
                fallback_used=fallback,
                details=details,
            ))

        return results

    def get_text(self, selector: str, fuzzy: bool = True, default: str = "") -> str:
        """获取元素的文本内容"""
        result = self.select_one(selector, fuzzy=fuzzy)
        if result and result.element:
            return result.element.get_text(strip=True)
        return default

    def get_attr(self, selector: str, attr: str, fuzzy: bool = True, default: str = "") -> str:
        """获取元素的属性值"""
        result = self.select_one(selector, fuzzy=fuzzy)
        if result and result.element:
            return result.element.get(attr, default)
        return default

    def get_html(self, selector: str, fuzzy: bool = True, default: str = "") -> str:
        """获取元素的内部HTML"""
        result = self.select_one(selector, fuzzy=fuzzy)
        if result and result.element:
            return str(result.element)
        return default
