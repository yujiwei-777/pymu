# ai_self_play/__init__.py
"""
AI自博弈组件 - 可嵌入其他系统的挂件模块
对外提供统一的调用接口：run_ai_self_play
"""
from .core.fault_tolerance import FaultToleranceManager
from .core.game_engine import AISelfPlayEngine
from .evaluator.creative_evaluator import CreativeEvaluator
from .evaluator.critic_evaluator import CriticEvaluator

# 初始化全局博弈引擎实例（避免重复初始化）
_global_engine = None


def _get_engine():
    """获取全局博弈引擎实例（单例模式）"""
    global _global_engine
    if _global_engine is None:
        _global_engine = AISelfPlayEngine()
    return _global_engine


def run_ai_self_play(user_prompt: str, preferred_ais: list = None) -> dict:
    """
    AI自博弈组件核心调用函数（其他系统只需调用这个函数）

    Args:
        user_prompt: 用户的原始对话/需求文本
        preferred_ais: 优先使用的AI列表，如["deepseek", "doubao", "kimi"]，默认使用全部

    Returns:
        dict: 自博弈结果，包含以下字段：
            - status: 执行状态（success/failed）
            - final_content: 最终优化后的内容
            - iterations: 实际迭代次数
            - max_iterations: 最大迭代次数
            - final_score: 最终评估分数
            - evaluation_history: 每轮评估的详细记录
            - used_ai: 实际使用的AI名称
            - error: 错误信息（仅status为failed时有值）
    """
    engine = _get_engine()
    return engine.run_self_play(user_prompt, preferred_ais)


# 暴露核心类（可选，供高级用户自定义使用）
__all__ = [
    "run_ai_self_play",
    "AISelfPlayEngine",
    "FaultToleranceManager",
    "CriticEvaluator",
    "CreativeEvaluator"
]