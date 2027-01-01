"""The files last saved or opened, and how full a disc each makes."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gpyro import config, disc, recent


class RecentTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": folder.name})
        patch.start()
        self.addCleanup(patch.stop)

    def file(self, name):
        path = self.folder / name
        path.write_text("x")
        return str(path)

    def names(self):
        return [os.path.basename(path) for path, _sizes in recent.listed()]

    def test_the_last_three_come_first(self):
        self.assertEqual(recent.listed(), [])
        a, b, c, d = (self.file(name) for name in "abcd")
        for path in (a, b, c, a, d):
            recent.opened(path)
        self.assertEqual(self.names(), ["d", "a", "c"])

    def test_a_file_that_is_gone_is_not_listed_and_takes_no_place(self):
        a, b, c, d = (self.file(name) for name in "abcd")
        for path in (a, b, c, d):
            recent.opened(path)
        os.remove(c)
        self.assertEqual(self.names(), ["d", "b", "a"])

    def test_sizes_are_kept_and_measuring_does_not_reorder(self):
        a, b = self.file("a"), self.file("b")
        recent.opened(a, [0, 2])  # an empty folder counts
        self.assertEqual(recent.listed(), [(a, [0, 2])])
        recent.opened(b)
        recent.measured(b, [3])
        recent.measured(a, [4, 5])
        recent.measured(self.file("c"), [6])  # never opened: not added
        self.assertEqual(recent.listed(), [(b, [3]), (a, [4, 5])])
        recent.opened(a)  # nothing counted yet: the last count stands
        self.assertEqual(recent.listed(), [(a, [4, 5]), (b, [3])])

    def test_the_language_stays_and_nonsense_is_ignored(self):
        config.set_language("fr")
        recent.opened(self.file("a"))
        self.assertEqual(config.language(), "fr")
        config.save({"recent": [1, {"path": 2}, {"path": self.file("b"),
                                                 "sizes": ["x"]}]})
        self.assertEqual(recent.listed(), [(str(self.folder / "b"), [])])
        config.save({"recent": "x"})
        self.assertEqual(recent.listed(), [])

    def test_a_list_that_cannot_be_saved_is_done_without(self):
        with mock.patch.object(config, "save", side_effect=OSError):
            recent.opened(self.file("a"))
        self.assertEqual(recent.listed(), [])

    def test_the_smallest_disc_that_holds_it(self):
        self.assertEqual(recent.fill([]), ("CD", []))
        self.assertEqual(recent.fill([368_640_000, 184_320_000]),
                         ("CD", [0.5, 0.25]))
        self.assertEqual(recent.fill([4_000_000_000])[0], "DVD")
        self.assertEqual(recent.fill([disc.LADDER[0][1]]), ("CD", [1.0]))
        huge = disc.LADDER[-1][1]
        self.assertEqual(recent.fill([huge, huge]), (None, [0.5, 0.5]))


if __name__ == "__main__":
    unittest.main()
