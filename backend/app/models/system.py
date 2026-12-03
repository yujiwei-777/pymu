from datetime import datetime
from app import db


class Banner(db.Model):
    """轮播图表"""
    __tablename__ = 'banners'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(100), nullable=False, comment='标题')
    image_path = db.Column(db.String(255), nullable=False, comment='图片路径')
    link_url = db.Column(db.String(255), comment='跳转链接')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    status = db.Column(db.SmallInteger, default=1, comment='状态：0-禁用，1-启用')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'image_path': self.image_path,
            'link_url': self.link_url,
            'sort_order': self.sort_order,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Banner {self.title}>'


class SystemConfig(db.Model):
    """系统配置表"""
    __tablename__ = 'system_configs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    config_key = db.Column(db.String(50), unique=True, nullable=False, comment='配置键')
    config_value = db.Column(db.Text, comment='配置值')
    config_type = db.Column(db.String(20), default='string', comment='配置类型')
    description = db.Column(db.String(255), comment='配置说明')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'config_key': self.config_key,
            'config_value': self.config_value,
            'config_type': self.config_type,
            'description': self.description
        }
    
    def __repr__(self):
        return f'<SystemConfig {self.config_key}>'