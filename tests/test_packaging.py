import os
import unittest

from gi.repository import GLib

from gpyro import pyro

ENTRY = os.path.join(os.path.dirname(__file__), os.pardir, "packaging",
                     "io.github.hsiliev.gPyro.desktop")


class DesktopEntryTest(unittest.TestCase):
    def test_the_system_offers_the_app_for_blank_discs(self):
        entry = GLib.KeyFile()
        entry.load_from_file(ENTRY, GLib.KeyFileFlags.NONE)
        handled = entry.get_string_list("Desktop Entry", "MimeType")
        for kind in ("cd", "dvd", "bd"):
            self.assertIn(f"x-content/blank-{kind}", handled)


class PackageTest(unittest.TestCase):
    def test_installing_brings_a_new_enough_pyro(self):
        with open(os.path.join(os.path.dirname(ENTRY), "control")) as control:
            depends = next(line for line in control if line.startswith("Depends:"))
        needed = ".".join(map(str, pyro.NEEDED))
        self.assertIn(f"pyro (>= {needed})", depends)


if __name__ == "__main__":
    unittest.main()
