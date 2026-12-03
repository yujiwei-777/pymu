# evaluator/creative_evaluator.py
import json
import re
from typing import Dict, List
from app.ai_self_play.adapters.base_adapter import BaseAIAdapter
from app.ai_self_play.config.ai_config import AI_CONFIGS, GAME_CONFIG
from app.ai_self_play.adapters.doubao_adapter import DoubaoAdapter
from app.ai_self_play.adapters.kimi_adapter import KimiAdapter
from app.ai_self_play.utils.common import safe_json_loads


class CreativeEvaluator:
    """创新评估组件：评估内容的创新性、独特性、实用性（多AI兜底）"""

    def __init__(self):
        # 主评估AI：doubao，兜底AI：kimi
        self.main_evaluator = DoubaoAdapter(AI_CONFIGS["doubao"])
        self.fallback_evaluator = KimiAdapter(AI_CONFIGS["kimi"])

    def _extract_json_from_content(self, content: str) -> str:
        """增强版：从AI返回内容中提取JSON并清理干扰字符"""
        if not content:
            return ""
        # 1. 移除代码块标记、多余换行/制表符
        content = content.strip().replace("```json", "").replace("```", "").replace("\n", "").replace("\t", "")
        # 2. 匹配JSON大括号范围（兼容冗余前缀/后缀）
        json_pattern = r'\{[\s\S]*\}'
        matches = re.findall(json_pattern, content)
        if matches:
            return matches[0].strip()
        # 3. 兜底：直接找首尾大括号（兼容小模型返回的非标准格式）
        try:
            start_idx = content.find("{")
            end_idx = content.rfind("}") + 1
            if start_idx != -1 and end_idx != 0:
                json_str = content[start_idx:end_idx].strip()
                # 修复单引号→双引号（小模型常见错误）
                json_str = json_str.replace("'", "\"")
                return json_str
        except:
            pass
        return ""

    def _evaluate_with_ai(self, ai_adapter: BaseAIAdapter, prompt: str) -> Dict:
        """增强版：用指定AI执行评估，字段缺失时自动补全"""
        messages = [{"role": "user", "content": prompt}]
        try:
            eval_result = ai_adapter.generate(messages, temperature=0.1)
            # 新增：打印调试日志，定位AI返回的原始内容
            print(f"【调试】{ai_adapter.__class__.__name__} 原始返回：{eval_result}")

            if not eval_result:
                raise ValueError("AI返回空内容")

            json_str = self._extract_json_from_content(eval_result)
            result = safe_json_loads(json_str)

            # 核心修复：补全缺失的score/suggestion字段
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
        创新评估（主AI失败则自动切换兜底AI）
        :param user_prompt: 用户原始请求
        :param content: 需要评估的内容
        :param context: 博弈上下文
        :return: 评估结果（分数+建议）
        """
        # 优化提示词：简化指令+强化格式要求（适配qwen2:0.5b小模型）
        eval_prompt = f"""
请严格按照以下要求输出JSON，仅包含score和suggestion字段，无其他内容：
1. 评估维度（总分100分）：
   - 创新性（0-40分）：是否有新颖观点
   - 独特性（0-30分）：是否有个性化表达
   - 实用性（0-30分）：建议是否可落地
2. 总分=创新性+独特性+实用性
3. 输出格式（必须严格遵守，无思考过程、无代码块）：
{{
  "score": 80,
  "suggestion": "内容有创新性，但实用性需提升"
}}

需要评估的内容：
- 用户需求：{user_prompt}
- 待评估内容：{content}
        """

        # 先用主AI（doubao）评估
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
            "suggestion": "评估失败，请增加内容的创新性和实用性"
        }