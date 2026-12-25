import unittest

from gpyro import buffer


class WatchTest(unittest.TestCase):
    def seen(self, *steps):
        """The warnings for (percent, share of the disc, second) in turn."""
        watch = buffer.Watch()
        return [watch.see(*step) for step in steps]

    def test_a_buffer_under_ten_percent_is_warned_of(self):
        self.assertEqual(self.seen((97, .1, 0), (10, .2, 1), (9, .3, 2)),
                         [None, None, 9])

    def test_filling_at_the_start_is_not(self):
        self.assertEqual(self.seen((0, 0, 0), (5, .01, 1), (80, .02, 2),
                                   (3, .03, 3)), [None] * 4)

    def test_emptying_at_the_very_end_is_not(self):
        self.assertEqual(self.seen((97, .5, 0), (4, .99, 9)), [None, None])

    def test_a_short_dip_is_shown_for_three_seconds_at_its_lowest(self):
        self.assertEqual(
            self.seen((97, .1, 0), (8, .2, 10), (4, .2, 11), (90, .3, 13),
                      (90, .3, 14), (7, .4, 20)),
            [None, 8, 4, 4, None, 7])


if __name__ == "__main__":
    unittest.main()
