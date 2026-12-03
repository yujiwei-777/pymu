# core/fault_tolerance.py
from typing import Dict, List
from app.ai_self_play.adapters.base_adapter import BaseAIAdapter
from app.ai_self_play.adapters.deepseek_adapter import DeepseekAdapter
from app.ai_self_play.adapters.doubao_adapter import DoubaoAdapter
from app.ai_self_play.adapters.kimi_adapter import KimiAdapter
from app.ai_self_play.config.ai_config import AI_CONFIGS, GAME_CONFIG


class FaultToleranceManager:
    """降级容错管理器：检测AI服务可用性，自动切换备用AI"""

    def __init__(self):
        # 初始化所有AI适配器
        self.ai_adapters = {
            "deepseek": DeepseekAdapter(AI_CONFIGS["deepseek"]),
            "kimi": KimiAdapter(AI_CONFIGS["kimi"]),
            "doubao": DoubaoAdapter(AI_CONFIGS["doubao"])
        }
        # 健康状态缓存
        self.health_status = {}

    def check_ai_health(self, ai_name: str) -> bool:
        """检查指定AI的健康状态（增强版：包含费用/权限检查）"""
        if ai_name not in self.ai_adapters:
            return False

        # 缓存健康状态（避免频繁检查）
        if ai_name in self.health_status:
            return self.health_status[ai_name]

        try:
            # 先执行基础健康检查
            status = self.ai_adapters[ai_name].health_check()
            # 针对DeepSeek额外检查402错误（欠费）
            if ai_name == "deepseek" and not status:
                # 标记为永久不可用（直到缓存重置）
                self.health_status[ai_name] = False
                return False
            self.health_status[ai_name] = status
            return status
        except Exception as e:
            print(f"检查{ai_name}健康状态失败: {e}")
            self.health_status[ai_name] = False
            return False

    def get_available_ai(self, preferred_ais: List[str]) -> BaseAIAdapter:
        """
        获取可用的AI适配器（优先使用指定列表，失败则降级到默认AI）
        :param preferred_ais: 优先使用的AI列表
        :return: 可用的AI适配器
        """
        # 检查优先列表中的AI
        for ai_name in preferred_ais:
            if self.check_ai_health(ai_name):
                return self.ai_adapters[ai_name]

        # 降级到默认AI
        fallback_ai = GAME_CONFIG["fallback_ai"]
        if self.check_ai_health(fallback_ai):
            return self.ai_adapters[fallback_ai]

        # 终极降级：遍历所有AI，返回第一个可用的
        for ai_name, adapter in self.ai_adapters.items():
            if self.check_ai_health(ai_name):
                return adapter

        # 所有AI都不可用，抛出异常
        raise Exception("所有AI服务均不可用，请检查配置或网络")

    def reset_health_cache(self):
        """重置健康状态缓存"""
        self.health_status = {}