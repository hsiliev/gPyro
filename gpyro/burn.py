"""The page that chooses a drive, burns and shows how it goes."""

from gi.repository import GLib, Gtk

from gpyro import dialogs, pyro

# The disc formats offered: a name and the UDF version pyro adds for it.
FORMATS = (("Standard (ISO 9660)", None), ("DVD (UDF 1.02)", "1.02"),
           ("Blu-ray (UDF 2.50)", "2.50"), ("Newest (UDF 2.60)", "2.60"))


class BurnPage(Gtk.Box):
    """Burns either an image file or the files of a compilation."""

    def __init__(self, window, program, **source):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                         margin_top=24, margin_bottom=24,
                         margin_start=24, margin_end=24)
        self.window, self.program, self.source = window, program, source
        self.job = None
        self._drives = []
        self._pulse = 0
        self._asked_for = None

        what = (f"Image: {source['image']}" if "image" in source
                else f"Data disc: {source['volume']}")
        title = Gtk.Label(label=what, xalign=0, wrap=True)
        title.add_css_class("title-3")
        self.append(title)

        self.options = Gtk.Grid(row_spacing=8, column_spacing=12)
        drive_line = Gtk.Box(spacing=8, hexpand=True)
        self.drive = Gtk.DropDown(hexpand=True)
        self.drive.connect("notify::selected", lambda *_: self._read_disc())
        drive_line.append(self.drive)
        self.refresh = Gtk.Button(icon_name="view-refresh-symbolic",
                                  tooltip_text="Look at the drives again")
        self.refresh.connect("clicked", lambda *_: self._read_drives())
        drive_line.append(self.refresh)
        self.options.attach(Gtk.Label(label="Drive", xalign=0), 0, 0, 1, 1)
        self.options.attach(drive_line, 1, 0, 1, 1)
        self.disc = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.options.attach(self.disc, 1, 1, 1, 1)
        self.format = self.advice = None
        self._picked = False  # A format chosen by hand is left alone.
        self._suggesting = False
        if "files" in source:
            self._add_format_choice()
        self.speed = Gtk.SpinButton.new_with_range(0, 100000, 100)
        self.speed.set_halign(Gtk.Align.START)
        self.options.attach(Gtk.Label(label="Speed (kB/s, 0 = automatic)", xalign=0),
                            0, 4, 1, 1)
        self.options.attach(self.speed, 1, 4, 1, 1)
        self.verify = Gtk.CheckButton(label="Verify after writing", active=True)
        self.simulate = Gtk.CheckButton(label="Test write with the laser off "
                                              "(CD, DVD-R, DVD-RW)")
        self.keep_open = Gtk.CheckButton(label="Leave the disc open for more files")
        for row, check in enumerate((self.verify, self.simulate, self.keep_open), 5):
            self.options.attach(check, 1, row, 1, 1)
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

    def _add_format_choice(self):
        self.format = Gtk.DropDown.new_from_strings([name for name, _ in FORMATS])
        self.format.set_halign(Gtk.Align.START)
        self.format.set_tooltip_text(
            "Chosen to suit the disc. The UDF formats add a UDF file system "
            "beside ISO 9660, over the same files.")
        self.format.connect("notify::selected", self._on_format)
        self.advice = Gtk.Label(xalign=0, wrap=True)
        self.advice.add_css_class("dim-label")
        self.options.attach(Gtk.Label(label="Disc format", xalign=0), 0, 2, 1, 1)
        self.options.attach(self.format, 1, 2, 1, 1)
        self.options.attach(self.advice, 1, 3, 1, 1)

    def _udf(self):
        return FORMATS[self.format.get_selected()][1]

    def _on_format(self, *_):
        if not self._suggesting:
            self._picked = True
        self._advise()

    def _suggest_format(self):
        if not self.format or self._picked:
            return
        best = pyro.best_udf(self.disc.get_label())
        self._suggesting = True
        self.format.set_selected([udf for _, udf in FORMATS].index(best))
        self._suggesting = False

    def _advise(self):
        if not self.format:
            return
        info = self.disc.get_label()
        disc = info.split(",")[0]
        if not info.startswith(("CD", "DVD", "BD-")):
            text = ""
        elif disc.startswith("CD") and self._udf():
            text = f"A {disc} needs no UDF: Standard is advised."
        elif self._udf() == pyro.best_udf(info):
            text = f"Suits the {disc} in the drive."
        else:
            text = ""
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
        index = self.drive.get_selected()
        return self._drives[index][0] if index < len(self._drives) else None

    def _read_drives(self):
        try:
            self._drives = pyro.list_drives(self.program)
            problem = "" if self._drives else "No optical drive found."
        except pyro.PyroError as error:
            self._drives, problem = [], f"Cannot run pyro: {error}"
        self.drive.set_model(Gtk.StringList.new(
            [f"{name}  ({device})" for device, name in self._drives]))
        self.status.set_label(problem)
        self.start.set_sensitive(bool(self._drives))
        self._read_disc()

    def _read_disc(self):
        device = self._device()
        self._asked_for = device
        if not device or self.busy:
            self.disc.set_label("")
            return
        self.disc.set_label("Reading the disc…")
        # The format depends on the disc, so wait for it.
        self.start.set_sensitive(False)

        def done(text):
            if self._asked_for == device and not self.busy:
                self.disc.set_label(text)
                self._suggest_format()
                self._advise()
                self.start.set_sensitive(True)

        pyro.disc_info(self.program, device, done)

    def _burn(self):
        source = dict(self.source)
        if self.format:
            source["udf"] = self._udf()
        args = pyro.burn_args(
            self._device(), verify=self.verify.get_active(),
            simulate=self.simulate.get_active(),
            keep_open=self.keep_open.get_active(),
            speed=self.speed.get_value_as_int(), **source)
        self.log.get_buffer().set_text("")
        try:
            self.job = pyro.Job(self.program, args, self._on_event, self._on_done)
        except pyro.PyroError as error:
            self.status.set_label(f"Cannot run pyro: {error}")
            return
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
            self.status.set_label(f"Failed: {error}")
        if error:
            self._append(error)
        self._read_disc()

    def _set_running(self, running):
        self.options.set_sensitive(not running)
        self.start.set_sensitive(not running)
        self.cancel.set_visible(running)
        self.progress.set_visible(True)
        self.window.set_busy(running)

    def _append(self, line):
        buffer = self.log.get_buffer()
        buffer.insert(buffer.get_end_iter(), line + "\n")
