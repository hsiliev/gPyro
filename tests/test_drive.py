import unittest
import xml.etree.ElementTree as ET

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from gpyro import drive  # noqa: E402


def moved(svg, part):
    """How far a part of the drawing is moved from where the icon has it."""
    node = ET.fromstring(svg).find(f".//*[@id='{part}']")
    return node.get("transform")


class DrawingTest(unittest.TestCase):
    def test_open_is_the_icon_and_closed_has_the_tray_in(self):
        self.assertEqual(moved(drive.drawing(1), "tray"), "translate(0 0.0)")
        self.assertEqual(moved(drive.drawing(0), "tray"), "translate(0 -78.0)")
        self.assertEqual(moved(drive.drawing(0.5), "tray"), "translate(0 -39.0)")
        # The shadow stays under the drive.
        self.assertEqual(moved(drive.drawing(0), "shadow"), "translate(0 -53.0)")


@unittest.skipUnless(Gtk.init_check(), "no display available")
class DriveTest(unittest.TestCase):
    def test_off_the_screen_the_tray_is_there_at_once(self):
        widget = drive.Drive()
        self.assertEqual(widget.position, 0)
        widget.set_open(True)
        self.assertEqual(widget.position, 1)
        self.assertEqual(widget.get_paintable().get_intrinsic_width(), 300)
        # Drawn finer than it is shown.
        natural = widget.measure(Gtk.Orientation.VERTICAL, -1)[1]
        self.assertEqual(natural, 150)

    def test_on_the_screen_the_tray_slides(self):
        widget = drive.Drive()
        window = Gtk.Window(child=widget)
        self.addCleanup(window.destroy)
        window.present()
        context, seen = GLib.MainContext.default(), []
        while not widget.get_mapped():
            context.iteration(False)
        widget.set_open(True)
        end = GLib.get_monotonic_time() + 5_000_000
        while widget.position != 1 and GLib.get_monotonic_time() < end:
            context.iteration(False)
            seen.append(widget.position)
        self.assertEqual(widget.position, 1)
        self.assertTrue(any(0 < at < 1 for at in seen), "it jumped")


if __name__ == "__main__":
    unittest.main()
