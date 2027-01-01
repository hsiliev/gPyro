"""The page that chooses a drive, burns and shows how it goes.

It has the settings, and in their place, from the start of a burn, the disc.
"""

import os
import re

from gi.repository import GLib, Gtk

from gpyro import (buffer, dialogs, disc, graph, mounts, pyro, rate,
                   speeds, spiral)
from gpyro.drivepage import DrivePage
from gpyro.i18n import _

# Where the kernel says what the drives can do.
DRIVE_TABLE = "/proc/sys/dev/cdrom/info"
SECTOR = 2048
SECTORS_PER_MIB = (1 << 20) // SECTOR
STARTS_AT = re.compile(r"Writing from sector (\d+)\.")

# The disc formats offered: a name and the UDF version pyro adds for it.
FORMATS = (("Standard (ISO 9660)", None), ("DVD (UDF 1.02)", "1.02"),
           ("Blu-ray (UDF 2.50)", "2.50"), ("Newest (UDF 2.60)", "2.60"))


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


class BurnPage(DrivePage):
    """Burns either an image file or the files of a compilation."""

    def __init__(self, window, program, **source):
        super().__init__(window, program)
        self.source = dict(source)
        self.size = self.source.pop("size", None)
        if self.size is None:
            self.size = _file_size(source["image"])
        self._simulated = False
        self._checks = 0  # Only the latest measuring of the image counts.
        self._picked = False  # A format chosen by hand is left alone.
        self._written = False  # True once only the verification is left.
        self._total = 0  # sectors this burn writes, as pyro counts them
        self._declined = False  # "No" to pyro's question
        self._then = None  # the burn that follows while the disc is erased
        self._agreed = False  # to erasing, and so to the burn after it
        self._wipes = False  # this burn erases the disc first
        self._needed = self.size  # bytes of the image, as last measured
        self._buffer = buffer.Watch()
        self._since = 0  # when the writing or the reading back began
        self._suggesting = False

        what = (_("Image: {path}").format(path=source['image']) if "image" in source
                else source["volume"])
        self._what = f"{what}, {GLib.format_size(self.size)}"
        self.settings = self._settings()
        self.options.append(self.settings)
        self.progress = self._progress()
        self.body.append(self.progress)
        self.append(self._bottom())
        self._begin_looking()

    def _progress(self):
        """What is shown of a burn: the disc and three figures."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                      visible=False)
        self.spiral = spiral.Spiral(least=150)
        box.append(self.spiral)
        self.graph = graph.Graph()
        box.append(self.graph)
        row = Gtk.Box(spacing=34, halign=Gtk.Align.CENTER)
        # The squares beside the names are the key to the disc.
        self.old, self.old_size, name, self.old_chip = _figure(row)
        name.set_label(_("already on the disc"))
        _mark(self.old_chip, "old")
        self.facts, self.chips = [], []
        for _number in range(3):
            column, big, small, chip = _figure(row)
            self.facts.append((big, small))
            self.chips.append(chip)
        speed, self.speed_figure, name, _chip = _figure(row)
        name.set_label(_("speed"))
        row.reorder_child_after(speed, self.facts[0][0].get_parent())
        self.warning = column  # the last figure, the buffer while writing
        box.append(row)
        return box

    def _bottom(self):
        """What pyro said, folded away, beside the button that matters now."""
        line = Gtk.Box(spacing=8)
        self.log = Gtk.TextView(editable=False, cursor_visible=False,
                                wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.details = Gtk.Expander(label=_("Details"), hexpand=True,
                                    valign=Gtk.Align.END)
        self.details.set_child(Gtk.ScrolledWindow(
            child=self.log, min_content_height=110, has_frame=True))
        line.append(self.details)
        self.cancel = Gtk.Button(label=_("Cancel burn"), visible=False,
                                 valign=Gtk.Align.END)
        self.cancel.add_css_class("destructive-action")
        self.cancel.connect("clicked", lambda *_: self.stop())
        line.append(self.cancel)
        self.start = Gtk.Button(label=_("Burn"), valign=Gtk.Align.END)
        self.start.add_css_class("suggested-action")
        self.start.connect("clicked", lambda *_: self._on_start())
        line.append(self.start)
        self.done = Gtk.Button(label=_("Done"), visible=False, valign=Gtk.Align.END)
        self.done.add_css_class("suggested-action")
        self.done.connect("clicked", lambda *_: self.window.finished(
            image="image" in self.source))
        line.append(self.done)
        return line

    def _settings(self):
        """What is proposed once the disc can take the job."""
        grid = Gtk.Grid(row_spacing=10, column_spacing=14, visible=False)
        self.format = self.advice = None
        if "files" in self.source:
            self._add_format_choice(grid)
        self.speeds = speeds.Speeds()
        grid.attach(self._name(_("Speed")), 0, 2, 1, 1)
        grid.attach(self.speeds, 1, 2, 1, 1)
        self.simulate = Gtk.CheckButton(label=_("Test write with the laser off"))
        self.keep_open = Gtk.CheckButton(
            label=_("Leave the disc open for more files"))
        for row, check in enumerate((self.simulate, self.keep_open), 3):
            grid.attach(check, 1, row, 1, 1)
        return grid

    def _add_format_choice(self, grid):
        self.format = Gtk.DropDown.new_from_strings(
            [_(name) for name, _udf in FORMATS])
        self.format.set_halign(Gtk.Align.START)
        self.format.set_tooltip_text(
            _("Chosen to suit the disc. The UDF formats add a UDF file system "
              "beside ISO 9660, over the same files."))
        self.format.connect("notify::selected", self._on_format)
        self.advice = Gtk.Label(xalign=0, wrap=True)
        self.advice.add_css_class("dim-label")
        grid.attach(self._name(_("Disc format")), 0, 0, 1, 1)
        grid.attach(self.format, 1, 0, 1, 1)
        grid.attach(self.advice, 1, 1, 1, 1)

    def _udf(self):
        return FORMATS[self.format.get_selected()][1]

    def _on_format(self, *_):
        if not self._suggesting:
            self._picked = True
            self._check_room()
        self._advise()

    def _propose(self, found):
        """Fit the settings to the disc."""
        self.speeds.offer(found, self.size)
        # What the disc does not allow is not shown, and cannot stay ticked.
        erased = self._erases(found)
        self.start.set_label(_("Erase and burn") if erased else _("Burn"))
        # Erasing is no test.
        for check, allowed in ((self.simulate,
                                disc.can_simulate(found) and not erased),
                               (self.keep_open, disc.can_keep_open(found))):
            check.set_visible(allowed)
            if not allowed:
                check.set_active(False)
        if self.format and not self._picked:
            self._suggesting = True
            self.format.set_selected(
                [udf for _name, udf in FORMATS].index(disc.best_udf(found)))
            self._suggesting = False
        self._advise()

    def _erases(self, found):
        return disc.must_blank(found, "image" in self.source)

    def _erase_note(self):
        if self._erases(self._found):
            return _("The {kind} will be erased first.").format(
                kind=self._found.kind)
        if not self._keeps_fit():
            return _("It only fits if the {kind} is erased first.").format(
                kind=self._found.kind)
        return ""

    def _keeps_fit(self):
        """Whether the image fits beside what is on the disc."""
        return (self._needed + (1 << 20) - 1) >> 20 <= self._found.free_mib \
            or self._erases(self._found)

    def _advise(self):
        found = self._found
        if not (self.format and found):
            return
        text = ""
        if found.kind.startswith("CD") and self._udf():
            text = _("A {kind} needs no UDF: Standard is advised.").format(
                kind=found.kind)
        elif self._udf() == disc.best_udf(found):
            text = _("Suits the {kind} in the drive.").format(kind=found.kind)
        self.advice.set_label(text)
        self.advice.set_visible(bool(text))

    def stop(self):
        if self.job:
            self.status.set_label(_("Stopping…"))
            self.detail.set_label(_("The drive is being left in a safe state."))
            self.job.cancel()

    def _show_progress(self, shown):
        """The disc of a burn in place of the settings, or the other way."""
        self.progress.set_visible(shown)
        self.options.set_visible(not shown)
        self.done.set_visible(False)
        self.start.set_visible(not shown)

    def _start_over(self):
        """Forget how the last burn ended and look at the drive."""
        self.details.set_expanded(False)
        self._read_disc()

    def _reset(self):
        """Nothing is offered until the disc is known."""
        self.start.set_label(_("Burn"))
        self.settings.set_visible(False)
        self.start.set_sensitive(False)
        self._say_verdict("")
        self._headline(_("Cannot burn yet"), self._what + ".")

    def fresh(self):
        """The same page anew, as for another language."""
        return BurnPage(self.window, self.program, size=self.size, **self.source)

    def _judge(self, device, text):
        found = self._found = disc.parse(text)
        free = GLib.format_size(found.free_mib << 20) if found else ""
        self.disc.set_label(disc.describe(found, free) if found else text)
        reason = self._problem(device, self.size)
        if reason:
            self._say_verdict(reason)
            return
        self._propose(found)
        self.settings.set_visible(True)
        self._check_room()

    def _problem(self, device, size):
        return disc.problem(
            self._found, size=size, image="image" in self.source,
            cannot=disc.cannot_write(_read(DRIVE_TABLE), device))

    def _check_room(self):
        """Offer to burn if the image, file system and all, fits the disc."""
        self._checks += 1
        check, look, device = self._checks, self._looks, self._device()

        def measured(size):
            if (check, look) != (self._checks, self._looks) or self.busy:
                return
            # An older pyro cannot say: the files alone have to do.
            self._needed = size or self.size
            reason = self._problem(device, self._needed)
            self._say_verdict(reason or self._erase_note())
            self.start.set_sensitive(not reason)
            self._headline(_("Cannot burn yet") if reason else _("Ready to burn"),
                           f"{self._what}." if reason else
                           f"{self._what}. " + _("It is verified after writing."))

        if not self._found:
            return
        self.start.set_sensitive(False)
        if "files" in self.source:
            pyro.image_size(self.program, self.source["files"], self._udf(),
                            measured)
        else:
            measured(self.size)

    def _on_start(self):
        """Burn, once the disc is not mounted."""
        device = self._device()
        where = mounts.point(device)
        if not where:
            self._ask_about_old_files()
            return

        def unmounted(error):
            self.start.set_sensitive(True)
            if error:
                dialogs.error(self.window, _("Cannot unmount the disc"), error)
            elif self._device() == device:
                self._on_start()  # It may be mounted a second time.

        def answered(yes):
            if yes:
                self.start.set_sensitive(False)
                mounts.unmount(where, unmounted)

        dialogs.confirm(
            self.window, _("Unmount the disc?"),
            _("It is open at {where} and has to be unmounted before it can be "
              "written.").format(where=where), _("Unmount"), answered)

    def _ask_about_old_files(self):
        """Burn, having asked what becomes of files already on the disc."""
        found = self._found
        if (self.simulate.get_active()
                or not disc.holds_files(found, "image" in self.source)):
            self._burn()
            return
        choices = self._old_file_choices(found)

        def picked(index):
            if index is not None:
                self._burn(choices[index][0])

        dialogs.pick(
            self.window, _("This disc already has files"),
            _("The {kind} already holds files. What should happen to them?")
            .format(kind=found.kind),
            [choice for _, choice in choices], picked)

    def _old_file_choices(self, found):
        """[(what `_burn` calls it, how the dialog puts it)]"""
        keep = ("keep", dialogs.Choice(
            _("Keep the old files"),
            _("The disc shows old and new together. A new file replaces an old "
              "one with the same name."), _("Burn"),
            possible=self._keeps_fit()))
        if found.kind in disc.BLANKABLE:
            return [keep, ("erase", dialogs.Choice(
                _("Erase the disc first"),
                _("The old files are gone for good. The whole disc is free again."),
                _("Erase and burn"), destructive=True))]
        return [keep, ("hide", dialogs.Choice(
            _("Show only the new files"),
            _("The old files stay on the disc, hidden, and still use space."),
            _("Burn"), possible=self._keeps_fit()))]

    def _burn(self, old=""):
        """`old` is what was chosen for files on the disc: keep, erase, hide."""
        source = dict(self.source)
        if self.format:
            source["udf"] = self._udf()
        args = pyro.burn_args(
            self._device(), simulate=self.simulate.get_active(),
            keep_open=self.keep_open.get_active(), append=old == "keep",
            speed=self.speeds.speed, **source)
        self.log.get_buffer().set_text("")
        self._then, self._agreed = None, bool(old)
        self._wipes = old == "erase" or self._erases(self._found)
        if self._wipes:
            self._erase(args)
        else:
            self._run(args, self._on_done, _("Preparing…"), self._running())

    def _erase(self, burn_args):
        """Run `pyro blank`; the burn follows."""
        # A quickly blanked DVD-RW takes one write only.
        full = (self._found.kind.startswith("DVD")
                and self.keep_open.get_active())
        self._then = burn_args
        self._run(pyro.blank_args(self._device(), full), self._on_erased,
                  _("Erasing the disc…"),
                  _("This can take many minutes. The tray is locked."))
        self.cancel.set_visible(False)  # an erase cannot be stopped

    def _run(self, args, done, headline, detail):
        """Start pyro and show the disc."""
        try:
            self.job = pyro.Job(self.program, args, self._on_event, done)
        except pyro.PyroError as error:
            self.status.set_label(_("Cannot run pyro: {error}").format(error=error))
            self._set_running(False)  # it may have been erasing
            return
        self._written = False
        self._simulated = self.simulate.get_active()
        self.cancel.set_label(_("Cancel burn"))
        self.details.set_expanded(False)
        self._begin()
        self._set_running(True)
        self._headline(headline, detail)

    def _on_erased(self, status, error):
        if status or self._declined:
            self._on_done(status, error)
            return
        args, self._then = self._then, None
        self._run(args, self._on_done, _("Preparing…"), self._running())

    def _running(self):
        return f"{self._what}. " + _("The tray is locked.")

    def _begin(self):
        """A blank drawing and no figures, for a burn about to start."""
        self._total, self._since = 0, GLib.get_monotonic_time()
        self._declined = False
        free = (disc.BLANKABLE[self._found.kind] if self._wipes
                else self._found.free_mib) * SECTORS_PER_MIB
        self._buffer = buffer.Watch()
        self._warn(False)
        single = disc.single_speed(self._found) * 1000
        self.spiral.burnt = self.graph.burnt = spiral.Burnt(
            capacity=free, chosen=round(self.speeds.speed * 1000 / single, 1),
            writing=rate.Meter(single), reading=rate.Meter(single))
        self.old.set_visible(False)
        self._say_speed(None)
        self._figures(0, "written", "–", ("100%", _("buffer")))
        self._show_progress(True)

    def _figures(self, share, what, time, third):
        """share of the files is written or verified."""
        done = (_("of {size} written") if what == "written"
                else _("of {size} verified")).format(
            size=GLib.format_size(self.size))
        figures = ((GLib.format_size(int(self.size * share)), done),
                   (time, _("left")), third)
        for (big, small), (value, name) in zip(self.facts, figures):
            big.set_label(value)
            small.set_label(name)
        _mark(self.chips[0], "written" if what == "written" else "verified")
        self._mark_bad(third == self._bad_places())
        self._redraw()

    def _redraw(self):
        self.spiral.queue_draw()
        self.graph.queue_draw()

    def _measure(self, meter, done):
        """Take a reading of how fast the pass that runs goes."""
        meter.see(self.spiral.burnt.start + done,
                  GLib.get_monotonic_time() / 1e6)
        self._say_speed(meter.latest)

    def _say_speed(self, speed):
        self.speed_figure.set_label("–" if speed is None else f"{speed:.1f}×")

    def _mark_bad(self, counting):
        """The last figure has a square while it counts bad places found."""
        _mark(self.chips[2], "bad" if counting and self.spiral.burnt.bad else "")

    def _bad_places(self):
        count = len(self.spiral.burnt.bad)
        return str(count), _("bad place") if count == 1 else _("bad places")

    def _reached(self, done, total):
        """(share done, time left) of the step that runs now."""
        seconds = (GLib.get_monotonic_time() - self._since) / 1e6
        return done / total, disc.left(seconds, done, total)

    def _on_event(self, event):
        kind, *values = event
        show = {"progress": self._on_writing, "verifying": self._on_verifying,
                "bad": self._on_bad, "message": self._on_message,
                "question": self._ask}[kind]
        show(*values)

    def _sectors(self, percent, done, total):
        """(done, total) sectors; guessed from the files if pyro says none."""
        if total is None:
            total = max(self.size // SECTOR, 1)
            done = total * percent // 100
        return done, total

    def _warn(self, low):
        """Point out a low buffer, on the disc and at its figure."""
        self.spiral.set_low(low)
        (self.warning.add_css_class if low
         else self.warning.remove_css_class)("low-buffer")
        (self.detail.remove_css_class if low
         else self.detail.add_css_class)("dim-label")

    def _on_writing(self, percent, level, done, total):
        done, total = self._sectors(percent, done, total)
        low = self._buffer.see(level, done / total,
                               GLib.get_monotonic_time() / 1e6)
        self._headline(
            _("Writing at {speed}").format(speed=self.speeds.label),
            self._running() if low is None else
            _("The buffer is low: data is reaching the drive too slowly."))
        burnt = self.spiral.burnt
        self._total = total
        burnt.capacity = max(burnt.capacity, burnt.start + total)
        burnt.written, burnt.head = done, burnt.start + done
        self._measure(burnt.writing, done)
        share, time = self._reached(done, total)
        self._figures(share, "written", time,
                      (f"{level}%", _("buffer")) if low is None
                      else (f"{low}%", _("buffer low")))
        self._warn(low is not None)

    def _on_verifying(self, percent, done, total):
        done, total = self._sectors(percent, done, total)
        burnt = self.spiral.burnt
        burnt.verified, burnt.head = done, burnt.start + done
        self._measure(burnt.reading, done)
        share, time = self._reached(done, total)
        self._figures(share, "verified", time, self._bad_places())

    def _on_bad(self, first, count):
        self.spiral.burnt.bad.append((first, count))
        self._append(_("Bad sectors: {count} from sector {first}.").format(
            count=count, first=first))
        self._redraw()

    def _on_message(self, text):
        self._append(text)
        if self._then:
            return  # what pyro says while erasing adds nothing
        self.detail.set_label(text)
        if match := STARTS_AT.fullmatch(text):
            self._starts_at(int(match[1]))
        if text.startswith("closing"):
            self._warn(False)
            self.spiral.burnt.written = self._total
            self._say_speed(None)
            self._redraw()
        # What follows writing: a tray to push in, then the reading back.
        if text.startswith(("Verifying", "Push the tray")):
            self._written = True
            self.cancel.set_label(_("Cancel verification"))
        if text.startswith("Verifying"):
            self._since = GLib.get_monotonic_time()
            self._figures(0, "verified", "–", self._bad_places())
            self._say_speed(None)
            self._headline(
                _("Verifying"),
                _("Comparing it with what was sent. Do not open the tray."))

    def _starts_at(self, sector):
        """The burn adds to what takes the disc up to `sector`."""
        self.spiral.burnt.start = sector
        self.spiral.burnt.capacity += sector  # before the free part
        self.old_size.set_label(GLib.format_size(sector * SECTOR))
        self.old.set_visible(sector > 0)

    def _ask(self, warning):
        job = self.job
        # The one thing not agreed to yet: keeping files would drop their UDF.
        if self._agreed and "UDF" not in warning:
            job.answer(True)  # said with the yes to erasing
            return
        erasing = self._then is not None
        headline, detail = self.status.get_label(), self.detail.get_label()
        self._headline(_("Waiting for your answer…"), self._what + ".")

        def answered(yes):
            if self.job is job and job.asking:
                self._declined = not yes
                self._agreed = yes and erasing
                self._headline(headline, detail)
                job.answer(yes)

        if erasing:
            dialogs.confirm(
                self.window, _("Erase this disc?"),
                f"{warning}\n" + _("The files are then burned to it."),
                _("Erase and burn"), answered, icon="dialog-warning")
        else:
            dialogs.confirm(self.window, _("Write to the disc?"), warning,
                            _("Burn"), answered, icon="dialog-warning")

    def _on_done(self, status, error):
        self.job = None
        self._set_running(False)
        if self._declined:  # nothing was done, so there is nothing to show
            self.back_to_settings()
            return
        if status != 0:
            self.details.set_expanded(True)
        if error:
            self._append(error)
        self._end(status)
        self._headline(*self._result(status, error))

    def _end(self, status):
        """The drawing and the figures as the burn has left them."""
        self._warn(False)
        burnt = self.spiral.burnt
        burnt.head = None
        self._say_speed(None)
        if status == 0:
            burnt.written = self._total
            if not self._simulated:
                burnt.verified = self._total
            self._figures(1, "written" if self._simulated else "verified",
                          "0 min", self._bad_places())
        else:
            self.facts[1][0].set_label("–")
            for label, text in zip(self.facts[2], self._bad_places()):
                label.set_label(text)
            self._mark_bad(True)
        self._redraw()
        self.done.set_visible(True)

    def _result(self, status, error):
        """The headline and the detail of a burn that has ended."""
        if status == 0:
            if self._simulated:
                return (_("Test write finished"),
                        _("Nothing was written to the disc."))
            said = _("The disc holds exactly what was sent.")
            return _("Burned and verified"), f"{self._averages()}{said}"
        return self._failure(error), _("The details say what happened.")

    def _averages(self):
        """The speeds over the whole burn, to go before what else is said."""
        write = self.spiral.burnt.writing.average
        read = self.spiral.burnt.reading.average
        if write is None or read is None:
            return ""
        return _("Written at {write}, read back at {read}.").format(
            write=f"{write:.1f}×", read=f"{read:.1f}×") + " "

    def _failure(self, error):
        if error.startswith("VERIFY FAILED"):
            return _("Verification failed: the disc does not hold what was sent.")
        if self._written and error.startswith("cancelled"):
            return _("Written, but the verification was cancelled.")
        return _("Failed: {error}").format(error=error)

    def _set_running(self, running):
        self.cancel.set_visible(running)
        self.window.set_busy(running)

    def _append(self, line):
        buffer = self.log.get_buffer()
        buffer.insert(buffer.get_end_iter(), line + "\n")


def _file_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0  # pyro says what is wrong with it.


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read()
    except OSError:
        return ""
