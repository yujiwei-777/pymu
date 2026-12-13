import unittest

from app.services.ranking import TrackIndex, cosine


class RankingTests(unittest.TestCase):
    def test_one_shared_listener_out_of_two(self):
        index = TrackIndex({1: {10: 1, 20: 1}, 2: {10: 1}, 3: {20: 1}})
        self.assertAlmostEqual(index.neighbors(10)[20], 0.5)
        self.assertAlmostEqual(index.neighbors(20)[10], 0.5)

    def test_partial_overlap_uses_full_norms(self):
        index = TrackIndex({1: {10: 3, 20: 5}, 2: {10: 4}, 3: {30: 1}})
        self.assertAlmostEqual(index.neighbors(10)[20], 0.6)
        self.assertAlmostEqual(cosine({1: 3, 2: 4}, {1: 5}), 0.6)
        self.assertEqual(index.neighbors(30), {})
        self.assertEqual(index.neighbors(99), {})
        self.assertEqual(cosine({}, {1: 1}), 0)

    def test_single_rating_prefers_stronger_neighbor(self):
        index = TrackIndex({1: {1: 10}, 2: {1: 5, 2: 5, 3: 5}, 3: {2: 4}})
        rows = index.rank(1, [1, 2, 3, 4])
        self.assertEqual([key for key, _ in rows], [3, 2, 4, 1])
        self.assertEqual(rows[-2:], [(4, None), (1, None)])

    def test_cold_start_and_ties_keep_catalog_order(self):
        catalog = [3, 2, 1]
        index = TrackIndex({1: {1: 5}, 2: {1: 5, 2: 4, 3: 4}})
        self.assertEqual(index.rank(99, catalog), [(key, None) for key in catalog])
        self.assertEqual([key for key, _ in index.rank(1, catalog)], catalog)
