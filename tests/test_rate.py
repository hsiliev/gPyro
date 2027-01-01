import unittest

from gpyro import pyro, rate

# Sectors that pass in a second at 1x of a DVD (1385 kB/s).
ONE = 1_385_000 / 2048


class MeterTest(unittest.TestCase):
    def meter(self, *readings):
        meter = rate.Meter(1_385_000)
        for sector, seconds in readings:
            meter.see(sector, seconds)
        return meter

    def test_the_speed_is_what_passed_since_the_last_reading(self):
        meter = self.meter((0, 10), (4 * ONE, 11), (12 * ONE, 12))
        self.assertEqual([(sector, round(x, 2)) for sector, x in meter.samples],
                         [(4 * ONE, 4), (12 * ONE, 8)])
        self.assertAlmostEqual(meter.latest, 8)
        self.assertAlmostEqual(meter.average, 6)

    def test_lines_read_together_make_one_reading(self):
        meter = self.meter((0, 1), (ONE, 1), (2 * ONE, 1.001), (4 * ONE, 2))
        self.assertEqual(len(meter.samples), 1)
        self.assertAlmostEqual(meter.latest, 4)

    def test_a_reading_is_due_after_exactly_the_gap(self):
        meter = rate.Meter()  # in bytes a second
        for sector, seconds in ((0, 0), (1, rate.GAP)):
            meter.see(sector, seconds)
        self.assertEqual(meter.latest, rate.SECTOR / rate.GAP)

    def test_a_progress_line_read_twice_is_no_stop(self):
        # The parser gives a line that has not ended, and again once it has.
        parser, meter = pyro.Parser(), rate.Meter()
        for second in range(4):
            line = f"\rwriting 1%  buffer 99%  sector {1000 * second}/9000"
            for event in parser.feed(line):
                meter.see(event[3], second)
        self.assertEqual([x for _, x in meter.samples], [1000 * rate.SECTOR] * 3)

    def test_there_is_no_speed_before_two_readings(self):
        for meter in (self.meter(), self.meter((0, 1))):
            self.assertEqual((meter.latest, meter.average), (None, None))


if __name__ == "__main__":
    unittest.main()
