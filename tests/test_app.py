import os
import tempfile
import unittest

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from gpyro.app import Application
from gpyro.burn import BurnPage
from gpyro.compilation import Compilation
from gpyro.editor import EditorPage


@unittest.skipUnless(Gtk.init_check(), "no display available")
class ApplicationTest(unittest.TestCase):
    def test_the_pages(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "c.gpyro")
        Compilation("SAVED").save(path)
        app = Application()
        seen = []

        def check(app):
            window = app.get_windows()[0]
            window.program = "/nonexistent/pyro"
            seen.append(window.get_title())
            seen.append(len(window.start_page.buttons))
            window.start_page.buttons[0].emit("clicked")
            seen.append(type(window.page))
            window.go_back()
            window.open_compilation(path)
            seen.append(window.page.volume.get_text())
            window.show_burn(image="/tmp/a.iso")
            seen.append(type(window.page))
            seen.append(window.page.start.get_sensitive())
            app.quit()

        app.connect_after("activate", check)
        app.run([])
        self.assertEqual(seen, ["gPyro", 3, EditorPage, "SAVED", BurnPage, False])


if __name__ == "__main__":
    unittest.main()
