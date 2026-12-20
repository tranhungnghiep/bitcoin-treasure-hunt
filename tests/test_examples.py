import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from examples import allowance, table1, table2, delays, reserve
from replay import monthly, compare, experiments


class Examples(unittest.TestCase):
    def test_shares(self):
        rows = list(table1())
        self.assertEqual(rows[3][1:], ["100.00", "66.67", "50.00", "33.33", "20.00", "9.09"])
        self.assertEqual(allowance(1, 100, 300), F(1, 4))
        self.assertGreater(allowance(1, 100, 1000) * 2**10, 90)

    def test_claims(self):
        rows = list(table2())[1:]
        self.assertEqual([r[1:] for r in rows], [[29000,29000,180000],
                         [119000,39000,80000],[79000,79000,80000]])
        for row in rows:
            self.assertEqual(sum(row[1:]) + 2000, 240000)

    def test_wallet(self):
        rows = list(delays())[1:]
        self.assertEqual(round(float(rows[1][2])), 879)
        self.assertGreater(float(rows[8][2]), 0)
        self.assertLess(float(rows[9][2]), 0)
        self.assertEqual(120000 - allowance(120000, 990, 1), F(120000, 991))

    def test_reserve(self):
        values = list(reserve([80000, 0, 0], F(1, 100)))
        self.assertEqual(values[0], (0, 80000))
        self.assertEqual(values[1], (800, 79200))
        self.assertEqual(sum(row[0] for row in values) + values[-1][1], 80000)

    def test_replay(self):
        rows = list(compare(monthly(), 12))
        self.assertEqual([round(r['paid24_btc']) for r in rows[:2]], [5377, 1772])
        self.assertEqual(round(rows[0]['last_share']*100, 2), 31.74)
        self.assertEqual(round(rows[1]['total_btc']), 33142)
        self.assertEqual(len(list(experiments())), 54)
