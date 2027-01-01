"""The bar through all the discs that the files fill, one colour for each item."""

from gi.repository import Gdk, Graphene, Gsk, Gtk

from gpyro import disc

# The colours of the icon: coral, amber, yellow and shades of its ink.
COLOURS = ("#ff6b4a", "#f2a900", "#ffd23f", "#8d86a3", "#c9c6d3", "#2a2438")
CSS = "".join(f".swatch-{i} {{ background: {colour}; border-radius: 2px; }}"
              for i, colour in enumerate(COLOURS)) + """
.stops button { background: none; box-shadow: none; border: 0; border-radius: 0;
    border-right: 1px solid alpha(currentColor, 0.25); padding: 0 6px 2px 0; }
.stops button label { font-weight: normal; }
.stops button:checked { border-right: 3px solid currentColor; }
.stops button:checked label { font-weight: bold; }
"""
HEIGHT = 22


def shares(sizes):
    """[(start, end)] of each size along the bar, as fractions of its width."""
    found, used = [], 0
    for size in sizes:
        found.append((disc.along(used), disc.along(used + size)))
        used += size
    return found


def _colour(text):
    colour = Gdk.RGBA()
    colour.parse(text)
    return colour


def _rect(x, width, height):
    return Graphene.Rect().init(x, 0, width, height)


class Gauge(Gtk.Widget):
    def __init__(self):
        super().__init__(height_request=HEIGHT, hexpand=True)
        self._parts = []  # (start, end, colour number)

    def fill(self, items):
        """items: [(bytes, colour number)], in the order they are on the disc."""
        found = shares([size for size, _ in items])
        self._parts = [(start, end, number % len(COLOURS))
                       for (start, end), (_, number) in zip(found, items)]
        self.queue_draw()

    def do_snapshot(self, snapshot):
        width, height = self.get_width(), self.get_height()
        clip = Gsk.RoundedRect()
        clip.init_from_rect(_rect(0, width, height), height / 2)
        snapshot.push_rounded_clip(clip)
        snapshot.append_color(_colour("rgba(128,128,128,0.25)"),
                              _rect(0, width, height))
        for start, end, number in self._parts:
            snapshot.append_color(
                _colour(COLOURS[number]),
                _rect(start * width, (end - start) * width, height))
            # A line between neighbours, whatever their colours.
            snapshot.append_color(_colour(COLOURS[-1]),
                                  _rect(end * width - 1, 1, height))
        # Where one disc ends and the next begins.
        for step in range(1, len(disc.LADDER)):
            snapshot.append_color(
                _colour("white"),
                _rect(step * width / len(disc.LADDER) - 1, 2, height))
        snapshot.pop()


STRIP = 5  # the height of the bar in the menu


class Strip(Gtk.Widget):
    """How full one disc is, a colour for each item."""

    def __init__(self, parts):
        """parts: [(share of the disc, colour number)]."""
        super().__init__(height_request=STRIP, hexpand=True, margin_top=2)
        self.parts = parts

    def do_snapshot(self, snapshot):
        width, height = self.get_width(), self.get_height()
        clip = Gsk.RoundedRect()
        clip.init_from_rect(_rect(0, width, height), height / 2)
        snapshot.push_rounded_clip(clip)
        snapshot.append_color(_colour("rgba(128,128,128,0.25)"),
                              _rect(0, width, height))
        used = 0
        for share, number in self.parts:
            snapshot.append_color(_colour(COLOURS[number % len(COLOURS)]),
                                  _rect(used * width, share * width, height))
            used += share
        snapshot.pop()
