"""Whether the files fit: the bar, the words and the size of the disc."""

from gi.repository import GLib, Gtk

from gpyro import disc, gauge, pyro


class Fit(Gtk.Box):
    """Plans for disc.ASSUMED until another size or a disc in a drive is chosen."""

    def __init__(self, program, on_change):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._program, self._on_change = program, on_change
        self._sizes = list(disc.SIZES)  # (kind, free bytes) as listed
        self._picked = False  # A size chosen by hand is left alone.
        self._reads = 0  # Only the answers to the latest look count.
        self._waiting = 0
        self.gauge = gauge.Gauge()
        self.append(self.gauge)
        line = Gtk.Box(spacing=8)
        self.total = Gtk.Label(xalign=0, hexpand=True, wrap=True)
        line.append(self.total)
        self.disc = Gtk.DropDown(tooltip_text="The disc to fill")
        line.append(self.disc)
        self.refresh = Gtk.Button(icon_name="view-refresh-symbolic",
                                  tooltip_text="Look at the drive again")
        self.refresh.connect("clicked", lambda *_: self.read())
        line.append(self.refresh)
        self.line = line
        self.append(line)
        self._list([])
        self.disc.connect("notify::selected", self._on_picked)

    @property
    def kind(self):
        return self._sizes[self.disc.get_selected()][0]

    @property
    def capacity(self):
        return self._sizes[self.disc.get_selected()][1]

    @property
    def reading(self):
        return self._waiting > 0

    def _list(self, found):
        """List the discs in the drives, then the sizes."""
        chosen = self._sizes[self.disc.get_selected()] if self._picked else None
        inside = [(one.kind, one.free_mib << 20) for one in found]
        self._sizes = inside + list(disc.SIZES)
        names = [f"{kind}, {GLib.format_size(size)}" for kind, size in self._sizes]
        names[:len(inside)] = [f"{name} in the drive" for name in names[:len(inside)]]
        picked = self._picked
        self.disc.set_model(Gtk.StringList.new(names))
        self.disc.set_selected(self._index(chosen))
        self._picked = picked

    def _index(self, chosen):
        if chosen in self._sizes:
            return self._sizes.index(chosen)
        # The disc chosen has gone: the listed size of its kind.
        kinds = [kind for kind, _ in self._sizes]
        kind = chosen[0] if chosen else disc.ASSUMED
        return len(kinds) - 1 - kinds[::-1].index(kind)

    def _on_picked(self, *_):
        self._picked = True
        self._on_change()

    def read(self):
        """Look in every drive for a disc that can be written."""
        self._reads += 1
        try:
            drives = pyro.list_drives(self._program)
        except pyro.PyroError:
            drives = []  # The burn page says what is wrong.
        self._waiting = len(drives)
        answers = {}
        for device, _ in drives:
            pyro.disc_info(self._program, device,
                           self._reader(self._reads, device, answers, drives))
        if not drives:
            self._show_drives([])

    def _reader(self, number, device, answers, drives):
        def done(text):
            if number != self._reads:
                return
            self._waiting -= 1
            answers[device] = disc.parse(text)
            if not self._waiting:
                found = (answers[name] for name, _ in drives)
                self._show_drives(list(filter(disc.writable, found)))

        return done

    def _show_drives(self, found):
        picked = self._picked
        self._list(found)
        self._picked = picked
        self._on_change()

    def show_files(self, items):
        """items: [(bytes or None while counted, colour number)].

        Returns True when there is something and it fits.
        """
        counted = [size for size, _ in items if size is not None]
        self.gauge.fill([item for item in items if item[0] is not None],
                        self.capacity)
        total = sum(counted)
        count = f"{len(items)} {'item' if len(items) == 1 else 'items'}"
        over = total - self.capacity
        if len(counted) < len(items):
            text = f"{count}, counting…"
        else:
            text = f"{count}, {GLib.format_size(total)}. {self._verdict(items, total)}"
        self.total.set_label(text)
        (self.total.add_css_class if over > 0
         else self.total.remove_css_class)("error")
        return bool(items) and len(counted) == len(items) and over <= 0

    def _verdict(self, items, total):
        room = GLib.format_size(abs(self.capacity - total))
        if total > self.capacity:
            return f"{room} too big for a {self.kind}."
        if not items:
            return f"Room for {room} on a {self.kind}."
        return f"Fits on a {self.kind}, {room} free."
