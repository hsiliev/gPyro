"""The bar that shows how the files fill the disc, one colour for each item."""

from gi.repository import Gdk, Graphene, Gsk, Gtk

# The colours of the icon: coral, amber, yellow and shades of its ink.
COLOURS = ("#ff6b4a", "#f2a900", "#ffd23f", "#8d86a3", "#c9c6d3", "#2a2438")
CSS = "".join(f".swatch-{i} {{ background: {colour}; border-radius: 2px; }}"
              for i, colour in enumerate(COLOURS))
HEIGHT = 16


def shares(sizes, capacity):
    """[(start, end)] of each size along the bar, as fractions of its width.

    The bar stands for the disc; what does not fit is squeezed into it.
    """
    scale = max(capacity, sum(sizes)) or 1
    found, used = [], 0
    for size in sizes:
        found.append((used / scale, (used + size) / scale))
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

    def fill(self, items, capacity):
        """items: [(bytes, colour number)], in the order they are on the disc."""
        found = shares([size for size, _ in items], capacity)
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
        snapshot.pop()
