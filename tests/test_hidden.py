import shutil
import unittest

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk  # noqa: E402


@unittest.skipUnless(shutil.which("gtk4-broadwayd"), "no gtk4-broadwayd")
class HiddenTest(unittest.TestCase):
    def test_test_windows_do_not_open_on_the_screen(self):
        self.assertTrue(Gtk.init_check())
        self.assertEqual(type(Gdk.Display.get_default()).__name__,
                         "GdkBroadwayDisplay")


if __name__ == "__main__":
    unittest.main()
