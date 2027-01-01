import os
import tempfile
import time
import unittest
from unittest import mock

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk

from gpyro import APP_ID, config, i18n
from gpyro.app import Application
from gpyro.compilation import Compilation


def wait_until(condition, seconds=10):
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            raise AssertionError("timed out")
        GLib.MainContext.default().iteration(False)
        time.sleep(0.002)


def own_instance():
    """An application that a gPyro already open does not take over."""
    app = Application()
    app.set_flags(app.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
    return app


@unittest.skipUnless(Gtk.init_check(), "no display available")
class ApplicationTest(unittest.TestCase):
    def setUp(self):
        # The window looks into the drives when it opens: touch none.
        config = tempfile.TemporaryDirectory()
        self.addCleanup(config.cleanup)
        patch = mock.patch.dict(os.environ, {
            "PYRO": "/bin/false", "XDG_CONFIG_HOME": config.name,
            "LANGUAGE": "", "LC_ALL": "C.UTF-8"})
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(i18n.set_language, "en")

    def test_activate_opens_an_empty_compilation_and_quit_ends_it(self):
        app = own_instance()
        seen = []

        def check(app):
            window = app.get_windows()[0]
            seen.append((window.get_title(), window.page.compilation.entries,
                         app.get_accels_for_action("win.open"),
                         app.get_accels_for_action("win.save")))
            app.activate_action("quit")

        app.connect_after("activate", check)
        app.run([])
        self.assertEqual(seen, [("gPyro", [], ["<Control>o"], ["<Control>s"])])

    def test_a_compilation_given_to_the_app_is_opened(self):
        with tempfile.TemporaryDirectory() as folder:
            saved = os.path.join(folder, "a.gpyro")
            Compilation(volume="HOLIDAY").save(saved)
            app = own_instance()
            seen = []

            def check(app, *_):
                seen.append(app.get_windows()[0].page.compilation.volume)
                app.quit()

            app.connect_after("open", check)
            app.run(["gpyro", saved])
        self.assertEqual(seen, ["HOLIDAY"])

    def test_something_else_given_to_the_app_just_opens_it(self):
        # The desktop may hand over the place of a blank disc.
        app = own_instance()
        seen = []

        def check(app, *_):
            window = app.get_windows()[0]
            seen.append((len(window.pages), window.page.compilation.entries))
            app.quit()

        app.connect_after("open", check)
        app.run(["gpyro", "burn:///"])
        self.assertEqual(seen, [(1, [])])

    def test_about_opens_with_nothing_selected(self):
        selected, shown = [], []

        def walk(widget):
            if isinstance(widget, Gtk.Label):
                shown.append(widget.get_text())
                if widget.get_selection_bounds()[0]:
                    selected.append(widget.get_text())
            child = widget.get_first_child()
            while child:
                walk(child)
                child = child.get_next_sibling()

        app = own_instance()

        def check(app):
            app.activate_action("about")

            def look():
                for window in Gtk.Window.list_toplevels():
                    if isinstance(window, Gtk.AboutDialog) and window.get_visible():
                        walk(window)
                        window.destroy()
                app.quit()

            GLib.timeout_add(500, look)

        app.connect_after("activate", check)
        app.run([])
        self.assertIn("gPyro", shown)
        self.assertEqual(selected, [])

    def test_a_language_chosen_in_the_menu_shows_at_once_and_stays(self):
        seen = []
        app = own_instance()

        def check(app):
            window = app.get_windows()[0]
            window.page.volume.set_text("HOLIDAY")
            app.activate_action("language", GLib.Variant("s", "de"))
            wait_until(lambda: window.page.burn.get_label() != "Burn…")
            seen.extend((window.page.burn.get_label(),
                         window.back.get_tooltip_text(),
                         window.page.compilation.volume, window.page.dirty,
                         config.language()))
            window.page.dirty = False
            app.quit()

        app.connect_after("activate", check)
        app.run([])
        self.assertEqual(seen, ["Brennen…", "Zurück",
                                "HOLIDAY", True, "de"])

    def test_the_window_icon_has_a_size_to_be_drawn_at(self):
        # GTK 4 finds a loose icon file but gives the window no icon from it.
        sizes = []
        app = own_instance()

        def check(app):
            theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
            sizes.extend(theme.get_icon_sizes(APP_ID) or [])
            app.quit()

        app.connect_after("activate", check)
        app.run([])
        self.assertTrue(sizes)

    def test_the_desktop_can_match_the_window_to_the_menu_entry(self):
        # X11 desktops find the icon by the program name of the window.
        Application()
        self.assertEqual(GLib.get_prgname(), APP_ID)


if __name__ == "__main__":
    unittest.main()
