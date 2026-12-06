from flask import abort, request
from flask_restx import Namespace, Resource, fields, reqparse
from flask_jwt_extended import jwt_required
from app import db
from app.models.forum import ForumPost, ForumReply, ForumPostLike
from app.utils.decorators import get_current_user
from sqlalchemy import case, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

api = Namespace('forum', description='论坛相关接口')

# ========== 数据模型定义 ==========

# 用户信息模型
user_info_model = api.model('UserInfo', {
    'id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'avatar': fields.String(description='头像')
})

# 帖子创建请求模型
post_create_model = api.model('PostCreate', {
    'title': fields.String(required=True, description='帖子标题', min_length=1, max_length=200),
    'content': fields.String(required=True, description='帖子内容', min_length=1, max_length=10000),
})

# 回复创建请求模型
reply_create_model = api.model('ReplyCreate', {
    'content': fields.String(required=True, description='回复内容', min_length=1, max_length=10000),
    'reply_to_id': fields.Integer(description='回复目标ID（如果是回复其他回复）'),
})

# 帖子模型
post_model = api.model('ForumPost', {
    'id': fields.Integer(description='帖子ID'),
    'user_id': fields.Integer(description='用户ID'),
    'user': fields.Nested(user_info_model, description='用户信息'),
    'title': fields.String(description='标题'),
    'content': fields.String(description='内容'),
    'view_count': fields.Integer(description='浏览次数'),
    'like_count': fields.Integer(description='点赞数'),
    'is_liked': fields.Boolean(description='当前用户是否已点赞'),
    'reply_count': fields.Integer(description='回复数'),
    'is_top': fields.Integer(description='是否置顶：1-是，0-否'),
    'is_essence': fields.Integer(description='是否精华：1-是，0-否'),
    'status': fields.Integer(description='状态：1-正常，0-删除'),
    'created_at': fields.String(description='创建时间'),
    'updated_at': fields.String(description='更新时间')
})

# 回复模型
reply_model = api.model('ForumReply', {
    'id': fields.Integer(description='回复ID'),
    'post_id': fields.Integer(description='帖子ID'),
    'user_id': fields.Integer(description='用户ID'),
    'user': fields.Nested(user_info_model, description='用户信息'),
    'content': fields.String(description='回复内容'),
    'reply_to_id': fields.Integer(description='回复目标ID'),
    'reply_to_user': fields.Nested(user_info_model, description='回复目标用户信息'),
    'like_count': fields.Integer(description='点赞数'),
    'status': fields.Integer(description='状态：1-正常，0-删除'),
    'created_at': fields.String(description='创建时间')
})

# 帖子列表响应模型
post_list_response = api.model('PostListResponse', {
    'posts': fields.List(fields.Nested(post_model), description='帖子列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

# 帖子创建响应模型
post_create_response = api.model('PostCreateResponse', {
    'message': fields.String(description='响应消息'),
    'post': fields.Nested(post_model, description='创建的帖子')
})

# 回复列表响应模型
reply_list_response = api.model('ReplyListResponse', {
    'replies': fields.List(fields.Nested(reply_model), description='回复列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'per_page': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

# 回复创建响应模型
reply_create_response = api.model('ReplyCreateResponse', {
    'message': fields.String(description='响应消息'),
    'reply': fields.Nested(reply_model, description='创建的回复')
})

# 操作响应模型
operation_response = api.model('OperationResponse', {
    'message': fields.String(description='操作结果消息')
})

# ========== 请求参数解析器 ==========

# 帖子列表查询参数
post_list_parser = reqparse.RequestParser()
post_list_parser.add_argument('page', type=int, default=1, help='页码')
post_list_parser.add_argument('per_page', type=int, default=20, help='每页数量')
post_list_parser.add_argument('sort', type=str, default='latest', choices=['latest', 'hot', 'replies'], help='排序方式')

# 分页参数
page_parser = reqparse.RequestParser()
page_parser.add_argument('page', type=int, default=1, help='页码')
page_parser.add_argument('per_page', type=int, default=20, help='每页数量')


def active_user():
    user = get_current_user()
    if not user or user.status != 1:
        abort(401, '账号不可用')
    return user


def visible_post(post_id):
    return ForumPost.query.filter_by(id=post_id, status=1).first_or_404()


def request_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, '请求内容必须是 JSON 对象')
    return data


def paginate(query, key):
    page = max(1, request.args.get('page', 1, type=int))
    per_page = min(100, max(1, request.args.get('per_page', 20, type=int)))
    result = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        key: [row.to_dict() for row in result.items],
        'total': result.total,
        'page': result.page,
        'per_page': result.per_page,
        'pages': result.pages,
    }


def increment(model, column, row_id, delta):
    value = column + delta
    if delta < 0:
        value = case((column > 0, value), else_=0)
    db.session.execute(update(model).where(model.id == row_id).values({column: value}))


def create_like(user_id, model, row_id, field):
    db.session.add(ForumPostLike(user_id=user_id, **{field: row_id}))
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        if ForumPostLike.query.filter_by(user_id=user_id, **{field: row_id}).first():
            abort(400, '已经点赞过了')
        raise
    increment(model, model.like_count, row_id, 1)
    db.session.commit()
    return {'message': '点赞成功'}, 200


@api.route('/posts')
class ForumPosts(Resource):
    @api.expect(post_list_parser)
    @api.marshal_with(post_list_response)
    @api.response(200, '获取成功', post_list_response)
    @api.doc(description='获取帖子列表')
    def get(self):
        """获取帖子列表"""
        sort = {'hot': ForumPost.like_count, 'replies': ForumPost.reply_count}
        column = sort.get(request.args.get('sort'), ForumPost.created_at)
        query = ForumPost.query.filter_by(status=1).options(joinedload(ForumPost.user))
        return paginate(query.order_by(ForumPost.is_top.desc(), column.desc(), ForumPost.id.desc()), 'posts')
    
    @jwt_required()
    @api.expect(post_create_model, validate=True)
    @api.marshal_with(post_create_response, code=201)
    @api.response(201, '创建成功', post_create_response)
    @api.response(400, '参数错误')
    def post(self):
        """发布新帖子"""
        user = active_user()
        data = request_object()
        
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        
        if not title or not content:
            abort(400, '标题和内容不能为空')
        
        # Create new post
        post = ForumPost(
            user_id=user.id,
            title=title,
            content=content,
            view_count=0,
            like_count=0,
            reply_count=0,
            is_top=0,
            is_essence=0,
            status=1
        )
        
        db.session.add(post)
        db.session.commit()
        return {'message': '发布成功', 'post': post.to_dict(detail=True)}, 201


@api.route('/posts/<int:post_id>')
class ForumPostDetail(Resource):
    @jwt_required(optional=True)
    @api.marshal_with(post_model)
    @api.response(200, '获取成功', post_model)
    @api.response(404, '帖子不存在')
    def get(self, post_id):
        """获取帖子详情"""
        post = visible_post(post_id)
        user = get_current_user()
        liked = user is not None and db.session.scalar(select(ForumPostLike.id).filter_by(
            user_id=user.id, post_id=post_id,
        )) is not None
        increment(ForumPost, ForumPost.view_count, post_id, 1)
        db.session.commit()
        return {**post.to_dict(detail=True), 'is_liked': liked}, 200
    
    @jwt_required()
    @api.expect(post_create_model)
    @api.marshal_with(post_create_response)
    @api.response(200, '更新成功', post_create_response)
    @api.response(403, '无权限')
    @api.response(404, '帖子不存在')
    def put(self, post_id):
        """更新帖子"""
        user = active_user()
        post = visible_post(post_id)
        
        # Check permission
        if post.user_id != user.id and user.role != 'admin':
            abort(403, '无权限修改此帖子')

        data = request_object()
        if not {'title', 'content'}.intersection(data):
            abort(400, '请提供标题或内容')
        changes = {}
        for field, limit in (('title', 200), ('content', 10000)):
            if field not in data:
                continue
            value = data[field]
            if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
                abort(400, '标题或内容的长度无效')
            changes[field] = value.strip()
        for field, value in changes.items():
            setattr(post, field, value)
        db.session.commit()
        return {'message': '更新成功', 'post': post.to_dict(detail=True)}, 200
    
    @jwt_required()
    @api.response(200, '删除成功', operation_response)
    @api.response(403, '无权限')
    @api.response(404, '帖子不存在')
    def delete(self, post_id):
        """删除帖子"""
        user = active_user()
        post = visible_post(post_id)
        
        # Check permission
        if post.user_id != user.id and user.role != 'admin':
            return {'message': '无权限删除此帖子'}, 403
        
        # Soft delete
        post.status = 0
        
        db.session.commit()
        return {'message': '删除成功'}, 200


@api.route('/posts/<int:post_id>/replies')
class ForumPostReplies(Resource):
    @api.expect(page_parser)
    @api.marshal_with(reply_list_response)
    @api.response(200, '获取成功', reply_list_response)
    @api.response(404, '帖子不存在')
    def get(self, post_id):
        """获取帖子回复列表"""
        visible_post(post_id)
        query = ForumReply.query.filter_by(post_id=post_id, status=1).options(
            joinedload(ForumReply.user), joinedload(ForumReply.reply_to).joinedload(ForumReply.user),
        )
        return paginate(query.order_by(ForumReply.created_at, ForumReply.id), 'replies')
    
    @jwt_required()
    @api.expect(reply_create_model, validate=True)
    @api.marshal_with(reply_create_response, code=201)
    @api.response(201, '回复成功', reply_create_response)
    @api.response(400, '参数错误')
    @api.response(404, '帖子不存在')
    def post(self, post_id):
        """回复帖子"""
        user = active_user()
        visible_post(post_id)
        
        data = request_object()
        content = data.get('content', '').strip()
        reply_to_id = data.get('reply_to_id')
        
        if not content:
            abort(400, '回复内容不能为空')
        
        # Check if replying to another reply
        if reply_to_id is not None:
            reply_to = ForumReply.query.filter_by(id=reply_to_id, post_id=post_id, status=1).first()
            if not reply_to:
                abort(404, '回复目标不存在')
        
        # Create reply
        reply = ForumReply(
            post_id=post_id,
            user_id=user.id,
            content=content,
            reply_to_id=reply_to_id,
            like_count=0,
            status=1
        )
        
        db.session.add(reply)
        increment(ForumPost, ForumPost.reply_count, post_id, 1)
        db.session.commit()
        return {'message': '回复成功', 'reply': reply.to_dict()}, 201


@api.route('/posts/<int:post_id>/like')
class ForumPostLikeEndpoint(Resource):
    @jwt_required()
    @api.response(200, '点赞成功', operation_response)
    @api.response(400, '已经点赞过了')
    @api.response(404, '帖子不存在')
    def post(self, post_id):
        """点赞帖子"""
        user = active_user()
        visible_post(post_id)
        return create_like(user.id, ForumPost, post_id, 'post_id')
    
    @jwt_required()
    @api.response(200, '取消点赞成功', operation_response)
    @api.response(400, '未点赞过')
    @api.response(404, '帖子不存在')
    def delete(self, post_id):
        """取消点赞帖子"""
        user = active_user()
        visible_post(post_id)
        count = ForumPostLike.query.filter_by(user_id=user.id, post_id=post_id).delete()
        if not count:
            abort(400, '未点赞过')
        increment(ForumPost, ForumPost.like_count, post_id, -1)
        db.session.commit()
        return {'message': '取消点赞成功'}, 200


@api.route('/replies/<int:reply_id>/like')
class ForumReplyLike(Resource):
    @jwt_required()
    @api.response(200, '点赞成功', operation_response)
    @api.response(400, '已经点赞过了')
    @api.response(404, '回复不存在')
    def post(self, reply_id):
        """点赞回复"""
        user = active_user()
        ForumReply.query.join(ForumPost).filter(
            ForumReply.id == reply_id, ForumReply.status == 1, ForumPost.status == 1,
        ).first_or_404()
        return create_like(user.id, ForumReply, reply_id, 'reply_id')


@api.route('/my-posts')
class MyForumPosts(Resource):
    @jwt_required()
    @api.expect(page_parser)
    @api.marshal_with(post_list_response)
    @api.response(200, '获取成功', post_list_response)
    def get(self):
        """获取我的帖子"""
        user = active_user()
        query = ForumPost.query.filter_by(user_id=user.id, status=1)
        return paginate(query.order_by(ForumPost.created_at.desc(), ForumPost.id.desc()), 'posts')
