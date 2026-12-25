import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from gi.repository import GLib

from gpyro import APP_ID, __version__, pyro

ENTRY = os.path.join(os.path.dirname(__file__), os.pardir, "packaging",
                     "io.github.hsiliev.gPyro.desktop")


class DesktopEntryTest(unittest.TestCase):
    def test_the_system_offers_the_app_for_blank_discs(self):
        entry = GLib.KeyFile()
        entry.load_from_file(ENTRY, GLib.KeyFileFlags.NONE)
        handled = entry.get_string_list("Desktop Entry", "MimeType")
        for kind in ("cd", "dvd", "bd"):
            self.assertIn(f"x-content/blank-{kind}", handled)


class FileTypeTest(unittest.TestCase):
    """The file type, asked of a desktop that has only what gPyro declares."""

    def test_a_compilation_has_gpyros_icon_and_opens_with_it(self):
        with tempfile.TemporaryDirectory() as data:
            os.makedirs(f"{data}/mime/packages")
            shutil.copy(ENTRY.replace(".desktop", ".xml"), f"{data}/mime/packages")
            subprocess.run(["update-mime-database", f"{data}/mime"], check=True)
            ask = ("from gi.repository import Gio; "
                   "kind = Gio.content_type_guess('a.gpyro', None)[0]; "
                   "print(kind, Gio.content_type_get_icon(kind).get_names()[0])")
            said = subprocess.run(
                [sys.executable, "-c", ask], capture_output=True, text=True,
                env={**os.environ, "XDG_DATA_HOME": data,
                     "XDG_DATA_DIRS": data}).stdout.split()
        self.assertEqual(said, ["application/x-gpyro", APP_ID])
        entry = GLib.KeyFile()
        entry.load_from_file(ENTRY, GLib.KeyFileFlags.NONE)
        self.assertIn("application/x-gpyro",
                      entry.get_string_list("Desktop Entry", "MimeType"))
        self.assertEqual(entry.get_string("Desktop Entry", "Exec"), "gpyro %f")


class PackageTest(unittest.TestCase):
    def test_installing_brings_a_new_enough_pyro(self):
        with open(os.path.join(os.path.dirname(ENTRY), "control")) as control:
            depends = next(line for line in control if line.startswith("Depends:"))
        needed = ".".join(map(str, pyro.NEEDED))
        self.assertIn(f"pyro (>= {needed})", depends)
        self.assertIn("python3-gi-cairo", depends)  # the disc is drawn with it


class ReleaseNotesTest(unittest.TestCase):
    def notes(self, version):
        script = os.path.join(os.path.dirname(ENTRY), "notes.sh")
        return subprocess.run([script, version], capture_output=True, text=True)

    def test_this_version_has_notes_for_its_release(self):
        found = self.notes(f"v{__version__}")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("pyro", found.stdout)
        self.assertNotIn("## ", found.stdout)

    def test_a_version_without_notes_is_not_released(self):
        missing = self.notes("9.9.9")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("CHANGELOG.md has nothing for 9.9.9", missing.stderr)


if __name__ == "__main__":
    unittest.main()
