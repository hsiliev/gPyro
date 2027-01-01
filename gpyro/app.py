import os
import sys

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from gpyro import (APP_ID, __version__, config, dialogs, gauge, i18n,  # noqa: E402
                   spiral)
from gpyro.window import MainWindow  # noqa: E402


# Themes give grid cells a margin too wide for compact view, and may draw the
# lines between the parts of a menu so that they cannot be seen.
STYLE = """
gridview > child box.compact { margin: 0; }
/* Green, where the theme has a blue picture of a ticked box. */
checkbutton.on-disc check:checked {
    -gtk-icon-source: -gtk-icontheme("object-select-symbolic");
    -gtk-icon-size: 14px; color: white; background: #2e8b2e;
    border: 1px solid #2e8b2e; border-radius: 3px; }
checkbutton.on-disc check:indeterminate {
    -gtk-icon-source: -gtk-icontheme("list-remove-symbolic");
    -gtk-icon-size: 14px; color: white; background: #2e8b2e;
    border: 1px solid #2e8b2e; border-radius: 3px; }
.left-out label, .left-out image, .left-out .swatch { opacity: 0.45; }
.fact { padding: 4px 10px; border-radius: 8px; }
.low-buffer { background-color: #e8590c; color: white; }
.low-buffer label { color: white; opacity: 1; }
.dragging frame { background-color: #fffbe9; border: 2px solid #f2a900; }
.dialog-body { padding: 36px 26px 18px 30px; }
.dialog-body checkbutton label {
    margin-left: 0; margin-right: 0; padding-left: 0; padding-right: 0; }
.dialog-title { font-weight: bold; font-size: 1.25em; }
popover.menu separator, popover.app-menu separator {
    background-color: alpha(currentColor, 0.2); min-height: 1px; }
popover.app-menu button.flat {
    margin: 0; padding: 5px 10px; min-height: 20px; font-weight: normal; }
popover.app-menu button.tile {
    margin: 0; padding: 6px; border: 1px solid alpha(currentColor, 0.2);
    border-radius: 6px; background: alpha(currentColor, 0.04);
    font-weight: normal; }
popover.app-menu button.tile:hover { background: alpha(currentColor, 0.1); }
"""


class Application(Gtk.Application):
    def __init__(self):
        # The window is matched to the .desktop file, and its icon, by this name.
        GLib.set_prgname(APP_ID)
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.HANDLES_OPEN)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # The saved language, or the system's while none is chosen.
        i18n.set_language(i18n.resolve(config.language()))
        # An installed icon is found by name; from a checkout it needs the folder.
        if display := Gdk.Display.get_default():
            Gtk.IconTheme.get_for_display(display).add_search_path(
                os.path.join(os.path.dirname(__file__), "icons"))
            style = Gtk.CssProvider()
            style.load_from_data(
                (gauge.CSS + spiral.CSS + STYLE).encode())
            Gtk.StyleContext.add_provider_for_display(
                display, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name(APP_ID)
        for name, callback, accel in (
            ("about", self._on_about, None),
            ("quit", self._on_quit, "<Primary>q"),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            self.add_action(action)
            if accel:
                self.set_accels_for_action(f"app.{name}", [accel])

        language = Gio.SimpleAction.new_stateful(
            "language", GLib.VariantType("s"),
            GLib.Variant("s", config.language()))
        language.connect("activate", self._on_language)
        self.add_action(language)

        self.set_accels_for_action("win.new", ["<Primary>n"])
        self.set_accels_for_action("win.open", ["<Primary>o"])
        self.set_accels_for_action("win.save", ["<Primary>s"])

    def do_activate(self):
        window = self.props.active_window or MainWindow(application=self)
        window.present()

    def do_open(self, files, _count, _hint):
        """A file opened with gPyro, also while it runs."""
        self.activate()
        window = self.props.active_window
        path = files[0].get_path()
        if path:
            window.open_from_desktop(path)

    def _on_language(self, action, chosen):
        action.set_state(chosen)
        preference = chosen.get_string()
        i18n.set_language(i18n.resolve(preference))
        # Once the menu that was clicked is done with: it is made anew.
        GLib.idle_add(self._relocalize)
        try:
            config.set_language(preference)
        except OSError as error:
            dialogs.error(self.props.active_window, _("Cannot save"), str(error))

    def _relocalize(self):
        """After a language change, make each window show the new language."""
        for window in self.get_windows():
            if isinstance(window, MainWindow):
                window.relocalize()

    def _on_quit(self, *_):
        # Closing asks about a running burn or unsaved changes; the
        # application ends with its last window.
        for window in self.get_windows():
            window.close()

    def _on_about(self, *_):
        about = Gtk.AboutDialog(
            transient_for=self.props.active_window,
            modal=True,
            program_name="gPyro",
            version=__version__,
            logo_icon_name=APP_ID,
            website="https://github.com/hsiliev/gPyro",
        )
        about.present()
        # The name can be selected, and gets the focus first, which selects it.
        about.set_focus(None)
        _select_nothing(about)


def _select_nothing(widget):
    if isinstance(widget, Gtk.Label) and widget.get_selectable():
        widget.select_region(0, 0)
    child = widget.get_first_child()
    while child:
        _select_nothing(child)
        child = child.get_next_sibling()


def main(argv=None):
    return Application().run(sys.argv if argv is None else argv)
