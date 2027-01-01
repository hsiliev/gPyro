"""Whether the files fit: the bar through the discs and the words under it."""

from gi.repository import GLib, Gtk

from gpyro import disc, gauge
from gpyro.i18n import _

FOLLOWS, KEPT = "Keep this disc", "Kept. Click to follow the files"


class Fit(Gtk.Box):
    """Plans for the smallest disc that holds the files, or for one kept."""

    def __init__(self, on_change):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._on_change = on_change
        self._kept = None  # the number in disc.LADDER of a disc clicked
        self.gauge = gauge.Gauge()
        self.append(self.gauge)
        row = Gtk.Box(homogeneous=True)
        row.add_css_class("stops")
        self.stops = [_stop(kind, size) for kind, size in disc.LADDER]
        for number, stop in enumerate(self.stops):
            stop.connect("clicked", lambda _, n=number: self._keep(n))
            row.append(stop)
        self.append(row)
        self.line = Gtk.Box(spacing=8)
        self.total = Gtk.Label(xalign=0, hexpand=True, wrap=True)
        self.line.append(self.total)
        self.append(self.line)

    def _keep(self, number):
        self._kept = None if self._kept == number else number
        self._on_change()

    def show_files(self, items, extra=0):
        """items: [(bytes or None while counted, colour number)]; extra: the
        bytes of the file system around them.

        Returns True when there is something and it fits.
        """
        counted = [size for size, _ in items if size is not None]
        self.gauge.fill([item for item in items if item[0] is not None])
        total = sum(counted)
        kind, capacity = self._mark(total + extra)
        ready = len(counted) == len(items)
        self._say(items, total if ready else None, kind, capacity - extra)
        return bool(items) and ready and total + extra <= capacity

    def _mark(self, total):
        """Mark the disc planned for under the bar; returns (name, bytes)."""
        number = disc.smallest(total) if self._kept is None else self._kept
        for each, stop in enumerate(self.stops):
            stop.set_active(each == number)
            stop.set_tooltip_text(_(KEPT if each == self._kept else FOLLOWS))
        kind, capacity = disc.LADDER[number]
        if self._kept is not None:
            kind = _("{kind} (kept)").format(kind=kind)
        return kind, capacity

    def _say(self, items, total, name, capacity):
        """The words under the discs; `total` is None while sizes are counted."""
        count = _("{count} item") if len(items) == 1 else _("{count} items")
        text = count.format(count=len(items)) + ", "
        if total is None:
            text += _("counting…")
        else:
            text += (f"{GLib.format_size(total)}. "
                     f"{_verdict(name, capacity - total, items)}")
        self.total.set_label(text)
        over = total is not None and total > capacity  # less the file system
        (self.total.add_css_class if over else self.total.remove_css_class)("error")


def _stop(kind, size):
    """A disc under the bar: its name over its size, at its end of the bar."""
    words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    for text in (kind, GLib.format_size(size)):
        label = Gtk.Label(label=text, xalign=1)
        words.append(label)
    words.get_last_child().add_css_class("caption")
    return Gtk.ToggleButton(child=words)


def _verdict(name, room, items):
    """How the files and a disc of that name go together."""
    size = GLib.format_size(abs(room))
    if room < 0:
        text = _("{size} too big for a {name}.")
    elif not items:
        text = _("Room for {size} on a {name}.")
    else:
        text = _("Fits on a {name}, {size} free.")
    return text.format(size=size, name=name)
