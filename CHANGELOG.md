# Changelog

Each release takes its notes from here: add a section `## <version>` before tagging.

## 0.3.2

- The menu lists the last three compilations and images, each with its size and
  how full a disc it makes.
- The language is chosen in the menu; the Preferences window is gone.

## 0.3.1

- Writing, verifying and checking look the same: the disc and the speed graph
  grow together with the window, with the figures below them.
- Shows the file being written, verified or checked.
- Lists the files that cannot be read back from a burned disc, and saves the
  list. It does so for a disc image too, if its files can be read.
- Needs `pyro` 0.0.5.

## 0.3.0

**New since 0.2.1**

- **Check a disc…** compares a burned disc with the compilation, byte for byte.
  It shows where the laser is, the file being read and the read speed, and lists
  what cannot be read, differs or is missing.
- Draws the write and read-back speed over the disc while burning, and says the
  averages when done.
- Speaks German, French, Russian and Bulgarian as well as English. It follows the
  language of the desktop, or the one chosen in **Preferences…** in the menu.

**Install**

Take `pyro_0.0.4_amd64.deb` from the
[libpyro releases](https://github.com/hsiliev/libpyro/releases). It was rebuilt
under the same version, so reinstall it if you already have 0.0.4. Then install
both:

    sudo apt install --reinstall ./pyro_0.0.4_amd64.deb ./gpyro_0.3.0_all.deb

## 0.2.1

**New since 0.2.0**

- Notices a disc put in while the burn screen is open, without waiting for
  Refresh: it sees the tray close and reads the disc again.
- Keeps a folder's size when its drive is briefly busy, rather than showing it
  as 0 bytes; it measures the folder again a moment later.

**Install**

Take `pyro_0.0.3_amd64.deb` from the
[libpyro releases](https://github.com/hsiliev/libpyro/releases), as it is now:
the package was rebuilt so `pyro` frees a drive's tray it only planned to use,
instead of leaving it locked until the burn screen opens. Then install both:

    sudo apt install --reinstall ./pyro_0.0.3_amd64.deb ./gpyro_0.2.1_all.deb

## 0.2.0

**New since 0.1.0**

- Erases a used CD-RW or DVD-RW before writing it, after asking, instead of
  refusing it.
- Points out in orange a drive buffer that has fallen under 10% while writing.
- Leaves files and folders off the disc, also inside an added folder: untick
  them. A tick inside an unticked folder takes just that, with a dash and a count
  on the folders above. Your own files are not touched.
- Removes what is selected from the list with a bin button or the Delete key.
- On the burn screen, what was already on the disc is violet grey instead of
  looking empty, and coloured squares on the figures say what the colours are.
- Keeps a "=" in names, which 0.1.0 replaced with "_".
- Asks what to do with files already on a disc that was left open: keep them,
  erase the disc first, or show only the new ones.

A compilation saved with something taken off does not open in 0.1.0.

**Install**

Take `pyro_0.0.3_amd64.deb` from the
[libpyro releases](https://github.com/hsiliev/libpyro/releases), as it is now:
an earlier download of the same version lacks what gPyro uses to show bad
sectors, to count the file system and to take the files. Then install both:

    sudo apt install --reinstall ./pyro_0.0.3_amd64.deb ./gpyro_0.2.0_all.deb

## 0.1.0

The first release of gPyro, a disc burning application for Linux Mint 22 or later.

**What it does**

- Collects files and folders for a data disc, by drag and drop or from the header
  bar, as a list, icons or compact tiles.
- Shows the smallest disc that holds the files, from CD to BD XL, on one bar; a
  disc can be picked and kept. The file system counts too.
- Offers to unmount a mounted disc before writing it.
- Burns a compilation or an `.iso` or `.img` image, proposing settings that fit
  the disc, at the slowest speed unless you pick another, and always verifies.
- Shows the burn on a disc: yellow as far as it is written, green as far as it
  is verified, red where sectors are bad, with the laser where it is.
- Saves and opens compilations (`.gpyro`), which the file manager shows with
  gPyro's icon and opens with it.

**Install**

Burning is done by `pyro`, which is a package of its own. Take
`pyro_<version>_amd64.deb`, 0.0.3 or later, from the
[libpyro releases](https://github.com/hsiliev/libpyro/releases) and install both:

    sudo apt install ./pyro_<version>_amd64.deb ./gpyro_0.1.0_all.deb

**Known limits**

- Audio CDs are not offered.
- Blanking and formatting on their own are not offered; a burn does them as needed.
