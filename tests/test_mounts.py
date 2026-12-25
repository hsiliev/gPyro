import tempfile
import unittest
from unittest import mock

from gi.repository import Gio, GLib

from gpyro import mounts

TABLE = ("proc /proc proc rw 0 0\n"
         "/dev/sr1 /media/me/OTHER iso9660 ro 0 0\n"
         "/dev/sr0 /media/me/My\\040Disc udf ro 0 0\n")


class PointTest(unittest.TestCase):
    def point(self, device):
        with tempfile.NamedTemporaryFile("w") as table:
            table.write(TABLE)
            table.flush()
            with mock.patch.object(mounts, "TABLE", table.name):
                return mounts.point(device)

    def test_where_the_disc_of_a_drive_is_mounted(self):
        self.assertEqual(self.point("/dev/sr0"), "/media/me/My Disc")
        self.assertIsNone(self.point("/dev/sr2"))

    def test_without_the_table_nothing_is_mounted(self):
        with mock.patch.object(mounts, "TABLE", "/nonexistent"):
            self.assertIsNone(mounts.point("/dev/sr0"))


class UnmountTest(unittest.TestCase):
    def unmount(self, failure=None):
        mount, said = mock.Mock(), []
        mount.unmount_with_operation.side_effect = \
            lambda flags, operation, cancel, done: done(mount, "result")
        mount.unmount_with_operation_finish.side_effect = failure
        found = mock.Mock(**{"find_enclosing_mount.return_value": mount})
        with mock.patch.object(Gio.File, "new_for_path", return_value=found):
            mounts.unmount("/media/me/D", said.append)
        return said

    def test_it_says_nothing_when_done_and_why_when_not(self):
        self.assertEqual(self.unmount(), [""])
        self.assertEqual(self.unmount(GLib.Error("target is busy")),
                         ["target is busy"])

    def test_what_is_not_mounted_is_said(self):
        said = []
        mounts.unmount("/nonexistent/disc", said.append)
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0])


if __name__ == "__main__":
    unittest.main()
