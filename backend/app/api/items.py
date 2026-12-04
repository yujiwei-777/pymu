from flask import request
from flask_restx import Namespace, Resource, fields, reqparse
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, desc, asc, and_, or_
from sqlalchemy.orm import joinedload
from datetime import datetime, timedelta
from app import db
from app.models.item import Item, Category
from app.models.behavior import UserBehavior, UserLike, UserCollection, UserRating
from app.models.system import Banner
from app.models.comment import Comment
from app.utils.decorators import get_current_user

api = Namespace('items', description='物品相关接口')

# ========== 数据模型定义 ==========

# 轮播图模型
banner_model = api.model('Banner', {
    'id': fields.Integer(description='轮播图ID'),
    'title': fields.String(description='标题'),
    'image_path': fields.String(description='图片路径'),
    'link_url': fields.String(description='跳转链接'),
    'sort_order': fields.Integer(description='排序顺序'),
    'status': fields.Integer(description='状态：0-禁用，1-启用'),
    'created_at': fields.String(description='创建时间')
})

# 轮播图列表响应模型
banner_list_response = api.model('BannerListResponse', {
    'banners': fields.List(fields.Nested(banner_model), description='轮播图列表')
})

# 分类模型
category_model = api.model('Category', {
    'id': fields.Integer(description='分类ID'),
    'name': fields.String(description='分类名称'),
    'description': fields.String(description='分类描述'),
    'sort_order': fields.Integer(description='排序顺序'),
    'status': fields.Integer(description='状态：1-启用，0-禁用')
})

# 物品基础模型
item_base_model = api.model('ItemBase', {
    'id': fields.Integer(description='物品ID'),
    'name': fields.String(description='物品名称'),
    'summary': fields.String(description='物品简介'),
    'detail': fields.String(description='物品详情'),
    'price': fields.Float(description='价格'),
    'cover_image': fields.String(description='封面图片'),
    'category_id': fields.Integer(description='分类ID'),
    'file_path': fields.String(description='附件路径'),
    'category_name': fields.String(description='分类名称'),
    'status': fields.Integer(description='状态：1-上架，0-下架'),
    'view_count': fields.Integer(description='浏览量'),
    'like_count': fields.Integer(description='点赞数'),
    'collect_count': fields.Integer(description='收藏数'),
    'comment_count': fields.Integer(description='评论数'),
    'avg_rating': fields.Float(description='平均评分'),
    'hot_score': fields.Float(description='热度分数'),
    'created_at': fields.String(description='创建时间')
})
# 附件路径响应模型
attachment_path_model = api.model('AttachmentPathResponse', {
    'item_id': fields.Integer(description='物品ID'),
    'file_path': fields.String(description='附件路径'),
    'name': fields.String(description='物品名称'),
    'message': fields.String(description='响应消息')
})
# 物品详情模型（包含用户交互状态）
item_detail_model = api.inherit('ItemDetail', item_base_model, {
    'is_liked': fields.Boolean(description='当前用户是否点赞'),
    'is_collected': fields.Boolean(description='当前用户是否收藏'),
    'user_rating': fields.Integer(description='当前用户评分')
})

# 筛选条件模型
filter_info_model = api.model('FilterInfo', {
    'category_id': fields.Integer(description='分类ID'),
    'keyword': fields.String(description='搜索关键词'),
    'date_filter': fields.String(description='日期筛选'),
    'date_from': fields.String(description='开始日期'),
    'date_to': fields.String(description='结束日期'),
    'price_min': fields.Float(description='最低价格'),
    'price_max': fields.Float(description='最高价格')
})

# 排序信息模型
sort_info_model = api.model('SortInfo', {
    'field': fields.String(description='排序字段'),
    'order': fields.String(description='排序方向：asc/desc')
})

# 物品列表响应模型
item_list_response = api.model('ItemListResponse', {
    'items': fields.List(fields.Nested(item_base_model), description='物品列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数'),
    'filters': fields.Nested(filter_info_model, description='筛选条件'),
    'sort': fields.Nested(sort_info_model, description='排序信息')
})

# 评分请求模型
rate_request_model = api.model('RateRequest', {
    'rating': fields.Integer(required=True, description='评分（1-5）', min=1, max=5)
})

# 评论请求模型
comment_request_model = api.model('CommentRequest', {
    'content': fields.String(required=True, description='评论内容', min_length=1, max_length=500),
    'parent_id': fields.Integer(description='父评论ID（用于回复）')
})

# 用户信息模型（用于评论）
user_info_model = api.model('UserInfo', {
    'id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'avatar': fields.String(description='头像')
})

# 评论模型
comment_model = api.model('Comment', {
    'id': fields.Integer(description='评论ID'),
    'user_id': fields.Integer(description='用户ID'),
    'user': fields.Nested(user_info_model, description='用户信息'),
    'item_id': fields.Integer(description='物品ID'),
    'content': fields.String(description='评论内容'),
    'parent_id': fields.Integer(description='父评论ID'),
    'replies': fields.List(fields.Raw, description='回复列表'),
    'status': fields.Integer(description='状态'),
    'created_at': fields.String(description='创建时间')
})

# 评论列表响应模型
comment_list_response = api.model('CommentListResponse', {
    'items': fields.List(fields.Nested(comment_model), description='评论列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

# 评论创建响应模型
comment_create_response = api.model('CommentCreateResponse', {
    'message': fields.String(description='响应消息'),
    'comment': fields.Nested(comment_model, description='创建的评论')
})

# 搜索响应模型
search_response = api.model('SearchResponse', {
    'query': fields.String(description='搜索关键词'),
    'results': fields.List(fields.Nested(item_base_model), description='搜索结果'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数'),
    'filters_applied': fields.Raw(description='应用的筛选条件'),
    'sort': fields.Nested(sort_info_model, description='排序信息')
})

# 操作响应模型
operation_response = api.model('OperationResponse', {
    'message': fields.String(description='操作结果消息')
})
# 批量附件路径请求参数
batch_attachment_parser = reqparse.RequestParser()
batch_attachment_parser.add_argument('item_ids', type=str, required=True, help='物品ID列表（逗号分隔，如 1,2,3）')

# 批量附件路径响应模型
batch_attachment_model = api.model('BatchAttachmentPathResponse', {
    'attachments': fields.List(fields.Nested(attachment_path_model), description='附件路径列表'),
    'total': fields.Integer(description='有效数量'),
    'message': fields.String(description='响应消息')
})

# 点赞响应模型
like_response = api.model('LikeResponse', {
    'message': fields.String(description='操作结果消息'),
    'like_count': fields.Integer(description='点赞数')
})

# 收藏响应模型
collect_response = api.model('CollectResponse', {
    'message': fields.String(description='操作结果消息'),
    'collect_count': fields.Integer(description='收藏数')
})

# 评分响应模型
rate_response = api.model('RateResponse', {
    'message': fields.String(description='操作结果消息'),
    'avg_rating': fields.Float(description='平均评分')
})

# 热门物品响应模型
hot_items_response = api.model('HotItemsResponse', {
    'items': fields.List(fields.Nested(item_base_model), description='热门物品列表')
})

# 分类列表响应模型
category_list_response = api.model('CategoryListResponse', {
    'categories': fields.List(fields.Nested(category_model), description='分类列表')
})

# 分类物品响应模型
category_items_response = api.model('CategoryItemsResponse', {
    'category': fields.Nested(category_model, description='分类信息'),
    'items': fields.List(fields.Nested(item_base_model), description='物品列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

# ========== 请求参数解析器 ==========

# 物品列表查询参数
item_list_parser = reqparse.RequestParser()
item_list_parser.add_argument('page', type=int, default=1, help='页码')
item_list_parser.add_argument('per_page', type=int, default=20, help='每页数量')
item_list_parser.add_argument('category_id', type=int, help='分类ID')
item_list_parser.add_argument('keyword', type=str, help='搜索关键词')
item_list_parser.add_argument('date_filter', type=str, choices=['today', 'week', 'month', 'year'], help='日期筛选')
item_list_parser.add_argument('date_from', type=str, help='开始日期（YYYY-MM-DD）')
item_list_parser.add_argument('date_to', type=str, help='结束日期（YYYY-MM-DD）')
item_list_parser.add_argument('price_min', type=float, help='最低价格')
item_list_parser.add_argument('price_max', type=float, help='最高价格')
item_list_parser.add_argument('sort', type=str, default='created', choices=['created', 'hot', 'rating', 'price', 'view_count', 'like_count', 'comment_count', 'collect_count'], help='排序字段')
item_list_parser.add_argument('order', type=str, default='desc', choices=['asc', 'desc'], help='排序方向')

# 搜索参数解析器
search_parser = reqparse.RequestParser()
search_parser.add_argument('q', type=str, required=True, help='搜索关键词')
search_parser.add_argument('category_id', type=int, help='分类ID')
search_parser.add_argument('price_min', type=float, help='最低价格')
search_parser.add_argument('price_max', type=float, help='最高价格')
search_parser.add_argument('min_rating', type=float, help='最低评分')
search_parser.add_argument('sort', type=str, default='relevance', choices=['relevance', 'hot', 'rating', 'price', 'created'], help='排序字段')
search_parser.add_argument('order', type=str, default='desc', choices=['asc', 'desc'], help='排序方向')
search_parser.add_argument('page', type=int, default=1, help='页码')
search_parser.add_argument('per_page', type=int, default=20, help='每页数量')

# 分页参数解析器
page_parser = reqparse.RequestParser()
page_parser.add_argument('page', type=int, default=1, help='页码')
page_parser.add_argument('per_page', type=int, default=20, help='每页数量')


@api.route('')
class ItemList(Resource):
    @api.expect(item_list_parser)
    @api.marshal_with(item_list_response)
    @api.response(200, '获取成功', item_list_response)
    @api.doc(description='''获取物品列表
    
    排序选项:
    - created: 创建时间
    - hot: 热度分数
    - rating: 平均评分
    - price: 价格
    - view_count: 浏览量
    - like_count: 点赞数
    - comment_count: 评论数
    - collect_count: 收藏数
    
    日期筛选:
    - date_filter: today(今日), week(本周), month(本月), year(今年)
    - date_from/date_to: 自定义日期范围 (格式: YYYY-MM-DD)
    
    价格筛选:
    - price_min/price_max: 价格范围
    ''')
    def get(self):
        """获取物品列表 - 支持多维度筛选和排序"""
        # Pagination parameters
        page = max(request.args.get('page', 1, type=int), 1)
        per_page = min(max(request.args.get('per_page', 20, type=int), 1), 100)
        
        # Filter parameters
        category_id = request.args.get('category_id', type=int)
        keyword = request.args.get('keyword', '').strip()
        date_filter = request.args.get('date_filter')  # today, week, month, year
        date_from = request.args.get('date_from')  # YYYY-MM-DD
        date_to = request.args.get('date_to')  # YYYY-MM-DD
        price_min = request.args.get('price_min', type=float)
        price_max = request.args.get('price_max', type=float)
        
        # Sort parameters
        sort = request.args.get('sort', 'created')  
        order = request.args.get('order', 'desc')  # asc, desc
        
        # Base query
        query = Item.query.filter_by(status=1)
        
        # Filter by category
        if category_id:
            query = query.filter_by(category_id=category_id)
        
        # Search by keyword in name only
        if keyword:
            query = query.filter(Item.name.contains(keyword, autoescape=True))
        
        # Filter by date
        if date_filter:
            now = datetime.now()
            if date_filter == 'today':
                start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
                query = query.filter(Item.created_at >= start_date)
            elif date_filter == 'week':
                start_date = now - timedelta(days=7)
                query = query.filter(Item.created_at >= start_date)
            elif date_filter == 'month':
                start_date = now - timedelta(days=30)
                query = query.filter(Item.created_at >= start_date)
            elif date_filter == 'year':
                start_date = now - timedelta(days=365)
                query = query.filter(Item.created_at >= start_date)
        
        # Custom date range filter
        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Item.created_at >= date_from_obj)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
                # Add 1 day to include items created on date_to
                date_to_obj = date_to_obj + timedelta(days=1)
                query = query.filter(Item.created_at < date_to_obj)
            except ValueError:
                pass
        
        # Filter by price range
        if price_min is not None:
            query = query.filter(Item.price >= price_min)
        if price_max is not None:
            query = query.filter(Item.price <= price_max)
        
        # Sort logic - support multiple dimensions
        sort_options = {
            'created': Item.created_at,
            'hot': Item.hot_score,
            'rating': Item.avg_rating,
            'price': Item.price,
            'view_count': Item.view_count,
            'like_count': Item.like_count,
            'comment_count': Item.comment_count,
            'collect_count': Item.collect_count
        }
        
        sort_column = sort_options.get(sort, Item.created_at)
        
        if order == 'desc':
            order_by = desc(sort_column)
        else:
            order_by = asc(sort_column)
        
        # Secondary sort by created_at for stable ordering
        if sort != 'created':
            query = query.order_by(order_by, desc(Item.created_at))
        else:
            query = query.order_by(order_by)
        
        # Stable ordering keeps tied rows on the same page across requests.
        query = query.options(joinedload(Item.category)).order_by(Item.id.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Build response
        return {
            'items': [item.to_dict() for item in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages,
            'filters': {
                'category_id': category_id,
                'keyword': keyword,
                'date_filter': date_filter,
                'date_from': date_from,
                'date_to': date_to,
                'price_min': price_min,
                'price_max': price_max
            },
            'sort': {
                'field': sort,
                'order': order
            }
        }, 200


@api.route('/<int:item_id>')
class ItemDetail(Resource):
    @api.marshal_with(item_detail_model)
    @api.response(200, '获取成功', item_detail_model)
    @api.response(404, '物品不存在')
    def get(self, item_id):
        """获取物品详情"""
        item = Item.query.get(item_id)
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        # Check if user has liked/collected/rated
        user_data = {'is_liked': False, 'is_collected': False, 'user_rating': 0}
        
        try:
            from flask_jwt_extended import verify_jwt_in_request
            verify_jwt_in_request(optional=True)
            user = get_current_user()
            if user:
                user_data['is_liked'] = UserLike.query.filter_by(
                    user_id=user.id, item_id=item_id
                ).first() is not None
                
                user_data['is_collected'] = UserCollection.query.filter_by(
                    user_id=user.id, item_id=item_id
                ).first() is not None
                
                rating = UserRating.query.filter_by(
                    user_id=user.id, item_id=item_id
                ).first()
                user_data['user_rating'] = rating.rating if rating else 0
        except:
            pass
        
        result = item.to_dict(detail=True)
        result.update(user_data)
        
        return result, 200


@api.route('/<int:item_id>/view')
class ItemView(Resource):
    @api.response(200, '记录成功', operation_response)
    @api.response(404, '物品不存在')
    def post(self, item_id):
        """记录浏览"""
        item = Item.query.get(item_id)
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        # Update view count
        item.view_count += 1
        
        # Record behavior if user is logged in
        try:
            from flask_jwt_extended import verify_jwt_in_request
            verify_jwt_in_request(optional=True)
            user = get_current_user()
            if user:
                behavior = UserBehavior(
                    user_id=user.id,
                    item_id=item_id,
                    behavior_type='view'
                )
                db.session.add(behavior)
        except:
            pass
        
        item.update_hot_score()
        db.session.commit()
        
        return {'message': '浏览记录成功'}, 200


@api.route('/<int:item_id>/like')
class ItemLike(Resource):
    @jwt_required()
    @api.marshal_with(like_response)
    @api.response(200, '点赞成功', like_response)
    @api.response(400, '已经点赞过了')
    @api.response(404, '物品不存在')
    def post(self, item_id):
        """点赞"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        # Check if already liked
        existing = UserLike.query.filter_by(
            user_id=user.id, item_id=item_id
        ).first()
        
        if existing:
            return {'message': '已经点赞过了'}, 400
        
        # Add like
        like = UserLike(user_id=user.id, item_id=item_id)
        behavior = UserBehavior(
            user_id=user.id,
            item_id=item_id,
            behavior_type='like'
        )
        
        item.like_count += 1
        item.update_hot_score()
        
        db.session.add(like)
        db.session.add(behavior)
        db.session.commit()
        
        return {'message': '点赞成功', 'like_count': item.like_count}, 200


@api.route('/<int:item_id>/unlike')
class ItemUnlike(Resource):
    @jwt_required()
    @api.marshal_with(like_response)
    @api.response(200, '取消成功', like_response)
    @api.response(400, '还没有点赞')
    @api.response(404, '物品不存在')
    def delete(self, item_id):
        """取消点赞"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item:
            return {'message': '物品不存在'}, 404
        
        like = UserLike.query.filter_by(
            user_id=user.id, item_id=item_id
        ).first()
        
        if not like:
            return {'message': '还没有点赞'}, 400
        
        item.like_count = max(0, item.like_count - 1)
        item.update_hot_score()
        
        db.session.delete(like)
        db.session.commit()
        
        return {'message': '取消点赞成功', 'like_count': item.like_count}, 200


@api.route('/<int:item_id>/collect')
class ItemCollect(Resource):
    @jwt_required()
    @api.marshal_with(collect_response)
    @api.response(200, '收藏成功', collect_response)
    @api.response(400, '已经收藏过了')
    @api.response(404, '物品不存在')
    def post(self, item_id):
        """收藏"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        # Check if already collected
        existing = UserCollection.query.filter_by(
            user_id=user.id, item_id=item_id
        ).first()
        
        if existing:
            return {'message': '已经收藏过了'}, 400
        
        # Add collection
        collection = UserCollection(user_id=user.id, item_id=item_id)
        behavior = UserBehavior(
            user_id=user.id,
            item_id=item_id,
            behavior_type='collect'
        )
        
        item.collect_count += 1
        item.update_hot_score()
        
        db.session.add(collection)
        db.session.add(behavior)
        db.session.commit()
        
        return {'message': '收藏成功', 'collect_count': item.collect_count}, 200


@api.route('/<int:item_id>/uncollect')
class ItemUncollect(Resource):
    @jwt_required()
    @api.marshal_with(collect_response)
    @api.response(200, '取消成功', collect_response)
    @api.response(400, '还没有收藏')
    @api.response(404, '物品不存在')
    def delete(self, item_id):
        """取消收藏"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item:
            return {'message': '物品不存在'}, 404
        
        collection = UserCollection.query.filter_by(
            user_id=user.id, item_id=item_id
        ).first()
        
        if not collection:
            return {'message': '还没有收藏'}, 400
        
        item.collect_count = max(0, item.collect_count - 1)
        item.update_hot_score()
        
        db.session.delete(collection)
        db.session.commit()
        
        return {'message': '取消收藏成功', 'collect_count': item.collect_count}, 200


@api.route('/<int:item_id>/rate')
class ItemRate(Resource):
    @jwt_required()
    @api.expect(rate_request_model)
    @api.marshal_with(rate_response)
    @api.response(200, '评分成功', rate_response)
    @api.response(400, '评分必须是1-5的整数')
    @api.response(404, '物品不存在')
    def post(self, item_id):
        """评分"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        data = request.get_json()
        rating_value = data.get('rating', 0)
        
        if not isinstance(rating_value, int) or rating_value < 1 or rating_value > 5:
            return {'message': '评分必须是1-5的整数'}, 400
        
        # Check if already rated
        rating = UserRating.query.filter_by(
            user_id=user.id, item_id=item_id
        ).first()
        
        if rating:
            # Update rating
            rating.rating = rating_value
        else:
            # Add new rating
            rating = UserRating(
                user_id=user.id,
                item_id=item_id,
                rating=rating_value
            )
            db.session.add(rating)
        
        # Record behavior
        behavior = UserBehavior(
            user_id=user.id,
            item_id=item_id,
            behavior_type='rate',
            rating=rating_value
        )
        db.session.add(behavior)
        
        # Update average rating
        avg_rating = db.session.query(func.avg(UserRating.rating))\
            .filter_by(item_id=item_id).scalar()
        item.avg_rating = round(avg_rating, 2) if avg_rating else 0
        
        db.session.commit()
        
        return {'message': '评分成功', 'avg_rating': float(item.avg_rating)}, 200


@api.route('/<int:item_id>/comments')
class ItemComments(Resource):
    @api.expect(page_parser)
    @api.marshal_with(comment_list_response)
    @api.response(200, '获取成功', comment_list_response)
    @api.response(404, '物品不存在')
    def get(self, item_id):
        """获取评论"""
        item = Item.query.get(item_id)
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        page = max(request.args.get('page', 1, type=int), 1)
        per_page = min(max(request.args.get('per_page', 20, type=int), 1), 100)
        
        # Get root comments (parent_id is None)
        query = Comment.query.filter_by(
            item_id=item_id,
            parent_id=None,
            status=1
        ).order_by(Comment.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Get comments with replies
        items = []
        for comment in pagination.items:
            comment_dict = comment.to_dict(include_replies=True)
            items.append(comment_dict)
        
        return {
            'items': items,
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }, 200
    
    @jwt_required()
    @api.expect(comment_request_model)
    @api.marshal_with(comment_create_response)
    @api.response(201, '评论成功', comment_create_response)
    @api.response(400, '参数错误')
    @api.response(404, '物品不存在')
    def post(self, item_id):
        """发表评论"""
        user = get_current_user()
        item = Item.query.get(item_id)
        
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404
        
        data = request.get_json()
        content = data.get('content', '').strip()
        parent_id = data.get('parent_id')
        
        if not content:
            return {'message': '评论内容不能为空'}, 400
        
        if len(content) > 500:
            return {'message': '评论内容不能超过500字'}, 400
        
        # Check parent comment if replying
        if parent_id:
            parent = Comment.query.get(parent_id)
            if not parent or parent.item_id != item_id:
                return {'message': '回复的评论不存在'}, 404
        
        # Create comment
        comment = Comment(
            user_id=user.id,
            item_id=item_id,
            content=content,
            parent_id=parent_id
        )
        
        # Record behavior
        behavior = UserBehavior(
            user_id=user.id,
            item_id=item_id,
            behavior_type='comment'
        )
        
        # Update comment count
        item.comment_count += 1
        item.update_hot_score()
        
        db.session.add(comment)
        db.session.add(behavior)
        db.session.commit()
        
        return {
            'message': '评论成功',
            'comment': comment.to_dict()
        }, 201


@api.route('/search')
class ItemSearch(Resource):
    @api.expect(search_parser)
    @api.marshal_with(search_response)
    @api.response(200, '搜索成功', search_response)
    @api.doc(description='''搜索接口
    
    支持功能:
    - 标题搜索
    - 分类筛选
    - 价格筛选
    - 评分筛选
    - 排序
    ''')
    def get(self):
        """搜索接口 - 在标题中搜索"""
        # Search parameters
        q = request.args.get('q', '', type=str).strip()  # Query string - ensure proper UTF-8 handling
        category_id = request.args.get('category_id', type=int)
        
        # Price range
        price_min = request.args.get('price_min', type=float)
        price_max = request.args.get('price_max', type=float)
        
        # Rating filter
        min_rating = request.args.get('min_rating', type=float)
        
        # Sort and pagination
        sort = request.args.get('sort', 'relevance')  # relevance, hot, rating, price, created
        order = request.args.get('order', 'desc')
        page = max(request.args.get('page', 1, type=int), 1)
        per_page = min(max(request.args.get('per_page', 20, type=int), 1), 100)
        
        # Base query
        query = Item.query.filter_by(status=1)
        
        # Apply search query - search in title only
        if q:
            query = query.filter(Item.name.contains(q, autoescape=True))
        
        # Category filter
        if category_id:
            query = query.filter_by(category_id=category_id)
        
        # Rating filter
        if min_rating is not None:
            query = query.filter(Item.avg_rating >= min_rating)
        
        # Price range
        if price_min is not None:
            query = query.filter(Item.price >= price_min)
        if price_max is not None:
            query = query.filter(Item.price <= price_max)
        
        # Sorting
        if sort == 'relevance' and q:
            # For relevance, just use hot_score as a proxy
            query = query.order_by(desc(Item.hot_score))
        elif sort == 'hot':
            order_by = desc(Item.hot_score) if order == 'desc' else asc(Item.hot_score)
            query = query.order_by(order_by)
        elif sort == 'rating':
            order_by = desc(Item.avg_rating) if order == 'desc' else asc(Item.avg_rating)
            query = query.order_by(order_by)
        elif sort == 'price':
            order_by = desc(Item.price) if order == 'desc' else asc(Item.price)
            query = query.order_by(order_by)
        elif sort == 'created':
            order_by = desc(Item.created_at) if order == 'desc' else asc(Item.created_at)
            query = query.order_by(order_by)
        else:
            query = query.order_by(desc(Item.created_at))
        
        query = query.options(joinedload(Item.category)).order_by(Item.id.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Build response
        return {
            'query': q,
            'results': [item.to_dict() for item in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages,
            'filters_applied': {
                'category_id': category_id,
                'min_rating': min_rating,
                'price_range': {'min': price_min, 'max': price_max}
            },
            'sort': {
                'field': sort,
                'order': order
            }
        }, 200



@api.route('/hot')
class HotItems(Resource):
    @api.param('limit', '返回数量（最多50）')
    @api.marshal_with(hot_items_response)
    @api.response(200, '获取成功', hot_items_response)
    def get(self):
        """获取热门物品"""
        limit = request.args.get('limit', 10, type=int)
        limit = min(max(limit, 1), 50)
        
        items = Item.query.filter_by(status=1)\
            .options(joinedload(Item.category))\
            .order_by(Item.hot_score.desc(), Item.id.desc())\
            .limit(limit)\
            .all()
        
        return {
            'items': [item.to_dict() for item in items]
        }, 200


@api.route('/categories')
class CategoryList(Resource):
    @api.marshal_with(category_list_response)
    @api.response(200, '获取成功', category_list_response)
    def get(self):
        """获取分类列表"""
        categories = Category.query.filter_by(status=1)\
            .order_by(Category.sort_order.asc())\
            .all()
        
        return {
            'categories': [cat.to_dict() for cat in categories]
        }, 200


@api.route('/categories/<int:category_id>/items')
class CategoryItems(Resource):
    @api.expect(page_parser)
    @api.marshal_with(category_items_response)
    @api.response(200, '获取成功', category_items_response)
    @api.response(404, '分类不存在')
    def get(self, category_id):
        """获取分类下的物品"""
        category = Category.query.get(category_id)
        if not category or category.status == 0:
            return {'message': '分类不存在'}, 404
        
        page = max(request.args.get('page', 1, type=int), 1)
        per_page = min(max(request.args.get('per_page', 20, type=int), 1), 100)
        
        query = Item.query.filter_by(
            category_id=category_id,
            status=1
        ).options(joinedload(Item.category)).order_by(Item.created_at.desc(), Item.id.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'category': category.to_dict(),
            'items': [item.to_dict() for item in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }, 200


@api.route('/banners')
class BannerList(Resource):
    @api.marshal_with(banner_list_response)
    @api.response(200, '获取成功', banner_list_response)
    def get(self):
        """获取轮播图列表"""
        banners = Banner.query.filter_by(status=1)\
            .order_by(Banner.sort_order.asc())\
            .all()
        
        return {
            'banners': [banner.to_dict() for banner in banners]
        }, 200


@api.route('/<int:item_id>/attachment')
class ItemAttachment(Resource):
    @api.marshal_with(attachment_path_model)
    @api.response(200, '获取成功', attachment_path_model)
    @api.response(404, '物品不存在或无附件')
    @api.doc(description='获取指定物品的附件路径')
    def get(self, item_id):
        """获取物品附件路径"""
        # 查询物品
        item = Item.query.get(item_id)
        if not item or item.status == 0:
            return {'message': '物品不存在'}, 404

        # 检查是否有附件路径
        if not item.file_path:
            return {'message': '该物品暂无附件'}, 404

        # 构造响应
        return {
            'item_id': item.id,
            'name': item.name,
            'file_path': item.file_path,
            'message': '附件路径获取成功'
        }, 200




@api.route('/attachments/batch')
class BatchItemAttachment(Resource):
    @api.expect(batch_attachment_parser)
    @api.marshal_with(batch_attachment_model)
    @api.response(200, '获取成功', batch_attachment_model)
    @api.doc(description='批量获取物品附件路径')
    def get(self):
        """批量获取物品附件路径"""
        # 获取参数（逗号分隔的ID字符串）
        item_ids_str = request.args.get('item_ids')
        if not item_ids_str:
            return {'message': '请传入物品ID列表'}, 400

        # 解析ID列表
        try:
            item_ids = [int(id.strip()) for id in item_ids_str.split(',') if id.strip().isdigit()]
        except:
            return {'message': '物品ID格式错误（需为数字，逗号分隔）'}, 400

        if not item_ids:
            return {'message': '无有效物品ID'}, 400

        # 查询物品并筛选有附件的记录
        items = Item.query.filter(
            Item.id.in_(item_ids),
            Item.status == 1,
            Item.file_path.isnot(None)
        ).all()

        # 构造批量响应
        attachments = [{
            'item_id': item.id,
            'name': item.name,
            'file_path': item.file_path,
            'message': '获取成功'
        } for item in items]

        return {
            'attachments': attachments,
            'total': len(attachments),
            'message': f'共获取{len(attachments)}个有效附件路径'
        }, 200