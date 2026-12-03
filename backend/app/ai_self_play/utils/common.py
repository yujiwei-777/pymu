# utils/common.py
import json
import logging
from typing import Any, Dict


def setup_logger(name: str, log_file: str = "ai_self_play.log", level: int = logging.INFO) -> logging.Logger:
    """
    设置日志配置
    :param name: 日志器名称
    :param log_file: 日志文件路径
    :param level: 日志级别
    :return: 配置好的日志器
    """
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    handler = logging.FileHandler(log_file)
    handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.addHandler(console_handler)

    return logger


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    安全的JSON解析（失败返回默认值）
    :param json_str: JSON字符串
    :param default: 默认值
    :return: 解析结果
    """
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def format_response_data(data: Dict) -> Dict:
    """
    格式化响应数据（统一返回格式）
    :param data: 原始数据
    :return: 格式化后的数据
    """
    return {
        "code": 200 if data.get("status") == "success" else 500,
        "message": "success" if data.get("status") == "success" else data.get("error", "failed"),
        "data": data
    }