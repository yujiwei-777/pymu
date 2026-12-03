# evaluator/critic_evaluator.py
import json
import re
from typing import Dict, List
from app.ai_self_play.adapters.base_adapter import BaseAIAdapter
from app.ai_self_play.config.ai_config import AI_CONFIGS, GAME_CONFIG
from app.ai_self_play.adapters.deepseek_adapter import DeepseekAdapter
from app.ai_self_play.adapters.kimi_adapter import KimiAdapter
from app.ai_self_play.utils.common import safe_json_loads


class CriticEvaluator:
    """批判评估组件：评估内容的准确性、逻辑性、完整性（多AI兜底+增强容错）"""

    def __init__(self):
        # 主评估AI：deepseek，兜底AI：kimi
        self.main_evaluator = DeepseekAdapter(AI_CONFIGS["deepseek"])
        self.fallback_evaluator = KimiAdapter(AI_CONFIGS["kimi"])

    def _extract_json_from_content(self, content: str) -> str:
        """增强版：提取JSON并清理干扰字符（适配小模型返回格式）"""
        if not content:
            return ""
        # 1. 移除代码块标记、多余换行/制表符
        content = content.strip().replace("```json", "").replace("```", "").replace("\n", "").replace("\t", "")
        # 2. 匹配JSON大括号范围（兼容冗余前缀/后缀）
        json_pattern = r'\{[\s\S]*\}'
        matches = re.findall(json_pattern, content)
        if matches:
            return matches[0].strip()
        # 3. 兜底：直接找首尾大括号 + 修复单引号
        try:
            start_idx = content.find("{")
            end_idx = content.rfind("}") + 1
            if start_idx != -1 and end_idx != 0:
                json_str = content[start_idx:end_idx].strip()
                json_str = json_str.replace("'", "\"")  # 单引号→双引号
                return json_str
        except:
            pass
        return ""

    def _evaluate_with_ai(self, ai_adapter: BaseAIAdapter, prompt: str) -> Dict:
        """增强版：AI评估+字段兜底+调试日志"""
        messages = [{"role": "user", "content": prompt}]
        try:
            eval_result = ai_adapter.generate(messages, temperature=0.1)
            # 新增：打印AI原始返回（调试用）
            print(f"【调试】{ai_adapter.__class__.__name__} 原始返回：{eval_result}")

            if not eval_result:
                raise ValueError("AI返回空内容")

            json_str = self._extract_json_from_content(eval_result)
            result = safe_json_loads(json_str)

            # 核心修复：字段缺失自动补全
            if not result:
                result = {}
            # 分数兜底（0-100区间）
            if "score" not in result or not isinstance(result["score"], (int, float)):
                result["score"] = 50  # 默认兜底分数
            else:
                result["score"] = max(0, min(100, int(result["score"])))
            # 建议兜底
            if "suggestion" not in result or not isinstance(result["suggestion"], str):
                result["suggestion"] = "未提供优化建议（评估AI返回格式异常）"

            return result
        except Exception as e:
            print(f"评估失败（AI: {ai_adapter.__class__.__name__}）: {e}")
            return None

    def evaluate(self, user_prompt: str, content: str, context: List[Dict] = None) -> Dict:
        """
        批判评估（主AI失败则自动切换兜底AI）
        :param user_prompt: 用户原始请求
        :param content: 需要评估的内容
        :param context: 博弈上下文
        :return: 评估结果（分数+建议）
        """
        # 优化提示词：简化指令+强化格式要求（适配小模型）
        eval_prompt = f"""
请严格按照以下要求输出JSON，仅包含score和suggestion字段，无其他内容：
1. 评估维度（总分100分）：
   - 准确性（0-40分）：是否符合用户需求、无事实错误
   - 逻辑性（0-30分）：结构清晰、论证合理
   - 完整性（0-30分）：覆盖核心需求、无关键信息缺失
2. 总分=准确性+逻辑性+完整性
3. 输出格式（必须严格遵守，无思考过程、无代码块）：
{{
  "score": 85,
  "suggestion": "内容准确性达标，但逻辑性需优化，建议补充论证过程"
}}

需要评估的内容：
- 用户需求：{user_prompt}
- 待评估内容：{content}
        """

        # 先用主AI（deepseek）评估
        result = self._evaluate_with_ai(self.main_evaluator, eval_prompt)
        if result:
            return result
        # 主AI失败，用兜底AI（kimi）评估
        result = self._evaluate_with_ai(self.fallback_evaluator, eval_prompt)
        if result:
            return result
        # 所有AI都失败，返回默认结果
        return {
            "score": GAME_CONFIG["min_evaluation_score"] - 10,
            "suggestion": "评估失败，请优化内容完整性和逻辑性"
        }