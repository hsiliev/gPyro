# gPyro

CD, DVD and Blu-ray burning application for Linux Mint (GTK 4), the graphical
front end of [libpyro](https://github.com/hsiliev/libpyro). See `AGENTS.md` for
how it works inside.

<p align="center">
  <img src="docs/demo.gif" alt="gPyro accepting dropped files, a folder being unticked, and a data CD burned and then checked">
</p>

Please report problems in the
[issue tracker](https://github.com/hsiliev/gPyro/issues).

## Install

A release attaches a Debian package (`.deb`) to the
[releases](https://github.com/hsiliev/gPyro/releases) page. Install it with:

    sudo apt install ./pyro_<version>_amd64.deb ./gpyro_<version>_all.deb

It adds `gpyro` to the command line and the app menu. Build it yourself with
`packaging/build-deb.sh <version>`. It needs Linux Mint 22 or later (GTK 4.10).

gPyro depends on the `pyro` package, 0.0.5 or later, which does the burning. It is
not in the Mint repositories: take `pyro_<version>_amd64.deb` from the releases of
[libpyro](https://github.com/hsiliev/libpyro) and install both together, as above.

## Run from source

    ./main.py

Needs the system packages `python3-gi` and `gir1.2-gtk-4.0`. gPyro uses the
`pyro` named by `PYRO`, else the one on `PATH`, else
`../libpyro/target/release/pyro`.

## How it works

gPyro opens on an empty data disc. Add files and folders by dragging them in or
with the two buttons in the header bar; they show as the tree the disc will have,
or as icons or a compact list. Untick anything to leave it off the disc without
removing it, and the bar below marks the smallest disc that holds what is ticked,
from CD to BD XL. Name the disc, then **Burn…**, or save the setup as a `.gpyro`
compilation to open later.

Burning asks for the drive, reads the disc, and either proposes settings that fit
it or says why it cannot. Pick a write speed and burn: gPyro always reads the disc
back to verify, drawing the disc as it fills — written, verified, and any bad
sectors — with the speed below it, the file it is at, and a list of the files that
cannot be read back. If the disc already holds files, or must be unmounted or erased first,
gPyro asks before writing anything. The burning itself is done by `pyro` in a
separate process, so a crash of the window cannot ruin a disc.

**Check a disc…** compares a burned disc with the files of the compilation, byte
for byte, and lists what cannot be read, differs or is missing.

The menu also offers the last three compilations and images, each with its size
and how full a disc it makes.

**New**, **Open…**, and dropping a `.gpyro`, `.iso` or `.img` file all do what you
would expect; the installed package also opens `.gpyro` files with gPyro.

## Languages

English, German, French, Russian and Bulgarian. gPyro follows the language of the
desktop; **Language** in the menu picks another, at once. What `pyro`
itself says, and the parts GTK draws (file dialogs, sizes, the About window), are
not changed by that choice.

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
