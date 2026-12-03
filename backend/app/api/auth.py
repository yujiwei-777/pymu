from datetime import datetime
from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from app import db
from app.models.user import User
from app.utils.validators import validate_email, validate_username

api = Namespace('auth', description='认证相关接口')

# Request models
register_model = api.model('Register', {
    'username': fields.String(required=True, description='用户名', min_length=3, max_length=50),
    'password': fields.String(required=True, description='密码', min_length=6),
    'email': fields.String(required=True, description='邮箱'),
    'nickname': fields.String(description='昵称'),
    'phone': fields.String(description='手机号'),
})

login_model = api.model('Login', {
    'username': fields.String(required=True, description='用户名或邮箱'),
    'password': fields.String(required=True, description='密码'),
})

# Response models
user_model = api.model('User', {
    'id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'email': fields.String(description='邮箱'),
    'nickname': fields.String(description='昵称'),
    'role': fields.String(description='角色'),
    'created_at': fields.String(description='注册时间'),
})

token_model = api.model('Token', {
    'message': fields.String(description='响应消息'),
    'access_token': fields.String(description='访问令牌'),
    'refresh_token': fields.String(description='刷新令牌'),
    'user': fields.Nested(user_model, description='用户信息'),
})


@api.route('/register')
class Register(Resource):
    @api.expect(register_model)
    @api.marshal_with(token_model, code=201)
    @api.response(201, '注册成功', token_model)
    @api.response(400, '参数错误')
    def post(self):
        """用户注册"""
        data = request.get_json()
        
        # Validate input
        username = data.get('username', '').strip()
        password = data.get('password', '')
        email = data.get('email', '').strip()
        nickname = data.get('nickname', '').strip()
        phone = data.get('phone', '').strip()
        
        if not username or not password or not email:
            return {'message': '用户名、密码和邮箱不能为空'}, 400
        
        if not validate_username(username):
            return {'message': '用户名格式错误，只能包含字母、数字和下划线，长度3-50'}, 400
        
        if not validate_email(email):
            return {'message': '邮箱格式错误'}, 400
        
        if len(password) < 6:
            return {'message': '密码长度至少6位'}, 400
        
        # Check if user exists
        if User.query.filter_by(username=username).first():
            return {'message': '用户名已存在'}, 400
        
        if User.query.filter_by(email=email).first():
            return {'message': '邮箱已被注册'}, 400
        
        # Create new user
        user = User(
            username=username,
            email=email,
            nickname=nickname or username,
            phone=phone,
            role='user',
            status=1
        )
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            
            # Create tokens
            access_token = create_access_token(identity=str(user.id))
            refresh_token = create_refresh_token(identity=str(user.id))
            
            return {
                'message': '注册成功',
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': user.to_dict()
            }, 201
            
        except Exception as e:
            db.session.rollback()
            return {'message': f'注册失败: {str(e)}'}, 500


@api.route('/login')
class Login(Resource):
    @api.expect(login_model)
    @api.response(200, '登录成功', token_model)
    @api.response(401, '用户名或密码错误')
    def post(self):
        """用户登录"""
        data = request.get_json()
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return {'message': '用户名和密码不能为空'}, 400
        
        # Find user by username or email
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if not user or not user.check_password(password):
            return {'message': '用户名或密码错误'}, 401
        
        if user.status == 0:
            return {'message': '账号已被禁用'}, 403
        
        # Update last login time
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Create tokens
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={'role': user.role}
        )
        refresh_token = create_refresh_token(identity=str(user.id))
        
        return {
            'message': '登录成功',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict(include_email=True)
        }, 200


@api.route('/logout')
class Logout(Resource):
    @jwt_required()
    @api.response(200, '登出成功')
    def post(self):
        """用户登出"""
        # In a production environment, you might want to blacklist the token
        # For now, we'll just return a success message
        return {'message': '登出成功'}, 200


@api.route('/refresh')
class RefreshToken(Resource):
    @jwt_required(refresh=True)
    @api.marshal_with(token_model)
    @api.response(200, '刷新成功', token_model)
    @api.response(401, '用户不存在或已被禁用')
    def post(self):
        """刷新Token"""
        user_id = get_jwt_identity()
        user = User.query.get(int(user_id))
        
        if not user or user.status == 0:
            return {'message': '用户不存在或已被禁用'}, 401
        
        access_token = create_access_token(
            identity=user_id,
            additional_claims={'role': user.role}
        )
        
        return {
            'message': 'Token刷新成功',
            'access_token': access_token
        }, 200


@api.route('/test')
class TestAuth(Resource):
    @jwt_required()
    @api.response(200, 'Token有效')
    def get(self):
        """测试Token是否有效 (GET)"""
        user_id = int(get_jwt_identity())
        jwt_data = get_jwt()
        return {
            'message': 'Token有效',
            'user_id': user_id,
            'jwt_data': jwt_data
        }, 200
    
    @jwt_required()
    @api.response(200, 'Token有效')
    def post(self):
        """测试Token是否有效 (POST)"""
        user_id = int(get_jwt_identity())
        jwt_data = get_jwt()
        return {
            'message': 'Token有效 (POST)',
            'user_id': user_id,
            'jwt_data': jwt_data
        }, 200