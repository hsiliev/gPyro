import unittest

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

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


if __name__ == "__main__":
    unittest.main()
