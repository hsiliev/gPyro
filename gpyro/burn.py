"""The page that chooses a drive, burns and shows how it goes."""

import os

from gi.repository import GLib, Gtk

from gpyro import dialogs, disc, pyro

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
        self._pulse = 0
        self._asked_for = None
        self._picked = False  # A format chosen by hand is left alone.
        self._speed = 0
        self._written = False  # True once only the verification is left.
        self._suggesting = False

        what = (f"Image: {source['image']}" if "image" in source
                else f"Data disc: {source['volume']}")
        title = Gtk.Label(label=what, xalign=0, wrap=True)
        title.add_css_class("title-3")
        self.append(title)

        self.options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.options.append(self._drive_choice())
        self.settings = self._settings()
        self.options.append(self.settings)
        self.append(self.options)

        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.add_css_class("title-4")
        self.append(self.status)
        self.progress = Gtk.ProgressBar(show_text=True, visible=False)
        self.append(self.progress)

        self.log = Gtk.TextView(editable=False, cursor_visible=False,
                                wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.append(Gtk.ScrolledWindow(child=self.log, vexpand=True, has_frame=True))

        buttons = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.cancel = Gtk.Button(label="Cancel burn", visible=False)
        self.cancel.add_css_class("destructive-action")
        self.cancel.connect("clicked", lambda *_: self.stop())
        buttons.append(self.cancel)
        self.start = Gtk.Button(label="Burn")
        self.start.add_css_class("suggested-action")
        self.start.connect("clicked", lambda *_: self._burn())
        buttons.append(self.start)
        self.append(buttons)

        self._read_drives()

    def _drive_choice(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        line = Gtk.Box(spacing=8)
        line.append(Gtk.Label(label="Drive"))
        self.drive = Gtk.DropDown(hexpand=True)
        self.drive.connect("notify::selected", lambda *_: self._read_disc())
        line.append(self.drive)
        self.refresh = Gtk.Button(icon_name="view-refresh-symbolic",
                                  tooltip_text="Look at the drives and discs again")
        self.refresh.connect("clicked", lambda *_: self._read_drives())
        line.append(self.refresh)
        box.append(line)
        self.disc = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.append(self.disc)
        self.verdict = Gtk.Label(xalign=0, wrap=True)
        self.verdict.add_css_class("heading")
        box.append(self.verdict)
        return box

    def _settings(self):
        """What is proposed once the disc can take the job."""
        grid = Gtk.Grid(row_spacing=8, column_spacing=12, visible=False)
        self.format = self.advice = None
        if "files" in self.source:
            self._add_format_choice(grid)
        self.simulate = Gtk.CheckButton(label="Test write with the laser off")
        self.keep_open = Gtk.CheckButton(label="Leave the disc open for more files")
        for row, check in enumerate((self.simulate, self.keep_open), 2):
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
        grid.attach(Gtk.Label(label="Disc format", xalign=0), 0, 0, 1, 1)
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
        self._speed = disc.slowest_speed(found)
        self.simulate.set_sensitive(disc.can_simulate(found))
        self.keep_open.set_sensitive(disc.can_keep_open(found))
        for check in (self.simulate, self.keep_open):
            if not check.get_sensitive():
                check.set_active(False)
        if self.format and not self._picked:
            self._suggesting = True
            self.format.set_selected(
                [udf for _, udf in FORMATS].index(disc.best_udf(found)))
            self._suggesting = False
        self._advise()

    def _advise(self):
        found = disc.parse(self.disc.get_label())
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
        self._asked_for = None
        self.drive.set_model(Gtk.StringList.new([CHOOSE, *names] if first else names))
        devices = [device for device, _ in self._drives]
        if chosen in devices:
            self.drive.set_selected(devices.index(chosen) + first)
        self.status.set_label(problem)
        self._read_disc()

    def _read_disc(self):
        """Look at the chosen drive; settings wait until its disc is known."""
        device = self._device()
        self._asked_for = device
        self.settings.set_visible(False)
        self.start.set_sensitive(False)
        self.verdict.set_label("")
        if not device or self.busy:
            self.disc.set_label("")
            return
        self.disc.set_label("Reading the disc…")

        def done(text):
            if self._asked_for == device and not self.busy:
                self.disc.set_label(text)
                self._judge(device, disc.parse(text))

        pyro.disc_info(self.program, device, done)

    def _judge(self, device, found):
        reason = disc.problem(found, size=self.size, image="image" in self.source,
                              cannot=disc.cannot_write(_read(DRIVE_TABLE), device))
        if reason:
            self.verdict.set_label(reason)
            return
        self.verdict.set_label(f"This can be written to the {found.kind}. "
                               "Check the settings, then burn.")
        self._propose(found)
        self.settings.set_visible(True)
        self.start.set_sensitive(True)

    def _burn(self):
        source = dict(self.source)
        if self.format:
            source["udf"] = self._udf()
        args = pyro.burn_args(
            self._device(), simulate=self.simulate.get_active(),
            keep_open=self.keep_open.get_active(),
            speed=self._speed, **source)
        self.log.get_buffer().set_text("")
        try:
            self.job = pyro.Job(self.program, args, self._on_event, self._on_done)
        except pyro.PyroError as error:
            self.status.set_label(f"Cannot run pyro: {error}")
            return
        self._written = False
        self.cancel.set_label("Cancel burn")
        self._set_running(True)
        self.status.set_label("Preparing…")
        self.progress.set_fraction(0)
        self.progress.set_text("")
        self._pulse = GLib.timeout_add(150, self._on_pulse)

    def _on_pulse(self):
        # Only while writing is it known how far along pyro is.
        if not self.progress.get_text():
            self.progress.pulse()
        return GLib.SOURCE_CONTINUE

    def _on_event(self, event):
        kind, *values = event
        if kind == "progress":
            percent, buffer = values
            self.status.set_label("Writing…")
            self.progress.set_fraction(percent / 100)
            self.progress.set_text(f"{percent}%  (buffer {buffer}%)")
        elif kind == "message":
            self._append(values[0])
            self.progress.set_text("")
            self.status.set_label(values[0])
            # What follows writing: a tray to push in, then the reading back.
            if values[0].startswith(("Verifying", "Push the tray")):
                self._written = True
                self.cancel.set_label("Cancel verification")
        else:
            self._ask(values[0])

    def _ask(self, warning):
        job = self.job
        self.status.set_label("Waiting for your answer…")

        def answered(yes):
            if self.job is job and job.asking:
                job.answer(yes)

        dialogs.confirm(self.window, "Write to the disc?", warning, "Burn", answered)

    def _on_done(self, status, error):
        self.job = None
        GLib.source_remove(self._pulse)
        self._set_running(False)
        if status == 0:
            self.progress.set_fraction(1)
            self.progress.set_text("Done")
            self.status.set_label("Finished successfully.")
        elif status == 3:
            self.progress.set_text("Not verified")
            self.status.set_label("Written, but it could not be verified.")
        else:
            self.progress.set_visible(False)
            self.status.set_label(self._failure(error))
        if error:
            self._append(error)
        self._read_disc()

    def _failure(self, error):
        if error.startswith("VERIFY FAILED"):
            return "Verification failed: the disc does not hold what was sent."
        if self._written and error.startswith("cancelled"):
            return "Written, but the verification was cancelled."
        return f"Failed: {error}"

    def _set_running(self, running):
        self.options.set_sensitive(not running)
        if running:
            self.start.set_sensitive(False)
        self.cancel.set_visible(running)
        self.progress.set_visible(True)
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
