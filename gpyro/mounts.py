"""Whether the disc in a drive is mounted, and unmounting it; no GTK."""

import re

from gi.repository import Gio, GLib

TABLE = "/proc/self/mounts"


def point(device):
    """Where the disc of `device` is mounted, or None."""
    try:
        with open(TABLE, encoding="utf-8", errors="surrogateescape") as table:
            lines = table.read().splitlines()
    except OSError:
        return None
    for line in lines:
        source, _, rest = line.partition(" ")
        if source == device:
            # A space and the like are written as \040.
            return re.sub(r"\\([0-7]{3})", lambda code: chr(int(code[1], 8)),
                          rest.split(" ")[0])
    return None


def unmount(where, on_done):
    """Unmount what is at `where`; on_done("") when done, else on_done(why)."""
    def finished(mount, result):
        try:
            mount.unmount_with_operation_finish(result)
        except GLib.Error as error:
            on_done(error.message)
            return
        on_done("")

    try:
        mount = Gio.File.new_for_path(where).find_enclosing_mount(None)
    except GLib.Error as error:
        on_done(error.message)
        return
    mount.unmount_with_operation(Gio.MountUnmountFlags.NONE, None, None, finished)
