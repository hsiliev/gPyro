import unittest

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from gpyro import APP_ID
from gpyro.app import Application


@unittest.skipUnless(Gtk.init_check(), "no display available")
class ApplicationTest(unittest.TestCase):
    def test_activate_opens_the_start_page_and_quit_ends_it(self):
        app = Application()
        seen = []

        def check(app):
            window = app.get_windows()[0]
            seen.append((window.get_title(), window.page is window.start_page))
            app.activate_action("quit")

        app.connect_after("activate", check)
        app.run([])
        self.assertEqual(seen, [("gPyro", True)])

    def test_the_desktop_can_match_the_window_to_the_menu_entry(self):
        # X11 desktops find the icon by the program name of the window.
        Application()
        self.assertEqual(GLib.get_prgname(), APP_ID)


if __name__ == "__main__":
    unittest.main()
