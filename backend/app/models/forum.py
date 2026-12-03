from datetime import datetime
from app import db


class ForumPost(db.Model):
    """论坛帖子表"""
    __tablename__ = 'forum_posts'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    title = db.Column(db.String(200), nullable=False, comment='帖子标题')
    content = db.Column(db.Text, nullable=False, comment='帖子内容')
    view_count = db.Column(db.Integer, default=0, comment='浏览次数')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')
    reply_count = db.Column(db.Integer, default=0, comment='回复数')
    is_top = db.Column(db.SmallInteger, default=0, comment='是否置顶')
    is_essence = db.Column(db.SmallInteger, default=0, comment='是否精华')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-隐藏，1-显示')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    replies = db.relationship('ForumReply', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    likes = db.relationship('ForumPostLike', 
                           foreign_keys='ForumPostLike.post_id',
                           backref='liked_post', 
                           lazy='dynamic', 
                           cascade='all, delete-orphan')
    
    def to_dict(self, detail=False):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'title': self.title,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'reply_count': self.reply_count,
            'is_top': self.is_top,
            'is_essence': self.is_essence,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if detail:
            data['content'] = self.content
            data['updated_at'] = self.updated_at.isoformat() if self.updated_at else None
        
        return data
    
    def __repr__(self):
        return f'<ForumPost {self.title}>'


class ForumReply(db.Model):
    """论坛回复表"""
    __tablename__ = 'forum_replies'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    post_id = db.Column(db.Integer, db.ForeignKey('forum_posts.id'), nullable=False, comment='帖子ID')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    content = db.Column(db.Text, nullable=False, comment='回复内容')
    reply_to_id = db.Column(db.Integer, db.ForeignKey('forum_replies.id'), comment='回复目标ID')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-隐藏，1-显示')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Self-referential relationship for nested replies
    replies = db.relationship(
        'ForumReply',
        backref=db.backref('reply_to', remote_side=[id]),
        lazy='dynamic'
    )
    
    # Likes relationship
    likes = db.relationship('ForumPostLike',
                           foreign_keys='ForumPostLike.reply_id',
                           backref='liked_reply',
                           lazy='dynamic',
                           cascade='all, delete-orphan')
    
    def to_dict(self):
        data = {
            'id': self.id,
            'post_id': self.post_id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'content': self.content,
            'reply_to_id': self.reply_to_id,
            'reply_to_user': self.reply_to.user.to_dict() if self.reply_to and self.reply_to.user else None,
            'like_count': self.like_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        return data
    
    def __repr__(self):
        return f'<ForumReply {self.id}>'


class ForumPostLike(db.Model):
    """论坛点赞表"""
    __tablename__ = 'forum_post_likes'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    post_id = db.Column(db.Integer, db.ForeignKey('forum_posts.id'), comment='帖子ID')
    reply_id = db.Column(db.Integer, db.ForeignKey('forum_replies.id'), comment='回复ID')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'post_id', name='uk_user_post'),
        db.UniqueConstraint('user_id', 'reply_id', name='uk_user_reply'),
        db.CheckConstraint(
            '(post_id IS NOT NULL AND reply_id IS NULL) OR (post_id IS NULL AND reply_id IS NOT NULL)',
            name='check_post_or_reply'
        ),
    )
    
    def __repr__(self):
        if self.post_id:
            return f'<ForumPostLike user:{self.user_id} post:{self.post_id}>'
        else:
            return f'<ForumPostLike user:{self.user_id} reply:{self.reply_id}>'