"""The page that chooses a drive, burns and shows how it goes."""

from gi.repository import GLib, Gtk

from gpyro import dialogs, pyro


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
        refresh = Gtk.Button(icon_name="view-refresh-symbolic",
                             tooltip_text="Look at the drives again")
        refresh.connect("clicked", lambda *_: self._read_drives())
        drive_line.append(refresh)
        self.options.attach(Gtk.Label(label="Drive", xalign=0), 0, 0, 1, 1)
        self.options.attach(drive_line, 1, 0, 1, 1)
        self.disc = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.options.attach(self.disc, 1, 1, 1, 1)
        self.speed = Gtk.SpinButton.new_with_range(0, 100000, 100)
        self.speed.set_halign(Gtk.Align.START)
        self.options.attach(Gtk.Label(label="Speed (kB/s, 0 = automatic)", xalign=0),
                            0, 2, 1, 1)
        self.options.attach(self.speed, 1, 2, 1, 1)
        self.verify = Gtk.CheckButton(label="Verify after writing", active=True)
        self.simulate = Gtk.CheckButton(label="Test write with the laser off "
                                              "(CD, DVD-R, DVD-RW)")
        self.keep_open = Gtk.CheckButton(label="Leave the disc open for more files")
        for row, check in enumerate((self.verify, self.simulate, self.keep_open), 3):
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

        def done(text):
            if self._asked_for == device:
                self.disc.set_label(text)

        pyro.disc_info(self.program, device, done)

    def _burn(self):
        args = pyro.burn_args(
            self._device(), verify=self.verify.get_active(),
            simulate=self.simulate.get_active(),
            keep_open=self.keep_open.get_active(),
            speed=self.speed.get_value_as_int(), **self.source)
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
