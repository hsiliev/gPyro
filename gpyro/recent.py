"""The compilations and images last saved or opened, kept in the settings.

Each is {"path": …, "sizes": […]}: the bytes of each thing ticked for the disc,
as last counted, so that the menu reads none of the files. No GTK.
"""

import os

from gpyro import config, disc

SHOWN = 3
KEPT = 10  # some may be gone for a while


def _entries():
    found = config.load().get("recent")
    return [entry for entry in found if _valid(entry)] \
        if isinstance(found, list) else []


def _valid(entry):
    return isinstance(entry, dict) and isinstance(entry.get("path"), str)


def _sizes(entry):
    sizes = entry.get("sizes")
    if isinstance(sizes, list) and all(
            type(size) is int and size >= 0 for size in sizes):
        return sizes
    return []


def _save(entries):
    settings = config.load()
    settings["recent"] = entries[:KEPT]
    try:
        config.save(settings)
    except OSError:
        pass  # the list is only a convenience


def opened(path, sizes=None):
    """`path` was saved or opened: it comes first. Without `sizes`, those
    counted before stand."""
    entries = _entries()
    old = next((entry for entry in entries if entry["path"] == path), {})
    new = {"path": path, "sizes": _sizes(old) if sizes is None else sizes}
    _save([new] + [entry for entry in entries if entry is not old])


def measured(path, sizes):
    """The files of `path` have been counted; it keeps its place."""
    entries = _entries()
    for entry in entries:
        if entry["path"] == path and entry.get("sizes") != sizes:
            entry["sizes"] = sizes
            _save(entries)


def listed():
    """[(path, sizes)] of the last files that are still there."""
    return [(entry["path"], _sizes(entry)) for entry in _entries()
            if os.path.isfile(entry["path"])][:SHOWN]


def fill(sizes):
    """(the smallest disc that holds them, what share of it each takes). With
    too much for any disc the name is None, and the shares are of the whole."""
    total = sum(sizes)
    name, capacity = disc.LADDER[disc.smallest(total)]
    if total > capacity:
        name, capacity = None, total
    return name, [size / capacity for size in sizes]
