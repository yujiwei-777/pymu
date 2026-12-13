"""Item-based collaborative filtering using observed interactions."""
from collections import defaultdict
from itertools import combinations
from app.services.ranking import TrackIndex, cosine

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.models.behavior import UserBehavior, UserCollection, UserLike, UserRating
from app.models.item import Item

BEHAVIOR_WEIGHTS = {'view': 1.0, 'comment': 2.5}


class RecommendationService:
    @staticmethod
    def build_user_item_matrix():
        matrix = defaultdict(dict)
        behaviors = UserBehavior.query.with_entities(
            UserBehavior.user_id, UserBehavior.item_id, UserBehavior.behavior_type, func.count()
        ).filter(UserBehavior.behavior_type.in_(BEHAVIOR_WEIGHTS)).group_by(
            UserBehavior.user_id, UserBehavior.item_id, UserBehavior.behavior_type
        )
        for user_id, item_id, behavior, count in behaviors.yield_per(1000):
            items = matrix[user_id]
            items[item_id] = items.get(item_id, 0.0) + BEHAVIOR_WEIGHTS[behavior] * count

        for model, weight in ((UserLike, 3.0), (UserCollection, 4.0)):
            for user_id, item_id in model.query.with_entities(model.user_id, model.item_id).yield_per(1000):
                items = matrix[user_id]
                items[item_id] = items.get(item_id, 0.0) + weight

        ratings = UserRating.query.with_entities(UserRating.user_id, UserRating.item_id, UserRating.rating)
        for user_id, item_id, rating in ratings.yield_per(1000):
            matrix[user_id][item_id] = float(rating) * 2.0
        return matrix

    @staticmethod
    def item_ratings(matrix):
        items = defaultdict(dict)
        for user_id, ratings in matrix.items():
            for item_id, score in ratings.items():
                items[item_id][user_id] = score
        return items

    calculate_cosine_similarity = staticmethod(cosine)

    @classmethod
    def build_similarity_matrix(cls, user_item_matrix):
        ratings = cls.item_ratings(user_item_matrix)
        matrix = {item_id: {item_id: 1.0} for item_id in ratings}
        for first, second in combinations(ratings, 2):
            score = cls.calculate_cosine_similarity(ratings[first], ratings[second])
            matrix[first][second] = matrix[second][first] = score
        return matrix

    @staticmethod
    def predict_user_item_score(user_id, item_id, user_item_matrix, similarity_matrix):
        similarities = similarity_matrix.get(item_id, {})
        numerator = denominator = 0.0
        for rated_item, rating in user_item_matrix.get(user_id, {}).items():
            similarity = similarities.get(rated_item, 0.0)
            if similarity > 0:
                numerator += similarity * rating
                denominator += similarity
        return numerator / denominator if denominator else 0.0

    @classmethod
    def paginate_for_user(cls, user_id, page, per_page):
        query = Item.query.filter_by(status=1).options(joinedload(Item.category))
        has_feedback = UserBehavior.query.filter(
            UserBehavior.user_id == user_id, UserBehavior.behavior_type.in_(BEHAVIOR_WEIGHTS)
        ).first() is not None or any(
            model.query.filter_by(user_id=user_id).first() is not None
            for model in (UserRating, UserLike, UserCollection)
        )
        if not has_feedback:
            popular = query.order_by(Item.hot_score.desc(), Item.id).paginate(
                page=page, per_page=per_page, error_out=False
            )
            return [(item, None) for item in popular.items], popular.total

        catalog = [key for key, in query.with_entities(Item.id).order_by(Item.hot_score.desc(), Item.id)]
        ranked = TrackIndex(cls.build_user_item_matrix()).rank(user_id, catalog)
        start = (page - 1) * per_page
        selected = ranked[start:start + per_page]
        if not selected:
            return [], len(ranked)
        items = {item.id: item for item in query.filter(Item.id.in_([key for key, _ in selected]))}
        return [(items[key], score) for key, score in selected if key in items], len(ranked)

    @classmethod
    def get_personalized_recommendations(cls, user_id, num_recommendations=20):
        rows, _ = cls.paginate_for_user(user_id, 1, num_recommendations)
        return [item for item, _ in rows]

    @classmethod
    def calculate_item_similarity(cls, item1_id, item2_id):
        ratings = cls.item_ratings(cls.build_user_item_matrix())
        return cls.calculate_cosine_similarity(ratings.get(item1_id, {}), ratings.get(item2_id, {}))

    @classmethod
    def find_similar_items(cls, item_id, num_items=10):
        scores = TrackIndex(cls.build_user_item_matrix()).neighbors(item_id)
        if not scores:
            return []
        visible = Item.query.with_entities(Item.id).filter(Item.status == 1, Item.id.in_(scores.keys()))
        return sorted(((key, scores[key]) for key, in visible),
                      key=lambda row: (-row[1], row[0]))[:num_items]

    @classmethod
    def related_tracks(cls, item, limit=10):
        query = Item.query.filter(Item.status == 1, Item.id != item.id).options(joinedload(Item.category))
        scores = dict(cls.find_similar_items(item.id, limit))
        matches = {track.id: track for track in query.filter(Item.id.in_(scores.keys()))} if scores else {}
        rows = [(matches[key], score, 'collaborative') for key, score in scores.items() if key in matches]
        if len(rows) < limit:
            fallback = query.filter(~Item.id.in_(scores.keys())).order_by(
                (Item.category_id == item.category_id).desc(), Item.hot_score.desc(), Item.id
            ).limit(limit - len(rows))
            for track in fallback:
                reason = 'genre' if track.category_id == item.category_id else 'popular'
                rows.append((track, None, reason))
        return rows

    get_user_item_matrix = build_user_item_matrix
    recommend_items_for_user = get_personalized_recommendations
