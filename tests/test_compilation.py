import json
import os
import tempfile
import unittest

from gpyro.compilation import (Compilation, CompilationError, list_folder,
                               size_of)


class CompilationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.file = os.path.join(self.folder, "a.txt")
        with open(self.file, "w") as file:
            file.write("abc")

    def test_an_added_name_keeps_its_equals_sign(self):
        path = os.path.join(os.path.dirname(self.file), "n=1")
        with open(path, "w") as file:
            file.write("x")
        compilation = Compilation()
        compilation.add(path)
        self.assertEqual(compilation.arguments(), ["--map", path, "/n=1"])
        saved = path + ".gpyro"
        compilation.save(saved)
        self.assertEqual(Compilation.load(saved).arguments(), compilation.arguments())

    def test_saved_and_loaded(self):
        compilation = Compilation("BACKUP")
        compilation.add(self.file)
        path = os.path.join(self.folder, "c.gpyro")
        compilation.save(path)
        self.assertEqual(Compilation.load(path), compilation)
        self.assertEqual(compilation.arguments(), ["--map", self.file, "/a.txt"])

    def test_a_version_1_file_loads_without_its_file_system(self):
        path = os.path.join(self.folder, "old.gpyro")
        with open(path, "w") as file:
            file.write('{"version":1,"volume":"OLD","udf":"2.50","entries":[]}')
        self.assertEqual(Compilation.load(path), Compilation("OLD"))

    def test_a_link_adds_what_it_points_to_under_its_own_name(self):
        link = os.path.join(self.folder, "link")
        os.symlink(self.file, link)
        entry = Compilation().add(link)
        self.assertEqual((entry.source, entry.target),
                         (os.path.realpath(self.file), "link"))

    def test_a_name_is_used_once(self):
        compilation = Compilation()
        compilation.add(self.file)
        with self.assertRaises(CompilationError):
            compilation.add(self.file)

    def test_a_missing_file_is_not_burned(self):
        compilation = Compilation()
        compilation.add(self.file)
        os.remove(self.file)
        with self.assertRaises(CompilationError):
            compilation.arguments()

    def test_bad_files_are_refused(self):
        path = os.path.join(self.folder, "bad.gpyro")
        for text in (
            "nonsense", "[]", '{"version": 2}', '{"version": 3}',
            '{"version":1,"volume":"V","udf":null,'
            '"entries":[{"source":"--yes","target":"a"}]}',
            '{"version":1,"volume":"V","udf":null,"entries":['
            '{"source":"/a","target":"a"},{"source":"/b","target":"a"}]}',
        ):
            with open(path, "w") as file:
                file.write(text)
            with self.assertRaises(CompilationError, msg=text):
                Compilation.load(path)

    def test_a_folder_is_listed_as_the_disc_will_have_it(self):
        os.mkdir(os.path.join(self.folder, "Zoo"))
        open(os.path.join(self.folder, ".hidden"), "w").close()
        os.symlink("Zoo", os.path.join(self.folder, "link"))
        # Folders first; hidden files go to the disc too; a link stays a link.
        self.assertEqual([(name, kind) for name, _, kind in list_folder(self.folder)],
                         [("Zoo", "folder"), (".hidden", "file"), ("a.txt", "file"),
                          ("link", "link")])
        self.assertEqual(list_folder(os.path.join(self.folder, "gone")), [])

    def test_size(self):
        self.assertEqual(size_of(self.folder), 3)
        self.assertEqual(size_of(os.path.join(self.folder, "gone")), 0)

    @unittest.skipIf(os.geteuid() == 0, "root reads through any folder")
    def test_an_unreadable_folder_raises_rather_than_counting_too_little(self):
        # A drive that goes busy must not be taken for an empty folder: that
        # would be cached as a size too small, never corrected.
        shut = os.path.join(self.folder, "shut")
        os.mkdir(shut)
        with open(os.path.join(shut, "big"), "w") as file:
            file.write("x" * 100)
        os.chmod(shut, 0)
        self.addCleanup(os.chmod, shut, 0o700)
        with self.assertRaises(OSError):
            size_of(self.folder)


class LeaveOutTest(unittest.TestCase):
    """Parts of an added folder stay off the disc; nothing is deleted."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = os.path.realpath(folder.name)
        for name in ("p/day=1/a", "p/day=1/b", "p/day2/c", "p/notes"):
            os.makedirs(os.path.dirname(f"{self.root}/{name}"), exist_ok=True)
            with open(f"{self.root}/{name}", "w") as file:
                file.write(name)
        self.compilation = Compilation()
        self.entry = self.compilation.add(f"{self.root}/p")

    def given(self):
        """What pyro is given: (source in the test's folder, path on the disc)."""
        given = self.compilation.arguments()
        self.assertEqual(given[::3], ["--map"] * (len(given) // 3))
        return sorted((os.path.relpath(source, self.root)
                       if source.startswith(self.root) else "empty", target)
                      for source, target in zip(given[1::3], given[2::3]))

    def test_what_was_added_can_stay_listed_and_off_the_disc(self):
        self.entry.leave_out("notes")
        self.entry.off = True
        self.assertEqual(self.compilation.arguments(), [])
        path = f"{self.root}/off.gpyro"
        self.compilation.save(path)
        with open(path) as file:
            # Version 4: an older gPyro would burn what is crossed out.
            self.assertEqual(json.load(file)["version"], 4)
        entry = Compilation.load(path).entries[0]
        self.assertEqual((entry.off, entry.left_out), (True, ["notes"]))

    def test_what_is_off_the_disc_may_be_gone_from_the_computer(self):
        other = self.compilation.add(f"{self.root}/p/notes")
        other.off = True
        os.remove(other.source)
        self.assertEqual(self.given(), [("p", "/p")])

    def test_adding_takes_the_place_of_what_is_crossed_out(self):
        self.entry.off = True
        again = self.compilation.add(f"{self.root}/p")
        self.assertEqual(self.compilation.entries, [again])
        self.assertFalse(again.off)

    def test_ticking_inside_an_unticked_folder_ticks_only_the_way_there(self):
        self.entry.untick()
        self.assertTrue(self.entry.off and self.entry.is_off("day=1/a"))
        self.entry.tick("day=1/a")
        self.assertEqual(self.given(), [("p/day=1/a", "/p/day=1/a")])
        self.assertEqual([self.entry.is_off(p) for p in ("", "day=1", "notes")],
                         [False, False, True])
        self.assertEqual([self.entry.is_mixed(p) for p in ("", "day=1", "day=1/a")],
                         [True, True, False])

    def test_ticking_under_an_unticked_folder_deeper_down(self):
        self.entry.untick("day=1")
        self.entry.tick("day=1/b")
        self.assertEqual(self.given(), [("p/day2", "/p/day2"),
                                        ("p/day=1/b", "/p/day=1/b"),
                                        ("p/notes", "/p/notes")])

    def test_ticking_a_folder_ticks_all_in_it(self):
        self.entry.leave_out("day=1/a")
        self.entry.tick()  # a click on the dash
        self.assertEqual(self.given(), [("p", "/p")])
        self.assertFalse(self.entry.is_mixed(""))

    def test_what_is_deleted_stays_off_the_disc_whatever_is_ticked(self):
        self.entry.leave_out("day=1/a")
        self.entry.remove("day=1")
        self.assertEqual((self.entry.removed, self.entry.left_out), (["day=1"], []))
        self.assertFalse(self.entry.is_mixed(""))  # nothing listed is unticked
        rest = [("p/day2", "/p/day2"), ("p/notes", "/p/notes")]
        self.assertEqual(self.given(), rest)
        self.entry.untick()
        self.entry.tick()
        self.assertEqual(self.given(), rest)
        self.entry.untick()
        self.entry.tick("notes")
        self.assertEqual(self.given(), [("p/notes", "/p/notes")])
        path = f"{self.root}/gone.gpyro"
        self.compilation.save(path)
        with open(path) as file:
            self.assertEqual(json.load(file)["version"], 4)
        self.assertEqual(Compilation.load(path).entries[0].removed, ["day=1"])

    def test_the_names_are_given_as_they_are(self):
        self.entry.leave_out("notes")
        self.assertIn(("p/day=1", "/p/day=1"), self.given())

    def test_the_rest_of_the_folder_is_given_piece_by_piece(self):
        self.entry.leave_out("day=1/a")
        self.assertEqual(self.given(), [("p/day2", "/p/day2"),
                                        ("p/day=1/b", "/p/day=1/b"),
                                        ("p/notes", "/p/notes")])
        self.assertTrue(os.path.exists(f"{self.root}/p/day=1/a"))

    def test_put_back_it_is_the_whole_folder_again(self):
        self.entry.leave_out("notes")
        self.entry.tick("notes")
        self.assertEqual(self.given(), [("p", "/p")])

    def test_a_folder_emptied_is_still_on_the_disc(self):
        self.entry.leave_out("day2/c")
        self.assertIn(("empty", "/p/day2"), self.given())

    def test_what_is_inside_a_folder_left_out_goes_with_it(self):
        self.entry.leave_out("day=1/a")
        self.entry.leave_out("day=1")
        self.assertEqual(self.entry.excluded(), ["day=1"])
        self.assertTrue(self.entry.is_off("day=1/a"))
        self.assertEqual(self.given(), [("p/day2", "/p/day2"),
                                        ("p/notes", "/p/notes")])

    def test_it_is_saved_and_loaded(self):
        path = f"{self.root}/x.gpyro"
        self.compilation.save(path)
        with open(path) as file:
            self.assertEqual(json.load(file)["version"], 2)  # older gPyro reads it
        self.entry.leave_out("day2")
        self.compilation.save(path)
        with open(path) as file:
            self.assertEqual(json.load(file)["version"], 3)
        self.assertEqual(Compilation.load(path).entries[0].left_out, ["day2"])

    def test_only_paths_inside_the_folder_are_taken(self):
        path = f"{self.root}/x.gpyro"
        for bad in ('"../x"', '"/etc"', '""', "1"):
            with open(path, "w") as file:
                file.write('{"version":3,"volume":"V","entries":[{"source":"/a",'
                           f'"target":"a","left_out":[{bad}]}}]}}')
            with self.assertRaises(CompilationError, msg=bad):
                Compilation.load(path)


if __name__ == "__main__":
    unittest.main()
