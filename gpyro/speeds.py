"""The write speeds as a row of buttons, each with how long writing takes."""

from gi.repository import Gtk

from gpyro import disc
from gpyro.i18n import _

SLOWEST = "Slowest, the safest choice."
FASTER = "Faster speeds can leave more read errors on the disc."
UNKNOWN = "The drive does not say what it offers, so 1x is asked for."


class Speeds(Gtk.Box):
    """The slowest is chosen whenever a disc is read; nothing is remembered."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.row = Gtk.Box(halign=Gtk.Align.START)
        self.row.add_css_class("linked")
        self.append(self.row)
        self.note = Gtk.Label(xalign=0, wrap=True)
        self.note.add_css_class("dim-label")
        self.append(self.note)
        self.speed, self.label = 0, ""  # the chosen one, in kB/s and in words

    def offer(self, found, size):
        """The speeds for the disc `found` and `size` bytes to write."""
        while child := self.row.get_first_child():
            self.row.remove(child)
        first = None
        for speed, label, time in disc.speed_choices(found, size):
            button = _button(label, time, first)
            button.connect("toggled", self._on_chosen, speed, label,
                           _(SLOWEST if first is None else FASTER))
            self.row.append(button)
            first = first or button
        first.set_active(True)
        if not found.speeds:
            self.note.set_label(_(UNKNOWN))

    def _on_chosen(self, button, speed, label, note):
        if button.get_active():
            self.speed, self.label = speed, label
            self.note.set_label(note)


def _button(label, time, group):
    lines = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    lines.append(Gtk.Label(label=label))
    below = Gtk.Label(label=time)
    below.add_css_class("caption")
    below.add_css_class("dim-label")
    lines.append(below)
    return Gtk.ToggleButton(child=lines, group=group)
