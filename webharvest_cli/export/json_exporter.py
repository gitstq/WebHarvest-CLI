"""
JSON格式导出器
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class JsonExporter:
    """JSON格式数据导出"""

    def export(
        self,
        data: List[Dict[str, Any]],
        output_path: str,
        indent: int = 2,
        ensure_ascii: bool = False,
        sort_keys: bool = False,
    ) -> str:
        """
        导出数据为JSON文件

        Args:
            data: 数据列表
            output_path: 输出文件路径
            indent: 缩进空格数
            ensure_ascii: 是否转义非ASCII字符
            sort_keys: 是否按键名排序

        Returns:
            输出文件路径
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=ensure_ascii, sort_keys=sort_keys)

        logger.info(f"JSON数据已导出至: {path} ({len(data)} 条记录)")
        return str(path)

    def export_string(
        self,
        data: List[Dict[str, Any]],
        indent: int = 2,
        ensure_ascii: bool = False,
    ) -> str:
        """导出为JSON字符串"""
        return json.dumps(data, indent=indent, ensure_ascii=ensure_ascii)
