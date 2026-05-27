"""
CSV格式导出器
"""

import csv
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class CsvExporter:
    """CSV格式数据导出"""

    def export(
        self,
        data: List[Dict[str, Any]],
        output_path: str,
        delimiter: str = ",",
        encoding: str = "utf-8-sig",
        include_header: bool = True,
    ) -> str:
        """
        导出数据为CSV文件

        Args:
            data: 数据列表
            output_path: 输出文件路径
            delimiter: 分隔符
            encoding: 文件编码
            include_header: 是否包含表头

        Returns:
            输出文件路径
        """
        if not data:
            logger.warning("数据为空，跳过CSV导出")
            return ""

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 收集所有字段名
        fieldnames: List[str] = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)

        with open(path, "w", newline="", encoding=encoding) as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=delimiter)
            if include_header:
                writer.writeheader()

            for item in data:
                row = {}
                for key in fieldnames:
                    value = item.get(key, "")
                    # 将列表和字典转换为字符串
                    if isinstance(value, (list, dict)):
                        row[key] = str(value)
                    else:
                        row[key] = value
                writer.writerow(row)

        logger.info(f"CSV数据已导出至: {path} ({len(data)} 条记录)")
        return str(path)

    def export_string(
        self,
        data: List[Dict[str, Any]],
        delimiter: str = ",",
    ) -> str:
        """导出为CSV字符串"""
        import io
        output = io.StringIO()

        if not data:
            return ""

        fieldnames = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)

        writer = csv.DictWriter(output, fieldnames=fieldnames, delimiter=delimiter)
        writer.writeheader()
        for item in data:
            row = {k: str(v) if isinstance(v, (list, dict)) else v for k, v in item.items()}
            writer.writerow(row)

        return output.getvalue()
