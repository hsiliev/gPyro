import math
import unittest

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

    def test_bad_sectors_are_red_however_few(self):
        image = self.draw(capacity=1_000_000, written=600_000, verified=600_000,
                          bad=[(300_000, 16)])
        self.assertTrue(like(self.at(image, 0.3001), spiral.RED))
        self.assertTrue(like(self.at(image, 0.45), spiral.GREEN))

    def test_the_laser_is_marked_where_it_is(self):
        image = self.draw(capacity=1000, written=500, verified=0, bad=[], head=500)
        self.assertTrue(like(self.at(image, 0.5), "#ffffff"))

    def test_a_session_added_starts_further_out(self):
        image = self.draw(capacity=1000, start=500, written=200, verified=0, bad=[])
        self.assertTrue(like(self.at(image, 0.2), spiral.TRACK))
        self.assertTrue(like(self.at(image, 0.6), spiral.YELLOW))


if __name__ == "__main__":
    unittest.main()
