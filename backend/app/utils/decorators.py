from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, get_jwt
from app.models.user import User


def admin_required():
    """管理员权限装饰器"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get('role') != 'admin':
                return jsonify({'message': '需要管理员权限'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_current_user():
    """获取当前登录用户"""
    user_id = get_jwt_identity()
    if user_id:
        return User.query.get(int(user_id))
    return None