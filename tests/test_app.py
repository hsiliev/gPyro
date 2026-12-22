import unittest

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from gpyro.app import Application


@unittest.skipUnless(Gtk.init_check(), "no display available")
class ApplicationTest(unittest.TestCase):
    def test_activate_opens_main_window(self):
        app = Application()
        titles = []

        def check(app):
            titles.extend(w.get_title() for w in app.get_windows())
            app.quit()

        app.connect_after("activate", check)
        app.run([])
        self.assertEqual(titles, ["gPyro"])


if __name__ == "__main__":
    unittest.main()
