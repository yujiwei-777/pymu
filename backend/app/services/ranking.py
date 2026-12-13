"""Sparse item-based ranking. No database or application context required."""
from collections import defaultdict
from math import sqrt


def norm(vector):
    return sqrt(sum(value * value for value in vector.values()))


def cosine(first, second):
    denominator = norm(first) * norm(second)
    if not denominator:
        return 0.0
    return min(1.0, sum(first[u] * second[u] for u in first.keys() & second.keys()) / denominator)


class TrackIndex:
    def __init__(self, feedback):
        self.feedback = feedback
        self.listeners = defaultdict(dict)
        for user, tracks in feedback.items():
            for track, weight in tracks.items():
                self.listeners[track][user] = weight
        self.norms = {track: norm(vector) for track, vector in self.listeners.items()}

    def neighbors(self, track):
        # Only co-occurring tracks can have a nonzero dot product. Norms use
        # all listeners, including those who interacted with just one track.
        dots = defaultdict(float)
        for listener, weight in self.listeners.get(track, {}).items():
            for other, value in self.feedback[listener].items():
                if other != track:
                    dots[other] += weight * value
        return {other: min(1.0, dot / (self.norms[track] * self.norms[other]))
                for other, dot in dots.items() if dot > 0}

    def rank(self, user, catalog):
        """Order new tracks by prediction, then similarity, then catalog order."""
        history = self.feedback.get(user, {})
        weighted, weights = defaultdict(float), defaultdict(float)
        for seen, rating in history.items():
            for candidate, similarity in self.neighbors(seen).items():
                if candidate not in history:
                    weighted[candidate] += rating * similarity
                    weights[candidate] += similarity
        predicted = [(key, weighted[key] / weights[key]) for key in catalog if key in weights]
        # A single rated track gives every neighbor the same predicted rating.
        predicted.sort(key=lambda row: (-round(row[1], 10), -weights[row[0]]))
        predicted.extend((key, None) for key in catalog if key not in weights and key not in history)
        predicted.extend((key, None) for key in catalog if key in history)
        return predicted
