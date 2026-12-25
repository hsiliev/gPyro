import unittest

from gpyro import gauge


class GaugeTest(unittest.TestCase):
    def test_each_item_takes_its_share_of_the_disc(self):
        self.assertEqual(gauge.shares([25, 50], 100), [(0.0, 0.25), (0.25, 0.75)])

    def test_what_does_not_fit_is_squeezed_into_the_bar(self):
        self.assertEqual(gauge.shares([300, 100], 100), [(0.0, 0.75), (0.75, 1.0)])

    def test_nothing_and_no_room(self):
        self.assertEqual(gauge.shares([], 0), [])
        self.assertEqual(gauge.shares([0], 0), [(0.0, 0.0)])


if __name__ == "__main__":
    unittest.main()
