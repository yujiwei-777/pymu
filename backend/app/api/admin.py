import os
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from flask import request, current_app, url_for
from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields
from sqlalchemy import func, desc, or_
from werkzeug.datastructures import FileStorage

from app import db
from app.models.behavior import UserBehavior
from app.models.comment import Comment
from app.models.forum import ForumPost
from app.models.item import Item, Category
from app.models.system import Banner, SystemConfig
from app.models.user import User
from app.utils.decorators import admin_required
from app.utils.helpers import generate_filename
# 在admin.py顶部导入相关库
from minio import Minio
from minio.error import S3Error

UPLOAD_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg', 'ico', 'mp3', 'wav'}


def upload_media(file):
    filename = os.path.basename(file.filename or '')
    stem, ext = os.path.splitext(filename)
    extension = ext[1:].lower()
    if not stem or extension not in UPLOAD_EXTENSIONS:
        api.abort(400, '不支持的文件格式')

    unique_filename = generate_filename(filename)
    settings = current_app.config
    if not settings['MINIO_ENDPOINT']:
        file.save(Path(settings['UPLOAD_FOLDER']) / unique_filename)
        return unique_filename, url_for('uploaded_file', filename=unique_filename)

    target_bucket = settings['MINIO_BUCKET_NAME']
    if extension == 'mp3':
        target_bucket = settings['MINIO_MP3_BUCKET_NAME']
    elif extension == 'wav':
        leading_digit = '10' if stem.startswith('10') else stem[0]
        if leading_digit in {'1', '2', '3', '4', '5', '6', '7', '8', '9', '10'}:
            target_bucket = settings['MINIO_WAV_BUCKET_PREFIX'] + leading_digit

    client = Minio(
        settings['MINIO_ENDPOINT'],
        access_key=settings['MINIO_ACCESS_KEY'],
        secret_key=settings['MINIO_SECRET_KEY'],
        secure=settings['MINIO_SECURE'],
    )
    if not client.bucket_exists(target_bucket):
        try:
            client.make_bucket(target_bucket)
        except S3Error as exc:
            if exc.code != 'BucketAlreadyOwnedByYou':
                raise

    client.put_object(
        target_bucket, unique_filename, file.stream,
        length=-1, part_size=10 * 1024 * 1024, content_type=file.mimetype,
    )
    scheme = 'https' if settings['MINIO_SECURE'] else 'http'
    base = settings['MINIO_PUBLIC_BASE'] or f"{scheme}://{settings['MINIO_ENDPOINT']}"
    return unique_filename, f"{base.rstrip('/')}/{target_bucket}/{quote(unique_filename)}"


api = Namespace('admin', description='管理员相关接口')

# ===================== 以下为原有模型定义（无修改） =====================
# Request/Response Models for Swagger
user_model = api.model('User', {
    'id': fields.Integer(readonly=True, description='用户ID'),
    'username': fields.String(required=True, description='用户名'),
    'email': fields.String(required=True, description='邮箱'),
    'phone': fields.String(description='手机号'),
    'nickname': fields.String(description='昵称'),
    'avatar': fields.String(description='头像路径'),
    'gender': fields.Integer(description='性别：0-未知，1-男，2-女'),
    'birthday': fields.Date(description='生日'),
    'signature': fields.String(description='个性签名'),
    'role': fields.String(description='角色：user/admin'),
    'status': fields.Integer(description='状态：0-禁用，1-正常'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

user_input_model = api.model('UserInput', {
    'username': fields.String(required=True, description='用户名'),
    'password': fields.String(description='密码'),
    'email': fields.String(required=True, description='邮箱'),
    'phone': fields.String(description='手机号'),
    'nickname': fields.String(description='昵称'),
    'role': fields.String(description='角色：user/admin'),
    'status': fields.Integer(description='状态：0-禁用，1-正常')
})

category_model = api.model('Category', {
    'id': fields.Integer(readonly=True, description='分类ID'),
    'name': fields.String(required=True, description='分类名称'),
    'description': fields.String(description='分类描述'),
    'icon': fields.String(description='分类图标'),
    'sort_order': fields.Integer(description='排序顺序'),
    'status': fields.Integer(description='状态：0-禁用，1-启用'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

item_model = api.model('Item', {
    'id': fields.Integer(readonly=True, description='物品ID'),
    'name': fields.String(required=True, description='物品名称'),
    'category_id': fields.Integer(description='分类ID'),
    'summary': fields.String(description='物品简介'),
    'detail': fields.String(description='物品详情'),
    'cover_image': fields.String(description='封面图片'),
    'file_path': fields.String(description='附件路径'),
    'price': fields.Float(description='价格'),
    'status': fields.Integer(description='状态：0-下架，1-上架'),
    'view_count': fields.Integer(readonly=True, description='浏览量'),
    'like_count': fields.Integer(readonly=True, description='点赞数'),
    'collect_count': fields.Integer(readonly=True, description='收藏数'),
    'comment_count': fields.Integer(readonly=True, description='评论数'),
    'avg_rating': fields.Float(readonly=True, description='平均评分'),
    'hot_score': fields.Float(readonly=True, description='热度分数'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

comment_model = api.model('Comment', {
    'id': fields.Integer(readonly=True, description='评论ID'),
    'user_id': fields.Integer(description='用户ID'),
    'item_id': fields.Integer(description='物品ID'),
    'content': fields.String(description='评论内容'),
    'rating': fields.Integer(description='评分'),
    'status': fields.Integer(description='状态'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

forum_post_model = api.model('ForumPost', {
    'id': fields.Integer(readonly=True, description='帖子ID'),
    'user_id': fields.Integer(description='用户ID'),
    'title': fields.String(required=True, description='标题'),
    'content': fields.String(required=True, description='内容'),
    'category': fields.String(description='分类'),
    'status': fields.Integer(description='状态'),
    'view_count': fields.Integer(readonly=True, description='浏览量'),
    'reply_count': fields.Integer(readonly=True, description='回复数'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

banner_model = api.model('Banner', {
    'id': fields.Integer(readonly=True, description='轮播图ID'),
    'title': fields.String(required=True, description='标题'),
    'image_path': fields.String(required=True, description='图片路径'),
    'link_url': fields.String(description='跳转链接'),
    'sort_order': fields.Integer(description='排序顺序'),
    'status': fields.Integer(description='状态：0-禁用，1-启用'),
    'created_at': fields.DateTime(readonly=True, description='创建时间')
})

system_config_model = api.model('SystemConfig', {
    'id': fields.Integer(readonly=True, description='配置ID'),
    'config_key': fields.String(required=True, description='配置键'),
    'config_value': fields.String(description='配置值'),
    'config_type': fields.String(description='配置类型'),
    'description': fields.String(description='配置说明')
})

statistics_model = api.model('Statistics', {
    'total_users': fields.Integer(description='总用户数'),
    'new_users_today': fields.Integer(description='今日新增用户'),
    'new_users_week': fields.Integer(description='本周新增用户'),
    'new_users_month': fields.Integer(description='本月新增用户'),
    'total_items': fields.Integer(description='总物品数'),
    'total_categories': fields.Integer(description='总分类数'),
    'total_comments': fields.Integer(description='总评论数'),
    'total_forum_posts': fields.Integer(description='总帖子数'),
    'total_behaviors': fields.Integer(description='总行为数'),
    'active_users_today': fields.Integer(description='今日活跃用户'),
    'popular_items': fields.List(fields.Raw, description='热门物品'),
    'popular_categories': fields.List(fields.Raw, description='热门分类'),
    'server_time': fields.DateTime(description='服务器当前时间'),
    'weekly_trend': fields.Raw(description='近7天浏览/收藏趋势'),
    'category_distribution': fields.Raw(description='分类占比分布'),
    'monthly_trend': fields.Raw(description='近6个月新增趋势')
})

upload_parser = api.parser()
upload_parser.add_argument('file', location='files', type=FileStorage, required=True, help='上传的文件')

# 文件上传响应模型
upload_response_model = api.model('UploadResponse', {
    'message': fields.String(description='响应消息'),
    'filename': fields.String(description='文件名'),
    'url': fields.String(description='文件访问URL')
})

# 批量文件上传响应模型
multiple_upload_response_model = api.model('MultipleUploadResponse', {
    'message': fields.String(description='响应消息'),
    'files': fields.List(fields.Nested(api.model('FileInfo', {
        'filename': fields.String(description='文件名'),
        'url': fields.String(description='文件访问URL')
    })), description='上传的文件列表')
})

# 分页参数
pagination_parser = api.parser()
pagination_parser.add_argument('page', type=int, default=1, help='页码')
pagination_parser.add_argument('per_page', type=int, default=10, help='每页数量')
pagination_parser.add_argument('search', type=str, help='搜索关键词')

# ===================== 以下为原有接口逻辑（无修改） =====================
@api.route('/statistics')
class StatisticsResource(Resource):
    @api.doc('获取系统统计数据')
    @api.marshal_with(statistics_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取系统统计数据"""
        now = datetime.utcnow()
        today_start = datetime(now.year, now.month, now.day)
        week_start = today_start - timedelta(days=now.weekday())
        month_start = datetime(now.year, now.month, 1)

        def shift_month(dt, offset):
            """计算某月的第一天（按偏移量）"""
            month = dt.month - 1 + offset
            year = dt.year + month // 12
            month = month % 12 + 1
            return datetime(year, month, 1)

        # 用户统计
        total_users = User.query.count()
        new_users_today = User.query.filter(User.created_at >= today_start).count()
        new_users_week = User.query.filter(User.created_at >= week_start).count()
        new_users_month = User.query.filter(User.created_at >= month_start).count()

        # 物品统计
        total_items = Item.query.count()
        total_categories = Category.query.count()
        total_comments = Comment.query.count()
        total_forum_posts = ForumPost.query.count()
        total_behaviors = UserBehavior.query.count()

        # 活跃用户
        active_users_today = db.session.query(func.count(func.distinct(UserBehavior.user_id))) \
                                 .filter(UserBehavior.created_at >= today_start).scalar() or 0

        # 热门物品（基于浏览量）
        popular_items = db.session.query(
            Item.id,
            Item.name,
            Item.view_count,
            Item.like_count,
            Item.avg_rating,
            Item.collect_count,
            Item.comment_count,
            Category.name.label('category_name')
        ).join(Category, Category.id == Item.category_id) \
            .order_by(desc(Item.view_count)) \
            .limit(10).all()

        popular_items_data = [
            {
                'id': item.id,
                'name': item.name,
                'view_count': item.view_count,
                'like_count': item.like_count,
                'collect_count': item.collect_count,
                'comment_count': item.comment_count,
                'rating_avg': float(item.avg_rating) if item.avg_rating else 0,
                'category_name': item.category_name
            }
            for item in popular_items
        ]

        # 热门分类（基于物品数量）
        popular_categories = db.session.query(
            Category.id,
            Category.name,
            func.count(Item.id).label('item_count')
        ).join(Item, Category.id == Item.category_id) \
            .group_by(Category.id) \
            .order_by(desc('item_count')) \
            .limit(10).all()

        popular_categories_data = [
            {
                'id': cat.id,
                'name': cat.name,
                'item_count': cat.item_count
            }
            for cat in popular_categories
        ]

        # 分类占比（包含所有分类）
        category_distribution = db.session.query(
            Category.id,
            Category.name,
            func.count(Item.id).label('item_count')
        ).outerjoin(Item, Category.id == Item.category_id) \
            .group_by(Category.id) \
            .order_by(desc('item_count')) \
            .all()

        category_distribution_data = [
            {
                'id': cat.id,
                'name': cat.name,
                'item_count': int(cat.item_count or 0)
            }
            for cat in category_distribution
        ]

        # 近7天行为趋势（浏览/收藏）
        week_trend_start = today_start - timedelta(days=6)
        behavior_stats = db.session.query(
            func.date(UserBehavior.created_at).label('date'),
            UserBehavior.behavior_type,
            func.count(UserBehavior.id).label('count')
        ).filter(
            UserBehavior.created_at >= week_trend_start,
            UserBehavior.behavior_type.in_(['view', 'collect'])
        ).group_by('date', UserBehavior.behavior_type).all()

        weekly_trend_map = {
            (week_trend_start + timedelta(days=i)).date(): {'view': 0, 'collect': 0}
            for i in range(7)
        }
        for stat_row in behavior_stats:
            date_key = stat_row.date
            if isinstance(date_key, str):
                try:
                    date_key = datetime.strptime(date_key, '%Y-%m-%d').date()
                except Exception:
                    continue
            if date_key not in weekly_trend_map:
                weekly_trend_map[date_key] = {'view': 0, 'collect': 0}
            weekly_trend_map[date_key][stat_row.behavior_type] = stat_row.count or 0

        sorted_week_days = sorted(weekly_trend_map.keys())
        weekly_trend = {
            'dates': [d.strftime('%Y-%m-%d') for d in sorted_week_days],
            'views': [weekly_trend_map[d].get('view', 0) for d in sorted_week_days],
            'collects': [weekly_trend_map[d].get('collect', 0) for d in sorted_week_days]
        }

        # 近6个月新增音乐与乐评
        current_month_start = datetime(now.year, now.month, 1)
        month_points = []
        for offset in range(5, -1, -1):
            month_point = shift_month(current_month_start, -offset)
            next_month = shift_month(month_point, 1)
            month_label = month_point.strftime('%Y-%m')
            month_points.append({
                'label': month_label,
                'new_items': Item.query.filter(
                    Item.created_at >= month_point,
                    Item.created_at < next_month
                ).count(),
                'new_comments': Comment.query.filter(
                    Comment.created_at >= month_point,
                    Comment.created_at < next_month
                ).count()
            })

        monthly_trend = {
            'months': [m['label'] for m in month_points],
            'new_items': [m['new_items'] for m in month_points],
            'new_comments': [m['new_comments'] for m in month_points]
        }

        return {
            'total_users': total_users,
            'new_users_today': new_users_today,
            'new_users_week': new_users_week,
            'new_users_month': new_users_month,
            'total_items': total_items,
            'total_categories': total_categories,
            'total_comments': total_comments,
            'total_forum_posts': total_forum_posts,
            'total_behaviors': total_behaviors,
            'active_users_today': active_users_today,
            'popular_items': popular_items_data,
            'popular_categories': popular_categories_data,
            'server_time': now,
            'weekly_trend': weekly_trend,
            'category_distribution': category_distribution_data,
            'monthly_trend': monthly_trend
        }


@api.route('/users')
class UserListResource(Resource):
    @api.doc('获取用户列表')
    @api.expect(pagination_parser)
    @api.marshal_list_with(user_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取用户列表"""
        args = pagination_parser.parse_args()
        page = args.get('page', 1)
        per_page = args.get('per_page', 10)
        search = args.get('search', '')

        query = User.query

        if search:
            query = query.filter(
                or_(
                    User.username.contains(search),
                    User.email.contains(search),
                    User.nickname.contains(search)
                )
            )

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        return [user.to_dict(include_email=True) for user in pagination.items], 200

    @api.doc('创建新用户')
    @api.expect(user_input_model)
    @api.marshal_with(user_model, code=201)
    @jwt_required()
    @admin_required()
    def post(self):
        """创建新用户"""
        data = request.json

        # 检查用户名是否已存在
        if User.query.filter_by(username=data.get('username')).first():
            api.abort(400, '用户名已存在')

        # 检查邮箱是否已存在
        if User.query.filter_by(email=data.get('email')).first():
            api.abort(400, '邮箱已存在')

        user = User()
        user.username = data.get('username')
        user.email = data.get('email')
        user.phone = data.get('phone')
        user.nickname = data.get('nickname')
        user.role = data.get('role', 'user')
        user.status = data.get('status', 1)

        if data.get('password'):
            user.set_password(data.get('password'))

        db.session.add(user)
        db.session.commit()

        return user.to_dict(include_email=True), 201


@api.route('/users/<int:user_id>')
@api.param('user_id', '用户ID')
class UserResource(Resource):
    @api.doc('获取用户详情')
    @api.marshal_with(user_model)
    @jwt_required()
    @admin_required()
    def get(self, user_id):
        """获取用户详情"""
        user = User.query.get_or_404(user_id)
        return user.to_dict(include_email=True)

    @api.doc('更新用户信息')
    @api.expect(user_input_model)
    @api.marshal_with(user_model)
    @jwt_required()
    @admin_required()
    def put(self, user_id):
        """更新用户信息"""
        user = User.query.get_or_404(user_id)
        data = request.json

        # 更新字段
        if data.get('email') and data.get('email') != user.email:
            if User.query.filter_by(email=data.get('email')).first():
                api.abort(400, '邮箱已被使用')
            user.email = data.get('email')

        if data.get('phone'):
            user.phone = data.get('phone')
        if data.get('nickname'):
            user.nickname = data.get('nickname')
        if data.get('avatar'):
            user.avatar = data.get('avatar')
        if data.get('gender') is not None:
            user.gender = data.get('gender')
        if data.get('birthday'):
            user.birthday = data.get('birthday')
        if data.get('signature'):
            user.signature = data.get('signature')
        if 'role' in data:
            user.role = data.get('role')
        if 'status' in data:
            user.status = data.get('status')
        if data.get('password'):
            user.set_password(data.get('password'))

        db.session.commit()
        return user.to_dict(include_email=True)

    @api.doc('删除用户')
    @jwt_required()
    @admin_required()
    def delete(self, user_id):
        """删除用户"""
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()
        return {'message': '用户删除成功'}, 200


@api.route('/categories')
class CategoryListResource(Resource):
    @api.doc('获取分类列表')
    @api.expect(pagination_parser)
    @api.marshal_list_with(category_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取分类列表"""
        args = pagination_parser.parse_args()
        page = args.get('page', 1)
        per_page = args.get('per_page', 10)
        search = args.get('search', '')

        query = Category.query

        if search:
            query = query.filter(Category.name.contains(search))

        pagination = query.order_by(Category.sort_order).paginate(page=page, per_page=per_page, error_out=False)

        return [cat.to_dict() for cat in pagination.items], 200

    @api.doc('创建新分类')
    @api.expect(category_model)
    @api.marshal_with(category_model, code=201)
    @jwt_required()
    @admin_required()
    def post(self):
        """创建新分类"""
        data = request.json

        category = Category()
        category.name = data.get('name')
        category.description = data.get('description')
        category.icon = data.get('icon')
        category.sort_order = data.get('sort_order', 0)
        category.status = data.get('status', 1)

        db.session.add(category)
        db.session.commit()

        return category.to_dict(), 201


@api.route('/categories/<int:category_id>')
@api.param('category_id', '分类ID')
class CategoryResource(Resource):
    @api.doc('获取分类详情')
    @api.marshal_with(category_model)
    @jwt_required()
    @admin_required()
    def get(self, category_id):
        """获取分类详情"""
        category = Category.query.get_or_404(category_id)
        return category.to_dict()

    @api.doc('更新分类信息')
    @api.expect(category_model)
    @api.marshal_with(category_model)
    @jwt_required()
    @admin_required()
    def put(self, category_id):
        """更新分类信息"""
        category = Category.query.get_or_404(category_id)
        data = request.json

        if data.get('name'):
            category.name = data.get('name')
        if data.get('description'):
            category.description = data.get('description')
        if data.get('icon'):
            category.icon = data.get('icon')
        if 'sort_order' in data:
            category.sort_order = data.get('sort_order')
        if 'status' in data:
            category.status = data.get('status')

        db.session.commit()
        return category.to_dict()

    @api.doc('删除分类')
    @jwt_required()
    @admin_required()
    def delete(self, category_id):
        """删除分类"""
        category = Category.query.get_or_404(category_id)

        # 检查是否有物品使用此分类
        if Item.query.filter_by(category_id=category_id).first():
            api.abort(400, '该分类下还有物品，无法删除')

        db.session.delete(category)
        db.session.commit()
        return {'message': '分类删除成功'}, 200


@api.route('/items')
class ItemListResource(Resource):
    @api.doc('获取物品列表')
    @api.expect(pagination_parser)
    @api.marshal_list_with(item_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取物品列表"""
        args = pagination_parser.parse_args()
        page = args.get('page', 1)
        per_page = args.get('per_page', 10)
        search = args.get('search', '')

        query = Item.query

        if search:
            query = query.filter(
                or_(
                    Item.name.contains(search),
                    Item.summary.contains(search),
                    Item.detail.contains(search)
                )
            )

        pagination = query.order_by(desc(Item.created_at)).paginate(page=page, per_page=per_page, error_out=False)

        return [item.to_dict() for item in pagination.items], 200

    @api.doc('创建新物品')
    @api.expect(item_model)
    @api.marshal_with(item_model, code=201)
    @jwt_required()
    @admin_required()
    def post(self):
        """创建新物品"""
        data = request.json

        item = Item()
        item.name = data.get('name')
        item.category_id = data.get('category_id')
        item.summary = data.get('summary')
        item.detail = data.get('detail')
        item.cover_image = data.get('cover_image')
        item.file_path = data.get('file_path')
        item.price = data.get('price', 0)
        item.status = data.get('status', 1)

        db.session.add(item)
        db.session.commit()

        return item.to_dict(), 201


@api.route('/items/<int:item_id>')
@api.param('item_id', '物品ID')
class ItemResource(Resource):
    @api.doc('获取物品详情')
    @api.marshal_with(item_model)
    @jwt_required()
    @admin_required()
    def get(self, item_id):
        """获取物品详情"""
        item = Item.query.get_or_404(item_id)
        return item.to_dict(detail=True)

    @api.doc('更新物品信息')
    @api.expect(item_model)
    @api.marshal_with(item_model)
    @jwt_required()
    @admin_required()
    def put(self, item_id):
        """更新物品信息"""
        item = Item.query.get_or_404(item_id)
        data = request.json

        if data.get('name'):
            item.name = data.get('name')
        if 'category_id' in data:
            item.category_id = data.get('category_id')
        if data.get('summary'):
            item.summary = data.get('summary')
        if data.get('detail'):
            item.detail = data.get('detail')
        if data.get('cover_image'):
            item.cover_image = data.get('cover_image')
        if data.get('file_path'):
            item.file_path = data.get('file_path')
        if 'price' in data:
            item.price = data.get('price')
        if 'status' in data:
            item.status = data.get('status')

        db.session.commit()
        return item.to_dict()

    @api.doc('删除物品')
    @jwt_required()
    @admin_required()
    def delete(self, item_id):
        """删除物品"""
        item = Item.query.get_or_404(item_id)
        db.session.delete(item)
        db.session.commit()
        return {'message': '物品删除成功'}, 200


@api.route('/comments')
class CommentListResource(Resource):
    @api.doc('获取评论列表')
    @api.expect(pagination_parser)
    @api.marshal_list_with(comment_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取评论列表"""
        args = pagination_parser.parse_args()
        page = args.get('page', 1)
        per_page = args.get('per_page', 10)
        search = args.get('search', '')

        query = Comment.query

        if search:
            query = query.filter(Comment.content.contains(search))

        pagination = query.order_by(desc(Comment.created_at)).paginate(page=page, per_page=per_page, error_out=False)

        return [comment.to_dict() for comment in pagination.items], 200


@api.route('/comments/<int:comment_id>')
@api.param('comment_id', '评论ID')
class CommentResource(Resource):
    @api.doc('获取评论详情')
    @api.marshal_with(comment_model)
    @jwt_required()
    @admin_required()
    def get(self, comment_id):
        """获取评论详情"""
        comment = Comment.query.get_or_404(comment_id)
        return comment.to_dict()

    @api.doc('更新评论状态')
    @api.expect(comment_model)
    @api.marshal_with(comment_model)
    @jwt_required()
    @admin_required()
    def put(self, comment_id):
        """更新评论状态"""
        comment = Comment.query.get_or_404(comment_id)
        data = request.json

        if 'status' in data:
            comment.status = data.get('status')

        db.session.commit()
        return comment.to_dict()

    @api.doc('删除评论')
    @jwt_required()
    @admin_required()
    def delete(self, comment_id):
        """删除评论"""
        comment = Comment.query.get_or_404(comment_id)
        db.session.delete(comment)
        db.session.commit()
        return {'message': '评论删除成功'}, 200


@api.route('/forum/posts')
class ForumPostListResource(Resource):
    @api.doc('获取帖子列表')
    @api.expect(pagination_parser)
    @api.marshal_list_with(forum_post_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取帖子列表"""
        args = pagination_parser.parse_args()
        page = args.get('page', 1)
        per_page = args.get('per_page', 10)
        search = args.get('search', '')

        query = ForumPost.query

        if search:
            query = query.filter(
                or_(
                    ForumPost.title.contains(search),
                    ForumPost.content.contains(search)
                )
            )

        pagination = query.order_by(desc(ForumPost.created_at)).paginate(page=page, per_page=per_page, error_out=False)

        return [post.to_dict() for post in pagination.items], 200


@api.route('/forum/posts/<int:post_id>')
@api.param('post_id', '帖子ID')
class ForumPostResource(Resource):
    @api.doc('获取帖子详情')
    @api.marshal_with(forum_post_model)
    @jwt_required()
    @admin_required()
    def get(self, post_id):
        """获取帖子详情"""
        post = ForumPost.query.get_or_404(post_id)
        return post.to_dict()

    @api.doc('更新帖子状态')
    @api.expect(forum_post_model)
    @api.marshal_with(forum_post_model)
    @jwt_required()
    @admin_required()
    def put(self, post_id):
        """更新帖子状态"""
        post = ForumPost.query.get_or_404(post_id)
        data = request.json

        if 'status' in data:
            post.status = data.get('status')
        if data.get('category'):
            post.category = data.get('category')

        db.session.commit()
        return post.to_dict()

    @api.doc('删除帖子')
    @jwt_required()
    @admin_required()
    def delete(self, post_id):
        """删除帖子"""
        post = ForumPost.query.get_or_404(post_id)
        db.session.delete(post)
        db.session.commit()
        return {'message': '帖子删除成功'}, 200


@api.route('/banners')
class BannerListResource(Resource):
    @api.doc('获取轮播图列表')
    @api.marshal_list_with(banner_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取轮播图列表"""
        banners = Banner.query.order_by(Banner.sort_order).all()
        return [banner.to_dict() for banner in banners], 200

    @api.doc('创建新轮播图')
    @api.expect(banner_model)
    @api.marshal_with(banner_model, code=201)
    @jwt_required()
    @admin_required()
    def post(self):
        """创建新轮播图"""
        data = request.json

        banner = Banner()
        banner.title = data.get('title')
        banner.image_path = data.get('image_path')
        banner.link_url = data.get('link_url')
        banner.sort_order = data.get('sort_order', 0)
        banner.status = data.get('status', 1)

        db.session.add(banner)
        db.session.commit()

        return banner.to_dict(), 201


@api.route('/banners/<int:banner_id>')
@api.param('banner_id', '轮播图ID')
class BannerResource(Resource):
    @api.doc('获取轮播图详情')
    @api.marshal_with(banner_model)
    @jwt_required()
    @admin_required()
    def get(self, banner_id):
        """获取轮播图详情"""
        banner = Banner.query.get_or_404(banner_id)
        return banner.to_dict()

    @api.doc('更新轮播图信息')
    @api.expect(banner_model)
    @api.marshal_with(banner_model)
    @jwt_required()
    @admin_required()
    def put(self, banner_id):
        """更新轮播图信息"""
        banner = Banner.query.get_or_404(banner_id)
        data = request.json

        if data.get('title'):
            banner.title = data.get('title')
        if data.get('image_path'):
            banner.image_path = data.get('image_path')
        if data.get('link_url'):
            banner.link_url = data.get('link_url')
        if 'sort_order' in data:
            banner.sort_order = data.get('sort_order')
        if 'status' in data:
            banner.status = data.get('status')

        db.session.commit()
        return banner.to_dict()

    @api.doc('删除轮播图')
    @jwt_required()
    @admin_required()
    def delete(self, banner_id):
        """删除轮播图"""
        banner = Banner.query.get_or_404(banner_id)
        db.session.delete(banner)
        db.session.commit()
        return {'message': '轮播图删除成功'}, 200


@api.route('/system/configs')
class SystemConfigListResource(Resource):
    @api.doc('获取系统配置列表')
    @api.marshal_list_with(system_config_model)
    @jwt_required()
    @admin_required()
    def get(self):
        """获取系统配置列表"""
        configs = SystemConfig.query.all()
        return [config.to_dict() for config in configs], 200

    @api.doc('创建新系统配置')
    @api.expect(system_config_model)
    @api.marshal_with(system_config_model, code=201)
    @jwt_required()
    @admin_required()
    def post(self):
        """创建新系统配置"""
        data = request.json

        # 检查配置键是否已存在
        if SystemConfig.query.filter_by(config_key=data.get('config_key')).first():
            api.abort(400, '配置键已存在')

        config = SystemConfig()
        config.config_key = data.get('config_key')
        config.config_value = data.get('config_value')
        config.config_type = data.get('config_type', 'string')
        config.description = data.get('description')

        db.session.add(config)
        db.session.commit()

        return config.to_dict(), 201


@api.route('/system/configs/<int:config_id>')
@api.param('config_id', '配置ID')
class SystemConfigResource(Resource):
    @api.doc('获取系统配置详情')
    @api.marshal_with(system_config_model)
    @jwt_required()
    @admin_required()
    def get(self, config_id):
        """获取系统配置详情"""
        config = SystemConfig.query.get_or_404(config_id)
        return config.to_dict()

    @api.doc('更新系统配置')
    @api.expect(system_config_model)
    @api.marshal_with(system_config_model)
    @jwt_required()
    @admin_required()
    def put(self, config_id):
        """更新系统配置"""
        config = SystemConfig.query.get_or_404(config_id)
        data = request.json

        if data.get('config_value'):
            config.config_value = data.get('config_value')
        if data.get('config_type'):
            config.config_type = data.get('config_type')
        if data.get('description'):
            config.description = data.get('description')

        db.session.commit()
        return config.to_dict()

    @api.doc('删除系统配置')
    @jwt_required()
    @admin_required()
    def delete(self, config_id):
        """删除系统配置"""
        config = SystemConfig.query.get_or_404(config_id)
        db.session.delete(config)
        db.session.commit()
        return {'message': '配置删除成功'}, 200

# ===================== 核心修改：文件上传逻辑（单文件+批量） =====================
@api.route('/upload')
class FileUploadResource(Resource):
    @api.doc('文件上传到MinIO（永久链接）')
    @api.expect(upload_parser)
    @api.marshal_with(upload_response_model, code=200)
    @jwt_required()
    @admin_required()
    def post(self):
        """上传文件并返回访问链接。"""
        file = upload_parser.parse_args()['file']
        if not file:
            api.abort(400, '没有文件上传')
        try:
            filename, url = upload_media(file)
        except (OSError, S3Error):
            current_app.logger.exception('Media upload failed')
            api.abort(502, '文件存储失败')
        return {'message': '文件上传成功', 'filename': filename, 'url': url}, 200


@api.route('/upload/multiple')
class MultipleFileUploadResource(Resource):
    @api.doc('批量文件上传到MinIO（永久链接）')
    @api.marshal_with(multiple_upload_response_model, code=200)
    @jwt_required()
    @admin_required()
    def post(self):
        """批量上传支持的文件并返回访问链接。"""
        files = request.files.getlist('files')
        if not files:
            api.abort(400, '没有文件上传')

        uploaded = []
        for file in files:
            if os.path.splitext(file.filename or '')[1][1:].lower() not in UPLOAD_EXTENSIONS:
                continue
            try:
                filename, url = upload_media(file)
            except (OSError, S3Error):
                current_app.logger.exception('Media upload failed')
                api.abort(502, '文件存储失败')
            uploaded.append({'filename': filename, 'url': url})

        if not uploaded:
            api.abort(400, '没有支持的文件')
        return {'message': f'成功上传 {len(uploaded)} 个文件', 'files': uploaded}, 200
