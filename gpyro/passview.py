"""What is shown of a pass over a disc: writing, verifying or checking.

The disc and the speed graph, four figures, the file at the laser and the files
with problems. The burn and the check page both show this.
"""

import re

from gi.repository import GLib, Gtk, Pango

from gpyro import dialogs, graph, spiral
from gpyro.i18n import _

# Least heights in pixels. The disc and the graph share what is left, 3 to 2.
DISC = 96
GAP = 8  # above the graph, and part of its share
GRAPH, LOW_GRAPH = 88, 64  # as usual, and with problems to show below
# What pyro calls each kind of problem, and what is said beside it. A file only
# on the disc is none: a disc of several sessions keeps older files.
NOTES = {"unreadable": "cannot be read", "differs": "different",
         "missing": "missing"}
EXTRA = "only on the disc"
# A file pyro takes up or has found fault with; or, for bad sectors with no
# file, that they hold the file system or which they are.
LISTED = re.compile(
    rf"(?:(file|{EXTRA}|{'|'.join(NOTES)}): (?P<path>.*))"
    rf"|(?:({'|'.join(NOTES)}) (?:structure|sectors (?P<first>\d+) (?P<count>\d+)))")


def _figure(row):
    """A new figure at the end of the row: (column, value, name, its square)."""
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    column.add_css_class("fact")
    big, small = Gtk.Label(), Gtk.Label()
    big.add_css_class("title-4")
    small.add_css_class("dim-label")
    chip = Gtk.Box(width_request=11, height_request=11,
                   valign=Gtk.Align.CENTER, visible=False)
    line = Gtk.Box(spacing=7, halign=Gtk.Align.CENTER)
    line.append(chip)
    line.append(small)
    column.append(big)
    column.append(line)
    row.append(column)
    return column, big, small, chip


def _mark(chip, colour):
    """Show the square in a colour of the disc, or none."""
    chip.set_visible(bool(colour))
    chip.set_css_classes([f"chip-{colour}"] if colour else [])


class PassView(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                         visible=False)
        self.append(self._drawings())
        self.append(self._figures())
        self.append(self._file_line())
        self.append(self._list())
        self.problems = []  # the rows of the list that are problems
        self.extras = []  # files only on the disc, listed at the end
        self._counting = False  # whether the last figure counts problems

    def _drawings(self):
        # Rows of one height: three for the disc, two for the graph.
        grid = Gtk.Grid(row_homogeneous=True, vexpand=True)
        self.spiral = spiral.Spiral(least=DISC)
        self.graph = graph.Graph(GRAPH)
        self.graph.set_vexpand(True)
        self.graph.set_margin_top(GAP)
        grid.attach(self.spiral, 0, 0, 1, 3)
        grid.attach(self.graph, 0, 3, 1, 2)
        return grid

    def _figures(self):
        row = Gtk.Box(spacing=28, halign=Gtk.Align.CENTER)
        # The squares beside the names are the key to the disc.
        self.old, self.old_size, self._old_name, self.old_chip = _figure(row)
        _mark(self.old_chip, "old")
        self.facts, self.chips = [], []
        for _number in range(4):
            column, big, small, chip = _figure(row)
            self.facts.append((big, small))
            self.chips.append(chip)
        self.warning = column  # the last figure, the buffer while writing
        return row

    def _file_line(self):
        """The file at the laser, said quietly: it changes all the time."""
        self.file_line = Gtk.Box(spacing=7, halign=Gtk.Align.CENTER)
        for name in ("current-file", "dim-label"):
            self.file_line.add_css_class(name)
        dot = Gtk.Box(valign=Gtk.Align.CENTER)
        dot.add_css_class("laser-dot")
        self.file_line.append(dot)
        self.current = Gtk.Label(ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.file_line.append(self.current)
        return self.file_line

    def _list(self):
        """The problems found so far; not there until there is one."""
        self._rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                             margin_top=4, margin_bottom=4,
                             margin_start=10, margin_end=10)
        self.listing = Gtk.ScrolledWindow(
            child=self._rows, min_content_height=52, has_frame=True,
            visible=False)
        return self.listing

    def begin(self):
        """No figures, file or problems, for a pass about to start."""
        while row := self._rows.get_first_child():
            self._rows.remove(row)
        self.problems.clear()
        self.extras.clear()
        self.listing.set_visible(False)
        self.graph.set_content_height(GRAPH)
        self.old.set_visible(False)
        self.current.set_label("")
        self.file_line.set_visible(True)
        self._old_name.set_label(_("already on the disc"))
        self.speed(None)
        self.left("–")

    def finish(self):
        """No pass runs: no file is at the laser."""
        self.file_line.set_visible(False)

    def _say(self, number, value, name, colour=""):
        big, small = self.facts[number]
        big.set_label(value)
        small.set_label(name)
        _mark(self.chips[number], colour)

    def amount(self, done, size, what):
        """`done` of `size` bytes are written, verified or checked."""
        name = {"written": _("of {size} written"),
                "verified": _("of {size} verified"),
                "checked": _("of {size} checked")}[what]
        self._say(0, GLib.format_size(done),
                  name.format(size=GLib.format_size(size)),
                  "written" if what == "written" else "verified")

    def speed(self, speed):
        self._say(1, "–" if speed is None else f"{speed:.1f}×", _("speed"))

    def left(self, time):
        self._say(2, time, _("left"))

    def buffer(self, level, name):
        """The last figure while writing."""
        self._counting = False
        self.facts[3][0].remove_css_class("error")
        self._say(3, level, name)

    def count(self):
        """The last figure counts the problems from now on."""
        self._counting = True
        count = len(self.problems)
        big = self.facts[3][0]
        (big.add_css_class if count else big.remove_css_class)("error")
        # The square is the key to the bad spots on the disc.
        self._say(3, str(count), _("problem") if count == 1 else _("problems"),
                  "bad" if count and self.spiral.burnt.bad else "")

    def said(self, line):
        """Take a line of pyro's about a file; says of which kind, or None."""
        match = LISTED.fullmatch(line)
        if not match:
            return None
        kind = match[1] or match[3]
        if kind == "file":
            self.current.set_label(match["path"])
        elif kind == EXTRA:
            self.extras.append(match["path"])
        else:
            self._add_problem(kind, match)
        return kind

    def _add_problem(self, kind, match):
        if (path := match["path"]) is None:
            path = (_("The disc’s list of files") if match["first"] is None
                    else _("{count} sectors from {first}").format(
                        count=match["count"], first=match["first"]))
        row = self._row("✗", path, _(NOTES[kind]), "error")
        row.kind, row.is_file = kind, match["path"] is not None
        self.problems.append(row)
        self.graph.set_content_height(LOW_GRAPH)  # so the list is in view
        if self._counting:
            self.count()

    def _row(self, sign, path, note, style):
        row = Gtk.Box(spacing=8)
        row.name = Gtk.Label(label=path, xalign=0, hexpand=True,
                             ellipsize=Pango.EllipsizeMode.MIDDLE)
        row.note = Gtk.Label(label=note)
        for label in (Gtk.Label(label=sign), row.name, row.note):
            label.add_css_class(style)
            row.append(label)
        self._rows.append(row)
        self.listing.set_visible(True)
        return row

    def list_extras(self):
        """The files only on the disc, after the problems."""
        for path in self.extras:
            self._row("·", path, _("only on the disc"), "dim-label")

    def _text(self):
        lines, row = [], self._rows.get_first_child()
        while row:
            lines.append(f"{row.name.get_label()}: {row.note.get_label()}\n")
            row = row.get_next_sibling()
        return "".join(lines)

    def save(self, window, disc_name):
        """Ask where, and write the list there."""
        dialog = dialogs.file_dialog(_("Save list…"), _("Text files"), [".txt"])
        dialog.set_initial_name(f"{disc_name or 'disc'}-differences.txt")
        dialogs.choose(dialog.save, dialog.save_finish, window,
                       lambda file: self._write(window, file.get_path()))

    def _write(self, window, path):
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(self._text())
        except OSError as error:
            dialogs.error(window, _("Cannot save"), str(error))
