"""
配置管理
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


DEFAULT_CONFIG = {
    "fetch": {
        "timeout": 30.0,
        "max_retries": 3,
        "retry_delay": 1.0,
        "retry_backoff": 2.0,
        "delay_between_requests": 0.5,
        "follow_redirects": True,
        "max_redirects": 5,
        "verify_ssl": True,
        "proxy": "",
    },
    "extract": {
        "fuzzy": True,
        "min_score": 0.3,
        "parser": "lxml",
    },
    "export": {
        "default_format": "json",
        "output_dir": "./output",
        "json_indent": 2,
        "csv_delimiter": ",",
        "csv_encoding": "utf-8-sig",
    },
}


def get_default_config() -> Dict[str, Any]:
    """获取默认配置"""
    return dict(DEFAULT_CONFIG)


def get_config_path() -> Path:
    """获取配置文件路径"""
    config_dir = Path.home() / ".webharvest"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.json"


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    加载配置文件

    Args:
        config_path: 自定义配置文件路径

    Returns:
        配置字典
    """
    path = Path(config_path) if config_path else get_config_path()

    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                user_config = json.load(f)
            # 合并默认配置和用户配置
            config = dict(DEFAULT_CONFIG)
            _deep_merge(config, user_config)
            return config
        except (json.JSONDecodeError, IOError) as e:
            return dict(DEFAULT_CONFIG)

    return dict(DEFAULT_CONFIG)


def save_config(config: Dict[str, Any], config_path: Optional[str] = None) -> str:
    """
    保存配置文件

    Args:
        config: 配置字典
        config_path: 自定义配置文件路径

    Returns:
        配置文件路径
    """
    path = Path(config_path) if config_path else get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    return str(path)


def _deep_merge(base: Dict, override: Dict) -> Dict:
    """深度合并字典"""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base
