"""Item-based collaborative filtering using observed interactions."""
from collections import defaultdict
from itertools import combinations
from math import sqrt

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

    @staticmethod
    def calculate_cosine_similarity(first, second):
        common_users = first.keys() & second.keys()
        dot = first_norm = second_norm = 0.0
        for user in common_users:
            a, b = first[user], second[user]
            dot += a * b
            first_norm += a * a
            second_norm += b * b
        return dot / sqrt(first_norm * second_norm) if first_norm and second_norm else 0.0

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

        matrix = cls.build_user_item_matrix()
        ratings = cls.item_ratings(matrix)
        history = matrix.get(user_id, {})
        candidates = query.with_entities(Item.id).order_by(Item.hot_score.desc(), Item.id).all()
        ranked = []
        for (item_id,) in candidates:
            if item_id not in ratings or item_id in history:
                continue
            similarities = {
                seen: cls.calculate_cosine_similarity(ratings[item_id], ratings[seen])
                for seen in history
            }
            score = cls.predict_user_item_score(user_id, item_id, matrix, {item_id: similarities})
            if score > 0:
                ranked.append((item_id, score))

        ranked.sort(key=lambda row: (-row[1], row[0]))
        scored_ids = {item_id for item_id, _ in ranked}
        ranked.extend((item_id, None) for (item_id,) in candidates
                      if item_id not in scored_ids and item_id not in history)
        ranked.extend((item_id, None) for (item_id,) in candidates if item_id in history)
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
        ratings = cls.item_ratings(cls.build_user_item_matrix())
        if item_id not in ratings:
            return []
        similarities = [
            (other, cls.calculate_cosine_similarity(ratings[item_id], scores))
            for other, scores in ratings.items() if other != item_id
        ]
        return sorted(
            ((other, similarity) for other, similarity in similarities if similarity > 0),
            key=lambda row: (-row[1], row[0]),
        )[:num_items]

    get_user_item_matrix = build_user_item_matrix
    recommend_items_for_user = get_personalized_recommendations
