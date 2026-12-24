"""Screenshots of the pages, with made-up data; needs a display.

usage: PYTHONPATH=. /usr/bin/python3 tests/shot.py FOLDER
"""
import os
import sys
import tempfile

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gio, GLib, Graphene, Gtk  # noqa: E402

from gpyro.app import Application  # noqa: E402


def snap(window, path):
    width, height = window.get_width(), window.get_height()
    snapshot = Gtk.Snapshot()
    Gtk.WidgetPaintable.new(window).snapshot(snapshot, width, height)
    window.get_renderer().render_texture(
        snapshot.to_node(), Graphene.Rect().init(0, 0, width, height)).save_to_png(path)


def steps(window, out, data):
    yield
    snap(window, f"{out}/empty.png")
    window.page.add_paths([f"{data}/Holiday photos", f"{data}/notes.txt"])
    yield
    snap(window, f"{out}/editor.png")
    window.page.grid_button.set_active(True)
    yield
    snap(window, f"{out}/grid.png")
    window.page.grid.view.emit("activate", 0)
    yield
    snap(window, f"{out}/inside.png")
    window.page.compact_button.set_active(True)
    yield
    snap(window, f"{out}/compact.png")
    window.page.list_button.set_active(True)
    window.page.dirty = False
    window.destroy()


def main(out):
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as data:
        os.makedirs(f"{data}/Holiday photos/Day 2")
        for name, size in (("Holiday photos/beach.jpg", 2_400_000),
                           ("Holiday photos/harbour.jpg", 1_900_000),
                           ("Holiday photos/Day 2/museum.jpg", 3_100_000),
                           ("notes.txt", 1200)):
            with open(f"{data}/{name}", "wb") as file:
                file.truncate(size)
        app = Application()
        # A gPyro that is already open must not take this run over.
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)

        def activated(app):
            pages = steps(app.get_windows()[0], out, data)
            GLib.timeout_add(1200, lambda: next(pages, False) is None)

        app.connect_after("activate", activated)
        app.run([])


if __name__ == "__main__":
    main(sys.argv[1])
