"""How far a burn has got: writing and the buffer side by side, then verifying."""

from gi.repository import Gtk


class Bars(Gtk.Grid):
    def __init__(self):
        super().__init__(row_spacing=8, column_spacing=16, visible=False)
        self.write, self.buffer, self.verify = (
            Gtk.ProgressBar(show_text=True) for _ in range(3))
        self.write.set_hexpand(True)
        self.buffer.set_size_request(180, -1)
        self.attach(self.write, 0, 0, 1, 1)
        self.attach(self.buffer, 1, 0, 1, 1)
        self.attach(self.verify, 0, 1, 2, 1)

    def start(self, verify):
        _set(self.write, "Write", 0)
        _set(self.buffer, "Buffer", 0)
        _set(self.verify, "Verify: next", 0)
        self.verify.set_visible(verify)
        self.set_visible(True)

    def writing(self, percent, buffer):
        _set(self.write, f"Write: {percent}%", percent / 100)
        _set(self.buffer, f"Buffer: {buffer}%", buffer / 100)

    def written(self):
        _set(self.write, "Write: done", 1)
        _set(self.buffer, "Buffer", 0)

    def reading_back(self):
        self.written()
        _set(self.verify, "Verify", 0)

    def verifying(self, percent):
        _set(self.verify, f"Verify: {percent}%", percent / 100)

    def done(self, verified):
        self.written()
        _set(self.verify, "Verify: done" if verified else "Verify: not done",
             1 if verified else 0)


def _set(bar, text, fraction):
    bar.set_text(text)
    bar.set_fraction(fraction)
