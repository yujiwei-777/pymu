from flask import request
from flask_restx import Namespace, Resource, fields, reqparse
from flask_jwt_extended import jwt_required
from app import db
from app.models.forum import ForumPost, ForumReply, ForumPostLike
from app.models.user import User
from app.utils.decorators import get_current_user, admin_required
from app.utils.helpers import paginate_query
from sqlalchemy import desc, asc
from datetime import datetime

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
    'content': fields.String(required=True, description='帖子内容', min_length=1),
})

# 回复创建请求模型
reply_create_model = api.model('ReplyCreate', {
    'content': fields.String(required=True, description='回复内容', min_length=1),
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

# 帖子详情响应模型
post_detail_response = api.inherit('PostDetailResponse', post_model, {})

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


@api.route('/posts')
class ForumPosts(Resource):
    @api.expect(post_list_parser)
    @api.marshal_with(post_list_response)
    @api.response(200, '获取成功', post_list_response)
    @api.doc(description='获取帖子列表')
    def get(self):
        """获取帖子列表"""
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        sort = request.args.get('sort', 'latest')  # latest, hot, replies
        
        query = ForumPost.query.filter_by(status=1)
        
        # Apply sorting
        if sort == 'hot':
            query = query.order_by(desc(ForumPost.like_count))
        elif sort == 'replies':
            query = query.order_by(desc(ForumPost.reply_count))
        else:  # latest
            query = query.order_by(desc(ForumPost.created_at))
        
        # Put topped posts first
        query = query.order_by(desc(ForumPost.is_top))
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'posts': [post.to_dict() for post in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }, 200
    
    @jwt_required()
    @api.expect(post_create_model)
    @api.marshal_with(post_create_response, code=201)
    @api.response(201, '创建成功', post_create_response)
    @api.response(400, '参数错误')
    def post(self):
        """发布新帖子"""
        user = get_current_user()
        data = request.get_json()
        
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        
        if not title or not content:
            return {'message': '标题和内容不能为空'}, 400
        
        if len(title) > 200:
            return {'message': '标题长度不能超过200字符'}, 400
        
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
        
        try:
            db.session.add(post)
            db.session.commit()
            return {
                'message': '发布成功',
                'post': post.to_dict(detail=True)
            }, 201
        except Exception as e:
            db.session.rollback()
            return {'message': f'发布失败: {str(e)}'}, 500


@api.route('/posts/<int:post_id>')
class ForumPostDetail(Resource):
    @api.marshal_with(post_model)
    @api.response(200, '获取成功', post_model)
    @api.response(404, '帖子不存在')
    def get(self, post_id):
        """获取帖子详情"""
        post = ForumPost.query.get_or_404(post_id)
        
        # Increment view count
        post.view_count += 1
        db.session.commit()
        
        return post.to_dict(detail=True), 200
    
    @jwt_required()
    @api.expect(post_create_model)
    @api.marshal_with(post_create_response)
    @api.response(200, '更新成功', post_create_response)
    @api.response(403, '无权限')
    @api.response(404, '帖子不存在')
    def put(self, post_id):
        """更新帖子"""
        user = get_current_user()
        post = ForumPost.query.get_or_404(post_id)
        
        # Check permission
        if post.user_id != user.id and user.role != 'admin':
            return {'message': '无权限修改此帖子'}, 403
        
        data = request.get_json()
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        
        if title:
            post.title = title
        if content:
            post.content = content
        
        post.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return {
                'message': '更新成功',
                'post': post.to_dict(detail=True)
            }, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'更新失败: {str(e)}'}, 500
    
    @jwt_required()
    @api.response(200, '删除成功', operation_response)
    @api.response(403, '无权限')
    @api.response(404, '帖子不存在')
    def delete(self, post_id):
        """删除帖子"""
        user = get_current_user()
        post = ForumPost.query.get_or_404(post_id)
        
        # Check permission
        if post.user_id != user.id and user.role != 'admin':
            return {'message': '无权限删除此帖子'}, 403
        
        # Soft delete
        post.status = 0
        
        try:
            db.session.commit()
            return {'message': '删除成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'删除失败: {str(e)}'}, 500


@api.route('/posts/<int:post_id>/replies')
class ForumPostReplies(Resource):
    @api.expect(page_parser)
    @api.marshal_with(reply_list_response)
    @api.response(200, '获取成功', reply_list_response)
    @api.response(404, '帖子不存在')
    def get(self, post_id):
        """获取帖子回复列表"""
        post = ForumPost.query.get_or_404(post_id)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Get replies
        replies_query = ForumReply.query.filter_by(
            post_id=post_id,
            status=1
        ).order_by(asc(ForumReply.created_at))
        
        pagination = replies_query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'replies': [reply.to_dict() for reply in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }, 200
    
    @jwt_required()
    @api.expect(reply_create_model)
    @api.marshal_with(reply_create_response, code=201)
    @api.response(201, '回复成功', reply_create_response)
    @api.response(400, '参数错误')
    @api.response(404, '帖子不存在')
    def post(self, post_id):
        """回复帖子"""
        user = get_current_user()
        post = ForumPost.query.get_or_404(post_id)
        
        data = request.get_json()
        content = data.get('content', '').strip()
        reply_to_id = data.get('reply_to_id')
        
        if not content:
            return {'message': '回复内容不能为空'}, 400
        
        # Check if replying to another reply
        if reply_to_id:
            reply_to = ForumReply.query.get(reply_to_id)
            if not reply_to or reply_to.post_id != post_id:
                return {'message': '回复目标不存在'}, 404
        
        # Create reply
        reply = ForumReply(
            post_id=post_id,
            user_id=user.id,
            content=content,
            reply_to_id=reply_to_id,
            like_count=0,
            status=1
        )
        
        # Update post reply count
        post.reply_count += 1
        
        try:
            db.session.add(reply)
            db.session.commit()
            return {
                'message': '回复成功',
                'reply': reply.to_dict()
            }, 201
        except Exception as e:
            db.session.rollback()
            return {'message': f'回复失败: {str(e)}'}, 500


@api.route('/posts/<int:post_id>/like')
class ForumPostLikeEndpoint(Resource):
    @jwt_required()
    @api.response(200, '点赞成功', operation_response)
    @api.response(400, '已经点赞过了')
    @api.response(404, '帖子不存在')
    def post(self, post_id):
        """点赞帖子"""
        user = get_current_user()
        post = ForumPost.query.get_or_404(post_id)
        
        # Check if already liked
        existing = ForumPostLike.query.filter_by(
            user_id=user.id,
            post_id=post_id
        ).first()
        
        if existing:
            return {'message': '已经点赞过了'}, 400
        
        # Create like
        like = ForumPostLike(
            user_id=user.id,
            post_id=post_id
        )
        
        # Update like count
        post.like_count += 1
        
        try:
            db.session.add(like)
            db.session.commit()
            return {'message': '点赞成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'点赞失败: {str(e)}'}, 500
    
    @jwt_required()
    @api.response(200, '取消点赞成功', operation_response)
    @api.response(400, '未点赞过')
    @api.response(404, '帖子不存在')
    def delete(self, post_id):
        """取消点赞帖子"""
        user = get_current_user()
        post = ForumPost.query.get_or_404(post_id)
        
        # Find like
        like = ForumPostLike.query.filter_by(
            user_id=user.id,
            post_id=post_id
        ).first()
        
        if not like:
            return {'message': '未点赞过'}, 400
        
        # Update like count
        post.like_count = max(0, post.like_count - 1)
        
        try:
            db.session.delete(like)
            db.session.commit()
            return {'message': '取消点赞成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'取消点赞失败: {str(e)}'}, 500


@api.route('/replies/<int:reply_id>/like')
class ForumReplyLike(Resource):
    @jwt_required()
    @api.response(200, '点赞成功', operation_response)
    @api.response(400, '已经点赞过了')
    @api.response(404, '回复不存在')
    def post(self, reply_id):
        """点赞回复"""
        user = get_current_user()
        reply = ForumReply.query.get_or_404(reply_id)
        
        # Check if already liked
        existing = ForumPostLike.query.filter_by(
            user_id=user.id,
            reply_id=reply_id
        ).first()
        
        if existing:
            return {'message': '已经点赞过了'}, 400
        
        # Create like
        like = ForumPostLike(
            user_id=user.id,
            reply_id=reply_id
        )
        
        # Update like count
        reply.like_count += 1
        
        try:
            db.session.add(like)
            db.session.commit()
            return {'message': '点赞成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'点赞失败: {str(e)}'}, 500


@api.route('/my-posts')
class MyForumPosts(Resource):
    @jwt_required()
    @api.expect(page_parser)
    @api.marshal_with(post_list_response)
    @api.response(200, '获取成功', post_list_response)
    def get(self):
        """获取我的帖子"""
        user = get_current_user()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = ForumPost.query.filter_by(
            user_id=user.id,
            status=1
        ).order_by(desc(ForumPost.created_at))
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'posts': [post.to_dict() for post in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }, 200