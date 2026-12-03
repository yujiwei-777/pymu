# test_evaluator.py
from app.ai_self_play.evaluator.critic_evaluator import CriticEvaluator
from app.ai_self_play.evaluator.creative_evaluator import CreativeEvaluator

# 测试批判评估
critic = CriticEvaluator()
result = critic.evaluate("介绍AI自博弈", "AI自博弈是多AI迭代优化的过程")
print("批判评估结果:", result)

# 测试创新评估
creative = CreativeEvaluator()
result = creative.evaluate("介绍AI自博弈", "AI自博弈是多AI迭代优化的过程")
print("创新评估结果:", result)