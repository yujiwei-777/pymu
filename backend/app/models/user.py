from datetime import datetime
from app import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    password = db.Column(db.String(255), nullable=False, comment='密码（加密存储）')
    email = db.Column(db.String(100), unique=True, nullable=False, comment='邮箱')
    phone = db.Column(db.String(20), comment='手机号')
    nickname = db.Column(db.String(50), comment='昵称')
    avatar = db.Column(db.String(255), comment='头像路径')
    gender = db.Column(db.SmallInteger, default=0, comment='性别：0-未知，1-男，2-女')
    birthday = db.Column(db.Date, comment='生日')
    signature = db.Column(db.String(255), comment='个性签名')
    role = db.Column(db.Enum('user', 'admin'), default='user', comment='角色')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-禁用，1-正常')
    last_login = db.Column(db.DateTime, comment='最后登录时间')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    behaviors = db.relationship('UserBehavior', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    likes = db.relationship('UserLike', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    collections = db.relationship('UserCollection', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    ratings = db.relationship('UserRating', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    forum_posts = db.relationship('ForumPost', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    forum_replies = db.relationship('ForumReply', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    forum_likes = db.relationship('ForumPostLike', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """设置密码"""
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password, password)
    
    def to_dict(self, include_email=False):
        """转换为字典"""
        data = {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname or self.username,
            'avatar': self.avatar or '/static/avatar.png',
            'gender': self.gender,
            'birthday': self.birthday.isoformat() if self.birthday else None,
            'signature': self.signature,
            'role': self.role,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_email:
            data['email'] = self.email
            data['phone'] = self.phone
        return data
    
    def __repr__(self):
        return f'<User {self.username}>'