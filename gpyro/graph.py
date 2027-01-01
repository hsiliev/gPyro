"""The speed over the disc, writing and reading back: the disc unrolled.

The hub is at the left and the rim at the right, as far as the disc holds. The
strip below has the colours of the drawing of the disc.
"""

import math
from bisect import bisect_left

import gi

gi.require_version("PangoCairo", "1.0")
from gi.repository import GLib, Gtk, Pango, PangoCairo  # noqa: E402

from gpyro import rate, spiral  # noqa: E402
from gpyro.i18n import _  # noqa: E402

LEFT, EDGE, TOP, BOTTOM, STRIP = 34, 12, 6, 32, 8
FIGURE = 14  # pixels a line of the scale's figures takes
PAPER, LINE, DIM, EDGED = "#ffffff", "#e4e3e9", "#6d687c", "#a97c00"


def top(burnt):
    """The speed at the top of the scale: an even number above all there is."""
    speeds = [x for meter in (burnt.writing, burnt.reading)
              for _sector, x in meter.samples]
    return 2 * (int(max([*speeds, burnt.chosen, 1]) * 1.15 / 2) + 1)


def _at(meter, sector):
    """The speed at `sector`, or None where the pass has not been."""
    index = bisect_left(meter.samples, (sector,))
    return meter.samples[index][1] if index < len(meter.samples) else None


def reading(burnt, share):
    """What to say of the place `share` along the disc; "" if nothing."""
    sector = share * burnt.capacity
    said = [(_("written {speed}"), _at(burnt.writing, sector)),
            (_("read back {speed}"), _at(burnt.reading, sector))]
    said = [text.format(speed=f"{x:.1f}×") for text, x in said if x is not None]
    if not said or sector < burnt.start:
        return ""
    return "   ".join([GLib.format_size(int(sector * rate.SECTOR)), *said])


class _Plot:
    """Where things go on a drawing, and how they are put there."""

    def __init__(self, context, width, height, burnt):
        self.context, self.burnt = context, burnt
        self.width, self.height = width - LEFT - EDGE, height - TOP - BOTTOM
        self.top = top(burnt)

    def x(self, sector):
        return LEFT + min(sector / self.burnt.capacity, 1) * self.width

    def y(self, speed):
        return TOP + self.height * (1 - speed / self.top)

    def box(self, x, y, width, height, colour):
        spiral.set_colour(self.context, colour)
        self.context.rectangle(x, y, width, height)
        self.context.fill()

    def path(self, points, colour, width):
        for point in points:
            self.context.line_to(*point)
        spiral.set_colour(self.context, colour)
        self.context.set_line_width(width)
        self.context.stroke()

    def words(self, text, x, y, colour, align=0):
        """`align` is the share of the text's width that goes left of `x`."""
        layout = PangoCairo.create_layout(self.context)
        layout.set_font_description(Pango.FontDescription("Sans 8"))
        layout.set_text(text, -1)
        wide = layout.get_pixel_size()[0]
        spiral.set_colour(self.context, colour)
        self.context.move_to(x - wide * align, y)
        PangoCairo.show_layout(self.context, layout)
        self.context.new_path()
        return wide


def _scale(plot):
    plot.box(LEFT, TOP, plot.width, plot.height, PAPER)
    # Even numbers, no closer than their figures are high.
    step = 2 * max(1, plot.top // 10,
                   math.ceil(plot.top * FIGURE / plot.height / 2))
    for speed in range(0, plot.top + 1, step):
        y = plot.y(speed)
        plot.path([(LEFT, y), (LEFT + plot.width, y)], LINE, 1)
        plot.words(f"{speed}×", LEFT - 5, y - 7, DIM, align=1)
    for part in range(5):
        sector = plot.burnt.capacity * part / 4
        x = plot.x(sector)
        plot.path([(x, TOP), (x, TOP + plot.height)], LINE, 1)
        plot.words(GLib.format_size(int(sector * rate.SECTOR)), x,
                   TOP + plot.height + STRIP + 6, DIM, align=part / 4)


def _chosen(plot):
    """The speed asked for, dashed."""
    speed = plot.burnt.chosen
    if not speed:
        return
    y = plot.y(speed)
    plot.context.set_dash([4, 4])
    plot.path([(LEFT, y), (LEFT + plot.width, y)], spiral.INK, 1)
    plot.context.set_dash([])
    plot.words(_("{speed} chosen").format(speed=f"{speed:g}×"), LEFT + 5,
               y + 2, DIM)


def _lines(plot):
    start, writing = plot.burnt.start, plot.burnt.writing
    # Yellow alone is faint on white: it has a darker edge.
    for meter, colour, width in ((writing, EDGED, 4), (writing, spiral.YELLOW, 2),
                                 (plot.burnt.reading, spiral.GREEN, 2)):
        plot.path([(plot.x(max(sector, start)), plot.y(x))
                   for sector, x in meter.samples], colour, width)


def _strip(plot):
    burnt, y = plot.burnt, TOP + plot.height + 3

    def part(first, count, colour, least=0):
        x = plot.x(first)
        plot.box(x, y, max(plot.x(first + count) - x, least), STRIP, colour)

    part(0, burnt.capacity, spiral.TRACK)
    part(0, burnt.start, spiral.OLD)
    part(burnt.start, burnt.written, spiral.YELLOW)
    part(burnt.start, burnt.verified, spiral.GREEN)
    for first, count in burnt.bad:
        part(first, count, spiral.RED, least=2)


def _pointed(plot, x):
    """A line where the pointer is, and what was measured there."""
    text = reading(plot.burnt, (x - LEFT) / plot.width)
    if not text:
        return
    plot.path([(x, TOP), (x, TOP + plot.height)], spiral.INK, 1)
    wide = plot.words(text, x, TOP + 3, spiral.INK, align=0.5) + 12
    left = min(max(x - wide / 2, LEFT), LEFT + plot.width - wide)
    plot.box(left, TOP + 1, wide, 19, spiral.INK)
    plot.words(text, left + 6, TOP + 3, PAPER)


def draw(context, width, height, burnt, pointer=None):
    """Draw the graph of `burnt` with cairo; `pointer` is the mouse's x."""
    plot = _Plot(context, width, height, burnt)
    _scale(plot)
    _chosen(plot)
    _lines(plot)
    _strip(plot)
    if pointer is not None:
        _pointed(plot, pointer)


HEIGHT = 150  # pixels


class Graph(Gtk.DrawingArea):
    def __init__(self, height=HEIGHT):
        super().__init__(content_height=height, hexpand=True)
        self.burnt = spiral.Burnt()
        self.pointer = None
        self.set_draw_func(lambda _area, context, width, height:
                           draw(context, width, height, self.burnt,
                                self.pointer))
        motion = Gtk.EventControllerMotion()
        motion.connect("motion", lambda _motion, x, _y: self._point(x))
        motion.connect("leave", lambda _motion: self._point(None))
        self.add_controller(motion)

    def _point(self, x):
        self.pointer = x
        self.queue_draw()
