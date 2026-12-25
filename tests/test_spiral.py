import math
import unittest
from unittest import mock

import cairo

from gpyro import spiral

SIZE = 360


def pixel(image, x, y):
    """(red, green, blue) at a point of the drawing."""
    at = int(y) * image.get_stride() + int(x) * 4
    blue, green, red = image.get_data()[at:at + 3]
    return red, green, blue


def like(found, colour):
    return all(abs(a - b) < 40 for a, b in zip(found, spiral.rgb(colour)))


class GeometryTest(unittest.TestCase):
    def test_a_disc_is_written_from_the_hub_outwards_by_area(self):
        self.assertEqual(spiral.radius(0), spiral.INNER)
        self.assertEqual(spiral.radius(1), spiral.OUTER)
        self.assertEqual(spiral.radius(2), spiral.OUTER)  # never off the disc
        # Half the sectors fill half the area, not half the way out.
        half = spiral.radius(0.5)
        self.assertTrue(math.isclose(half ** 2 - spiral.INNER ** 2,
                                     spiral.OUTER ** 2 - half ** 2))


class DrawingTest(unittest.TestCase):
    def draw(self, **state):
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
        spiral.draw(cairo.Context(image), SIZE, spiral.Burnt(**state))
        image.flush()
        return image

    def at(self, image, share):
        """The colour of the track at a share of the disc."""
        x, y = spiral.point(spiral.along(share), SIZE)
        return pixel(image, x, y)

    def test_written_is_yellow_and_checked_is_green(self):
        image = self.draw(capacity=1000, written=600, verified=200, bad=[])
        self.assertTrue(like(self.at(image, 0.1), spiral.GREEN))
        self.assertTrue(like(self.at(image, 0.4), spiral.YELLOW))
        self.assertTrue(like(self.at(image, 0.8), spiral.TRACK))

    def test_what_was_on_the_disc_before_is_violet_grey_not_empty(self):
        image = self.draw(capacity=1000, start=300, written=200, verified=0, bad=[])
        self.assertTrue(like(self.at(image, 0.15), "#7d769a"))
        self.assertTrue(like(self.at(image, 0.4), spiral.YELLOW))
        self.assertTrue(like(self.at(image, 0.8), spiral.TRACK))

    def test_bad_sectors_are_red_however_few(self):
        image = self.draw(capacity=1_000_000, written=600_000, verified=600_000,
                          bad=[(300_000, 16)])
        self.assertTrue(like(self.at(image, 0.3001), spiral.RED))
        self.assertTrue(like(self.at(image, 0.45), spiral.GREEN))

    def test_the_laser_is_marked_where_it_is(self):
        image = self.draw(capacity=1000, written=500, verified=0, bad=[], head=500)
        self.assertTrue(like(self.at(image, 0.5), "#ffffff"))

    def test_a_low_buffer_rings_the_laser_in_orange(self):
        state = dict(capacity=1000, written=500, verified=0, bad=[], head=500)
        x, y = spiral.point(spiral.along(0.5), SIZE)
        calm, low = self.draw(**state), self.draw(low=True, **state)
        self.assertTrue(like(pixel(low, x, y), spiral.ORANGE))
        # The ring reaches past the mark, over the next turns of the track.
        out = 11 + 16 * spiral.STILL
        def orange(image):  # as it shows through, over the track
            red, green, blue = pixel(image, x + out, y)
            return red > 200 and green < 130 and blue < 80

        self.assertEqual((orange(calm), orange(low)), (False, True))

    def test_the_ring_beats_while_the_buffer_is_low(self):
        widget = spiral.Spiral()
        clock = mock.Mock()
        widget.set_low(True)
        clock.get_frame_time.return_value = 0
        widget._beat(widget, clock)
        first = widget.burnt.pulse
        clock.get_frame_time.return_value = spiral.BEAT // 2
        widget._beat(widget, clock)
        self.assertNotEqual(widget.burnt.pulse, first)
        widget.set_low(False)
        self.assertFalse(widget.burnt.low)

    def test_a_session_added_starts_further_out(self):
        image = self.draw(capacity=1000, start=500, written=200, verified=0, bad=[])
        self.assertTrue(like(self.at(image, 0.2), spiral.OLD))
        self.assertTrue(like(self.at(image, 0.6), spiral.YELLOW))


class SizeTest(unittest.TestCase):
    def rim(self, width, height):
        """The first and last column and row the disc reaches."""
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        spiral.fit(cairo.Context(image), width, height, spiral.Burnt())
        image.flush()
        data, stride = image.get_data(), image.get_stride()
        drawn = [(x, y) for y in range(height) for x in range(width)
                 if data[y * stride + x * 4 + 3]]
        xs, ys = zip(*drawn)
        return min(xs), max(xs), min(ys), max(ys)

    def test_the_disc_is_as_large_as_fits_and_in_the_middle(self):
        for width, height in ((600, 300), (300, 600), (500, 500)):
            left, right, top, bottom = self.rim(width, height)
            side = min(width, height)
            self.assertGreater(right - left, 0.95 * side, (width, height))
            self.assertGreater(bottom - top, 0.95 * side, (width, height))
            self.assertAlmostEqual((left + right) / 2, width / 2, delta=2)
            self.assertAlmostEqual((top + bottom) / 2, height / 2, delta=2)

    def test_the_widget_takes_the_room_there_is(self):
        widget = spiral.Spiral()
        self.assertTrue(widget.get_hexpand() and widget.get_vexpand())


if __name__ == "__main__":
    unittest.main()
