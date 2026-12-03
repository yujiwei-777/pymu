from datetime import datetime
from app import db


class Category(db.Model):
    """分类表"""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False, comment='分类名称')
    description = db.Column(db.String(255), comment='分类描述')
    icon = db.Column(db.String(255), comment='分类图标')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-禁用，1-启用')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    items = db.relationship('Item', backref='category', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon,
            'sort_order': self.sort_order,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f'<Category {self.name}>'


class Item(db.Model):
    """物品表"""
    __tablename__ = 'items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False, comment='分类ID')
    name = db.Column(db.String(100), nullable=False, comment='物品名称')
    summary = db.Column(db.String(500), comment='物品简介')
    detail = db.Column(db.Text, comment='物品详情')
    cover_image = db.Column(db.String(255), comment='封面图片')
    file_path = db.Column(db.String(255), comment='附件路径')
    price = db.Column(db.Numeric(10, 2), default=0, comment='价格')
    view_count = db.Column(db.Integer, default=0, comment='浏览次数')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')
    collect_count = db.Column(db.Integer, default=0, comment='收藏数')
    comment_count = db.Column(db.Integer, default=0, comment='评论数')
    avg_rating = db.Column(db.Numeric(3, 2), default=0, comment='平均评分')
    hot_score = db.Column(db.Numeric(10, 2), default=0, comment='热度分数')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-下架，1-上架')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    behaviors = db.relationship('UserBehavior', backref='item', lazy='dynamic', cascade='all, delete-orphan')
    likes = db.relationship('UserLike', backref='item', lazy='dynamic', cascade='all, delete-orphan')
    collections = db.relationship('UserCollection', backref='item', lazy='dynamic', cascade='all, delete-orphan')
    ratings = db.relationship('UserRating', backref='item', lazy='dynamic', cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='item', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self, detail=True):
        data = {
            'id': self.id,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'name': self.name,
            'summary': self.summary,
            'detail': self.detail,
            'cover_image': self.cover_image,
            'file_path': self.file_path,
            'price': float(self.price) if self.price else 0,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'collect_count': self.collect_count,
            'comment_count': self.comment_count,
            'avg_rating': float(self.avg_rating) if self.avg_rating else 0,
            'hot_score': float(self.hot_score) if self.hot_score else 0,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

        if detail:
            data['file_path'] = self.file_path
            data['updated_at'] = self.updated_at.isoformat() if self.updated_at else None

        return data

    def update_hot_score(self):
        """更新热度分数"""
        from datetime import datetime, timedelta

        # 热度分数 = 浏览数*0.1 + 点赞数*0.3 + 收藏数*0.4 + 评论数*0.2
        base_score = (
                self.view_count * 0.1 +
                self.like_count * 0.3 +
                self.collect_count * 0.4 +
                self.comment_count * 0.2
        )

        # 时间衰减因子
        if self.created_at:
            days_old = (datetime.utcnow() - self.created_at).days
            decay_factor = 1 / (1 + days_old * 0.01)
        else:
            decay_factor = 1

        self.hot_score = base_score * decay_factor

    def __repr__(self):
        return f'<Item {self.name}>'