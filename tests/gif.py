"""An animated demo for the README, with made-up data: files dropped in, a
folder unticked, a data CD burned and then checked. Needs a display and ffmpeg.

usage: PYTHONPATH=. /usr/bin/python3 tests/gif.py docs/demo.gif
"""
import locale
import os
import subprocess
import sys
import tempfile

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gio, GLib, Graphene, Gtk  # noqa: E402

from gpyro import media, mounts, rate  # noqa: E402
from gpyro.app import Application  # noqa: E402

FPS = 6
WIDTH = 600  # the GIF is scaled to this; the window is drawn larger
HEIGHT = 760  # of the window: room for the disc and the graph
# A burn of minutes is shown in seconds: the speeds are timed as if it were not.
TIMELAPSE = 150

# Stands in for pyro: a made-up drive with a blank CD, a short burn and a check.
PYRO = r"""#!/bin/sh
case "$*" in
--version) echo 'pyro 0.0.5';;
drives) echo '/dev/sr0  ATAPI iHBS112 2';;
*info) echo 'ATAPI iHBS112 2'
   if [ -e "$0.burned" ]; then echo 'CD-R, complete, 0 MiB free'
   else echo 'CD-R, blank, 703 MiB free'; fi
   echo 'Write speeds: 706, 1764, 3528 kB/s';;
iso*) exit 2;;  # cannot say the image size: the files' own sizes are used
*" check "*)
   printf '\nfile: Holiday photos/beach.jpg\n'
   printf '\rreading  12%%  sector 30000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/beach.jpg\n'
   printf '\rreading  27%%  sector 70000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/beach.jpg\n'
   printf '\rreading  45%%  sector 118000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/harbour.jpg\n'
   printf '\rreading  60%%  sector 158000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/harbour.jpg\n'
   printf '\rreading  74%%  sector 195000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/Day 2/museum.jpg\n'
   printf '\rreading  88%%  sector 232000/264000'; sleep 0.6
   printf '\nfile: Holiday photos/Day 2/museum.jpg\n'
   printf '\rreading  99%%  sector 262000/264000'
   printf '\nfile: notes.txt\n'
   printf '\rreading 100%%  sector 264000/264000\n'
   printf '4 of 4 files match.\nThe disc holds what was given.\n';;
*)
   printf '\nfile: Holiday photos/beach.jpg\n' >&2
   printf '\rwriting  13%%  buffer  95%%  sector 22000/264000' >&2; sleep 0.6
   printf '\rwriting  25%%  buffer  96%%  sector 52000/264000' >&2; sleep 0.6
   printf '\nfile: Holiday photos/harbour.jpg\n' >&2
   printf '\rwriting  37%%  buffer  97%%  sector 84000/264000' >&2; sleep 0.6
   printf '\rwriting  49%%  buffer  95%%  sector 118000/264000' >&2; sleep 0.6
   printf '\rwriting  61%%  buffer  96%%  sector 154000/264000' >&2; sleep 0.6
   printf '\nfile: Holiday photos/Day 2/museum.jpg\n' >&2
   printf '\rwriting  73%%  buffer  97%%  sector 191000/264000' >&2; sleep 0.6
   printf '\rwriting  85%%  buffer  95%%  sector 228000/264000' >&2; sleep 0.6
   printf '\rwriting  99%%  buffer  96%%  sector 262000/264000' >&2; sleep 0.6
   printf '\nclosing...\nVerifying...\n' >&2; sleep 0.25
   printf '\nfile: Holiday photos/beach.jpg\n' >&2
   printf '\rverifying  12%%  sector 30000/264000' >&2; sleep 0.6
   printf '\rverifying  27%%  sector 70000/264000' >&2; sleep 0.6
   printf '\nfile: Holiday photos/harbour.jpg\n' >&2
   printf '\rverifying  43%%  sector 113000/264000' >&2; sleep 0.6
   printf '\rverifying  60%%  sector 158000/264000' >&2; sleep 0.6
   printf '\nfile: Holiday photos/Day 2/museum.jpg\n' >&2
   printf '\rverifying  78%%  sector 205000/264000' >&2; sleep 0.6
   printf '\rverifying  96%%  sector 252000/264000' >&2; sleep 0.6
   touch "$0.burned"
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
    # writing, then verifying, with the speed drawn below the disc
    yield from until(lambda: not burn.busy, 150)
    yield from hold(12)  # burned and verified, with the average speeds
    burn.done.emit("clicked")
    yield from hold(5)  # back at the files
    page.check.emit("clicked")
    yield from until(lambda: window.page is not page
                     and window.page.start.get_sensitive())
    yield from hold(7)
    check = window.page
    check.start.emit("clicked")
    yield from until(lambda: not check.busy)  # the laser, and each file
    yield from hold(14)  # the disc matches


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
                    f"{frames_dir}/f%04d.png", "-vf", f"{scale},palettegen=stats_mode=diff",
                    palette], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i",
                    f"{frames_dir}/f%04d.png", "-i", palette, "-lavfi",
                    f"{scale}[x];[x][1:v]paletteuse="
                    "dither=none:diff_mode=rectangle", "-loop", "0", out],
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
        os.environ.update(XDG_CONFIG_HOME=data, LANGUAGE="", LC_ALL="C.UTF-8")
        locale.setlocale(locale.LC_ALL, "C.UTF-8")  # points in the sizes
        see = rate.Meter.see
        rate.Meter.see = lambda meter, sector, now: see(meter, sector,
                                                        now * TIMELAPSE)
        app = Application()
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)

        def activated(_app):
            Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
            window = app.get_windows()[0]
            window.set_default_size(window.get_default_size()[0], HEIGHT)
            window._gif_data = data
            window._gif_done = lambda: (assemble(frames, out), window.destroy())
            record(window, frames)

        app.connect_after("activate", activated)
        app.run([])


if __name__ == "__main__":
    main(sys.argv[1])
