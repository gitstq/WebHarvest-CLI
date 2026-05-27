"""
SQLite格式导出器
"""

import sqlite3
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class SqliteExporter:
    """SQLite格式数据导出"""

    def export(
        self,
        data: List[Dict[str, Any]],
        output_path: str,
        table_name: str = "harvest_data",
        if_exists: str = "replace",
    ) -> str:
        """
        导出数据为SQLite数据库

        Args:
            data: 数据列表
            output_path: 输出文件路径
            table_name: 表名
            if_exists: 表已存在时的处理方式 (replace/append/fail)

        Returns:
            输出文件路径
        """
        if not data:
            logger.warning("数据为空，跳过SQLite导出")
            return ""

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 收集字段名和推断类型
        fieldnames = list(data[0].keys())
        type_map = self._infer_types(data, fieldnames)

        # 创建表
        columns = []
        for name in fieldnames:
            col_type = type_map.get(name, "TEXT")
            columns.append(f'"{name}" {col_type}')

        # 添加元数据列
        columns.append('_harvested_at TEXT')

        create_sql = f'CREATE TABLE IF NOT EXISTS "{table_name}" ({", ".join(columns)})'

        # 插入数据
        placeholders = ", ".join(["?"] * (len(fieldnames) + 1))
        insert_sql = f'INSERT INTO "{table_name}" VALUES ({placeholders})'

        conn = sqlite3.connect(str(path))
        try:
            cursor = conn.cursor()

            if if_exists == "replace":
                cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')

            cursor.execute(create_sql)

            now = datetime.now().isoformat()
            for item in data:
                values = []
                for name in fieldnames:
                    value = item.get(name)
                    if isinstance(value, (list, dict)):
                        value = str(value)
                    values.append(value)
                values.append(now)
                cursor.execute(insert_sql, values)

            conn.commit()
            logger.info(f"SQLite数据已导出至: {path} ({len(data)} 条记录)")
        finally:
            conn.close()

        return str(path)

    def _infer_types(self, data: List[Dict[str, Any]], fieldnames: List[str]) -> Dict[str, str]:
        """推断字段类型"""
        type_map: Dict[str, str] = {}

        for name in fieldnames:
            values = [item.get(name) for item in data if item.get(name) is not None]

            if not values:
                type_map[name] = "TEXT"
                continue

            # 检查是否所有值都是整数
            if all(isinstance(v, int) and not isinstance(v, bool) for v in values):
                type_map[name] = "INTEGER"
            # 检查是否所有值都是浮点数
            elif all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
                type_map[name] = "REAL"
            else:
                type_map[name] = "TEXT"

        return type_map
