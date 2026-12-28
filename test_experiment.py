import unittest

import experiment as e


class Checks(unittest.TestCase):
    def test_unmatched(self):
        a = {"id": ["X1", "X2"], "other": ["X1", "X2"]}
        links, _ = e.match(a, {"id": ["X1", "X2"]}, 0.3)
        self.assertEqual(list(links.values()).count("id"), 1)

    def test_empty(self):
        self.assertIsNone(e.match({"x": []}, {"x": []}, 0)[0]["x"])

    def test_malformed(self):
        with self.assertRaises(ValueError):
            e.parse("a,a\n1,2\n3,4")

    def test_shuffle(self):
        a, b, _ = e.fixture(333, 4)
        self.assertEqual(
            e.match(a, b, 0.5)[0],
            e.match(a, {k: v[::-1] for k, v in b.items()}, 0.5)[0],
        )

    def test_identical_evidence(self):
        _links, scores = e.match(
            {"z": ["1", "2"]}, {"a": ["1", "2"], "b": ["2", "1"]}, 0
        )
        self.assertEqual(scores[0, 0], scores[0, 1])
