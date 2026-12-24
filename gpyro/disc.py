"""What is in the drive, whether it can take a job, and what to propose.

The rules are those of `check_disc` in libpyro's burn.rs, so that the user
hears of a wrong disc before setting anything.
"""

import math
import os
import re
from dataclasses import dataclass

INFO = re.compile(r"(.+), (blank|appendable|complete|in an unknown state), (\d+) MiB free")
# Rewritten in place, whatever they hold.
OVERWRITABLE = {"DVD-RAM", "DVD-RW (restricted overwrite)", "DVD+RW", "DVD+RW DL",
                "BD-RE"}
# Written in sessions, until closed.
SEQUENTIAL = {"CD-R", "CD-RW", "DVD-R", "DVD-RW (sequential)", "DVD-R DL", "DVD+R",
              "DVD+R DL", "BD-R"}
TEST_WRITE = {"CD-R", "CD-RW", "DVD-R", "DVD-R DL", "DVD-RW (sequential)"}
BLANKABLE = {"CD-RW", "DVD-RW (sequential)"}
# The kinds of disc the kernel reports about, by its row in the drive table.
KERNEL_ROWS = {
    "Can write CD-R": {"CD-R"},
    "Can write CD-RW": {"CD-RW"},
    "Can write DVD-R": {"DVD-R", "DVD-R DL", "DVD-RW (sequential)",
                        "DVD-RW (restricted overwrite)"},
    "Can write DVD-RAM": {"DVD-RAM"},
}


@dataclass
class Disc:
    kind: str
    state: str
    free_mib: int
    interrupted: bool


def parse(info):
    """The disc that `pyro info` told of, or None."""
    lines = info.splitlines()
    match = INFO.fullmatch(lines[0]) if lines else None
    if not match:
        return None
    interrupted = any(line.startswith("A burn was interrupted") for line in lines)
    return Disc(match[1], match[2], int(match[3]), interrupted)


def cannot_write(table, device):
    """The kinds of disc the kernel says the drive does not write."""
    rows = {}
    for line in table.splitlines():
        name, colon, values = line.partition(":")
        if colon:
            rows[name] = values.split()
    name = os.path.basename(device)
    if name not in rows.get("drive name", []):
        return set()
    column = rows["drive name"].index(name)
    return {kind for row, kinds in KERNEL_ROWS.items()
            if rows.get(row, [])[column:column + 1] == ["0"] for kind in kinds}


def problem(disc, *, size, image, cannot):
    """Why the disc cannot take `size` bytes, or None if it can."""
    if disc is None:
        return "Insert a disc that can be written, then look again."
    if disc.kind not in OVERWRITABLE | SEQUENTIAL:
        return f"A {disc.kind} cannot be written."
    if disc.kind in cannot:
        return f"This drive cannot write a {disc.kind}."
    if disc.kind in SEQUENTIAL and (reason := _session_problem(disc, image)):
        return reason
    needed = math.ceil(size / (1 << 20))
    if needed > disc.free_mib:
        return (f"It does not fit: {needed} MiB are needed and the {disc.kind} "
                f"has {disc.free_mib} MiB free.")
    return None


def _session_problem(disc, image):
    """What can be wrong with a disc that is written in sessions."""
    if disc.state not in ("blank", "appendable"):
        hint = "; blank it first (pyro blank)" if disc.kind in BLANKABLE else ""
        return f"The {disc.kind} is closed{hint}."
    if disc.interrupted:
        return "A burn was interrupted on this disc; run `pyro close` first."
    if image and disc.state == "appendable":
        return f"The {disc.kind} already holds data: an image needs a blank disc."
    return None


def best_udf(disc):
    """The UDF version that suits the disc, or None."""
    for prefix, version in (("DVD", "1.02"), ("BD-", "2.50")):
        if disc.kind.startswith(prefix):
            return version
    return None


def can_simulate(disc):
    return disc.kind in TEST_WRITE


def can_keep_open(disc):
    return disc.kind in SEQUENTIAL
