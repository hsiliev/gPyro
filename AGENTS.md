# AGENTS.md

Notes for AI coding agents (and people) continuing work on gPyro. User-facing docs are in
`README.md`. This file describes the code as it is; when behaviour changes, update it.

## What it is

A GTK 4 disc burning application for Linux Mint, written in Python: the graphical front end
of libpyro. It ships as a `.deb`. License: Apache 2.0. The layout follows the owner's sibling
projects `../gInlay` and `../gatalog` (those use GTK 3; gPyro uses GTK 4).

## Commands

Use the system Python (`/usr/bin/python3`): the GTK bindings come from distro packages
(`python3-gi`, `gir1.2-gtk-4.0`).

    ./main.py                                                 # run
    PYTHONPATH=. /usr/bin/python3 tests/test_pyro.py          # one test file
    PYTHONPATH=. /usr/bin/python3 tests/test_image.py         # ticks against real images
    for t in tests/test_*.py; do PYTHONPATH=. /usr/bin/python3 "$t"; done   # what CI runs
    PYTHONPATH=. /usr/bin/python3 tests/shot.py /tmp/ui       # screenshots; needs a display
    packaging/build-deb.sh 0.0.0                              # note: deletes ./build first

Tests use shell scripts in place of `pyro` and touch no drive. One test builds an image with
the real `pyro` and is skipped without it, as is `test_image.py`, which also
needs `isoinfo`; CI has neither. The window tests are skipped without a display; CI
runs them under `xvfb-run`. They drive an unshown window and answer the dialogs themselves,
so `window.close()` does nothing there: emit `close-request`.

**A test must not put a window on the screen**: the owner works on the machine meanwhile.
Import `tests.hidden` before Gtk; it starts `gtk4-broadwayd` and uses that display.

## Quality

The owner's tools are in `~/workspace`: `crapper` (keep every function under CRAP 10), `dryer`
(no duplicate at 0.8 or above) and `mutator` (kill the survivors). Coverage needs a virtual
environment that sees the system GTK bindings (`.venv`, ignored by git):

    /usr/bin/python3 -m venv --system-site-packages .venv
    ~/workspace/crapper/crapper
    ~/workspace/dryer/dryer --threshold 0.8 gpyro tests
    ~/workspace/mutator/mutator --test-command "env PYTHONPATH=. timeout 60 $PWD/.venv/bin/python -m unittest discover -s ." gpyro

mutator skips mutants on lines that coverage does not mark, which includes the later lines of
a statement that spans several. Those have not been run.

## Glossary

| Term | Meaning |
|---|---|
| Compilation | What goes on a data disc: a disc name and entries; saved as `.gpyro` |
| Entry | One file or folder of this computer (`source`) and its name on the disc (`target`) |
| Image | A finished disc file (`.iso`, `.img`), written as it is |
| Job | One running `pyro` command |
| Question | `pyro` asking for a "yes" before it destroys data |
| Verify | Reading the disc back and comparing it with what was sent |

## Layout

| File | Contents |
|---|---|
| `main.py` | Entry point |
| `gpyro/app.py` | `Gtk.Application`, menu actions, icon |
| `gpyro/i18n.py` | The language in use and `_()`; follows the desktop's locale unless one is chosen; no GTK |
| `gpyro/translations.py` | German, French, Russian and Bulgarian, keyed by the English text |
| `gpyro/config.py` | Saved settings, `~/.config/gpyro/settings.json`: the language and the files used last; no GTK |
| `gpyro/recent.py` | The compilations and images last saved or opened, with the sizes last counted, and the disc they fill; no GTK |
| `gpyro/menu.py` | The header's menu: New, Open, the recent files, language (`app.language`), About, Quit. A popover of its own, not a menu model; made anew on a change of language |
| `gpyro/window.py` | Main window: the compilation with the burn page over it; New, Open and the recent files; unsaved and busy guards; what a drop on an empty compilation does (`open_dropped`) |
| `gpyro/editor.py` | Files and folders of a data disc |
| `gpyro/tree.py` | The rows of the editor's tree; what is below a folder is read from disk when it is opened. The "on the disc" tick box of rows and tiles |
| `gpyro/grid.py` | The same files as tiles, big or compact, one folder at a time. The view chosen lives in `window.view`, for one run; it is not saved |
| `gpyro/hint.py` | The empty compilation: the drive, whose tray opens while files are dragged over |
| `gpyro/drive.py` | Draws the drive from the icon, moving the parts it names `tray`, `shadow` and `ground`: keep those ids |
| `gpyro/fit.py` | Below the files: the bar, the discs under it, and whether the files fit |
| `gpyro/gauge.py` | The bar, one colour of the icon for each item; the same colours mark the items in the list |
| `gpyro/speeds.py` | The speeds as a row of buttons with the time each takes |
| `gpyro/buffer.py` | When a low buffer is pointed out; no GTK |
| `gpyro/spiral.py` | The disc of a burn, drawn with cairo: what was there before, written, verified and bad sectors; the figures below carry its colours |
| `gpyro/graph.py` | Speed over the disc below the spiral, writing and reading back, drawn with cairo |
| `gpyro/rate.py` | Speed from the sectors of pyro's progress lines; no GTK |
| `gpyro/drivepage.py` | What the burn and check pages share: the drive, reading its disc, watching for another |
| `gpyro/passview.py` | What both show of a pass over the disc: disc and graph (3 to 2 of the height left), four figures, the file at the laser, the files with problems |
| `gpyro/checkpage.py` | Compares a burned disc with the files of a compilation |
| `gpyro/burn.py` | Drive, then proposed settings; in their place the progress of a burn |
| `gpyro/disc.py` | What is in the drive, whether it can take a job, what to propose; no GTK |
| `gpyro/dialogs.py` | Questions and errors in Mint 27's layout (GTK 4's `AlertDialog` still has the old one); file dialogs and drops |
| `gpyro/compilation.py` | The compilation model and `.gpyro` files |
| `gpyro/mounts.py` | Whether the disc of a drive is mounted, and unmounting it; no GTK. Burn asks first |
| `gpyro/media.py` | The kernel's cheap drive status (a `CDROM_DRIVE_STATUS` ioctl); no GTK, no pyro. Only tells the burn page that the disc changed, so it reads it again with pyro |
| `gpyro/pyro.py` | Runs the `pyro` program and reads what it prints |
| `gpyro/icons/` | Application icon, in a `hicolor` tree (GTK 4 needs one): hand-drawn, in the colours of the sibling projects |
| `packaging/` | `.deb` build script, control file, desktop entry |
| `.github/workflows/` | `tests.yml` (push and PR), `release.yml` (a `v*` tag builds the `.deb` and attaches it to a release) |
| `docs/demo.gif` | The README's animation — files dropped in, a folder unticked, a data CD burned and checked; made with `tests/gif.py` (needs a display and ffmpeg). `tests/shot.py` still makes the per-page screenshots |

## Design rules

- **No burning code here.** Drive and disc work belongs in libpyro, a separate repository
  with its own `AGENTS.md`; read it before changing anything there.
- **Plain GTK 4**, no libadwaita, no `.ui` files. Lowest GTK is 4.10 (`Gtk.FileDialog`): Mint 22 or later.
- **`compilation.py` has no GTK imports.** Keep it that way.
- **Keep the GUI responsive**: run `pyro` and walk folders off the main loop (`pyro drives`
  is the exception, it only reads sysfs). Only touch widgets from the main loop.
- **Do not write to, blank or format a physical disc** without asking the owner first.
- Before a hardware test, ask the owner to check the trays: of their drives only the ATAPI
  iHBS112 closes its tray by itself; the others have to be pushed in.

## libpyro

libpyro (`git@github.com:hsiliev/libpyro.git`, expected at `../libpyro`) is a
Rust library with the command line tool `pyro`. It talks to drives with its own
MMC commands.

gPyro runs `pyro` as a separate process, so a crash of the window does not stop
the writing. It is found as `$PYRO`, else `pyro` on `PATH`, else
`../libpyro/target/release/pyro` (`cargo build --release` there).

gPyro needs `pyro` 0.0.5 or later (`pyro.NEEDED`, and `Depends` in `packaging/control`):
it asks `--version` before listing drives.

`pyro` has no machine readable output, so `pyro.py` depends on its text. The
sources are `pyro/src/app.rs`, `args.rs` and `run.rs` in libpyro:

- `drives` prints `DEVICE  VENDOR MODEL FIRMWARE` to stdout; `-d DEV info`
  prints the drive on the first line, then the disc.
- `burn` writes everything to stderr. Progress is
  `\rwriting NN%  buffer NN%  sector D/T`, then `\rverifying NN%  sector D/T`.
  Neither ends its line. `bad sectors FIRST COUNT` is a line of its own, and
  `Writing from sector N.` comes before a session that is added.
- With `--each`, burn and check print `file: PATH` as a file is reached, and
  `unreadable: PATH`, `differs: PATH` (check also `missing:` and `only on the
  disc:`) for a problem. Bad sectors with no file are `<kind> structure`, or
  `<kind> sectors FIRST COUNT` if the image's files could not be read.
  `passview.LISTED` reads them all.
- Before destroying data it asks `Type yes to continue:` and reads stdin. gPyro
  shows the lines before it in a dialog and answers only what the user chose.
  Do not replace this with `-y`.
  The one exception to asking is the burn after an erase (see Erasing).
- Errors are lines starting `pyro: `. Exit status: 0 done, 1 failed, 2 wrong
  usage.
- SIGINT ends a burn safely and unlocks the tray.
- Files are passed as `--map SOURCE /TARGET`, three arguments each, so that
  nothing in a name is read as anything but the name.

## Translations

Every text a user reads goes through `i18n._`, at the time it is shown, with
`str.format` for what varies; never build the key. Add it to all four catalogues:
`tests/test_i18n.py` fails if one lacks a text, has one no longer used, or changes a
placeholder. `_` is the translator, so never use it as a throwaway where `_()` is
called (the same test checks). A text kept in a constant is listed in the test's
`NAMED`. What `pyro` prints stays English, and is matched in English.

A change of language rebuilds the compilation page, and a burn page still at its
settings; one that is burning or shows its result is left as it is. Rows opened in
the tree close. GTK's own texts and `GLib.format_size` follow the desktop's locale,
not the choice. The translations have not been reviewed by native speakers.

## Compilation files

`.gpyro` files are JSON:

```json
{"version": 4, "volume": "DATA",
 "entries": [{"source": "/home/me/photos", "target": "photos",
              "left_out": ["2019/raw"], "off": true, "removed": ["tmp"]}]}
```

Every target is a name in the root folder of the disc. `left_out` names the unticked files
and folders inside the source; `off` is the entry itself unticked; `removed` names those
deleted from the list, which no tick brings back. All of them stay off the disc. Ticking
inside an unticked folder leaves out what else is on the way there, by name (`Entry.tick`),
so a file added to such a folder later is included. A file is saved with the lowest version
that says it all: 4 for `off` or `removed`, 3 for `left_out`, else 2, which 0.1.0 opens. A
change of the format needs a new `version`, and old files should still load: version 1 also
had `udf`, which is ignored.

`pyro` cannot exclude, so `Compilation.arguments` lists the rest of such a folder piece by
piece, and gives an empty temporary folder for one with nothing left in it. Only the folders
above something left out are expanded, but one with many thousands of files could exceed the
system's limit on arguments.

## Planning for a disc

The editor reads no drive. Folder sizes are counted off the main loop (`size_of`), which
raises if a folder cannot be read through (a busy removable drive, say) rather than returning
too small a total; the editor then leaves the row at "…" and tries again with a short backoff,
so a momentary failure is never cached as `0`. The files are planned for the smallest disc of
`disc.LADDER` (CD to BD XL) that holds them; a disc clicked under the bar is kept until clicked again.
The bar runs through all six discs, each a sixth of its width (`disc.along`), so it is not
to scale. An empty compilation starts at CD. "Burn…" is off while the files are too big
for the disc marked. The burn page checks the real disc. Whether `pyro` can burn a BD XL
is unknown.

## Burn page

The order is: drive (preselected only when there is one), then the disc is read with
`pyro info`, then `disc.problem` either says why it cannot take the job or the settings are
shown, proposed to fit the disc. While the page is up and no burn is running, it polls the
kernel's cheap drive status (`media.status`, every `drivepage.POLL_MS`); when that changes — a disc
put in and the tray closed, or one taken out — it reads the disc again with `pyro`, so the
user need not press Refresh. The disc is still identified only by `pyro`. The poll stops once
the page is left (`_watch_media` returns False when the page has no root). `disc.py` mirrors `check_disc` and the size check of
libpyro's `burn.rs`: change them together.

The editor and the burn page compare the size of the image, not of the files:
`pyro iso --size` says it, without reading the files, for the disc format in question
(`pyro.image_size`). A `pyro` without that option leaves the size of the files. The check is
a courtesy: `pyro burn` itself refuses, before writing anything, what does not fit, and the
files or the disc may differ from what was measured.

`pyro` does not report what a drive can write. `/proc/sys/dev/cdrom/info` covers CD-R, CD-RW,
DVD-R and DVD-RAM only; for the rest `pyro` fails at the burn.

Settled by the owner: the write speed is preselected to the slowest whenever a disc is read
and is never remembered; the user may pick a faster one of the `Write speeds:` of `pyro info`
(1x of the kind if none). A real write is always verified (never `--no-verify`). Verification
can be cancelled (SIGINT), which leaves a written disc.

The disc format belongs to this page, not to the compilation: CD gets ISO 9660 alone, DVD adds
UDF 1.02, Blu-ray adds UDF 2.50. A choice made by hand is kept.

After "Burn" the disc takes the place of the settings, and stays when the burn has
ended: "Done" leaves for the compilation, or after an image for an empty one unless
the compilation is not saved; Back returns to the settings. "No" to `pyro`'s question
returns to the settings at once. The distance of a sector from the hub is drawn to
scale by area, the turns and the angle are not.

`python3-gi-cairo` is needed to draw it.

A buffer under 10% while writing is pointed out in orange: its figure, a ring around the
laser, and the line under the headline. Not while it first fills (until over 80%) or in the
last 1% of the disc; it stays 3 seconds at the lowest value seen (`buffer.Watch`). It is only
as fine as `pyro`'s progress lines, one for each thousandth of the disc.

The speed is not reported by `pyro`: `rate.Meter` times its progress lines, taking
a reading no sooner than `rate.GAP` after the last, as lines arrive in bunches. So
it includes the drive's buffer, mostly at the start. The average is of the whole
pass and is said when the burn succeeds; a test write has none.

## Checking a disc

"Check a disc…" compares the disc with what "Burn" would send: `pyro check --each
--map`. Its
results are on stdout and the rest on stderr, read merged. It exits 1 both for a disc
that differs and on an error: the `N of M files match.` line tells them apart. Files
only on the disc are listed but do not fail it, as a disc of several sessions keeps
older files. Tried against an image and stand-ins, not yet against a disc.

The check page shows the same view as a burn (`passview`), its disc and graph
along the data read rather than the disc's sectors, from `reading NN%  sector D/T`.
The file being read is a quiet line under the figures. Problems so far are listed
below it, and disc and graph get lower for them; no room is kept while there are
none. Files only on the disc are added to the list when the check ends. "Save
list…" saves what is listed. While writing, the file named is the one being sent
to the drive, a little ahead of the laser.

## Files already on the disc

For files (not an image) on an appendable disc written in sessions (`disc.holds_files`),
"Burn" first asks, with `dialogs.pick`: keep them (`pyro burn --append`; same names are
replaced, UDF only if the format has it), erase first (CD-RW, DVD-RW) or show only the new
ones. The choice answers `pyro`'s own question, unless it warns that UDF would be lost.
A test write asks nothing. Appending to an overwritable disc (DVD+RW, BD-RE) is not offered:
it is overwritten. Appending has been tried only against stand-ins.

## Erasing

A burn overwrites and formats overwritable discs by itself. A CD-RW or sequential DVD-RW is
erased by gPyro when `disc.must_blank` says so: it runs `pyro blank`, whose question becomes
the one dialog ("Erase this disc?"), then `pyro burn`, and answers that one with the same yes.
The blank is quick, but full for a DVD-RW to be left open. It cannot be cancelled. A closed
disc does not tell its size, so the fit is checked against `disc.BLANKABLE` before erasing;
`pyro burn` may still refuse a smaller one after it has been erased.

## Packaging

`packaging/build-deb.sh` makes `gpyro_<version>_all.deb`: the code in `/usr/lib/gpyro`, a
launcher in `/usr/bin`, the desktop entry, the `.gpyro` file type and the icon. The version comes from the tag.

Release notes come from `CHANGELOG.md` (`packaging/notes.sh`): add the version's section
before its tag, or the release fails.

**A release includes a new `docs/demo.gif`**: before the tag, remake it, look through its
frames and commit it, so the README shows what is being released:

    PYTHONPATH=. LC_ALL=C.UTF-8 LANGUAGE= /usr/bin/python3 tests/gif.py docs/demo.gif

**`pyro` is a package of its own** (the owner's choice), built by `packaging/build-deb.sh`
of libpyro and attached to its releases from 0.0.3. `control` `Depends` on it from
`pyro.NEEDED` up. No package repository holds either, so both files are installed
together.

## Current limits and known gaps

- The owner has burned a DVD with the application and it worked. CD and Blu-ray burns
  from it have not been reported.
- Audio CDs are not offered, nor blanking or formatting on their
  own, though `pyro` can do them all.

- A compilation cannot create, rename or move folders on the disc.

## Conventions

- Keep code compact and dependency-light, matching the surrounding style. Only distribution
  packages.
- Add or extend a `tests/test_*.py` script for new logic. Test what a user would see.
- Code, icons and text must be original or under a licence compatible with Apache 2.0.
- Use made-up data in screenshots and tests.
