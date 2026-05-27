"""
Schema加载器：从JSON/YAML文件加载提取规则
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from ..core.schema import ExtractionSchema, SchemaField, FieldType

logger = logging.getLogger(__name__)


class SchemaLoader:
    """提取规则加载器"""

    # 内置Schema模板
    BUILTIN_SCHEMAS = {
        "article": {
            "name": "Article Extractor",
            "description": "Extract article content from web pages",
            "version": "1.0",
            "root_selector": "article, .article, .post, .content, main",
            "fields": [
                {"name": "title", "selector": "h1, .title, .post-title", "type": "text"},
                {"name": "author", "selector": ".author, .byline, [rel=author]", "type": "text"},
                {"name": "publish_date", "selector": "time, .date, .publish-date", "type": "text",
                 "regex": r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})", "group": 1},
                {"name": "content", "selector": ".article-body, .post-content, .entry-content, article p",
                 "type": "text"},
                {"name": "tags", "selector": ".tags a, .tag, [rel=tag]", "type": "text", "multiple": True},
                {"name": "summary", "selector": ".summary, .excerpt, meta[name=description]",
                 "type": "attr", "attr": "content"},
            ],
        },
        "product": {
            "name": "Product Extractor",
            "description": "Extract product information from e-commerce pages",
            "version": "1.0",
            "root_selector": ".product, .product-detail, .item-detail",
            "fields": [
                {"name": "name", "selector": ".product-name, .title, h1", "type": "text"},
                {"name": "price", "selector": ".price, .product-price", "type": "text",
                 "regex": r"([\d,]+\.?\d*)", "group": 1},
                {"name": "original_price", "selector": ".original-price, .old-price", "type": "text",
                 "regex": r"([\d,]+\.?\d*)", "group": 1},
                {"name": "description", "selector": ".description, .product-desc", "type": "html"},
                {"name": "image_url", "selector": ".product-image img, .main-image img",
                 "type": "attr", "attr": "src"},
                {"name": "rating", "selector": ".rating, .stars", "type": "text",
                 "regex": r"([\d.]+)", "group": 1},
                {"name": "reviews_count", "selector": ".reviews-count, .review-count", "type": "text",
                 "regex": r"(\d+)", "group": 1},
                {"name": "in_stock", "selector": ".stock, .availability", "type": "text"},
            ],
        },
        "links": {
            "name": "Links Extractor",
            "description": "Extract all links from a web page",
            "version": "1.0",
            "fields": [
                {"name": "links", "selector": "a[href]", "type": "list",
                 "item_selector": "a[href]",
                 "children": [
                     {"name": "text", "selector": "", "type": "text"},
                     {"name": "href", "selector": "", "type": "attr", "attr": "href"},
                 ]},
            ],
        },
    }

    @classmethod
    def load(cls, path: str) -> ExtractionSchema:
        """
        从JSON文件加载Schema

        Args:
            path: JSON文件路径

        Returns:
            ExtractionSchema实例
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Schema文件不存在: {path}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        logger.info(f"已加载Schema: {data.get('name', 'unnamed')} (v{data.get('version', '1.0')})")
        return ExtractionSchema.from_dict(data)

    @classmethod
    def load_builtin(cls, name: str) -> ExtractionSchema:
        """
        加载内置Schema模板

        Args:
            name: 模板名称 (article/product/links)

        Returns:
            ExtractionSchema实例
        """
        if name not in cls.BUILTIN_SCHEMAS:
            available = ", ".join(cls.BUILTIN_SCHEMAS.keys())
            raise ValueError(f"未知模板 '{name}'，可用模板: {available}")

        data = cls.BUILTIN_SCHEMAS[name]
        logger.info(f"已加载内置模板: {data['name']}")
        return ExtractionSchema.from_dict(data)

    @classmethod
    def list_templates(cls) -> List[Dict[str, str]]:
        """列出所有内置模板"""
        return [
            {"name": key, "description": value["description"]}
            for key, value in cls.BUILTIN_SCHEMAS.items()
        ]

    @classmethod
    def save(cls, schema: ExtractionSchema, path: str) -> str:
        """
        保存Schema到JSON文件

        Args:
            schema: ExtractionSchema实例
            path: 输出文件路径

        Returns:
            文件路径
        """
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(schema.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"Schema已保存至: {file_path}")
        return str(file_path)
