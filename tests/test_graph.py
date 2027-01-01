import unittest

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("PangoCairo", "1.0")
import cairo  # noqa: E402
from gi.repository import GLib  # noqa: E402

from gpyro import graph, spiral  # noqa: E402

WIDE, HIGH = 600, 160


def burnt():
    """Half of a disc written at 4x, a quarter read back at 8x."""
    made = spiral.Burnt(capacity=1000, written=500, verified=250, chosen=4)
    made.writing.samples = [(s, 4.0) for s in range(10, 501, 10)]
    made.reading.samples = [(s, 8.0) for s in range(10, 251, 10)]
    return made


def drawn(made, hover=None, high=HIGH):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDE, high)
    graph.draw(cairo.Context(surface), WIDE, high, made, hover)
    data = bytes(surface.get_data())

    def colour(x, y):
        blue, green, red = data[(y * WIDE + x) * 4:][:3]
        return "#%02x%02x%02x" % (red, green, blue)

    return colour


class GraphTest(unittest.TestCase):
    def column(self, colour, share, wanted):
        """The heights at which `wanted` shows, `share` along the disc."""
        x = round(graph.LEFT + share * (WIDE - graph.LEFT - graph.EDGE))
        return [y for y in range(HIGH) if colour(x, y) == wanted]

    def test_each_speed_is_a_line_as_far_as_it_has_got(self):
        colour = drawn(burnt())
        green = self.column(colour, 0.2, spiral.GREEN)
        yellow = self.column(colour, 0.2, spiral.YELLOW)
        # The faster line is higher; the strip below is the disc unrolled.
        self.assertLess(min(green), min(yellow))
        self.assertFalse(self.column(colour, 0.9, spiral.GREEN))
        self.assertFalse(self.column(colour, 0.9, spiral.YELLOW))

    def test_the_strip_has_the_colours_of_the_disc(self):
        made = burnt()
        made.start, made.bad = 100, [(700, 20)]
        colour, y = drawn(made), HIGH - graph.BOTTOM + graph.STRIP // 2 + 3
        plot = WIDE - graph.LEFT - graph.EDGE
        self.assertEqual(
            [colour(round(graph.LEFT + share * plot), y)
             for share in (0.05, 0.2, 0.5, 0.71, 0.9)],
            [spiral.OLD, spiral.GREEN, spiral.YELLOW, spiral.RED, spiral.TRACK])

    def test_the_scale_holds_the_fastest(self):
        self.assertEqual(graph.top(burnt()), 10)
        self.assertEqual(graph.top(spiral.Burnt()), 2)
        self.assertEqual(graph.top(spiral.Burnt(chosen=2.4)), 4)

    def test_a_low_graph_has_fewer_lines_so_their_figures_fit(self):
        made = spiral.Burnt()
        made.reading.samples = [(1, 10.0)]  # a scale up to 12x, at the hub
        colour = drawn(made, high=96)
        x = graph.LEFT + 40
        lines = [y for y in range(96 - graph.BOTTOM + 1)
                 if colour(x, y) != graph.PAPER and colour(x, y - 1) == graph.PAPER]
        self.assertGreater(len(lines), 1)
        self.assertGreaterEqual(min(b - a for a, b in zip(lines, lines[1:])), 14)

    def test_what_is_under_the_pointer_is_said(self):
        made = burnt()
        self.assertEqual(graph.reading(made, 0.2),
                         f"{GLib.format_size(409_600)}   written 4.0×   read back 8.0×")
        self.assertEqual(graph.reading(made, 0.4), f"{GLib.format_size(819_200)}   written 4.0×")
        self.assertEqual(graph.reading(made, 0.9), "")
        self.assertEqual(graph.reading(spiral.Burnt(), 0.5), "")
        drawn(made, hover=200)  # and it draws


if __name__ == "__main__":
    unittest.main()
