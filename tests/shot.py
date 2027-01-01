"""Screenshots of the pages, with made-up data; needs a display.

usage: PYTHONPATH=. /usr/bin/python3 tests/shot.py FOLDER
"""
import os
import sys
import tempfile

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gio, GLib, Graphene, Gtk  # noqa: E402

from gpyro import mounts  # noqa: E402
from gpyro.app import Application  # noqa: E402


def snap(window, path):
    width, height = window.get_width(), window.get_height()
    context, node = GLib.MainContext.default(), None
    for _ in range(100):  # until the window has been drawn
        snapshot = Gtk.Snapshot()
        Gtk.WidgetPaintable.new(window).snapshot(snapshot, width, height)
        node = snapshot.to_node()
        if node:
            break
        window.queue_draw()
        GLib.usleep(20_000)
        context.iteration(False)
    window.get_renderer().render_texture(
        node, Graphene.Rect().init(0, 0, width, height)).save_to_png(path)


# Stands in for pyro: screenshots show a made-up drive and touch none.
PYRO = """#!/bin/sh
case "$*" in
--version) echo 'pyro 0.0.5';;
drives) echo '/dev/sr0  ATAPI iHBS112 2';;
*info) echo 'ATAPI iHBS112 2'; echo 'DVD+R, blank, 4482 MiB free'
   echo 'Write speeds: 3324, 5540, 11080, 16620, 22160 kB/s';;
*) printf '\\rwriting  42%%  buffer  97%%  sector 970000/2300000' >&2; sleep 4
   printf '\\nclosing...\\nVerifying...\\n' >&2
   printf '\\nbad sectors 420000 16\\n\\nunreadable: Holiday photos/beach.jpg\\n\\nfile: Music/evening.flac\\n\\rverifying  63%%  sector 1450000/2300000' >&2; sleep 4
   printf '\\nVerified: the disc holds what was sent.\\n' >&2;;
esac
"""


def burning(window, out):
    """The burn page, from before the burn to after it."""
    window.page.burn.emit("clicked")
    yield
    snap(window, f"{out}/burn.png")
    window.page.start.emit("clicked")
    yield
    snap(window, f"{out}/writing.png")
    while window.page.spiral.burnt.verified == 0:
        yield
    snap(window, f"{out}/verifying.png")
    while window.page.busy:
        yield
    yield
    snap(window, f"{out}/done.png")
    window.go_back()


def steps(window, out, data):
    yield
    snap(window, f"{out}/empty.png")
    window.page._on_hover(True)
    yield
    snap(window, f"{out}/dragging.png")
    window.page._on_hover(False)
    window.page.add_paths([f"{data}/Holiday photos", f"{data}/Music",
                           f"{data}/notes.txt"])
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
    yield from burning(window, out)
    window.page.dirty = False
    window.destroy()


def main(out):
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as data:
        os.makedirs(f"{data}/Holiday photos/Day 2")
        os.makedirs(f"{data}/Music")
        # Empty files that only claim their size.
        for name, size in (("Holiday photos/beach.jpg", 1_100_000_000),
                           ("Holiday photos/harbour.jpg", 900_000_000),
                           ("Holiday photos/Day 2/museum.jpg", 700_000_000),
                           ("Music/summer.flac", 900_000_000),
                           ("notes.txt", 1200)):
            with open(f"{data}/{name}", "wb") as file:
                file.truncate(size)
        with open(f"{data}/pyro", "w") as file:
            file.write(PYRO)
        os.chmod(f"{data}/pyro", 0o700)
        os.environ["PYRO"] = f"{data}/pyro"
        # Its drive is made up: what is mounted here is not asked about.
        mounts.TABLE = os.devnull
        app = Application()
        # A gPyro that is already open must not take this run over.
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)

        def activated(app):
            # A hidden display does not move them on: they would stay half done.
            Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
            pages = steps(app.get_windows()[0], out, data)
            GLib.timeout_add(1200, lambda: next(pages, False) is None)

        app.connect_after("activate", activated)
        app.run([])


if __name__ == "__main__":
    main(sys.argv[1])
