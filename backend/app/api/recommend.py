from flask import request
from flask_restx import Namespace, Resource, fields, reqparse
from flask_jwt_extended import jwt_required
from app.models.item import Item
from app.utils.decorators import get_current_user
from app.services.recommend_service import RecommendationService
from sqlalchemy import desc

api = Namespace('recommend', description='推荐相关接口')

# ========== 数据模型定义 ==========

# 推荐物品模型
recommend_item_model = api.model('RecommendItem', {
    'id': fields.Integer(description='物品ID'),
    'name': fields.String(description='物品名称'),
    'summary': fields.String(description='物品简介'),
    'detail': fields.String(description='物品详情'),
    'cover_image': fields.String(description='封面图片'),
    'price': fields.Float(description='价格'),
    'category_id': fields.Integer(description='分类ID'),
    'category_name': fields.String(description='分类名称'),
    'view_count': fields.Integer(description='浏览量'),
    'like_count': fields.Integer(description='点赞数'),
    'collect_count': fields.Integer(description='收藏数'),
    'comment_count': fields.Integer(description='评论数'),
    'avg_rating': fields.Float(description='平均评分'),
    'hot_score': fields.Float(description='热度分数'),
    'similarity_score': fields.Float(description='相似度分数'),
    'status': fields.Integer(description='状态'),
    'created_at': fields.String(description='创建时间')
})

# 个性化推荐响应模型
personalized_response = api.model('PersonalizedResponse', {
    'recommendations': fields.List(fields.Nested(recommend_item_model), description='推荐列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

# 基于物品的推荐响应模型
item_based_response = api.model('ItemBasedResponse', {
    'item': fields.Raw(description='当前物品信息'),
    'recommendations': fields.List(fields.Nested(recommend_item_model), description='相似物品推荐')
})

# 热门推荐响应模型
popular_response = api.model('PopularResponse', {
    'items': fields.List(fields.Nested(recommend_item_model), description='热门物品列表'),
    'total': fields.Integer(description='总数')
})

# 新品推荐响应模型
new_items_response = api.model('NewItemsResponse', {
    'items': fields.List(fields.Nested(recommend_item_model), description='新品列表'),
    'total': fields.Integer(description='总数')
})

# ========== 请求参数解析器 ==========

# 个性化推荐参数
personalized_parser = reqparse.RequestParser()
personalized_parser.add_argument('page', type=int, default=1, help='页码')
personalized_parser.add_argument('per_page', type=int, default=20, help='每页数量')

# 热门推荐参数
popular_parser = reqparse.RequestParser()
popular_parser.add_argument('category_id', type=int, help='分类ID')
popular_parser.add_argument('limit', type=int, default=20, help='返回数量')

# 新品推荐参数
new_items_parser = reqparse.RequestParser()
new_items_parser.add_argument('limit', type=int, default=20, help='返回数量')


@api.route('/personalized')
class PersonalizedRecommend(Resource):
    @jwt_required()
    @api.expect(personalized_parser)
    @api.marshal_with(personalized_response)
    @api.response(200, '获取成功', personalized_response)
    @api.doc(description='获取个性化推荐 - 基于物品的协同过滤')
    def get(self):
        """获取按预测评分排序的推荐。"""
        user = get_current_user()
        if not user or not user.status:
            api.abort(401, '用户不存在或已被禁用')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        if page < 1 or not 1 <= per_page <= 100:
            api.abort(400, '页码需大于 0，每页数量须在 1–100 之间')

        rows, total = RecommendationService.paginate_for_user(user.id, page, per_page)
        return {
            'recommendations': [
                {**item.to_dict(), 'similarity_score': round(min(score / 10, 1.0), 3) if score else None}
                for item, score in rows
            ],
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page,
        }, 200


@api.route('/item-based/<int:item_id>')
class ItemBasedRecommend(Resource):
    @api.marshal_with(item_based_response)
    @api.response(200, '获取成功', item_based_response)
    @api.response(404, '物品不存在')
    @api.doc(description='基于物品的推荐')
    def get(self, item_id):
        """获取相似物品推荐"""
        item = Item.query.filter_by(id=item_id, status=1).first_or_404()
        
        # Simple item-based recommendation
        # Get items from the same category
        similar_items = Item.query.filter(
            Item.category_id == item.category_id,
            Item.id != item_id,
            Item.status == 1
        ).order_by(desc(Item.hot_score)).limit(20).all()
        
        items_data = []
        for similar_item in similar_items:
            item_dict = similar_item.to_dict()
            # Calculate simple similarity based on category and price range
            price_diff = abs(similar_item.price - item.price) if similar_item.price and item.price else 0
            similarity = 1.0 - min(price_diff / 100, 1.0)  # Simple similarity calculation
            item_dict['similarity_score'] = round(similarity, 2)
            items_data.append(item_dict)
        
        # Sort by similarity score
        items_data.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        return {
            'item': item.to_dict(),
            'recommendations': items_data[:10]  # Return top 10
        }, 200


@api.route('/popular')
class PopularRecommend(Resource):
    @api.expect(popular_parser)
    @api.marshal_with(popular_response)
    @api.response(200, '获取成功', popular_response)
    @api.doc(description='热门推荐')
    def get(self):
        """获取热门推荐"""
        category_id = request.args.get('category_id', type=int)
        limit = min(max(request.args.get('limit', 20, type=int), 1), 100)
        
        query = Item.query.filter_by(status=1)
        
        if category_id:
            query = query.filter_by(category_id=category_id)
        
        # Get popular items based on hot score
        popular_items = query.order_by(desc(Item.hot_score)).limit(limit).all()
        
        return {
            'items': [item.to_dict() for item in popular_items],
            'total': len(popular_items)
        }, 200


@api.route('/new')
class NewItemsRecommend(Resource):
    @api.expect(new_items_parser)
    @api.marshal_with(new_items_response)
    @api.response(200, '获取成功', new_items_response)
    @api.doc(description='新品推荐')
    def get(self):
        """获取新品推荐"""
        limit = min(max(request.args.get('limit', 20, type=int), 1), 100)
        
        # Get newest items
        new_items = Item.query.filter_by(status=1)\
            .order_by(desc(Item.created_at))\
            .limit(limit).all()
        
        return {
            'items': [item.to_dict() for item in new_items],
            'total': len(new_items)
        }, 200