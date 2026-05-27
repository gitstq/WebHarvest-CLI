"""
数据提取Schema定义

使用声明式Schema定义需要提取的数据字段，支持类型验证和默认值。
"""

from typing import Optional, Any, List, Dict, Union
from dataclasses import dataclass, field
from enum import Enum


class FieldType(str, Enum):
    """字段类型枚举"""
    TEXT = "text"
    HTML = "html"
    ATTR = "attr"
    LIST = "list"
    NESTED = "nested"
    REGEX = "regex"
    CSS = "css"


@dataclass
class SchemaField:
    """
    数据提取字段定义

    Attributes:
        name: 字段名称（输出JSON的key）
        selector: CSS选择器
        field_type: 字段类型
        attr: 当type=ATTR时，指定要提取的属性名
        default: 默认值
        regex: 当type=REGEX时，使用的正则表达式
        group: 当type=REGEX时，提取的捕获组索引
        children: 当type=NESTED时，子字段定义
        item_selector: 当type=LIST时，列表项的选择器
        multiple: 是否提取多个匹配值
        description: 字段描述
        transform: 可选的转换函数名
    """
    name: str
    selector: str = ""
    field_type: FieldType = FieldType.TEXT
    attr: str = ""
    default: Any = None
    regex: str = ""
    group: int = 0
    children: List["SchemaField"] = field(default_factory=list)
    item_selector: str = ""
    multiple: bool = False
    description: str = ""
    transform: str = ""


@dataclass
class ExtractionSchema:
    """
    数据提取Schema

    定义从网页中提取结构化数据的完整规则。
    """
    name: str
    description: str = ""
    version: str = "1.0"
    base_url: str = ""
    root_selector: str = ""  # 数据容器的选择器
    fields: List[SchemaField] = field(default_factory=list)
    pagination: Dict[str, Any] = field(default_factory=dict)  # 分页配置
    metadata: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        def _field_to_dict(f: SchemaField) -> Dict[str, Any]:
            d = {
                "name": f.name,
                "selector": f.selector,
                "type": f.field_type.value,
                "default": f.default,
                "multiple": f.multiple,
                "description": f.description,
            }
            if f.attr:
                d["attr"] = f.attr
            if f.regex:
                d["regex"] = f.regex
            if f.group:
                d["group"] = f.group
            if f.children:
                d["children"] = [_field_to_dict(c) for c in f.children]
            if f.item_selector:
                d["item_selector"] = f.item_selector
            if f.transform:
                d["transform"] = f.transform
            return d

        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "base_url": self.base_url,
            "root_selector": self.root_selector,
            "fields": [_field_to_dict(f) for f in self.fields],
            "pagination": self.pagination,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExtractionSchema":
        """从字典创建Schema"""
        def _dict_to_field(d: Dict[str, Any]) -> SchemaField:
            return SchemaField(
                name=d["name"],
                selector=d.get("selector", ""),
                field_type=FieldType(d.get("type", "text")),
                attr=d.get("attr", ""),
                default=d.get("default"),
                regex=d.get("regex", ""),
                group=d.get("group", 0),
                children=[_dict_to_field(c) for c in d.get("children", [])],
                item_selector=d.get("item_selector", ""),
                multiple=d.get("multiple", False),
                description=d.get("description", ""),
                transform=d.get("transform", ""),
            )

        return cls(
            name=data["name"],
            description=data.get("description", ""),
            version=data.get("version", "1.0"),
            base_url=data.get("base_url", ""),
            root_selector=data.get("root_selector", ""),
            fields=[_dict_to_field(f) for f in data.get("fields", [])],
            pagination=data.get("pagination", {}),
            metadata=data.get("metadata", {}),
        )
