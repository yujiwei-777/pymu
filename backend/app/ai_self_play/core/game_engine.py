# core/game_engine.py
from typing import Dict, List, Optional, Tuple
from app.ai_self_play.core.fault_tolerance import FaultToleranceManager
from app.ai_self_play.evaluator.critic_evaluator import CriticEvaluator
from app.ai_self_play.evaluator.creative_evaluator import CreativeEvaluator
from app.ai_self_play.config.ai_config import GAME_CONFIG, AI_CONFIGS
from app.ai_self_play.adapters.deepseek_adapter import DeepseekAdapter
from app.ai_self_play.adapters.doubao_adapter import DoubaoAdapter
from app.ai_self_play.adapters.kimi_adapter import KimiAdapter


class AISelfPlayEngine:
    """AI自博弈核心引擎：协调多AI迭代生成、评估、优化"""

    def __init__(self):
        self.fault_tolerance = FaultToleranceManager()
        self.critic_evaluator = CriticEvaluator()
        self.creative_evaluator = CreativeEvaluator()
        self.max_iterations = GAME_CONFIG["max_iterations"]
        self.min_score = GAME_CONFIG["min_evaluation_score"]
        self.eval_weights = GAME_CONFIG["evaluation_weight"]
        # 初始化三个AI适配器（强制全部参与）
        self.ai_adapters = {
            "deepseek": DeepseekAdapter(AI_CONFIGS["deepseek"]),
            "doubao": DoubaoAdapter(AI_CONFIGS["doubao"]),
            "kimi": KimiAdapter(AI_CONFIGS["kimi"])
        }

    def _calculate_final_score(self, critic_score: float, creative_score: float) -> float:
        """计算最终评估分数（加权求和）"""
        return (critic_score * self.eval_weights["critic"]) + (creative_score * self.eval_weights["creative"])

    def _generate_optimization_prompt(self, user_prompt: str, current_content: str, critic_suggestion: str,
                                      creative_suggestion: str) -> str:
        """生成优化提示词：指导AI基于评估建议优化内容"""
        optimization_prompt = f"""
        请你基于以下评估建议，优化对用户需求的回答：
        1. 用户原始需求：{user_prompt}
        2. 当前回答内容：{current_content}
        3. 批判评估建议：{critic_suggestion}
        4. 创新评估建议：{creative_suggestion}

        优化要求：
        - 严格按照评估建议修正问题
        - 保持内容的准确性和逻辑性
        - 提升内容的创新性和实用性
        - 优化后的内容要完整、清晰、有价值
        - 不要改变核心语义，仅做迭代优化
        """
        return optimization_prompt

    def _generate_with_multi_ai(self, prompt: str) -> Tuple[str, str]:
        """
        多AI生成内容，返回最优内容 + 使用的AI名称
        :param prompt: 生成提示词
        :return: (最优内容, AI名称)
        """
        messages = [{"role": "user", "content": prompt}]
        generate_results = {}

        # 让三个AI都生成内容
        for ai_name, adapter in self.ai_adapters.items():
            try:
                content = adapter.generate(messages)
                if content and content.strip():
                    generate_results[ai_name] = content.strip()
            except Exception as e:
                print(f"{ai_name} 生成失败: {e}")
                continue

        if not generate_results:
            raise Exception("所有AI生成内容失败")

        # 对每个AI的生成结果打分，选分数最高的
        best_content = ""
        best_ai = ""
        best_score = 0
        for ai_name, content in generate_results.items():
            # 快速评估（仅用批判分数，简化逻辑）
            critic_result = self.critic_evaluator.evaluate(prompt, content)
            creative_result = self.creative_evaluator.evaluate(prompt, content)
            final_score = self._calculate_final_score(critic_result["score"], creative_result["score"])
            if final_score > best_score:
                best_score = final_score
                best_content = content
                best_ai = ai_name

        return best_content, best_ai

    def run_self_play(self, user_prompt: str, preferred_ais: List[str] = None) -> Dict:
        """
        运行AI自博弈流程（强制多AI参与）
        :param user_prompt: 用户原始对话内容
        :param preferred_ais: 优先使用的AI列表（仅做兼容，实际强制用三个AI）
        :return: 博弈结果
        """
        # 初始化结果
        final_content = ""
        iterations = 0
        evaluation_history = []
        current_content = ""
        used_ai = ""

        try:
            # 1. 初始生成：多AI生成 + 选最优
            current_content, used_ai = self._generate_with_multi_ai(user_prompt)
            if not current_content:
                raise Exception("初始内容生成失败")

            # 2. 迭代博弈优化
            while iterations < self.max_iterations:
                iterations += 1

                # 3. 评估当前内容（多AI分工评估）
                critic_result = self.critic_evaluator.evaluate(user_prompt, current_content)
                creative_result = self.creative_evaluator.evaluate(user_prompt, current_content)
                final_score = self._calculate_final_score(critic_result["score"], creative_result["score"])

                # 记录评估历史
                evaluation_history.append({
                    "iteration": iterations,
                    "critic_score": critic_result["score"],
                    "creative_score": creative_result["score"],
                    "final_score": final_score,
                    "critic_suggestion": critic_result["suggestion"],
                    "creative_suggestion": creative_result["suggestion"]
                })

                # 4. 判断是否达到终止条件
                if final_score >= self.min_score:
                    final_content = current_content
                    break

                # 5. 生成优化提示词，多AI迭代优化
                optimization_prompt = self._generate_optimization_prompt(
                    user_prompt,
                    current_content,
                    critic_result["suggestion"],
                    creative_result["suggestion"]
                )
                current_content, _ = self._generate_with_multi_ai(optimization_prompt)

                # 容错：如果优化生成失败，使用上一版内容
                if not current_content:
                    final_content = current_content if current_content else "内容生成失败"
                    break

            # 6. 最终结果（如果达到最大迭代次数仍未达标，使用最后一版内容）
            if not final_content:
                final_content = current_content

            return {
                "status": "success",
                "final_content": final_content,
                "iterations": iterations,
                "max_iterations": self.max_iterations,
                "final_score": evaluation_history[-1]["final_score"] if evaluation_history else 0,
                "evaluation_history": evaluation_history,
                "used_ai": used_ai,  # 最终选的最优AI
                "all_used_ais": ["deepseek", "doubao", "kimi"]  # 新增：标记所有参与的AI
            }

        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "final_content": "",
                "iterations": iterations,
                "evaluation_history": evaluation_history,
                "used_ai": used_ai,
                "all_used_ais": ["deepseek", "doubao", "kimi"]
            }