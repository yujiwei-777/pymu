from flask import request
from flask_restx import Namespace, Resource, fields
import logging

# 导入AI自博弈核心函数
from app.ai_self_play import run_ai_self_play
from app.ai_self_play.config.ai_config import AI_CONFIGS

# ===================== 初始化日志 =====================
logger = logging.getLogger(__name__)

# ===================== 初始化命名空间 =====================
api = Namespace('ai-self-play', description='AI自博弈相关接口')

# ===================== 定义请求/响应模型（适配实际返回字段） =====================
# 请求参数模型（不变）
ai_self_play_request_model = api.model('AISelfPlayRequest', {
    'user_prompt': fields.String(required=True, description='用户原始对话/需求文本'),
    'preferred_ais': fields.List(fields.String, required=False, default=None,
                                 description='优先使用的AI列表，如["deepseek", "doubao", "kimi"]')
})

# 修正：评估历史项模型（匹配实际返回的字段）
evaluation_history_item_model = api.model('EvaluationHistoryItem', {
    'iteration': fields.Integer(description='迭代轮次'),
    'critic_score': fields.Float(description='批评维度评分'),  # 新增
    'creative_score': fields.Float(description='创意维度评分'), # 新增
    'final_score': fields.Float(description='本轮综合评分'),    # 新增
    'critic_suggestion': fields.String(description='批评维度改进建议'), # 新增
    'creative_suggestion': fields.String(description='创意维度评价'), # 新增
    # 保留原有字段（如果实际返回里有）
    'content': fields.String(description='本轮生成内容', required=False),
    'feedback': fields.String(description='本轮评估反馈', required=False),
    'ai_name': fields.String(description='本轮使用的AI名称', required=False)
})

# 修正：主响应模型（补充 all_used_ais 字段）
ai_self_play_response_model = api.model('AISelfPlayResponse', {
    'status': fields.String(required=True, description='执行状态（success/failed）'),
    'final_content': fields.String(description='最终优化后的内容'),
    'iterations': fields.Integer(description='实际迭代次数'),
    'max_iterations': fields.Integer(description='最大迭代次数'),
    'final_score': fields.Float(description='最终评估分数'),
    'evaluation_history': fields.List(fields.Nested(evaluation_history_item_model),
                                      description='每轮评估的详细记录'),
    'used_ai': fields.String(description='实际使用的AI名称'),
    'all_used_ais': fields.List(fields.String, description='参与迭代的所有AI列表', required=False), # 新增
    'error': fields.String(description='错误信息（仅status为failed时有值）', required=False)
})

# ===================== 定义接口资源 =====================
@api.route('/run')
class AISelfPlayRunResource(Resource):
    @api.doc('执行AI自博弈')
    @api.expect(ai_self_play_request_model)
    @api.marshal_with(ai_self_play_response_model, code=200)  # 现在模型和实际返回字段匹配
    def post(self):
        """迭代生成和评估用户需求。"""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            api.abort(400, '请求必须是 JSON 对象')
        prompt = data.get('user_prompt')
        preferred = data.get('preferred_ais')
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
            api.abort(400, '请输入 1–4000 个字符')
        if preferred is not None and (
            not isinstance(preferred, list) or
            any(not isinstance(name, str) or name not in AI_CONFIGS for name in preferred)
        ):
            api.abort(400, '包含未知的 AI 服务')
        if not any(config['base_url'] for config in AI_CONFIGS.values()):
            api.abort(503, 'AI 服务尚未配置')
        try:
            return run_ai_self_play(prompt.strip(), preferred), 200
        except Exception:
            logger.exception('AI self-play failed')
            api.abort(502, 'AI 服务调用失败')


@api.route('/health')
class AISelfPlayHealthResource(Resource):
    def get(self):
        configured = [name for name, config in AI_CONFIGS.items() if config['base_url']]
        if not configured:
            return {'status': 'unavailable', 'message': 'AI 服务尚未配置'}, 503
        return {'status': 'success', 'engine_status': 'configured', 'providers': configured}, 200
