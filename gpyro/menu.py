"""The menu of the header's button: start or open, what was used last with how
full a disc it makes, the language, about and quit.
"""

import os

from gi.repository import GLib, Gtk, Pango

from gpyro import gauge, i18n, recent
from gpyro.compilation import IMAGE_SUFFIXES, SUFFIX
from gpyro.i18n import _

WIDTH = 290  # of what is in the menu, in pixels
IMAGE_COLOUR = 3  # an image is one thing, in a shade of the icon's ink


def _button(icon, label, accel="", **kwargs):
    """A line or a button of the menu; `label` keeps what it says."""
    button = Gtk.Button(**kwargs)
    line = Gtk.Box(spacing=10)
    line.append(Gtk.Image(icon_name=icon))
    line.append(Gtk.Label(label=label, xalign=0, hexpand=True))
    if accel:
        _ok, key, mods = Gtk.accelerator_parse(accel)
        shortcut = Gtk.Label(label=Gtk.accelerator_get_label(key, mods))
        shortcut.add_css_class("dim-label")
        line.append(shortcut)
    button.set_child(line)
    button.label = label
    return button


def _line(icon, label, accel="", **kwargs):
    button = _button(icon, label, accel, **kwargs)
    button.add_css_class("flat")
    return button


def _recent_row(path, sizes):
    """A button that opens `path`; `labels` are its name, size and disc."""
    image = path.lower().endswith(IMAGE_SUFFIXES)
    name = os.path.basename(path) if image else \
        os.path.basename(path).removesuffix(SUFFIX)
    disc_name, shares = recent.fill(sizes)
    size = disc_text = ""
    if sizes:
        size = GLib.format_size(sum(sizes))
        disc_text = (_("on a {disc}").format(disc=disc_name) if disc_name
                     else _("too big for any disc"))
    row = Gtk.Button(action_name="win.open-recent",
                     action_target=GLib.Variant("s", path), tooltip_text=path)
    row.add_css_class("flat")
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    row.labels = [Gtk.Label(label=text, xalign=0)
                  for text in (name, size, disc_text)]
    row.labels[0].set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    column.append(row.labels[0])
    facts = Gtk.Box(spacing=8)
    row.labels[1].set_hexpand(True)
    for label in row.labels[1:]:
        for style in ("dim-label", "caption"):
            label.add_css_class(style)
        facts.append(label)
    column.append(facts)
    column.append(gauge.Strip(
        [(share, IMAGE_COLOUR if image else number)
         for number, share in enumerate(shares)]))
    row.set_child(column)
    return row


class Menu(Gtk.Popover):
    """`entries` are its buttons but for the recent files, which are
    `recents`, filled in each time it opens."""

    def __init__(self):
        super().__init__()
        self.add_css_class("app-menu")
        self.entries, self.recents = [], []
        self.stack = Gtk.Stack(
            transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT,
            vhomogeneous=False, interpolate_size=True)
        self.stack.add_named(self._main(), "main")
        self.stack.add_named(self._language(), "language")
        self.set_child(self.stack)
        self.connect("show", lambda *_: self.fill())

    def _entry(self, box, button, closes=True):
        if closes:
            button.connect("clicked", lambda *_: self.popdown())
        self.entries.append(button)
        box.append(button)

    def _main(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                      width_request=WIDTH)
        top = Gtk.Box(spacing=6, homogeneous=True)
        for icon, label, action, accel in (
                ("document-new-symbolic", _("New"), "win.new", "Ctrl+N"),
                ("folder-open-symbolic", _("Open…"), "win.open", "Ctrl+O")):
            button = _button(icon, label, action_name=action,
                             tooltip_text=accel)
            button.add_css_class("tile")
            button.get_child().set_halign(Gtk.Align.CENTER)
            button.get_child().get_last_child().set_hexpand(False)
            self._entry(top, button)
        box.append(top)
        self.recent_part = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        heading = Gtk.Label(label=_("Recent"), xalign=0, margin_top=8,
                            margin_start=10)
        for style in ("dim-label", "caption"):
            heading.add_css_class(style)
        self.recent_part.append(heading)
        self._rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.recent_part.append(self._rows)
        box.append(self.recent_part)
        box.append(Gtk.Separator(margin_top=6, margin_bottom=6))
        language = _line("preferences-desktop-locale-symbolic", _("Language"))
        language.get_child().append(Gtk.Image(icon_name="go-next-symbolic"))
        language.connect("clicked", lambda *_:
                         self.stack.set_visible_child_name("language"))
        self._entry(box, language, closes=False)
        self._entry(box, _line("help-about-symbolic", _("About gPyro"),
                               action_name="app.about"))
        self._entry(box, _line("application-exit-symbolic", _("Quit"),
                               "<Primary>q", action_name="app.quit"))
        return box

    def _language(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.back = _line("go-previous-symbolic", _("Language"))
        self.back.connect("clicked", lambda *_:
                          self.stack.set_visible_child_name("main"))
        box.append(self.back)
        box.append(Gtk.Separator(margin_top=4, margin_bottom=4))
        self.languages = []
        for code, name in [(i18n.SYSTEM, _("Automatic (system language)")),
                           *i18n.languages()]:
            choice = Gtk.CheckButton(
                label=name, action_name="app.language",
                action_target=GLib.Variant("s", code), margin_start=10,
                margin_top=2, margin_bottom=2)
            self.languages.append(choice)
            box.append(choice)
        return box

    def fill(self):
        """Show the main part, with the files used last as they are now."""
        self.stack.set_visible_child_name("main")
        while row := self._rows.get_first_child():
            self._rows.remove(row)
        self.recents = [_recent_row(*found) for found in recent.listed()]
        for row in self.recents:
            row.connect("clicked", lambda *_: self.popdown())
            self._rows.append(row)
        self.recent_part.set_visible(bool(self.recents))
