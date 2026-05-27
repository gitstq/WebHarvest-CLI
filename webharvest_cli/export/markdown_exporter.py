"""
Markdown格式导出器
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MarkdownExporter:
    """Markdown格式数据导出"""

    def export(
        self,
        data: List[Dict[str, Any]],
        output_path: str,
        title: str = "Extracted Data",
        table_style: bool = True,
    ) -> str:
        """
        导出数据为Markdown文件

        Args:
            data: 数据列表
            output_path: 输出文件路径
            title: 文档标题
            table_style: 是否使用表格样式（否则使用列表样式）

        Returns:
            输出文件路径
        """
        if not data:
            logger.warning("数据为空，跳过Markdown导出")
            return ""

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        content = self._generate_markdown(data, title, table_style)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Markdown数据已导出至: {path} ({len(data)} 条记录)")
        return str(path)

    def export_string(
        self,
        data: List[Dict[str, Any]],
        title: str = "Extracted Data",
        table_style: bool = True,
    ) -> str:
        """导出为Markdown字符串"""
        return self._generate_markdown(data, title, table_style)

    def _generate_markdown(
        self,
        data: List[Dict[str, Any]],
        title: str,
        table_style: bool,
    ) -> str:
        """生成Markdown内容"""
        lines = [f"# {title}", "", f"**Total Records:** {len(data)}", ""]

        if not data:
            lines.append("> No data extracted.")
            return "\n".join(lines)

        # 收集字段名
        fieldnames = list(data[0].keys())

        if table_style:
            # 表格样式
            lines.append("| " + " | ".join(fieldnames) + " |")
            lines.append("| " + " | ".join(["---"] * len(fieldnames)) + " |")

            for item in data:
                row_values = []
                for key in fieldnames:
                    value = item.get(key, "")
                    if isinstance(value, (list, dict)):
                        value = str(value)
                    # 转义Markdown表格中的竖线
                    value = str(value).replace("|", "\\|").replace("\n", " ")
                    row_values.append(value)
                lines.append("| " + " | ".join(row_values) + " |")
        else:
            # 列表样式
            for i, item in enumerate(data, 1):
                lines.append(f"## Record {i}")
                lines.append("")
                for key, value in item.items():
                    if isinstance(value, (list, dict)):
                        value = str(value)
                    lines.append(f"- **{key}:** {value}")
                lines.append("")

        return "\n".join(lines)
