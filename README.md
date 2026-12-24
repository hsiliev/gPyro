# gPyro

CD, DVD and Blu-ray burning application for Linux Mint (GTK 4), the graphical
front end of [libpyro](https://github.com/hsiliev/libpyro). See `AGENTS.md` for
how it works inside.

![gPyro editing a data disc, with sample data](docs/screenshot.png)

## Install

A release attaches a Debian package (`.deb`) to the
[releases](https://github.com/hsiliev/gPyro/releases) page. Install it with:

    sudo apt install ./gpyro_<version>_all.deb

It adds `gpyro` to the command line and the app menu. Build it yourself with
`packaging/build-deb.sh <version>`. It needs Linux Mint 22 or later (GTK 4.10).

The package does not contain `pyro`, which does the burning. There is no `pyro`
package yet: build it from libpyro and put it on `PATH`:

    cargo build --release
    sudo install target/release/pyro /usr/local/bin/

## Run from source

    ./main.py

Needs the system packages `python3-gi` and `gir1.2-gtk-4.0`. gPyro uses the
`pyro` named by `PYRO`, else the one on `PATH`, else
`../libpyro/target/release/pyro`.

## How it works

gPyro opens on a start screen with three choices:

- **New data disk**: add files and folders (buttons or drag and drop), name the
  disc, then burn or save the compilation. On the burn screen the disc format
  is chosen to suit the disc in the drive; you can change it.
- **Load compilation**: open a saved `.gpyro` file.
- **Burn image**: write an `.iso` or `.img` file.

Before anything is written, gPyro shows the warning of `pyro` and asks. `pyro`
runs as a separate process, so a crash of the window does not stop a burn.

## Not implemented

- Audio CDs, appending to a disc, blanking and formatting.
- Creating, renaming or moving folders inside a compilation.

## Development checks

    for t in tests/test_*.py; do PYTHONPATH=. /usr/bin/python3 "$t"; done
    PYTHONPATH=. /usr/bin/python3 tests/shot.py /tmp/ui    # screenshots; needs a display

## License

Copyright 2026 Hristo Iliev. Licensed under the Apache License 2.0, see [LICENSE](LICENSE).
