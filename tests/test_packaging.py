import os
import unittest

from gi.repository import GLib

ENTRY = os.path.join(os.path.dirname(__file__), os.pardir, "packaging",
                     "io.github.hsiliev.gPyro.desktop")


class DesktopEntryTest(unittest.TestCase):
    def test_the_system_offers_the_app_for_blank_discs(self):
        entry = GLib.KeyFile()
        entry.load_from_file(ENTRY, GLib.KeyFileFlags.NONE)
        handled = entry.get_string_list("Desktop Entry", "MimeType")
        for kind in ("cd", "dvd", "bd"):
            self.assertIn(f"x-content/blank-{kind}", handled)


if __name__ == "__main__":
    unittest.main()
