"""Transactional writes for track reactions and ratings."""
from flask import abort
from sqlalchemy import func, select, update

from app import db
from app.models.behavior import UserBehavior, UserRating
from app.models.item import Item
from app.utils.decorators import get_current_user


def active_user_id():
    user = get_current_user()
    if user is None or user.status != 1:
        abort(401, '账号不可用')
    return user.id


def lock_track(item_id, *, visible=True):
    condition = Item.id == item_id
    if visible:
        condition &= Item.status == 1
    # Serialize writes to the same track on SQLite and MySQL before reading counts.
    changed = db.session.execute(
        update(Item).where(condition).values(updated_at=Item.updated_at)
    )
    if not changed.rowcount:
        db.session.rollback()
        abort(404, '曲目不存在')
    return db.session.get(Item, item_id, populate_existing=True)


def update_reaction(item_id, model, counter, enabled):
    item = lock_track(item_id, visible=enabled)
    user_id = active_user_id()
    existing = db.session.scalar(select(model).filter_by(user_id=user_id, item_id=item_id))
    if enabled and existing is None:
        db.session.add(model(user_id=user_id, item_id=item_id))
        db.session.add(UserBehavior(user_id=user_id, item_id=item_id, behavior_type=counter.split('_')[0]))
        setattr(item, counter, (getattr(item, counter) or 0) + 1)
        item.update_hot_score()
    elif not enabled and existing is not None:
        db.session.delete(existing)
        setattr(item, counter, max(0, (getattr(item, counter) or 0) - 1))
        item.update_hot_score()
    count = getattr(item, counter) or 0
    db.session.commit()
    return {'message': '操作成功', counter: count}, 200


def save_rating(item_id, value):
    item = lock_track(item_id)
    user_id = active_user_id()
    rating = db.session.scalar(select(UserRating).filter_by(user_id=user_id, item_id=item_id))
    if rating is None:
        rating = UserRating(user_id=user_id, item_id=item_id, rating=value)
        db.session.add(rating)
        db.session.add(UserBehavior(user_id=user_id, item_id=item_id, behavior_type='rate', rating=value))
    elif rating.rating != value:
        rating.rating = value
        db.session.add(UserBehavior(user_id=user_id, item_id=item_id, behavior_type='rate', rating=value))
    average = db.session.scalar(select(func.avg(UserRating.rating)).where(UserRating.item_id == item_id))
    item.avg_rating = round(float(average), 2)
    db.session.commit()
    return {'message': '评分成功', 'avg_rating': float(item.avg_rating)}, 200
