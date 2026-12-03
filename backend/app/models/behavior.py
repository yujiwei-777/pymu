from datetime import datetime
from app import db


class UserBehavior(db.Model):
    """用户行为记录表"""
    __tablename__ = 'user_behaviors'
    
    id = db.Column(db.BigInteger().with_variant(db.Integer(), 'sqlite'), primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False, comment='物品ID')
    behavior_type = db.Column(
        db.Enum('view', 'like', 'collect', 'rate', 'comment'),
        nullable=False,
        comment='行为类型'
    )
    rating = db.Column(db.SmallInteger, comment='评分（1-5）')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<UserBehavior {self.user_id}-{self.item_id}-{self.behavior_type}>'


class UserLike(db.Model):
    """用户点赞表"""
    __tablename__ = 'user_likes'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False, comment='物品ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'item_id', name='uk_user_item_like'),
    )
    
    def __repr__(self):
        return f'<UserLike {self.user_id}-{self.item_id}>'


class UserCollection(db.Model):
    """用户收藏表"""
    __tablename__ = 'user_collections'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False, comment='物品ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'item_id', name='uk_user_item_collect'),
    )
    
    def __repr__(self):
        return f'<UserCollection {self.user_id}-{self.item_id}>'


class UserRating(db.Model):
    """用户评分表"""
    __tablename__ = 'user_ratings'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False, comment='物品ID')
    rating = db.Column(db.SmallInteger, nullable=False, comment='评分（1-5）')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'item_id', name='uk_user_item_rating'),
        db.CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_range'),
    )
    
    def __repr__(self):
        return f'<UserRating {self.user_id}-{self.item_id}: {self.rating}>'