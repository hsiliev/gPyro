"""The disc of a burn: a spiral track, coloured as far as the laser has got.

How far a sector is from the hub is real: a disc is written from the hub
outwards. The turns are far fewer than a disc has, and the angle is made up.
"""

import math
from dataclasses import dataclass, field

from gi.repository import Gtk

from gpyro import rate

# Of half the drawing's width: where the first and the last sector lie.
INNER, OUTER = 0.34, 0.95
TURNS = 18
STEPS = 2400  # points of a line along the whole track
SMALLEST = 0.004  # of the track: a bad spot is drawn at least this long
BLANK, TRACK, INK = "#d9d8e1", "#c3c2ce", "#2a2438"
YELLOW, GREEN, RED = "#ffd23f", "#35a35a", "#e0303f"
ORANGE = "#e8590c"  # the buffer is low
OLD = "#7d769a"  # what was on the disc before this burn
# The squares that mark the figures with the colours of the drawing.
CSS = "".join(
    f".chip-{name} {{ background: {colour}; border-radius: 3px; }}"
    for name, colour in (("old", OLD), ("written", YELLOW), ("verified", GREEN),
                         ("bad", RED)))
# The laser of the drawing, to mark the file it is reading.
CSS += (f".laser-dot {{ background: #ffffff; border: 3px solid {INK};"
        " border-radius: 7px; min-width: 7px; min-height: 7px; }"
        f".current-file {{ background: alpha({GREEN}, 0.12);"
        " border-radius: 6px; padding: 7px 10px; }")
BEAT = 1_100_000  # microseconds from one ring to the next
STILL = 0.35  # where the ring stands when nothing is to move


@dataclass
class Burnt:
    """A burn so far, in sectors."""
    capacity: int = 1  # of the disc
    start: int = 0  # where this burn began
    written: int = 0  # from the start
    verified: int = 0  # from the start
    bad: list = field(default_factory=list)  # (first sector, count)
    head: int = None  # the sector at the laser; None when it is at rest
    low: bool = False  # the drive's buffer
    pulse: float = STILL  # how far the ring around the laser has spread, 0 to 1
    chosen: float = 0  # the speed asked for, in multiples of 1x
    writing: rate.Meter = field(default_factory=rate.Meter)
    reading: rate.Meter = field(default_factory=rate.Meter)


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def radius(share):
    """How far out the sector at `share` of the disc's sectors lies."""
    share = min(max(share, 0), 1)
    return math.sqrt(INNER ** 2 + share * (OUTER ** 2 - INNER ** 2))


def along(share):
    """How far along the drawn track that sector is, 0 to 1."""
    return (radius(share) - INNER) / (OUTER - INNER)


def point(t, size):
    """Where on a drawing `size` wide the track is at `t`."""
    out = (INNER + (OUTER - INNER) * t) * size / 2
    angle = t * TURNS * 2 * math.pi - math.pi / 2
    return size / 2 + out * math.cos(angle), size / 2 + out * math.sin(angle)


def set_colour(context, colour):
    context.set_source_rgb(*(part / 255 for part in rgb(colour)))


def _track(context, size, first, last, colour, width):
    """Draw the track from `first` to `last`, both 0 to 1."""
    steps = max(2, math.ceil((last - first) * STEPS))
    context.move_to(*point(first, size))
    for step in range(1, steps + 1):
        context.line_to(*point(first + (last - first) * step / steps, size))
    set_colour(context, colour)
    context.set_line_width(width)
    context.stroke()


def _circle(context, x, y, r, fill=None, line=3):
    context.new_sub_path()
    context.arc(x, y, r, 0, 2 * math.pi)
    if fill:
        set_colour(context, fill)
        context.fill_preserve()
    set_colour(context, INK)
    context.set_line_width(line)
    context.stroke()


def _laser(context, x, y, burnt):
    """The mark where the laser is, ringed while the buffer is low."""
    if burnt.low:
        context.new_sub_path()
        context.arc(x, y, 11 + 16 * burnt.pulse, 0, 2 * math.pi)
        context.set_source_rgba(*(part / 255 for part in rgb(ORANGE)),
                                1 - 0.6 * burnt.pulse)
        context.set_line_width(5)
        context.stroke()
    _circle(context, x, y, 7, ORANGE if burnt.low else "#ffffff")


def draw(context, size, burnt):
    """Draw the disc of `burnt` in a square `size` wide, with cairo."""
    half = size / 2
    gap = (OUTER - INNER) * half / TURNS
    set_colour(context, BLANK)
    context.arc(half, half, 0.98 * half, 0, 2 * math.pi)
    context.new_sub_path()
    context.arc_negative(half, half, (INNER - 0.03) * half, 2 * math.pi, 0)
    context.fill()

    def along_disc(sector):
        return along(sector / burnt.capacity)

    _track(context, size, 0, 1, TRACK, gap * 0.75)
    if burnt.start:
        _track(context, size, 0, along_disc(burnt.start), OLD, gap * 0.82)
    for done, colour in ((burnt.written, YELLOW), (burnt.verified, GREEN)):
        if done:
            _track(context, size, along_disc(burnt.start),
                   along_disc(burnt.start + done), colour, gap * 0.82)
    for first, count in burnt.bad:
        begin = along_disc(first)
        end = max(along_disc(first + count), begin + SMALLEST)
        _track(context, size, begin, end, RED, gap * 1.2)
    if burnt.head is not None:
        _laser(context, *point(along_disc(burnt.head), size), burnt)
    _circle(context, half, half, 0.98 * half)
    _circle(context, half, half, 0.17 * half)


def fit(context, width, height, burnt):
    """Draw the disc as large as fits, in the middle."""
    size = min(width, height)
    context.translate((width - size) / 2, (height - size) / 2)
    draw(context, size, burnt)


class Spiral(Gtk.DrawingArea):
    """Grows and shrinks with the window, but not below `least`."""

    def __init__(self, least=200):
        super().__init__(content_width=least, content_height=least,
                         hexpand=True, vexpand=True)
        self.burnt = Burnt()
        self._tick = None
        self.set_draw_func(lambda _, context, width, height:
                           fit(context, width, height, self.burnt))

    def set_low(self, low):
        """Ring the laser, beating unless the desktop has animations off."""
        self.burnt.low, self.burnt.pulse = low, STILL
        settings = Gtk.Settings.get_default()
        beats = low and settings.props.gtk_enable_animations
        if beats and self._tick is None:
            self._tick = self.add_tick_callback(self._beat)
        elif not beats and self._tick is not None:
            self.remove_tick_callback(self._tick)
            self._tick = None
        self.queue_draw()

    def _beat(self, _widget, clock):
        self.burnt.pulse = clock.get_frame_time() % BEAT / BEAT
        self.queue_draw()
        return True
