"""Whether a drive has a disc ready to read, by the kernel's cheap status.

No GTK and no pyro: the burn page polls this to notice that a disc was put in
and the tray closed, then reads the disc itself with pyro. Opening the device
without blocking only asks the kernel; it does not spin the drive up, mount
anything, or get in the way of a burn.
"""

import fcntl
import os

# From <linux/cdrom.h>: the ioctl, and the one status that means a disc is in
# and the drive is ready to be read.
CDROM_DRIVE_STATUS = 0x5326
CDS_DISC_OK = 4


def status(device):
    """The kernel's drive status for `device`, an int of <linux/cdrom.h>, or
    None if it cannot be asked now: no such device, not an optical drive, or
    busy (pyro has it)."""
    try:
        descriptor = os.open(device, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        return fcntl.ioctl(descriptor, CDROM_DRIVE_STATUS, 0)
    except OSError:
        return None
    finally:
        os.close(descriptor)
