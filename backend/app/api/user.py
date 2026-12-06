import os
from flask import request, current_app
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import contains_eager
from app import db
from app.models.user import User
from app.models.behavior import UserCollection
from app.models.item import Item
from app.models.comment import Comment
from app.models.forum import ForumPost
from app.utils.validators import validate_email, validate_phone
from app.utils.helpers import generate_filename, paginate_query
from app.utils.decorators import get_current_user

api = Namespace('user', description='用户相关接口')

# Response models
user_model = api.model('User', {
    'id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'email': fields.String(description='邮箱'),
    'phone': fields.String(description='手机号'),
    'avatar': fields.String(description='头像'),
    'gender': fields.Integer(description='性别：0-未知，1-男，2-女'),
    'birthday': fields.String(description='生日'),
    'signature': fields.String(description='个性签名'),
    'created_at': fields.String(description='注册时间'),
})

update_profile_model = api.model('UpdateProfile', {
    'nickname': fields.String(description='昵称'),
    'gender': fields.Integer(description='性别：0-未知，1-男，2-女'),
    'birthday': fields.String(description='生日 YYYY-MM-DD'),
    'signature': fields.String(description='个性签名'),
    'phone': fields.String(description='手机号'),
})

change_password_model = api.model('ChangePassword', {
    'old_password': fields.String(required=True, description='原密码'),
    'new_password': fields.String(required=True, description='新密码', min_length=6),
})


@api.route('/profile')
class UserProfile(Resource):
    @jwt_required()
    @api.response(200, '获取成功', user_model)
    def get(self):
        """获取个人信息"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        return user.to_dict(include_email=True), 200
    
    @jwt_required()
    @api.expect(update_profile_model)
    @api.response(200, '更新成功')
    def put(self):
        """更新个人信息"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        data = request.get_json()
        
        # Update fields
        if 'nickname' in data:
            user.nickname = data['nickname'].strip()
        
        if 'gender' in data and data['gender'] in [0, 1, 2]:
            user.gender = data['gender']
        
        if 'birthday' in data:
            try:
                from datetime import datetime
                user.birthday = datetime.strptime(data['birthday'], '%Y-%m-%d').date()
            except ValueError:
                return {'message': '生日格式错误，应为YYYY-MM-DD'}, 400
        
        if 'signature' in data:
            user.signature = data['signature'].strip()[:255]
        
        if 'phone' in data:
            phone = data['phone'].strip()
            if phone and not validate_phone(phone):
                return {'message': '手机号格式错误'}, 400
            user.phone = phone
        
        try:
            db.session.commit()
            return {'message': '更新成功', 'user': user.to_dict(include_email=True)}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'更新失败: {str(e)}'}, 500


@api.route('/avatar')
class UserAvatar(Resource):
    @jwt_required()
    @api.response(200, '上传成功')
    def post(self):
        """上传头像"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        if 'file' not in request.files:
            return {'message': '请选择要上传的图片'}, 400
        
        file = request.files['file']
        if file.filename == '':
            return {'message': '请选择要上传的图片'}, 400
        
        # Check file extension
        allowed_extensions = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
        if '.' not in file.filename or \
           file.filename.rsplit('.', 1)[1].lower() not in allowed_extensions:
            return {'message': '只支持jpg, jpeg, png, gif, webp格式的图片'}, 400
        
        # Save file
        filename = os.path.basename(file.filename)
        new_filename = f"avatar_{user.id}_{generate_filename(filename)}"
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
        os.makedirs(upload_path, exist_ok=True)
        
        file_path = os.path.join(upload_path, new_filename)
        file.save(file_path)
        
        # Update user avatar
        user.avatar = f"/static/uploads/avatars/{new_filename}"
        
        try:
            db.session.commit()
            return {'message': '头像上传成功', 'avatar': user.avatar}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'上传失败: {str(e)}'}, 500


@api.route('/password')
class UserPassword(Resource):
    @jwt_required()
    @api.expect(change_password_model)
    @api.response(200, '修改成功')
    def put(self):
        """修改密码"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        data = request.get_json()
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        
        if not old_password or not new_password:
            return {'message': '原密码和新密码不能为空'}, 400
        
        if not user.check_password(old_password):
            return {'message': '原密码错误'}, 400
        
        if len(new_password) < 6:
            return {'message': '新密码长度至少6位'}, 400
        
        user.set_password(new_password)
        
        try:
            db.session.commit()
            return {'message': '密码修改成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': f'修改失败: {str(e)}'}, 500


@api.route('/collections')
class UserCollections(Resource):
    @jwt_required()
    @api.response(200, '获取成功')
    def get(self):
        """获取收藏列表"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        page = max(1, request.args.get('page', 1, type=int))
        per_page = min(100, max(1, request.args.get('per_page', 20, type=int)))

        query = (UserCollection.query.filter_by(user_id=user.id)
                 .join(UserCollection.item).filter(Item.status == 1)
                 .options(contains_eager(UserCollection.item).joinedload(Item.category))
                 .order_by(UserCollection.created_at.desc(), UserCollection.id.desc()))
        
        # 手动分页处理
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Format items
        items = []
        for collection in pagination.items:
            item_dict = collection.item.to_dict() if collection.item else None
            if item_dict:
                item_dict['collected_at'] = collection.created_at.isoformat()
                items.append(item_dict)
        
        result = {
            'items': items,
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }
        return result, 200


@api.route('/comments')
class UserComments(Resource):
    @jwt_required()
    @api.response(200, '获取成功')
    def get(self):
        """获取评论列表"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = Comment.query.filter_by(user_id=user.id)\
            .order_by(Comment.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        items = []
        for comment in pagination.items:
            comment_dict = comment.to_dict()
            if comment.item:
                comment_dict['item'] = {
                    'id': comment.item.id,
                    'name': comment.item.name,
                    'cover_image': comment.item.cover_image
                }
            items.append(comment_dict)
        
        return {
            'items': items,
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }, 200


@api.route('/posts')
class UserPosts(Resource):
    @jwt_required()
    @api.response(200, '获取成功')
    def get(self):
        """获取帖子列表"""
        user = get_current_user()
        if not user:
            return {'message': '用户不存在'}, 404
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = ForumPost.query.filter_by(user_id=user.id)\
            .order_by(ForumPost.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'items': [post.to_dict() for post in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }, 200
