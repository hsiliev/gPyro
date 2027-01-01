"""The page that compares a burned disc with the files of a compilation.

The disc is only read. `pyro check --map` takes the files as `burn` does.
"""

import re

from gi.repository import GLib, Gtk

from gpyro import disc, passview, pyro, rate, spiral
from gpyro.drivepage import DrivePage
from gpyro.i18n import _

COUNTED = re.compile(r"(\d+) of (\d+) files match\.")


class CheckPage(DrivePage):
    def __init__(self, window, program, files, volume, size):
        super().__init__(window, program)
        self.files, self.volume, self.size = files, volume, size
        self._count = None  # (files that match, files)
        self._since = 0
        self.view = self.progress = passview.PassView()
        self.spiral, self.graph = self.view.spiral, self.view.graph
        self.body.append(self.view)
        self.append(self._bottom())
        self._begin_looking()

    def _bottom(self):
        line = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.save_list = Gtk.Button(label=_("Save list…"), visible=False)
        self.cancel = Gtk.Button(label=_("Cancel check"), visible=False)
        self.start = Gtk.Button(label=_("Check disc"))
        self.start.add_css_class("suggested-action")
        self.done = Gtk.Button(label=_("Done"), visible=False)
        self.done.add_css_class("suggested-action")
        for button, action in (
                (self.save_list,
                 lambda: self.view.save(self.window, self.volume)),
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
        return ""

    def _show_progress(self, shown):
        """The disc in place of the drive, or the drive again."""
        self.view.set_visible(shown)
        self.options.set_visible(not shown)
        self.start.set_visible(not shown)
        self.cancel.set_visible(shown and self.busy)
        for widget in (self.done, self.save_list):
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
        self._count = None
        self._since = GLib.get_monotonic_time()
        # Their size until pyro says how much it will read.
        single = disc.single_speed(self._found) * 1000 or 1
        self.spiral.burnt = self.graph.burnt = spiral.Burnt(
            capacity=max(self.size // rate.SECTOR, 1),
            reading=rate.Meter(single))
        self.view.begin()
        self.view.amount(0, self.size, "checked")
        self.view.count()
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
            self.view.speed(burnt.reading.latest)
        self.spiral.queue_draw()
        self.graph.queue_draw()
        self.view.amount(done * rate.SECTOR, total * rate.SECTOR, "checked")
        self.view.left(disc.left((now - self._since) / 1e6, done, total))

    def _on_message(self, text):
        if match := COUNTED.fullmatch(text):
            self._count = int(match[1]), int(match[2])
        else:
            self.view.said(text)

    def _on_done(self, _status, error):
        self.job = None
        self.window.set_busy(False)
        self.cancel.set_visible(False)
        self.done.set_visible(True)
        self.view.finish()
        self.spiral.burnt.head = None
        self.spiral.queue_draw()
        # pyro fails a disc that differs; the count says it did compare.
        if self._count is None:
            self._say_failure(error)
        else:
            self._say_result()
        self.save_list.set_visible(bool(self.view.problems or self.view.extras))

    def _say_failure(self, error):
        if error.startswith("cancelled"):
            self._headline(_("The check was cancelled."), self._what())
        else:
            self._headline(_("The disc could not be checked"), error)

    def _say_result(self):
        matching, files = self._count
        differs = bool(self.view.problems)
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
        burnt = self.spiral.burnt
        burnt.verified = burnt.capacity
        self.view.amount(burnt.capacity * rate.SECTOR,
                         burnt.capacity * rate.SECTOR, "checked")
        self.view.speed(None)
        self.view.left("0 min")
        self.view.list_extras()
        self.graph.queue_draw()

    def _average(self):
        """The speed over the whole check, to go after what else is said."""
        read = self.spiral.burnt.reading.average
        if read is None:
            return ""
        return " " + _("Read at {speed} on average.").format(speed=f"{read:.1f}×")
