"""A page that works on the disc of a drive: choosing it and reading what is in it."""

from gi.repository import GLib, Gtk

from gpyro import disc, media, pyro  # noqa: F401
from gpyro.i18n import _

# How often to ask the kernel whether the disc in the drive has changed.
POLL_MS = 1500
CHOOSE = "Choose a drive…"  # translated where shown


class DrivePage(Gtk.Box):
    """A headline, what to add to it, and the drive with its disc.

    A subclass makes `progress`, shown instead of `options` while it works,
    and says `_reset`, `_judge(device, text)`, `_show_progress(shown)`,
    `_start_over` and `fresh`.
    """

    def __init__(self, window, program):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                         margin_top=24, margin_bottom=24,
                         margin_start=24, margin_end=24)
        self.window, self.program = window, program
        self.job = None
        self._drives = []
        self._found = None  # the disc in the chosen drive
        self._looks = 0  # Only the answer to the latest look counts.
        self._media = None  # the kernel's drive status at the last disc read
        # What does not fit a short window scrolls; the buttons stay.
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.append(Gtk.ScrolledWindow(
            child=self.body, vexpand=True,
            hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.add_css_class("title-2")
        self.body.append(self.status)
        self.detail = Gtk.Label(xalign=0, wrap=True)
        self.detail.add_css_class("dim-label")
        self.body.append(self.detail)
        # One column of names, across the grids.
        self._names = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
        self.options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                               margin_top=6)
        self.options.append(self._drive_choice())
        self.body.append(self.options)

    def _begin_looking(self):
        """Once the subclass has made its widgets."""
        self._read_drives()
        GLib.timeout_add(POLL_MS, self._watch_media)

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
                                  tooltip_text=_("Refresh"))
        self.refresh.connect("clicked", lambda *_: self._read_drives())
        line.append(self.refresh)
        grid.attach(self._name(_("Drive")), 0, 0, 1, 1)
        grid.attach(line, 1, 0, 1, 1)
        self.disc = Gtk.Label(xalign=0, wrap=True, selectable=True)
        grid.attach(self._name(_("In the drive")), 0, 1, 1, 1)
        grid.attach(self.disc, 1, 1, 1, 1)
        self.verdict = Gtk.Label(xalign=0, wrap=True, visible=False)
        self.verdict.add_css_class("heading")
        grid.attach(self.verdict, 1, 2, 1, 1)
        return grid

    @property
    def busy(self):
        return self.job is not None

    def _device(self):
        # With several drives the first line only asks to choose.
        index = self.drive.get_selected() - (len(self._drives) > 1)
        return self._drives[index][0] if 0 <= index < len(self._drives) else None

    def _read_drives(self):
        chosen = self._device()
        try:
            self._drives = pyro.list_drives(self.program)
            problem = "" if self._drives else _("No optical drive found.")
        except pyro.PyroError as error:
            self._drives, problem = [], _("Cannot run pyro: {error}").format(error=error)
        names = [f"{name}  ({device})" for device, name in self._drives]
        first = len(names) > 1
        self.drive.set_model(
            Gtk.StringList.new([_(CHOOSE), *names] if first else names))
        devices = [device for device, _ in self._drives]
        if chosen in devices:
            self.drive.set_selected(devices.index(chosen) + first)
        self._start_over()
        if problem:
            self.status.set_label(problem)

    def back_to_settings(self):
        """Leave the disc of a job that has ended; False if not on it."""
        if not self.progress.get_visible() or self.busy:
            return False
        self._show_progress(False)
        self._start_over()
        return True

    def _read_disc(self):
        """Look at the chosen drive; settings wait until its disc is known."""
        device = self._device()
        self._looks += 1
        look = self._looks
        self._found = None
        self._reset()
        if not device or self.busy:
            self.disc.set_label("")
            return
        self.disc.set_label(_("Reading the disc…"))
        self._media = media.status(device)  # the change the poller watches from

        def done(text):
            if look == self._looks and not self.busy:
                self._judge(device, text)

        pyro.disc_info(self.program, device, done)

    def _watch_media(self):
        """Read the disc again, without a Refresh, once the kernel says the one
        in the drive has changed: a disc put in and the tray closed, or taken
        out. Cheap; the disc itself is still identified by pyro. Off while a
        burn runs, so the device is left alone, and gone once the page is."""
        if self.get_root() is None:
            return False
        device = self._device()
        if device and not self.busy:
            now = media.status(device)
            if now is not None and now != self._media:
                self._media = now
                self._read_disc()
        return True

    def _headline(self, headline, detail):
        """How things stand."""
        self.status.set_label(headline)
        self.detail.set_label(detail)

    def _say_verdict(self, reason):
        self.verdict.set_label(reason)
        self.verdict.set_visible(bool(reason))
