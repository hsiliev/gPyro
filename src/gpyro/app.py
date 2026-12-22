import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk  # noqa: E402

from gpyro import APP_ID, __version__  # noqa: E402
from gpyro.window import MainWindow  # noqa: E402


class Application(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        for name, callback, accel in (
            ("about", self._on_about, None),
            ("quit", lambda *_: self.quit(), "<Primary>q"),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            self.add_action(action)
            if accel:
                self.set_accels_for_action(f"app.{name}", [accel])

    def do_activate(self):
        window = self.props.active_window or MainWindow(application=self)
        window.present()

    def _on_about(self, *_):
        Gtk.AboutDialog(
            transient_for=self.props.active_window,
            modal=True,
            program_name="gPyro",
            version=__version__,
            website="https://github.com/hsiliev/gPyro",
        ).present()


def main(argv=None):
    return Application().run(sys.argv if argv is None else argv)
