"""The page that chooses a drive, burns and shows how it goes."""

import os

from gi.repository import GLib, Gtk

from gpyro import bars, dialogs, disc, mounts, pyro, speeds

# Where the kernel says what the drives can do.
DRIVE_TABLE = "/proc/sys/dev/cdrom/info"
CHOOSE = "Choose a drive…"

# The disc formats offered: a name and the UDF version pyro adds for it.
FORMATS = (("Standard (ISO 9660)", None), ("DVD (UDF 1.02)", "1.02"),
           ("Blu-ray (UDF 2.50)", "2.50"), ("Newest (UDF 2.60)", "2.60"))


class BurnPage(Gtk.Box):
    """Burns either an image file or the files of a compilation."""

    def __init__(self, window, program, **source):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                         margin_top=24, margin_bottom=24,
                         margin_start=24, margin_end=24)
        self.window, self.program = window, program
        self.source = dict(source)
        self.size = self.source.pop("size", None)
        if self.size is None:
            self.size = _file_size(source["image"])
        self.job = None
        self._drives = []
        self._found = None  # the disc in the chosen drive
        self._outcome = None  # (headline, detail) of the burn that has ended
        self._simulated = False
        self._looks = 0  # Only the answer to the latest look counts.
        self._picked = False  # A format chosen by hand is left alone.
        self._written = False  # True once only the verification is left.
        self._suggesting = False

        what = (f"Image: {source['image']}" if "image" in source
                else source["volume"])
        self._what = f"{what}, {GLib.format_size(self.size)}"
        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.add_css_class("title-2")
        self.append(self.status)
        self.detail = Gtk.Label(xalign=0, wrap=True)
        self.detail.add_css_class("dim-label")
        self.append(self.detail)

        # One column of names, across the two grids.
        self._names = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
        self.options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                               margin_top=6)
        self.options.append(self._drive_choice())
        self.settings = self._settings()
        self.options.append(self.settings)
        self.append(self.options)

        self.bars = bars.Bars()
        self.append(self.bars)
        self.append(self._bottom())
        self._read_drives()

    def _bottom(self):
        """What pyro said, folded away, beside the button that matters now."""
        line = Gtk.Box(spacing=8, vexpand=True, valign=Gtk.Align.END)
        self.log = Gtk.TextView(editable=False, cursor_visible=False,
                                wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.details = Gtk.Expander(label="Details", hexpand=True,
                                    valign=Gtk.Align.END)
        self.details.set_child(Gtk.ScrolledWindow(
            child=self.log, min_content_height=110, has_frame=True))
        line.append(self.details)
        self.cancel = Gtk.Button(label="Cancel burn", visible=False,
                                 valign=Gtk.Align.END)
        self.cancel.add_css_class("destructive-action")
        self.cancel.connect("clicked", lambda *_: self.stop())
        line.append(self.cancel)
        self.start = Gtk.Button(label="Burn", valign=Gtk.Align.END)
        self.start.add_css_class("suggested-action")
        self.start.connect("clicked", lambda *_: self._on_start())
        line.append(self.start)
        return line

    def _name(self, text):
        label = Gtk.Label(label=text, xalign=0, valign=Gtk.Align.CENTER)
        label.add_css_class("dim-label")
        self._names.add_widget(label)
        return label

    def _drive_choice(self):
        grid = Gtk.Grid(row_spacing=10, column_spacing=14)
        line = Gtk.Box(spacing=8)
        self.drive = Gtk.DropDown(hexpand=True)
        self.drive.connect("notify::selected", lambda *_: self._start_over())
        line.append(self.drive)
        self.refresh = Gtk.Button(icon_name="view-refresh-symbolic",
                                  tooltip_text="Refresh")
        self.refresh.connect("clicked", lambda *_: self._read_drives())
        line.append(self.refresh)
        grid.attach(self._name("Drive"), 0, 0, 1, 1)
        grid.attach(line, 1, 0, 1, 1)
        self.disc = Gtk.Label(xalign=0, wrap=True, selectable=True)
        grid.attach(self._name("In the drive"), 0, 1, 1, 1)
        grid.attach(self.disc, 1, 1, 1, 1)
        self.verdict = Gtk.Label(xalign=0, wrap=True, visible=False)
        self.verdict.add_css_class("heading")
        grid.attach(self.verdict, 1, 2, 1, 1)
        return grid

    def _settings(self):
        """What is proposed once the disc can take the job."""
        grid = Gtk.Grid(row_spacing=10, column_spacing=14, visible=False)
        self.format = self.advice = None
        if "files" in self.source:
            self._add_format_choice(grid)
        self.speeds = speeds.Speeds()
        grid.attach(self._name("Speed"), 0, 2, 1, 1)
        grid.attach(self.speeds, 1, 2, 1, 1)
        self.simulate = Gtk.CheckButton(label="Test write with the laser off")
        self.keep_open = Gtk.CheckButton(label="Leave the disc open for more files")
        for row, check in enumerate((self.simulate, self.keep_open), 3):
            grid.attach(check, 1, row, 1, 1)
        return grid

    def _add_format_choice(self, grid):
        self.format = Gtk.DropDown.new_from_strings([name for name, _ in FORMATS])
        self.format.set_halign(Gtk.Align.START)
        self.format.set_tooltip_text(
            "Chosen to suit the disc. The UDF formats add a UDF file system "
            "beside ISO 9660, over the same files.")
        self.format.connect("notify::selected", self._on_format)
        self.advice = Gtk.Label(xalign=0, wrap=True)
        self.advice.add_css_class("dim-label")
        grid.attach(self._name("Disc format"), 0, 0, 1, 1)
        grid.attach(self.format, 1, 0, 1, 1)
        grid.attach(self.advice, 1, 1, 1, 1)

    def _udf(self):
        return FORMATS[self.format.get_selected()][1]

    def _on_format(self, *_):
        if not self._suggesting:
            self._picked = True
        self._advise()

    def _propose(self, found):
        """Fit the settings to the disc."""
        self.speeds.offer(found, self.size)
        # What the disc does not allow is not shown, and cannot stay ticked.
        for check, allowed in ((self.simulate, disc.can_simulate(found)),
                               (self.keep_open, disc.can_keep_open(found))):
            check.set_visible(allowed)
            if not allowed:
                check.set_active(False)
        if self.format and not self._picked:
            self._suggesting = True
            self.format.set_selected(
                [udf for _, udf in FORMATS].index(disc.best_udf(found)))
            self._suggesting = False
        self._advise()

    def _advise(self):
        found = self._found
        if not (self.format and found):
            return
        text = ""
        if found.kind.startswith("CD") and self._udf():
            text = f"A {found.kind} needs no UDF: Standard is advised."
        elif self._udf() == disc.best_udf(found):
            text = f"Suits the {found.kind} in the drive."
        self.advice.set_label(text)
        self.advice.set_visible(bool(text))

    @property
    def busy(self):
        return self.job is not None

    def stop(self):
        if self.job:
            self.status.set_label("Stopping…")
            self.detail.set_label("The drive is being left in a safe state.")
            self.job.cancel()

    def _device(self):
        # With several drives the first line only asks to choose.
        index = self.drive.get_selected() - (len(self._drives) > 1)
        return self._drives[index][0] if 0 <= index < len(self._drives) else None

    def _read_drives(self):
        chosen = self._device()
        try:
            self._drives = pyro.list_drives(self.program)
            problem = "" if self._drives else "No optical drive found."
        except pyro.PyroError as error:
            self._drives, problem = [], f"Cannot run pyro: {error}"
        names = [f"{name}  ({device})" for device, name in self._drives]
        first = len(names) > 1
        self.drive.set_model(Gtk.StringList.new([CHOOSE, *names] if first else names))
        devices = [device for device, _ in self._drives]
        if chosen in devices:
            self.drive.set_selected(devices.index(chosen) + first)
        self._start_over()
        if problem:
            self.status.set_label(problem)

    def _start_over(self):
        """Forget how the last burn ended and look at the drive."""
        self._outcome = None
        self.bars.set_visible(False)
        self.start.set_label("Burn")
        self.details.set_expanded(False)
        self._read_disc()

    def _read_disc(self):
        """Look at the chosen drive; settings wait until its disc is known."""
        device = self._device()
        self._looks += 1
        look = self._looks
        self._found = None
        self.settings.set_visible(False)
        self.start.set_sensitive(False)
        self._say_verdict("")
        self._headline("Cannot burn yet", self._what + ".")
        if not device or self.busy:
            self.disc.set_label("")
            return
        self.disc.set_label("Reading the disc…")

        def done(text):
            if look == self._looks and not self.busy:
                self._judge(device, text)

        pyro.disc_info(self.program, device, done)

    def _headline(self, headline, detail):
        """How things stand; a burn that has ended keeps the last word."""
        headline, detail = self._outcome or (headline, detail)
        self.status.set_label(headline)
        self.detail.set_label(detail)

    def _say_verdict(self, reason):
        self.verdict.set_label(reason)
        self.verdict.set_visible(bool(reason))

    def _judge(self, device, text):
        found = self._found = disc.parse(text)
        free = GLib.format_size(found.free_mib << 20) if found else ""
        self.disc.set_label(disc.describe(found, free) if found else text)
        reason = disc.problem(found, size=self.size, image="image" in self.source,
                              cannot=disc.cannot_write(_read(DRIVE_TABLE), device))
        if reason:
            self._say_verdict(reason)
            return
        self._headline("Ready to burn",
                       f"{self._what}. It is verified after writing.")
        self._propose(found)
        self.settings.set_visible(True)
        self.start.set_sensitive(True)

    def _on_start(self):
        """Burn, once the disc is not mounted."""
        device = self._device()
        where = mounts.point(device)
        if not where:
            self._burn()
            return

        def unmounted(error):
            self.start.set_sensitive(True)
            if error:
                dialogs.error(self.window, "Cannot unmount the disc", error)
            elif self._device() == device:
                self._on_start()  # It may be mounted a second time.

        def answered(yes):
            if yes:
                self.start.set_sensitive(False)
                mounts.unmount(where, unmounted)

        dialogs.confirm(
            self.window, "Unmount the disc?",
            f"It is open at {where} and has to be unmounted before it can be "
            "written.", "Unmount", answered)

    def _burn(self):
        source = dict(self.source)
        if self.format:
            source["udf"] = self._udf()
        args = pyro.burn_args(
            self._device(), simulate=self.simulate.get_active(),
            keep_open=self.keep_open.get_active(),
            speed=self.speeds.speed, **source)
        self.log.get_buffer().set_text("")
        try:
            self.job = pyro.Job(self.program, args, self._on_event, self._on_done)
        except pyro.PyroError as error:
            self.status.set_label(f"Cannot run pyro: {error}")
            return
        self._written, self._outcome = False, None
        self._simulated = self.simulate.get_active()
        self.cancel.set_label("Cancel burn")
        self.details.set_expanded(False)
        self._set_running(True)
        self.bars.start(verify=not self._simulated)
        self._headline("Preparing…", self._running())

    def _running(self):
        return f"{self._what}. Do not open the tray."

    def _on_event(self, event):
        kind, *values = event
        show = {"progress": self._on_writing, "verifying": self._on_verifying,
                "message": self._on_message, "question": self._ask}[kind]
        show(*values)

    def _on_writing(self, percent, buffer):
        self._headline(f"Writing at {self.speeds.label}", self._running())
        self.bars.writing(percent, buffer)

    def _on_verifying(self, percent):
        self.bars.verifying(percent)

    def _on_message(self, text):
        self._append(text)
        self.detail.set_label(text)
        if text.startswith("closing"):
            self.bars.written()
        # What follows writing: a tray to push in, then the reading back.
        if text.startswith(("Verifying", "Push the tray")):
            self._written = True
            self.cancel.set_label("Cancel verification")
        if text.startswith("Verifying"):
            self.bars.reading_back()
            self._headline("Verifying",
                           "Comparing it with what was sent.")

    def _ask(self, warning):
        job = self.job
        self._headline("Waiting for your answer…", self._what + ".")

        def answered(yes):
            if self.job is job and job.asking:
                job.answer(yes)

        dialogs.confirm(self.window, "Write to the disc?", warning, "Burn",
                        answered, icon="dialog-warning")

    def _on_done(self, status, error):
        self.job = None
        self._set_running(False)
        if status in (0, 3):
            self.bars.done(status == 0 and not self._simulated)
        self._outcome = self._result(status, error)
        if status == 0:
            self.start.set_label("Burn another copy")
        else:
            self.details.set_expanded(True)
        if error:
            self._append(error)
        self._headline("", "")
        self._read_disc()

    def _result(self, status, error):
        """The headline and the detail of a burn that has ended."""
        if status == 0:
            if self._simulated:
                return "Test write finished", "Nothing was written to the disc."
            return "Burned and verified", "The disc holds exactly what was sent."
        if status == 3:
            return ("Written, but it could not be verified.",
                    "The details say why.")
        return self._failure(error), "The details say what happened."

    def _failure(self, error):
        if error.startswith("VERIFY FAILED"):
            return "Verification failed: the disc does not hold what was sent."
        if self._written and error.startswith("cancelled"):
            return "Written, but the verification was cancelled."
        return f"Failed: {error}"

    def _set_running(self, running):
        self.options.set_sensitive(not running)
        self.start.set_visible(not running)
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
