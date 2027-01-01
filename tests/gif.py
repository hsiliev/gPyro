"""An animated demo for the README, with made-up data: files dropped in, a
folder unticked, and a data CD burned. Needs a display and ffmpeg.

usage: PYTHONPATH=. /usr/bin/python3 tests/gif.py docs/demo.gif
"""
import os
import subprocess
import sys
import tempfile

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gio, GLib, Graphene, Gtk  # noqa: E402

from gpyro import media, mounts  # noqa: E402
from gpyro.app import Application  # noqa: E402

FPS = 6
WIDTH = 600  # the GIF is scaled to this; the window is drawn larger

# Stands in for pyro: a made-up drive with a blank CD, and a short burn.
PYRO = r"""#!/bin/sh
case "$*" in
--version) echo 'pyro 0.0.3';;
drives) echo '/dev/sr0  ATAPI iHBS112 2';;
*info) echo 'ATAPI iHBS112 2'; echo 'CD-R, blank, 703 MiB free'
   echo 'Write speeds: 706, 1764, 3528 kB/s';;
iso*) exit 2;;  # cannot say the image size: the files' own sizes are used
*) printf '\rwriting  17%%  buffer  94%%  sector 60000/360000' >&2; sleep 0.4
   printf '\rwriting  52%%  buffer  96%%  sector 190000/360000' >&2; sleep 0.4
   printf '\rwriting  89%%  buffer  97%%  sector 320000/360000' >&2; sleep 0.4
   printf '\nclosing...\nVerifying...\n' >&2; sleep 0.25
   printf '\rverifying  46%%  sector 165000/360000' >&2; sleep 0.4
   printf '\rverifying  96%%  sector 345000/360000' >&2; sleep 0.4
   printf '\nVerified: the disc holds what was sent.\n' >&2;;
esac
"""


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


def hold(frames):
    for _ in range(frames):
        yield


def until(predicate, most=80):
    for _ in range(most):
        if predicate():
            return
        yield


def slide_tray(window, frames):
    """Draw the drive's tray sliding out, frame by frame."""
    drive = window.page.hint.drive
    for step in range(1, frames + 1):
        drive._show(step / frames)
        yield


def untick(page, name):
    for index in range(page.top.get_n_items()):
        node = page.top.get_item(index)
        if node.name == name:
            page.act(node)
            return


def scenario(window, data):
    page = window.page
    yield from hold(3)  # the empty compilation: the drive, its tray in
    page._on_hover(True)  # files dragged over: the heading changes
    yield from slide_tray(window, 6)  # and the tray slides out
    yield from hold(2)
    page._on_hover(False)
    page.add_paths([f"{data}/Holiday photos", f"{data}/Music",
                    f"{data}/notes.txt"])
    yield from hold(10)  # the files as a tree; the bar fills to a DVD
    untick(page, "Music")  # a folder left off the disc
    yield from hold(10)  # struck through; now the files fit a CD
    page.burn.emit("clicked")
    yield from until(lambda: window.page is not page
                     and window.page.start.get_sensitive())
    yield from hold(7)  # the burn page: a blank CD, settings proposed
    burn = window.page
    burn.start.emit("clicked")
    yield from until(lambda: not burn.busy)  # writing, then verifying
    yield from hold(9)  # burned and verified


def record(window, frames_dir):
    os.makedirs(frames_dir, exist_ok=True)
    steps = scenario(window, window._gif_data)
    count = [0]

    def tick():
        snap(window, f"{frames_dir}/f{count[0]:04d}.png")
        count[0] += 1
        try:
            next(steps)
        except StopIteration:
            window._gif_done()
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    GLib.timeout_add(1000 // FPS, tick)


def assemble(frames_dir, out):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    palette = f"{frames_dir}/palette.png"
    scale = f"scale={WIDTH}:-1:flags=lanczos"
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i",
                    f"{frames_dir}/f%04d.png", "-vf", f"{scale},palettegen",
                    palette], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i",
                    f"{frames_dir}/f%04d.png", "-i", palette, "-lavfi",
                    f"{scale}[x];[x][1:v]paletteuse", "-loop", "0", out],
                   check=True, capture_output=True)


def make_data(data):
    os.makedirs(f"{data}/Holiday photos/Day 2")
    os.makedirs(f"{data}/Music")
    for name, size in (("Holiday photos/beach.jpg", 280_000_000),
                       ("Holiday photos/harbour.jpg", 150_000_000),
                       ("Holiday photos/Day 2/museum.jpg", 80_000_000),
                       ("Music/summer.flac", 250_000_000),
                       ("Music/evening.flac", 150_000_000),
                       ("notes.txt", 1800)):
        with open(f"{data}/{name}", "wb") as file:
            file.truncate(size)


def main(out):
    media.status = lambda device: media.CDS_DISC_OK  # never poke a real drive
    with tempfile.TemporaryDirectory() as data, \
            tempfile.TemporaryDirectory() as frames:
        make_data(data)
        with open(f"{data}/pyro", "w") as file:
            file.write(PYRO)
        os.chmod(f"{data}/pyro", 0o700)
        os.environ["PYRO"] = f"{data}/pyro"
        mounts.TABLE = os.devnull
        app = Application()
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)

        def activated(_app):
            Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
            window = app.get_windows()[0]
            window._gif_data = data
            window._gif_done = lambda: (assemble(frames, out), window.destroy())
            record(window, frames)

        app.connect_after("activate", activated)
        app.run([])


if __name__ == "__main__":
    main(sys.argv[1])
