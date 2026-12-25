import unittest

from gpyro import disc

MIB = 1 << 20
# /proc/sys/dev/cdrom/info of a DVD writer (sr0) and a CD reader (sr1).
TABLE = """CD-ROM information, Id: cdrom.c 3.20

drive name:\t\tsr1\tsr0
Can write CD-R:\t\t0\t1
Can write CD-RW:\t0\t1
Can write DVD-R:\t0\t1
Can write DVD-RAM:\t0\t1
"""


def problem(info, size=MIB, image=False, cannot=()):
    return disc.problem(disc.parse(info), size=size, image=image, cannot=cannot)


class DiscTest(unittest.TestCase):
    def test_what_pyro_tells_is_read(self):
        found = disc.parse("DVD-RW (sequential), appendable, 12 MiB free\n"
                           "A burn was interrupted; run `pyro close` before appending.")
        self.assertEqual(found, disc.Disc("DVD-RW (sequential)", "appendable", 12, True))
        self.assertIsNone(disc.parse("disc: no disc, or one the drive cannot identify"))
        self.assertIsNone(disc.parse(""))

    def test_discs_that_take_the_job(self):
        for info in ("CD-R, blank, 700 MiB free", "CD-R, appendable, 9 MiB free",
                     "DVD+RW, complete, 4483 MiB free",
                     "BD-RE, blank, 23000 MiB free\nNot formatted yet."):
            self.assertIsNone(problem(info), info)

    def test_discs_that_do_not_and_why(self):
        for info, why in (
                ("DVD-ROM, complete, 0 MiB free", "cannot be written"),
                ("BD-R (random recording), blank, 9 MiB free", "cannot be written"),
                ("profile 0x0050, blank, 9 MiB free", "cannot be written"),
                ("CD-R, complete, 0 MiB free", "is closed."),
                ("CD-RW, complete, 0 MiB free", "blank it first"),
                ("CD-R, in an unknown state, 0 MiB free", "is closed"),
                ("CD-R, appendable, 9 MiB free\nA burn was interrupted; x", "pyro close"),
                ("CD-R, blank, 0 MiB free", "does not fit")):
            self.assertIn(why, problem(info), info)
        self.assertEqual(disc.problem(None, size=1, image=False, cannot=()),
                         "Insert a disc that can be written, then refresh.")

    def test_size_and_images(self):
        self.assertIsNone(problem("CD-R, blank, 1 MiB free", size=MIB))
        self.assertIn("does not fit", problem("CD-R, blank, 1 MiB free", size=MIB + 1))
        appendable = "CD-R, appendable, 99 MiB free"
        self.assertIn("image", problem(appendable, image=True))
        self.assertIsNone(problem("DVD+RW, complete, 9 MiB free", image=True))

    def test_a_drive_that_cannot_write_the_kind(self):
        reader = disc.cannot_write(TABLE, "/dev/sr1")
        self.assertEqual(disc.cannot_write(TABLE, "/dev/sr0"), set())
        self.assertEqual(disc.cannot_write(TABLE, "/dev/sr7"), set())
        self.assertEqual(disc.cannot_write("", "/dev/sr0"), set())
        for kind in ("CD-R", "CD-RW", "DVD-R", "DVD-RAM"):
            info = f"{kind}, blank, 99 MiB free"
            self.assertIn("This drive cannot write", problem(info, cannot=reader))
        # The kernel says nothing of these: pyro finds out.
        self.assertIsNone(problem("BD-R, blank, 99 MiB free", cannot=reader))

    def test_the_slowest_speed_is_1x_of_the_kind(self):
        for kind, speed in (("CD-R", 176), ("DVD+RW", 1385), ("BD-R", 4496)):
            self.assertEqual(disc.slowest_speed(disc.Disc(kind, "blank", 1, False)), speed)

    def test_the_slowest_speed_the_drive_reports_wins(self):
        found = disc.parse("DVD+RW, blank, 4483 MiB free\n"
                           "Write speeds: 3324, 5540 kB/s")
        self.assertEqual(disc.slowest_speed(found), 3324)

    def test_proposals(self):
        for kind, udf, test_write, keep_open in (
                ("CD-R", None, True, True), ("CD-RW", None, True, True),
                ("DVD-R", "1.02", True, True), ("DVD-RW (sequential)", "1.02", True, True),
                ("DVD+R", "1.02", False, True), ("DVD+RW", "1.02", False, False),
                ("BD-R", "2.50", False, True), ("BD-RE", "2.50", False, False)):
            found = disc.Disc(kind, "blank", 1, False)
            self.assertEqual((disc.best_udf(found), disc.can_simulate(found),
                              disc.can_keep_open(found)),
                             (udf, test_write, keep_open), kind)


    def test_the_disc_is_said_in_words(self):
        for info, said in (
                ("DVD+R, blank, 9 MiB free", "Blank DVD+R, 9 MB free"),
                ("CD-R, appendable, 9 MiB free", "CD-R with files on it, 9 MB free"),
                ("CD-R, complete, 0 MiB free", "Closed CD-R"),
                ("DVD+RW, complete, 9 MiB free", "DVD+RW with files on it, 9 MB free"),
                ("CD-R, in an unknown state, 0 MiB free", "CD-R in an unknown state")):
            self.assertEqual(disc.describe(disc.parse(info), "9 MB"), said)

    def test_the_speed_is_said_as_a_multiple(self):
        for info, said in (
                ("DVD+R, blank, 9 MiB free\nWrite speeds: 3324, 5540 kB/s", "2.4x"),
                ("CD-R, blank, 9 MiB free", "1x"),
                ("BD-R, blank, 9 MiB free\nWrite speeds: 8992 kB/s", "2x")):
            self.assertEqual(disc.speed_text(disc.parse(info)), f"{said}, the slowest")
        unknown = disc.Disc("profile 0x50", "blank", 1, False)
        self.assertEqual(disc.speed_text(unknown), "The slowest")

if __name__ == "__main__":
    unittest.main()
