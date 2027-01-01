"""What is in the drive, whether it can take a job, and what to propose.

The rules are those of `check_disc` in libpyro's burn.rs, so that the user
hears of a wrong disc before setting anything.
"""

import math
import os
import re
from dataclasses import dataclass

from gpyro.i18n import _

INFO = re.compile(r"(.+), (blank|appendable|complete|in an unknown state), (\d+) MiB free")
SPEEDS = re.compile(r"Write speeds: ([\d, ]+) kB/s")
# Rewritten in place, whatever they hold.
OVERWRITABLE = {"DVD-RAM", "DVD-RW (restricted overwrite)", "DVD+RW", "DVD+RW DL",
                "BD-RE"}
# Written in sessions, until closed.
SEQUENTIAL = {"CD-R", "CD-RW", "DVD-R", "DVD-RW (sequential)", "DVD-R DL", "DVD+R",
              "DVD+R DL", "BD-R"}
# By the start of a kind's name: the UDF version that suits it, and 1x in kB/s.
FAMILIES = {"CD": (None, 176), "DVD": ("1.02", 1385), "BD-": ("2.50", 4496)}
TEST_WRITE = {"CD-R", "CD-RW", "DVD-R", "DVD-R DL", "DVD-RW (sequential)"}
# Written in sessions, but can be erased: what each holds, in MiB, as an erased
# disc says. A closed one does not tell, so these are the usual sizes.
BLANKABLE = {"CD-RW": 703, "DVD-RW (sequential)": 4489}
# The discs the files are planned for, the smallest first, in bytes.
LADDER = (("CD", 737_280_000), ("DVD", 4_700_372_992), ("DVD DL", 8_547_991_552),
          ("BD", 25_025_314_816), ("BD DL", 50_050_629_632),
          ("BD XL", 100_103_356_416))


def smallest(total):
    """Which of LADDER first holds `total` bytes; the last if none does."""
    return next((i for i, (_, size) in enumerate(LADDER) if total <= size),
                len(LADDER) - 1)


def along(total):
    """How far `total` bytes are on a bar that gives each disc the same width."""
    step = smallest(total)
    low = LADDER[step - 1][1] if step else 0
    return min((step + (total - low) / (LADDER[step][1] - low)) / len(LADDER), 1)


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
    speeds: tuple = ()  # kB/s the drive offers for it; () if it cannot say


def parse(info):
    """The disc that `pyro info` told of, or None."""
    lines = info.splitlines()
    match = INFO.fullmatch(lines[0]) if lines else None
    if not match:
        return None
    interrupted = any(line.startswith("A burn was interrupted") for line in lines)
    return Disc(match[1], match[2], int(match[3]), interrupted, _speeds(lines))


def _speeds(lines):
    found = next(filter(None, map(SPEEDS.fullmatch, lines)), None)
    return tuple(int(speed) for speed in found[1].split(",")) if found else ()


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
        return _("Insert a disc that can be written, then refresh.")
    if disc.kind not in OVERWRITABLE | SEQUENTIAL:
        return _("A {kind} cannot be written.").format(kind=disc.kind)
    if disc.kind in cannot:
        return _("This drive cannot write a {kind}.").format(kind=disc.kind)
    erased = must_blank(disc, image)
    if (disc.kind in SEQUENTIAL and not erased
            and (reason := _session_problem(disc, image))):
        return reason
    needed = math.ceil(size / (1 << 20))
    free = room(disc, image)
    if needed > free and not fits_once_erased(disc, needed, image):
        return _("It does not fit: {needed} MiB are needed and the {kind} has "
                 "{free} MiB free.").format(needed=needed, kind=disc.kind,
                                            free=free)
    return None


def must_blank(disc, image):
    """Whether the disc has to be erased before this job: it is closed or left
    unfinished, or holds something and an image needs all of it."""
    return disc.kind in BLANKABLE and (
        disc.state not in ("blank", "appendable") or disc.interrupted
        or (image and disc.state == "appendable"))


def holds_files(disc, image):
    """Whether the disc has files that a burn of files could keep or hide."""
    return (not image and disc.kind in SEQUENTIAL and disc.state == "appendable"
            and not disc.interrupted)


def fits_once_erased(disc, mib, image):
    return holds_files(disc, image) and mib <= BLANKABLE.get(disc.kind, 0)


def room(disc, image):
    """The MiB the job can use, after the erasing if there is one."""
    return BLANKABLE[disc.kind] if must_blank(disc, image) else disc.free_mib


def _session_problem(disc, image):
    """What can be wrong with a disc that is written in sessions."""
    if disc.state not in ("blank", "appendable"):
        return _("The {kind} is closed.").format(kind=disc.kind)
    if disc.interrupted:
        return _("A burn was interrupted on this disc; run `pyro close` first.")
    if image and disc.state == "appendable":
        return _("The {kind} already holds data: an image needs a blank disc."
                 ).format(kind=disc.kind)
    return None


def _family(disc):
    return next((values for prefix, values in FAMILIES.items()
                 if disc.kind.startswith(prefix)), (None, 0))


def single_speed(disc):
    """1x of the disc's kind, in kB/s."""
    return _family(disc)[1]


def best_udf(disc):
    """The UDF version that suits the disc, or None."""
    return _family(disc)[0]


def planned_udf(total):
    """The UDF version of the smallest disc for `total` bytes, or None."""
    kind = LADDER[smallest(total)][0].split()[0]
    return best_udf(Disc("BD-R" if kind == "BD" else kind, "", 0, False))


def writable(disc):
    """Whether something can still be written to it."""
    return (disc is not None and disc.kind in OVERWRITABLE | SEQUENTIAL
            and (disc.kind in OVERWRITABLE
                 or disc.state in ("blank", "appendable")))


def describe(disc, free):
    """The disc in words; `free` is its free space as text."""
    return _description(disc).format(kind=disc.kind, free=free)


def _description(disc):
    if disc.state == "blank":
        return _("Blank {kind}, {free} free")
    if disc.state == "in an unknown state":
        return _("{kind} in an unknown state")
    if disc.state == "complete" and disc.kind in SEQUENTIAL:
        return _("Closed {kind}")
    if disc.kind in OVERWRITABLE:
        # A new burn starts at the beginning: all of it is there, and all goes.
        return _("{kind} with files on it, which will be erased. It holds {free}")
    return _("{kind} with files on it, {free} free")


def left(seconds, done, total):
    """How long the rest takes if it goes on as `done` of `total` did."""
    if done * 50 < total or not seconds:
        return "–"  # too early to tell
    rest = seconds * (total - done) / done
    if rest < 60:
        return _("under 1 min")
    return _("{minutes} min").format(minutes=math.ceil(rest / 60))


def speed_choices(disc, size):
    """[(kB/s, "4x", "11 min")] for writing `size` bytes, the slowest first."""
    single = single_speed(disc)
    choices = {}
    for speed in sorted(disc.speeds or [single]):
        label = f"{round(speed / single, 1):g}x"
        minutes = max(1, round(size / (speed * 1000) / 60))
        time = _("{minutes} min").format(minutes=minutes)
        choices.setdefault(label, (speed, label, time))
    return list(choices.values())


def can_simulate(disc):
    return disc.kind in TEST_WRITE


def can_keep_open(disc):
    return disc.kind in SEQUENTIAL
