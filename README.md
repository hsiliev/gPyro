# gPyro

CD, DVD and Blu-ray burning application for Linux Mint (GTK 4), the graphical
front end of [libpyro](https://github.com/hsiliev/libpyro). See `AGENTS.md` for
how it works inside.

![gPyro accepting dropped files, a folder being unticked, and a data CD burning](docs/demo.gif)

Please report problems in the
[issue tracker](https://github.com/hsiliev/gPyro/issues).

## Install

A release attaches a Debian package (`.deb`) to the
[releases](https://github.com/hsiliev/gPyro/releases) page. Install it with:

    sudo apt install ./pyro_<version>_amd64.deb ./gpyro_<version>_all.deb

It adds `gpyro` to the command line and the app menu. Build it yourself with
`packaging/build-deb.sh <version>`. It needs Linux Mint 22 or later (GTK 4.10).

gPyro depends on the `pyro` package, 0.0.3 or later, which does the burning. It is
not in the Mint repositories: take `pyro_<version>_amd64.deb` from the releases of
[libpyro](https://github.com/hsiliev/libpyro) and install both together, as above.

## Run from source

    ./main.py

Needs the system packages `python3-gi` and `gir1.2-gtk-4.0`. gPyro uses the
`pyro` named by `PYRO`, else the one on `PATH`, else
`../libpyro/target/release/pyro`.

## How it works

gPyro opens with an empty data disc. Add files and folders (the two buttons
at the left of the header bar, or drag and drop); they are shown as the tree the disc will have, or, with the buttons above
it, as icons or as a compact list in columns, one folder at a time (double-click
a folder to go into it). The bar below fills with one colour for each thing you
added, moving from disc to disc: CD, DVD, DVD DL, BD, BD DL, BD XL. The smallest that
holds the files is marked; click one to keep it. Drag files over an empty disc and the
drive opens its tray. Name the disc, then burn or save the compilation. On the burn
screen the disc format is chosen to suit the disc; you can change it.

Untick a file or folder to leave it off the disc: it stays listed, struck
through. Ticking something inside an unticked folder ticks just it and the folders
above it; a dash marks a folder that is only partly on the disc. The bin button or
the Delete key takes what is selected off the list. Your files stay where they are.

The arrow button in the header bar saves the compilation (Ctrl+S). The menu has
**New** (Ctrl+N) and **Open…** (Ctrl+O), which opens a saved
`.gpyro` compilation, or an `.iso` or `.img` image to burn. A compilation or
image dropped on an empty disc is opened the same way; once the disc has files,
what you drop is added to it.

Burning starts with the drive (chosen for you if there is only one). gPyro looks
at the disc and, if it can take the job, proposes the settings; if it cannot, it
says why. The speeds `pyro` reports for the disc are a row of buttons, each with
about how long writing takes; the slowest is chosen unless you pick another.
gPyro always reads the disc back; the verification can be cancelled.
The installed package makes `.gpyro` files open with gPyro, under its icon.
While it burns you see a disc: yellow as far as it is written, green as far as it
is verified, red where sectors are bad. A buffer under 10% is pointed out in orange. "Done" takes you back when it has ended.
The kernel does not tell whether a drive writes Blu-ray or DVD+R
discs, so for those `pyro` reports it when the burn starts.

If a disc left open already has files, gPyro asks what to do with them: keep them
beside the new ones, erase the disc first (CD-RW, DVD-RW), or show only the new
ones. A burn overwrites what is on a DVD+RW, DVD-RAM, BD-RE or restricted overwrite
DVD-RW, formatting it if needed. A CD-RW or sequential DVD-RW that is closed, or that
holds something when an image is burned, is erased first, if you agree. A mounted disc is unmounted first, if you agree. Before anything is written, gPyro shows the warning of `pyro` and asks. `pyro`
runs as a separate process, so a crash of the window does not stop a burn.

## Not implemented

- Audio CDs.
- Blanking or formatting on its own.
- Creating, renaming or moving folders inside a compilation.

## Development checks

    for t in tests/test_*.py; do PYTHONPATH=. /usr/bin/python3 "$t"; done
    PYTHONPATH=. /usr/bin/python3 tests/shot.py /tmp/ui    # screenshots; needs a display
    PYTHONPATH=. /usr/bin/python3 tests/gif.py docs/demo.gif   # the README demo; needs a display and ffmpeg

## License

Copyright 2026 Hristo Iliev. Licensed under the Apache License 2.0, see [LICENSE](LICENSE).
