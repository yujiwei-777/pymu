# adapters/base_adapter.py
from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class BaseAIAdapter(ABC):
    """AI适配器抽象基类，定义统一的接口"""

    def __init__(self, config: Dict):
        self.config = config
        self.api_key = config.get("api_key")
        self.timeout = config.get("timeout", 30)
        self.max_retries = config.get("max_retries", 3)

    @abstractmethod
    def generate(self, messages: List[Dict], **kwargs) -> Optional[str]:
        """
        核心生成方法：接收对话消息列表，返回AI生成的文本
        :param messages: 对话消息列表，格式如 [{"role": "user", "content": "xxx"}, ...]
        :param kwargs: 额外参数（如temperature、top_p等）
        :return: 生成的文本，失败返回None
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        健康检查：判断当前AI服务是否可用
        :return: 可用返回True，否则False
        """
        pass
