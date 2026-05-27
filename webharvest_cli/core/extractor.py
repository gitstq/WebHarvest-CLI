"""
结构化数据提取器

根据Schema定义从HTML页面中提取结构化数据。
支持嵌套提取、列表提取、正则提取、属性提取等多种模式。
"""

import re
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

from bs4 import Tag

from .selector import FuzzySelector, SelectorResult
from .schema import ExtractionSchema, SchemaField, FieldType

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """提取结果"""
    data: List[Dict[str, Any]]
    total_items: int
    success: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)


class DataExtractor:
    """
    结构化数据提取器

    根据ExtractionSchema从HTML中提取结构化数据。
    """

    def __init__(self, fuzzy: bool = True, min_score: float = 0.3):
        """
        Args:
            fuzzy: 是否启用模糊匹配
            min_score: 模糊匹配最低置信度
        """
        self.fuzzy = fuzzy
        self.min_score = min_score

    def extract(self, html: str, schema: ExtractionSchema) -> ExtractionResult:
        """
        根据Schema从HTML中提取数据

        Args:
            html: HTML内容
            schema: 提取规则

        Returns:
            ExtractionResult
        """
        selector = FuzzySelector(html)
        errors = []
        warnings = []
        stats = {
            "fields_total": len(schema.fields),
            "fields_matched": 0,
            "fields_fuzzy": 0,
            "fields_failed": 0,
        }

        try:
            # 确定数据容器
            if schema.root_selector:
                container_result = selector.select_one(
                    schema.root_selector, fuzzy=self.fuzzy, min_score=self.min_score
                )
                if container_result:
                    container = container_result.element
                    if container_result.strategy != "exact":
                        stats["fields_fuzzy"] += 1
                        warnings.append(
                            f"根选择器使用了模糊匹配 (策略: {container_result.strategy}, "
                            f"置信度: {container_result.score}): {schema.root_selector}"
                        )
                else:
                    errors.append(f"根选择器未匹配到任何元素: {schema.root_selector}")
                    return ExtractionResult(
                        data=[], total_items=0, success=False,
                        errors=errors, warnings=warnings, stats=stats,
                    )
            else:
                container = selector.soup

            # 提取数据
            data = self._extract_from_container(container, schema.fields, selector, stats)

            # 验证数据完整性
            validated_data = []
            for item in data:
                validated = self._validate_item(item, schema.fields)
                validated_data.append(validated)

            stats["fields_matched"] = stats["fields_total"] - stats["fields_failed"]

            return ExtractionResult(
                data=validated_data,
                total_items=len(validated_data),
                success=True,
                errors=errors,
                warnings=warnings,
                stats=stats,
            )

        except Exception as e:
            errors.append(f"提取过程发生异常: {str(e)}")
            logger.error(f"数据提取异常: {e}", exc_info=True)
            return ExtractionResult(
                data=[], total_items=0, success=False,
                errors=errors, warnings=warnings, stats=stats,
            )

    def _extract_from_container(
        self,
        container: Any,
        fields: List[SchemaField],
        selector: FuzzySelector,
        stats: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """从容器中提取所有字段"""
        # 检查是否有列表类型字段
        list_field = next((f for f in fields if f.field_type == FieldType.LIST), None)

        if list_field:
            return self._extract_list(container, list_field, selector, stats)

        # 单条数据提取
        item = {}
        for f in fields:
            value = self._extract_field(container, f, selector, stats)
            item[f.name] = value

        return [item]

    def _extract_list(
        self,
        container: Any,
        list_field: SchemaField,
        selector: FuzzySelector,
        stats: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """提取列表类型数据"""
        items = []
        item_selector = list_field.item_selector or list_field.selector

        if isinstance(container, Tag):
            elements = container.select(item_selector)
            if not elements and self.fuzzy:
                result = selector.select_all(item_selector, fuzzy=True, min_score=self.min_score)
                elements = [r.element for r in result if isinstance(r.element, Tag)]
        else:
            elements = []

        for el in elements:
            item = {}
            for child_field in list_field.children:
                value = self._extract_field(el, child_field, selector, stats)
                item[child_field.name] = value
            items.append(item)

        return items

    def _extract_field(
        self,
        container: Any,
        field_def: SchemaField,
        selector: FuzzySelector,
        stats: Dict[str, Any],
    ) -> Any:
        """提取单个字段"""
        try:
            if field_def.field_type == FieldType.TEXT:
                return self._extract_text(container, field_def, selector, stats)
            elif field_def.field_type == FieldType.HTML:
                return self._extract_html(container, field_def, selector, stats)
            elif field_def.field_type == FieldType.ATTR:
                return self._extract_attr(container, field_def, selector, stats)
            elif field_def.field_type == FieldType.REGEX:
                return self._extract_regex(container, field_def, selector, stats)
            elif field_def.field_type == FieldType.CSS:
                return self._extract_css(container, field_def, selector, stats)
            elif field_def.field_type == FieldType.NESTED:
                return self._extract_nested(container, field_def, selector, stats)
            else:
                return field_def.default
        except Exception as e:
            logger.warning(f"提取字段 '{field_def.name}' 失败: {e}")
            stats["fields_failed"] += 1
            return field_def.default

    def _extract_text(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """提取文本内容"""
        if not isinstance(container, Tag):
            return field_def.default

        if field_def.multiple:
            elements = container.select(field_def.selector)
            if not elements and self.fuzzy:
                results = selector.select_all(field_def.selector, fuzzy=True, min_score=self.min_score)
                elements = [r.element for r in results]
            texts = [el.get_text(strip=True) for el in elements if isinstance(el, Tag)]
            return texts if texts else field_def.default

        result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
        if result:
            if result.strategy != "exact":
                stats["fields_fuzzy"] += 1
            return result.element.get_text(strip=True) if isinstance(result.element, Tag) else field_def.default

        stats["fields_failed"] += 1
        return field_def.default

    def _extract_html(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """提取内部HTML"""
        if not isinstance(container, Tag):
            return field_def.default

        result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
        if result and isinstance(result.element, Tag):
            if result.strategy != "exact":
                stats["fields_fuzzy"] += 1
            return str(result.element.decode_contents())
        stats["fields_failed"] += 1
        return field_def.default

    def _extract_attr(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """提取元素属性"""
        if not isinstance(container, Tag):
            return field_def.default

        result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
        if result and isinstance(result.element, Tag):
            if result.strategy != "exact":
                stats["fields_fuzzy"] += 1
            attr_val = result.element.get(field_def.attr, field_def.default)
            return attr_val if attr_val is not None else field_def.default

        stats["fields_failed"] += 1
        return field_def.default

    def _extract_regex(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """通过正则表达式提取"""
        if not isinstance(container, Tag):
            return field_def.default

        # 先获取文本内容
        text_source = ""
        if field_def.selector:
            result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
            if result and isinstance(result.element, Tag):
                text_source = result.element.get_text()
        else:
            text_source = container.get_text()

        if not text_source:
            stats["fields_failed"] += 1
            return field_def.default

        try:
            pattern = re.compile(field_def.regex, re.DOTALL)
            match = pattern.search(text_source)
            if match:
                if field_def.group and field_def.group <= len(match.groups()):
                    return match.group(field_def.group)
                return match.group(0)
        except re.error as e:
            logger.warning(f"正则表达式错误 '{field_def.regex}': {e}")

        stats["fields_failed"] += 1
        return field_def.default

    def _extract_css(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """提取CSS属性值"""
        if not isinstance(container, Tag):
            return field_def.default

        result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
        if result and isinstance(result.element, Tag):
            style = result.element.get("style", "")
            if style:
                # 简单解析内联样式
                for prop in style.split(";"):
                    prop = prop.strip()
                    if ":" in prop:
                        key, val = prop.split(":", 1)
                        if key.strip().lower() == field_def.attr.lower():
                            return val.strip()
            stats["fields_fuzzy"] += 1

        stats["fields_failed"] += 1
        return field_def.default

    def _extract_nested(
        self, container: Any, field_def: SchemaField,
        selector: FuzzySelector, stats: Dict[str, Any]
    ) -> Any:
        """提取嵌套数据"""
        if not isinstance(container, Tag):
            return field_def.default

        result = selector.select_one(field_def.selector, fuzzy=self.fuzzy, min_score=self.min_score)
        if result and isinstance(result.element, Tag):
            if result.strategy != "exact":
                stats["fields_fuzzy"] += 1
            nested_data = {}
            for child in field_def.children:
                nested_data[child.name] = self._extract_field(result.element, child, selector, stats)
            return nested_data

        stats["fields_failed"] += 1
        return field_def.default

    def _validate_item(self, item: Dict[str, Any], fields: List[SchemaField]) -> Dict[str, Any]:
        """验证数据项完整性"""
        validated = {}
        for f in fields:
            value = item.get(f.name, f.default)
            if value is None and f.default is not None:
                value = f.default
            validated[f.name] = value
        return validated
