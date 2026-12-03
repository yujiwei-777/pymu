from datetime import datetime
from app import db


class Comment(db.Model):
    """评论表"""
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=False, comment='物品ID')
    content = db.Column(db.Text, nullable=False, comment='评论内容')
    parent_id = db.Column(db.Integer, db.ForeignKey('comments.id'), comment='父评论ID')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-隐藏，1-显示')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Self-referential relationship for nested comments
    replies = db.relationship(
        'Comment',
        backref=db.backref('parent', remote_side=[id]),
        lazy='dynamic'
    )
    
    def to_dict(self, include_replies=False):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'item_id': self.item_id,
            'content': self.content,
            'parent_id': self.parent_id,
            'like_count': self.like_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_replies:
            data['replies'] = [reply.to_dict() for reply in self.replies.filter_by(status=1)]
        
        return data
    
    def __repr__(self):
        return f'<Comment {self.id}>'