"""Uses the window as a person would, with the dialogs answered by the test.

The window is not shown, and a shell script stands in for pyro.
"""
import os
import tempfile
import time
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from gpyro import dialogs  # noqa: E402
from gpyro.burn import BurnPage  # noqa: E402
from gpyro.compilation import Compilation  # noqa: E402
from gpyro.window import MainWindow  # noqa: E402

FAKE = r"""#!/bin/sh
case "$*" in
drives) echo '/dev/sr9  FAKE BURNER 1';;
*info) printf 'FAKE BURNER 1\n%s, blank\n' "$(cat "$0.disc" 2>/dev/null || echo DVD+RW)";;
*) echo "$*" > "$0.args"
   printf 'Everything will be lost.\nType yes to continue: ' >&2
   read answer
   [ "$answer" = yes ] || { printf '\npyro: cancelled.\n' >&2; exit 1; }
   printf '\rwriting  50%%  buffer  99%%' >&2
   sleep 0.2
   printf '\nclosing...\n' >&2
   exit $(cat "$0.status" 2>/dev/null || echo 0);;
esac
"""


def wait_until(condition, seconds=10):
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            raise AssertionError("timed out")
        GLib.MainContext.default().iteration(False)
        time.sleep(0.002)


def buttons(widget, label):
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        yield widget
    child = widget.get_first_child()
    while child:
        yield from buttons(child, label)
        child = child.get_next_sibling()


def click(widget, label):
    next(buttons(widget, label)).emit("clicked")


@unittest.skipUnless(Gtk.init_check(), "no display available")
class WindowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        fake = self.path("pyro")
        with open(fake, "w") as file:
            file.write(FAKE)
        os.chmod(fake, 0o700)
        self.asked, self.errors = [], []
        self.yes = True   # the answer to every question
        self.picked = []  # what the next file dialog returns
        for name, stand_in in (("confirm", self.confirm), ("error", self.error),
                               ("choose", self.choose)):
            patch = mock.patch.object(dialogs, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)
        self.window = MainWindow(program=fake)
        self.addCleanup(self.window.destroy)

    def confirm(self, _parent, title, _detail, _action, on_answer):
        self.asked.append(title)
        answer = self.yes
        GLib.idle_add(lambda: on_answer(answer) and False)

    def error(self, _parent, title, detail):
        self.errors.append((title, detail))

    def choose(self, _start, _finish, _parent, on_chosen):
        on_chosen(self.picked.pop(0))

    def path(self, name):
        return os.path.join(self.folder, name)

    def file(self, name, text="abc"):
        with open(self.path(name), "w") as file:
            file.write(text)
        return self.path(name)

    def editor(self):
        self.window.new_disc()
        return self.window.page

    def names(self, editor):
        return [e.target for e in editor.compilation.entries]

    def test_the_start_page_opens_a_new_disc_and_a_saved_one(self):
        path = self.path("c.gpyro")
        Compilation("SAVED").save(path)
        new, load, image = self.window.start_page.buttons
        new.emit("clicked")
        self.assertEqual(self.window.page.volume.get_text(), "DATA")
        self.window.go_back()
        self.picked = [Gio.File.new_for_path(path)]
        load.emit("clicked")
        self.assertEqual(self.window.page.volume.get_text(), "SAVED")
        self.window.go_back()
        self.picked = [Gio.File.new_for_path(self.file("a.iso"))]
        image.emit("clicked")
        self.assertIsInstance(self.window.page, BurnPage)

    def test_a_bad_compilation_is_said(self):
        self.window.open_compilation(self.file("bad.gpyro", "nonsense"))
        self.assertEqual(self.errors[0][0], "Cannot load the compilation")

    def test_files_are_added_counted_and_removed(self):
        editor = self.editor()
        self.picked = [[Gio.File.new_for_path(self.file("a.txt"))]]
        click(editor, "Add files…")
        wait_until(lambda: "counting" not in editor.total.get_label())
        self.assertEqual(editor.total.get_label(), "1 items, 3 bytes")
        editor.list.select_row(editor.list.get_row_at_index(0))
        click(editor, "Remove")
        self.assertEqual(self.names(editor), [])
        self.assertFalse(editor.burn.get_sensitive())

    def test_each_row_shows_its_own_size(self):
        editor = self.editor()
        editor.add_paths([self.file("a", "a"), self.file("b", "bbbbb")])
        wait_until(lambda: "counting" not in editor.total.get_label())
        sizes = [editor.list.get_row_at_index(i).size.get_label() for i in (0, 1)]
        self.assertEqual(sizes, ["1 byte", "5 bytes"])

    def test_what_cannot_be_added_is_said(self):
        editor = self.editor()
        path = self.file("a.txt")
        editor.add_paths([path, path])
        self.assertEqual(self.names(editor), ["a.txt"])
        self.assertIn("already on the disc", self.errors[0][1])

    def save_as(self, editor, name):
        self.picked = [Gio.File.new_for_path(self.path(name))]
        click(editor, "Save compilation…")

    def test_saving_adds_the_suffix(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.save_as(editor, "mine")
        saved = Compilation.load(self.path("mine.gpyro"))
        self.assertEqual(saved, editor.compilation)
        self.assertFalse(editor.dirty)
        self.assertEqual(self.asked, [])

    def test_saving_does_not_silently_replace_the_suffixed_file(self):
        self.file("mine.gpyro", "precious")
        editor = self.editor()
        self.yes = False
        self.save_as(editor, "mine")
        wait_until(lambda: self.asked)
        GLib.MainContext.default().iteration(False)
        with open(self.path("mine.gpyro")) as file:
            self.assertEqual(file.read(), "precious")
        self.yes = True
        self.save_as(editor, "mine")
        wait_until(lambda: os.path.getsize(self.path("mine.gpyro")) > 8)

    def test_a_failed_save_is_said(self):
        editor = self.editor()
        self.save_as(editor, "no/such/folder.gpyro")
        self.assertEqual(self.errors[0][0], "Cannot save")

    def test_a_new_name_is_a_change_to_save(self):
        editor = self.editor()
        self.assertFalse(editor.dirty)
        editor.volume.set_text("PHOTOS")
        self.assertTrue(editor.dirty)
        self.save_as(editor, "one.gpyro")
        self.assertEqual(Compilation.load(self.path("one.gpyro")).volume, "PHOTOS")

    def test_the_suggested_file_name_is_the_disc_name(self):
        names = []
        with mock.patch.object(Gtk.FileDialog, "set_initial_name",
                               lambda _, name: names.append(name)), \
                mock.patch.object(dialogs, "choose"):
            editor = self.editor()
            editor.save()
            editor.volume.set_text("")
            editor.save()
        self.assertEqual(names, ["DATA.gpyro", "compilation.gpyro"])

    def test_leaving_unsaved_changes_asks(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.yes = False
        self.window.go_back()
        self.window.emit("close-request")
        wait_until(lambda: len(self.asked) == 2)
        GLib.MainContext.default().iteration(False)
        self.assertIs(self.window.page, editor)
        self.yes = True
        self.window.go_back()
        wait_until(lambda: self.window.page is self.window.start_page)

    def burn(self):
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        wait_until(lambda: "DVD+RW" in page.disc.get_label())
        page.start.emit("clicked")
        return page

    def test_a_burn_shows_how_it_ends(self):
        for status, said in ((0, "Finished successfully."),
                             (3, "could not be verified"),
                             (1, "Failed: pyro stopped unexpectedly")):
            self.file("pyro.status", str(status))
            page = self.burn()
            self.assertTrue(self.window.emit("close-request"))  # refused
            self.assertEqual(self.errors[-1][0], "A burn is running")
            self.assertFalse(self.window.back.get_sensitive())
            wait_until(lambda: not page.busy)
            self.assertIn(said, page.status.get_label())
            if status == 0:
                self.assertEqual(page.progress.get_fraction(), 1)
            self.assertTrue(self.window.back.get_sensitive())
            self.window.go_back()

    def data_disc(self, disc):
        """The burn page of a compilation, once the disc has been read."""
        self.file("pyro.disc", disc)
        editor = self.editor()
        editor.add_paths([self.file(f"{disc}.txt")])
        editor.burn.emit("clicked")
        page = self.window.page
        wait_until(lambda: disc in page.disc.get_label())
        return page

    def written_with(self, page):
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        with open(self.path("pyro.args")) as file:
            return file.read()

    def test_the_disc_chooses_the_format(self):
        for disc, shown, udf in (("CD-R", "Standard (ISO 9660)", None),
                                 ("DVD+RW", "DVD (UDF 1.02)", "1.02"),
                                 ("BD-RE", "Blu-ray (UDF 2.50)", "2.50")):
            page = self.data_disc(disc)
            self.assertEqual(page.format.get_selected_item().get_string(), shown)
            self.assertIn(disc, page.advice.get_label())
            args = self.written_with(page)
            if udf:
                self.assertIn(f"--udf-version {udf}", args)
            else:
                self.assertNotIn("--udf-version", args)

    def test_a_format_picked_by_hand_stays_and_a_cd_warns_of_udf(self):
        page = self.data_disc("CD-R")
        page.format.set_selected(3)
        self.assertIn("Standard is advised", page.advice.get_label())
        page.refresh.emit("clicked")
        wait_until(lambda: "CD-R" in page.disc.get_label())
        self.assertIn("--udf-version 2.60", self.written_with(page))

    def test_nothing_is_burned_before_the_disc_is_read(self):
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        self.assertFalse(page.start.get_sensitive())
        wait_until(page.start.get_sensitive)
        self.assertIsNone(page.format)

    def test_no_at_the_question_cancels(self):
        self.yes = False
        page = self.burn()
        wait_until(lambda: not page.busy)
        self.assertEqual(page.status.get_label(), "Failed: cancelled.")


if __name__ == "__main__":
    unittest.main()
