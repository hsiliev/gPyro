"""The page that compares a burned disc with the files of a compilation.

The disc is only read. `pyro check --map` takes the files as `burn` does.
"""

import re

from gi.repository import GLib, Gtk, Pango

from gpyro import dialogs, disc, graph, pyro, rate, spiral
from gpyro.drivepage import DrivePage
from gpyro.i18n import _

NEEDED = (0, 0, 4)  # the first pyro with `check --each --map`
COUNTED = re.compile(r"(\d+) of (\d+) files match\.")
# Pixels, as usual and once there are problems to show below them.
DISC, LOW_DISC, LOW_GRAPH = 150, 120, 96
# What pyro calls each kind of difference, and the heading it is listed under.
KINDS = (("unreadable", "Cannot be read"), ("differs", "Different on the disc"),
         ("missing", "Missing from the disc"),
         ("only on the disc", "Only on the disc"))
# What is said beside a problem while checking. A file only on the disc is
# none: a disc of several sessions keeps older files.
NOTES = {"unreadable": "cannot be read", "differs": "different",
         "missing": "missing"}
LISTED = re.compile(
    f"(file|{'|'.join(kind for kind, _heading in KINDS)}): (.*)")


class CheckPage(DrivePage):
    def __init__(self, window, program, files, volume, size):
        super().__init__(window, program)
        self.files, self.volume, self.size = files, volume, size
        self._differences = []  # (kind, path)
        self._count = None  # (files that match, files)
        self._since = 0
        self.progress = self._progress()
        self.body.append(self.progress)
        self.graph = graph.Graph()
        self.graph.set_visible(False)
        self.body.append(self.graph)
        self.watch = self._watch()
        self.body.append(self.watch)
        self.results = self._results()
        self.body.append(self.results)
        self.append(self._bottom())
        self._begin_looking()

    def _progress(self):
        """The disc, filling as it is read, the figures and the file."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                      visible=False)
        self.spiral = spiral.Spiral(least=DISC)
        box.append(self.spiral)
        figures = Gtk.Box(spacing=28, halign=Gtk.Align.CENTER)
        self.percent = Gtk.Label()
        self.percent.add_css_class("title-4")
        self.speed = Gtk.Label()
        self.left = Gtk.Label()
        self.left.add_css_class("dim-label")
        for figure in (self.percent, self.speed, self.left):
            figures.append(figure)
        box.append(figures)
        box.append(self._file_line())
        return box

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

    def _watch(self):
        """The problems found so far; not there until there is one."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4,
                      visible=False)
        self.problems_head = Gtk.Label(xalign=0)
        for name in ("heading", "error"):
            self.problems_head.add_css_class(name)
        box.append(self.problems_head)
        self.problems = []  # the rows of the list
        self._rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                             margin_top=4, margin_bottom=4,
                             margin_start=10, margin_end=10)
        box.append(Gtk.ScrolledWindow(
            child=self._rows, min_content_height=52, has_frame=True))
        return box

    def _add_problem(self, path, note):
        row = Gtk.Box(spacing=8)
        row.name = Gtk.Label(label=path, xalign=0, hexpand=True,
                             ellipsize=Pango.EllipsizeMode.MIDDLE)
        row.note = Gtk.Label(label=note)
        for label in (Gtk.Label(label="✗"), row.name, row.note):
            label.add_css_class("error")
            row.append(label)
        self.problems.append(row)
        self._rows.append(row)
        self.problems_head.set_label(
            _("Problems ({count})").format(count=len(self.problems)))
        self.watch.set_visible(True)
        self._make_room(LOW_DISC, LOW_GRAPH)  # so the list is in view

    def _begin_watch(self):
        self.current.set_label("")
        self.file_line.set_visible(True)
        for row in self.problems:
            self._rows.remove(row)
        self.problems.clear()
        self.watch.set_visible(False)
        self._make_room(DISC, graph.HEIGHT)

    def _make_room(self, disc_height, graph_height):
        self.spiral.set_content_height(disc_height)
        self.graph.set_content_height(graph_height)

    def _results(self):
        self.found = Gtk.TextView(editable=False, cursor_visible=False,
                                  left_margin=10, top_margin=8)
        self._heading = self.found.get_buffer().create_tag(weight=700)
        return Gtk.ScrolledWindow(child=self.found, min_content_height=200,
                                  vexpand=True, has_frame=True, visible=False)

    def _bottom(self):
        line = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.save_list = Gtk.Button(label=_("Save list…"), visible=False)
        self.cancel = Gtk.Button(label=_("Cancel check"), visible=False)
        self.start = Gtk.Button(label=_("Check disc"))
        self.start.add_css_class("suggested-action")
        self.done = Gtk.Button(label=_("Done"), visible=False)
        self.done.add_css_class("suggested-action")
        for button, action in (
                (self.save_list, self._save),
                (self.cancel, self.stop),
                (self.start, self._check),
                (self.done, lambda: self.window.finished(image=False))):
            button.connect("clicked", lambda _button, act=action: act())
            line.append(button)
        return line

    def fresh(self):
        return CheckPage(self.window, self.program, self.files, self.volume,
                         self.size)

    def _what(self):
        return _("{volume}. The disc is only read.").format(volume=self.volume)

    def _reset(self):
        self.start.set_sensitive(False)
        self._say_verdict("")
        self._headline(_("Cannot check yet"), self._what())

    def _start_over(self):
        self._show_progress(False)
        self._read_disc()

    def _judge(self, _device, text):
        found = self._found = disc.parse(text)
        free = GLib.format_size(found.free_mib << 20) if found else ""
        self.disc.set_label(disc.describe(found, free) if found else text)
        reason = self._problem(found)
        self._say_verdict(reason)
        if not reason:
            self.start.set_sensitive(True)
            self._headline(_("Ready to check"), self._what())

    def _problem(self, found):
        if not found:
            return _("Insert the disc to check, then refresh.")
        if found.state == "blank":
            return _("The disc is blank.")
        try:
            pyro.require(self.program, NEEDED)
        except pyro.PyroError as error:
            return str(error)
        return ""

    def _show_progress(self, shown):
        """The disc in place of the drive, or the drive again."""
        self.progress.set_visible(shown)
        self.graph.set_visible(shown)
        self.watch.set_visible(shown and self.busy and bool(self.problems))
        self.options.set_visible(not shown)
        self.start.set_visible(not shown)
        self.cancel.set_visible(shown and self.busy)
        for widget in (self.done, self.results, self.save_list):
            widget.set_visible(False)
        self.status.remove_css_class("error")

    def _check(self):
        args = pyro.check_args(self._device(), self.files)
        try:
            self.job = pyro.Job(self.program, args, self._on_event,
                                self._on_done, merged=True)
        except pyro.PyroError as error:
            self.status.set_label(_("Cannot run pyro: {error}").format(error=error))
            return
        self._differences, self._count = [], None
        self._since = GLib.get_monotonic_time()
        # Their size until pyro says how much it will read.
        single = disc.single_speed(self._found) * 1000 or 1
        self.spiral.burnt = self.graph.burnt = spiral.Burnt(
            capacity=max(self.size // rate.SECTOR, 1),
            reading=rate.Meter(single))
        self.speed.set_label("–")
        self.percent.set_label("0%")
        self.left.set_label("")
        self._begin_watch()
        self._show_progress(True)
        self.window.set_busy(True)
        self._headline(
            _("Checking the disc"),
            _("Comparing it with {volume} on this computer.").format(
                volume=self.volume))

    def stop(self):
        if self.job:
            self.status.set_label(_("Stopping…"))
            self.job.cancel()

    def _on_event(self, event):
        kind, *values = event
        if kind == "reading":
            self._on_reading(*values)
        elif kind == "message":
            self._on_message(values[0])

    def _on_reading(self, percent, done, total):
        burnt = self.spiral.burnt
        burnt.capacity, burnt.verified, burnt.head = total, done, done
        now = GLib.get_monotonic_time()
        burnt.reading.see(burnt.verified, now / 1e6)
        if burnt.reading.latest is not None:
            self.speed.set_label(f"{burnt.reading.latest:.1f}×")
        self.spiral.queue_draw()
        self.graph.queue_draw()
        self.percent.set_label(f"{percent}%")
        seconds = (now - self._since) / 1e6
        left = disc.left(seconds, burnt.verified, burnt.capacity)
        self.left.set_label("" if left == "–" else
                            _("checked, {time} left").format(time=left))

    def _on_message(self, text):
        if match := COUNTED.fullmatch(text):
            self._count = int(match[1]), int(match[2])
        elif match := LISTED.fullmatch(text):
            kind, path = match.groups()
            if kind == "file":
                self.current.set_label(path)
                return
            self._differences.append((kind, path))
            if kind in NOTES:
                self._add_problem(path, _(NOTES[kind]))

    def _on_done(self, _status, error):
        self.job = None
        self.window.set_busy(False)
        self.cancel.set_visible(False)
        self.done.set_visible(True)
        self.watch.set_visible(False)
        self.file_line.set_visible(False)
        self.spiral.burnt.head = None
        self.spiral.queue_draw()
        # pyro fails a disc that differs; the count says it did compare.
        if self._count is None:
            self._say_failure(error)
        else:
            self._say_result()

    def _say_failure(self, error):
        if error.startswith("cancelled"):
            self._headline(_("The check was cancelled."), self._what())
        else:
            self._headline(_("The disc could not be checked"), error)

    def _say_result(self):
        matching, files = self._count
        differs = any(kind in NOTES for kind, _path in self._differences)
        headline = (_("The disc differs from {volume}") if differs
                    else _("The disc matches {volume}"))
        detail = (_("All {files} files are there and read the same.")
                  if matching == files
                  else _("{matching} of {files} files match."))
        self._headline(headline.format(volume=self.volume),
                       detail.format(matching=matching, files=files)
                       + self._average())
        if differs:
            self.status.add_css_class("error")
        self._list()
        self.spiral.burnt.verified = self.spiral.burnt.capacity
        for figure in (self.speed, self.left):
            figure.set_label("")
        self.graph.queue_draw()
        self.progress.set_visible(not self._differences)
        for widget in (self.results, self.save_list):
            widget.set_visible(bool(self._differences))

    def _average(self):
        """The speed over the whole check, to go after what else is said."""
        read = self.spiral.burnt.reading.average
        if read is None:
            return ""
        return " " + _("Read at {speed} on average.").format(speed=f"{read:.1f}×")

    def _list(self):
        """What differs, by kind."""
        text = self.found.get_buffer()
        text.set_text("")
        for kind, heading in KINDS:
            paths = [path for each, path in self._differences if each == kind]
            if paths:
                text.insert_with_tags(text.get_end_iter(),
                                      f"{_(heading)} ({len(paths)})\n",
                                      self._heading)
                text.insert(text.get_end_iter(),
                            "".join(f"    {path}\n" for path in paths))

    def _save(self):
        dialog = dialogs.file_dialog(_("Save list…"), _("Text files"), [".txt"])
        dialog.set_initial_name(f"{self.volume or 'disc'}-differences.txt")
        dialogs.choose(dialog.save, dialog.save_finish, self.window,
                       lambda file: self._write(file.get_path()))

    def _write(self, path):
        text = self.found.get_buffer()
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(text.get_text(*text.get_bounds(), False))
        except OSError as error:
            dialogs.error(self.window, _("Cannot save"), str(error))
