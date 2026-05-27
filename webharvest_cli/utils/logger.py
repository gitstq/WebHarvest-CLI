"""
日志配置
"""

import logging
import sys
from typing import Optional


def setup_logger(
    level: str = "INFO",
    format_string: Optional[str] = None,
    file_path: Optional[str] = None,
) -> logging.Logger:
    """
    配置日志系统

    Args:
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
        format_string: 自定义日志格式
        file_path: 日志文件路径（可选）

    Returns:
        配置好的Logger实例
    """
    if format_string is None:
        format_string = (
            "\u001b[36m[%(asctime)s]\u001b[0m "
            "\u001b[32m[%(levelname)s]\u001b[0m "
            "\u001b[34m[%(name)s]\u001b[0m "
            "%(message)s"
        )

    logger = logging.getLogger("webharvest")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 清除已有handler
    logger.handlers.clear()

    # 控制台handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(logging.Formatter(format_string))
    logger.addHandler(console_handler)

    # 文件handler（可选）
    if file_path:
        file_handler = logging.FileHandler(file_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s")
        )
        logger.addHandler(file_handler)

    return logger
