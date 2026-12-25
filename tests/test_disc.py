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
                ("DVD+RW, complete, 9 MiB free",
                 "DVD+RW with files on it, which will be erased. It holds 9 MB"),
                ("BD-RE, appendable, 9 MiB free",
                 "BD-RE with files on it, which will be erased. It holds 9 MB"),
                ("CD-RW, appendable, 9 MiB free", "CD-RW with files on it, 9 MB free"),
                ("CD-R, in an unknown state, 0 MiB free", "CD-R in an unknown state")):
            self.assertEqual(disc.describe(disc.parse(info), "9 MB"), said)

    def test_the_speeds_offered_and_how_long_each_takes_to_write(self):
        found = disc.parse("DVD+R, blank, 9 MiB free\n"
                           "Write speeds: 11080, 3324, 5540, 5541 kB/s")
        # Slowest first; speeds that read the same are one.
        self.assertEqual(disc.speed_choices(found, 3_600_000_000),
                         [(3324, "2.4x", "18 min"), (5540, "4x", "11 min"),
                          (11080, "8x", "5 min")])

    def test_a_drive_that_reports_no_speed_gets_1x(self):
        for kind, kbps in (("CD-R", 176), ("BD-R", 4496)):
            found = disc.Disc(kind, "blank", 1, False)
            self.assertEqual(disc.speed_choices(found, 1), [(kbps, "1x", "1 min")])

class LadderTest(unittest.TestCase):
    def test_the_smallest_disc_that_holds_the_files(self):
        for total, kind in ((0, "CD"), (737_280_000, "CD"), (737_280_001, "DVD"),
                            (30 * 10**9, "BD DL"), (10**12, "BD XL")):
            self.assertEqual(disc.LADDER[disc.smallest(total)][0], kind, total)

    def test_each_disc_has_a_sixth_of_the_bar(self):
        self.assertEqual(disc.along(0), 0)
        for number, (_, size) in enumerate(disc.LADDER, 1):
            self.assertAlmostEqual(disc.along(size), number / 6)
        cd, dvd = disc.LADDER[0][1], disc.LADDER[1][1]
        self.assertAlmostEqual(disc.along((cd + dvd) / 2), 1.5 / 6)
        self.assertEqual(disc.along(10**12), 1)  # no further than the end


class TimeLeftTest(unittest.TestCase):
    def test_how_long_a_step_still_takes(self):
        for seconds, done, total, said in (
                (0, 0, 100, "–"), (1, 1, 100, "–"),  # too early to tell
                (60, 25, 100, "3 min"), (90, 50, 100, "2 min"),
                (30, 50, 100, "under 1 min"), (60, 100, 100, "under 1 min")):
            self.assertEqual(disc.left(seconds, done, total), said, (seconds, done))


class PlannedFormatTest(unittest.TestCase):
    def test_the_format_of_the_disc_planned_for(self):
        for total, udf in ((1, None), (10 ** 9, "1.02"), (8 * 10 ** 9, "1.02"),
                           (10 ** 10, "2.50"), (10 ** 11, "2.50")):
            self.assertEqual(disc.planned_udf(total), udf, total)


class BlankingTest(unittest.TestCase):
    def must(self, info, image=False):
        return disc.must_blank(disc.parse(info), image)

    def test_which_discs_are_erased_before_a_burn(self):
        for info in ("CD-RW, complete, 0 MiB free",
                     "DVD-RW (sequential), in an unknown state, 0 MiB free",
                     "CD-RW, appendable, 9 MiB free\nA burn was interrupted; x"):
            self.assertTrue(self.must(info), info)
        # An image needs the whole disc; files are added to it as a session.
        appendable = "CD-RW, appendable, 9 MiB free"
        self.assertEqual((self.must(appendable, True), self.must(appendable)),
                         (True, False))
        for info in ("CD-RW, blank, 700 MiB free", "CD-R, complete, 0 MiB free",
                     "DVD+RW, complete, 4483 MiB free"):
            self.assertFalse(self.must(info, True), info)

    def test_the_fit_is_that_of_the_erased_disc(self):
        for info, mib in (("CD-RW, complete, 0 MiB free", 703),
                          ("DVD-RW (sequential), complete, 0 MiB free", 4489)):
            self.assertIsNone(problem(info, size=mib * MIB), info)
            self.assertIn("does not fit", problem(info, size=(mib + 1) * MIB))


class OldFilesTest(unittest.TestCase):
    def holds(self, info, image=False):
        return disc.holds_files(disc.parse(info), image)

    def test_which_discs_have_files_that_could_be_kept(self):
        self.assertTrue(self.holds("CD-RW, appendable, 600 MiB free"))
        self.assertTrue(self.holds("DVD+R, appendable, 600 MiB free"))
        for info in ("CD-RW, blank, 700 MiB free", "CD-RW, complete, 0 MiB free",
                     "DVD+RW, complete, 4483 MiB free",
                     "CD-R, appendable, 9 MiB free\nA burn was interrupted; x"):
            self.assertFalse(self.holds(info), info)
        self.assertFalse(self.holds("CD-R, appendable, 9 MiB free", image=True))

    def test_what_only_fits_once_erased_is_not_refused(self):
        info = "CD-RW, appendable, 10 MiB free"
        self.assertIsNone(problem(info, size=600 * MIB))
        self.assertIn("does not fit", problem(info, size=800 * MIB))
        self.assertIn("does not fit",
                      problem("CD-R, appendable, 10 MiB free", size=11 * MIB))


if __name__ == "__main__":
    unittest.main()
