import unittest

from gpyro import disc, gauge

CD, DVD = disc.LADDER[0][1], disc.LADDER[1][1]


class GaugeTest(unittest.TestCase):
    def rounded(self, sizes):
        return [(round(a * 6, 3), round(b * 6, 3)) for a, b in gauge.shares(sizes)]

    def test_each_item_takes_its_part_of_the_discs(self):
        # In sixths of the bar: half a CD, then on to the end of a DVD.
        self.assertEqual(self.rounded([CD / 2, DVD - CD / 2]),
                         [(0, 0.5), (0.5, 2)])

    def test_nothing_is_drawn_past_the_end(self):
        self.assertEqual(self.rounded([10**12, 5]), [(0, 6), (6, 6)])
        self.assertEqual(gauge.shares([]), [])


if __name__ == "__main__":
    unittest.main()
