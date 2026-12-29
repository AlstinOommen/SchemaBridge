import unittest

import experiment as e


class Workflow(unittest.TestCase):
    def test_projection(self):
        r = e.project(
            'name,pay\n"X,Y",100.15\nZ,10',
            "annual,worker,extra\n0,x,1\n0,y,2",
            [["worker", "keep"], ["annual", "year"]],
        )
        self.assertEqual(r["preview"][1], ["1201.80", "X,Y"])
        self.assertIn('"X,Y"', r["csv"])
        self.assertEqual(r["omitted"], ["extra"])

    def test_refuse(self):
        for ops in [
            [["a", "keep"], ["a", "keep"]],
            [["a", "year"], [None, "keep"]],
            [["a", "keep"], [None, "keep"]],
        ]:
            with self.assertRaises(ValueError):
                e.project("x,y\n =1,2\n3,4", "a\n1\n2", ops)
