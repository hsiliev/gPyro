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

    def test_saved_and_loaded(self):
        compilation = Compilation("BACKUP")
        compilation.add(self.file)
        path = os.path.join(self.folder, "c.gpyro")
        compilation.save(path)
        self.assertEqual(Compilation.load(path), compilation)
        self.assertEqual(compilation.arguments(), [f"{self.file}=/a.txt"])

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


if __name__ == "__main__":
    unittest.main()
