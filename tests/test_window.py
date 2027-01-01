"""Uses the window as a person would, with the dialogs answered by the test.

The window is not shown, and a shell script stands in for pyro.
"""
import os
import tempfile
import time
import unittest
from unittest import mock

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, GObject, Gtk  # noqa: E402

from gpyro import burn, checkpage, dialogs, disc, drivepage, pyro, rate  # noqa: E402
from gpyro import editor as editor_module  # noqa: E402
from gpyro import i18n, media, mounts, passview  # noqa: E402
from gpyro.burn import BurnPage  # noqa: E402
from gpyro.compilation import Compilation  # noqa: E402
from gpyro.compilation import size_of as real_size_of  # noqa: E402
from gpyro.editor import EditorPage  # noqa: E402
from gpyro.grid import Tile  # noqa: E402
from gpyro.tree import Node, TreeLine, dress  # noqa: E402
from gpyro.window import MainWindow  # noqa: E402

FAKE = r"""#!/bin/sh
case "$*" in
--version) cat "$0.version" 2>/dev/null || echo 'pyro 0.0.5';;
# How many sectors an image takes; without the file, a pyro that cannot say.
iso*) echo "$*" > "$0.iso"; cat "$0.sectors" 2>/dev/null || exit 2;;
*" check "*) echo "$*" > "$0.checked"
   [ -e "$0.slow" ] && { trap 'printf "\npyro: cancelled.\n"; exit 1' INT
      printf '\rreading  40%%  sector 800/2000'; while [ -e "$0" ]; do sleep 0.05; done; }
   [ -e "$0.stuck" ] && { printf 'pyro: the drive gave up\n' >&2; exit 1; }
   printf '\rreading 100%%  sector 2000/2000\n' >&2
   [ -e "$0.differences" ] || { printf '3 of 3 files match.\nThe disc holds what was given.\n' >&2; exit 0; }
   printf '2 of 3 files match.\n' >&2; cat "$0.differences"; exit 1;;
*" blank"|*" blank --full") echo "$*" > "$0.blank"
   printf 'Blanking destroys everything on the CD-RW.\nType yes to continue: ' >&2
   read answer
   [ "$answer" = yes ] || { printf '\npyro: cancelled.\n' >&2; exit 1; }
   printf '\nBlanking...\n' >&2
   [ -e "$0.stuck" ] && { printf 'pyro: the drive gave up\n' >&2; exit 1; }
   exit 0;;
drives) cat "$0.drives" 2>/dev/null || echo '/dev/sr9  FAKE BURNER 1';;
*info) echo 'FAKE BURNER 1'
   cat "$0.disc.${2##*/}" 2>/dev/null || cat "$0.disc" 2>/dev/null ||
      echo 'DVD+RW, blank, 4483 MiB free';;
*) echo "$*" > "$0.args"
   cat "$0.warn" >&2 2>/dev/null || printf 'Everything will be lost.\n' >&2
   printf 'Type yes to continue: ' >&2
   read answer
   [ "$answer" = yes ] || { printf '\npyro: cancelled.\n' >&2; exit 1; }
   printf '\rwriting  50%%  buffer  99%%  sector 50/100' >&2
   sleep 0.2
   trap 'printf "\npyro: cancelled. An unfinished disc.\n" >&2; exit 1' INT
   case "$*" in *--simulate*) exit 0;; esac
   printf '\nclosing...\nVerifying...\n\rverifying  40%%  sector 40/100' >&2
   [ -e "$0.each" ] && { printf '\n'; cat "$0.each"; } >&2
   case "$(cat "$0.verify" 2>/dev/null)" in
   # Ends with the test's folder, should the test not cancel it.
   slow) while [ -e "$0" ]; do sleep 0.05; done;;
   bad) printf '\nbad sectors 16 16\nVERIFY FAILED. Different: [(16, 16)].\n' >&2
      exit 1;;
   esac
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


def flip(line):
    """Click the tick box of a row or tile."""
    line.tick.set_active(not line.tick.get_active())


def buttons(widget, label):
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        yield widget
    child = widget.get_first_child()
    while child:
        yield from buttons(child, label)
        child = child.get_next_sibling()


def drop(widget, *paths):
    """Drop files on a widget, as a file manager would."""
    target = next(c for c in widget.observe_controllers()
                  if isinstance(c, Gtk.DropTarget))
    files = Gdk.FileList.new_from_list([Gio.File.new_for_path(p) for p in paths])
    target.emit("drop", GObject.Value(Gdk.FileList, files), 0, 0)


def click(widget, label):
    next(buttons(widget, label)).emit("clicked")


def icon_names(image):
    """The theme icons an image may show, the wanted one first."""
    gicon = image.get_gicon()
    return list(gicon.get_names()) if gicon else [image.get_icon_name()]


@unittest.skipUnless(Gtk.init_check(), "no display available")
class WindowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        # What is remembered goes here, not among the user's settings.
        home = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": folder.name})
        home.start()
        self.addCleanup(home.stop)
        fake = self.path("pyro")
        with open(fake, "w") as file:
            file.write(FAKE)
        os.chmod(fake, 0o700)
        self.asked, self.errors, self.icons = [], [], []
        self.yes = True   # the answer to every question
        self.picked = []  # what the next file dialog returns
        self.choice = 0   # which radio button is picked; None cancels
        self.offered = []  # [(name, possible)] of each such dialog
        for name, stand_in in (("confirm", self.confirm), ("error", self.error),
                               ("pick", self.pick),
                               ("choose", self.choose)):
            patch = mock.patch.object(dialogs, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)
        self.window = MainWindow(program=fake)
        self.addCleanup(self.window.destroy)

    def pick(self, _parent, title, _detail, choices, on_answer):
        self.asked.append(title)
        self.offered.append([(c.name, c.possible) for c in choices])
        on_answer(self.choice)

    def confirm(self, _parent, title, _detail, _action, on_answer, icon=None):
        self.asked.append(title)
        self.icons.append(icon)
        answer = self.yes
        GLib.idle_add(lambda: on_answer(answer) and False)

    def error(self, _parent, title, detail, icon=None):
        self.errors.append((title, detail))
        self.icons.append(icon)

    def choose(self, _start, _finish, _parent, on_chosen):
        on_chosen(self.picked.pop(0))

    def path(self, name):
        return os.path.join(self.folder, name)

    def file(self, name, text="abc"):
        with open(self.path(name), "w") as file:
            file.write(text)
        return self.path(name)

    def editor(self):
        """An empty compilation, whatever was there."""
        while len(self.window.pages) > 1:
            self.window.go_back()
        self.window.page.dirty = False
        self.window.lookup_action("new").activate(None)
        return self.window.page

    def open_from_menu(self, path):
        self.picked = [Gio.File.new_for_path(path)]
        self.window.lookup_action("open").activate(None)

    def names(self, editor):
        return [e.target for e in editor.compilation.entries]

    def rows(self, editor):
        """The rows of the tree as they are open now."""
        model = editor.selection
        return [model.get_item(i) for i in range(model.get_n_items())]

    def tree(self, editor):
        return [(row.get_depth(), row.get_item().name) for row in self.rows(editor)]

    def shown(self, row):
        """What the line of a row says."""
        widget = TreeLine(lambda node: None, lambda node: None)
        widget.show_row(row)
        return (widget.name.get_label(), widget.get_tooltip_text(),
                widget.size.get_label(), icon_names(widget.icon))

    def folder_of_drivers(self):
        os.makedirs(self.path("Drivers/net"))
        self.file("Drivers/net/eth.bin", "12345")
        self.file("Drivers/readme.txt")
        os.symlink("readme.txt", self.path("Drivers/shortcut"))
        return self.path("Drivers")

    def test_an_added_folder_shows_its_tree(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers()])
        self.assertEqual(self.tree(editor), [(0, "Drivers"), (1, "net"),
                                             (1, "readme.txt"), (1, "shortcut")])
        self.rows(editor)[1].set_expanded(True)
        self.assertEqual(self.tree(editor)[1:3], [(1, "net"), (2, "eth.bin")])

    def test_each_line_of_the_tree_says_what_it_is(self):
        editor = self.editor()
        folder = self.folder_of_drivers()
        editor.add_paths([folder])
        wait_until(lambda: "counting" not in editor.total.get_label())
        top, net, readme, link = self.rows(editor)
        wait_until(lambda: self.shown(top)[2] != "…")
        self.assertEqual(self.shown(top)[:2], ("Drivers", folder))
        # The theme's coloured icons, by the kind of file, as in the file manager.
        self.assertEqual(self.shown(readme)[:3], ("readme.txt", None, "3 bytes"))
        self.assertIn("text-plain", self.shown(readme)[3])
        self.assertEqual(self.shown(link)[3], ["emblem-symbolic-link"])
        self.assertEqual(self.shown(net)[3], ["folder"])

    def test_a_folder_inside_is_measured_when_it_is_shown(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers()])
        net = self.rows(editor)[1]
        line = TreeLine(editor.measure, editor.act)
        line.show_row(net)
        wait_until(lambda: line.size.get_label() == "5 bytes")
        line.forget_row()

    def test_a_folder_that_was_busy_is_measured_again_not_left_at_zero(self):
        # A drive busy for a moment once cached the folder at 0 for good; now
        # the reading fails loudly and is tried again, reaching the real size.
        editor = self.editor()
        folder = self.folder_of_drivers()
        top = os.path.realpath(folder)
        failed = []

        def flaky(path):
            if path == top and not failed:
                failed.append(path)
                raise OSError("the drive is busy")
            return real_size_of(path)

        patch = mock.patch.object(editor_module, "size_of", flaky)
        patch.start()
        self.addCleanup(patch.stop)
        editor.add_paths([folder])
        node = editor.top.get_item(0)
        want = GLib.format_size(real_size_of(top))
        self.assertEqual(node.size_text, "…")  # never a wrong 0 meanwhile
        wait_until(lambda: node.size_text == want)
        self.assertEqual(failed, [top])  # it really did fail the first time

    def tiles(self, editor):
        model = editor.grid.selection
        return [model.get_item(i).name for i in range(model.get_n_items())]

    def grid_of_drivers(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers()])
        editor.grid_button.set_active(True)
        return editor

    def test_the_grid_shows_one_folder_at_a_time(self):
        editor = self.grid_of_drivers()
        self.assertIs(editor.views.get_visible_child(), editor.grid)
        self.assertEqual(self.tiles(editor), ["Drivers"])
        self.assertFalse(editor.grid.bar.get_visible())
        editor.grid.view.emit("activate", 0)
        self.assertEqual(self.tiles(editor), ["net", "readme.txt", "shortcut"])
        editor.grid.view.emit("activate", 1)  # a file is not gone into
        editor.grid.view.emit("activate", 0)
        self.assertEqual((self.tiles(editor), editor.grid.where.get_label()),
                         (["eth.bin"], "Drivers / net"))
        editor.grid.up.emit("clicked")
        self.assertEqual(editor.grid.where.get_label(), "Drivers")
        editor.grid.up.emit("clicked")
        self.assertEqual(self.tiles(editor), ["Drivers"])
        self.assertFalse(editor.grid.bar.get_visible())

    def test_a_tile_says_what_it_is(self):
        editor = self.grid_of_drivers()
        tile = Tile()
        tile.show_node(editor.grid.selection.get_item(0))
        self.assertEqual((tile.name.get_label(), tile.icon.get_icon_name(),
                          tile.get_tooltip_text()),
                         ("Drivers", "folder", self.path("Drivers")))
        editor.grid.view.emit("activate", 0)
        tile.show_node(editor.grid.selection.get_item(1))
        self.assertIn("text-plain", tile.icon.get_gicon().get_names())
        self.assertIsNone(tile.get_tooltip_text())
        tile.show_node(editor.grid.selection.get_item(2))
        self.assertEqual(tile.icon.get_icon_name(), "emblem-symbolic-link")

    def press_delete(self, editor):
        keys = next(c for c in editor.views.observe_controllers()
                    if isinstance(c, Gtk.EventControllerKey))
        return keys.emit("key-pressed", Gdk.KEY_Delete, 0, 0)

    def test_delete_takes_off_the_list_in_the_grid_and_the_list_alike(self):
        editor = self.grid_of_drivers()
        editor.grid.view.emit("activate", 0)
        editor.grid.selection.select_item(1, True)  # readme.txt
        self.press_delete(editor)
        self.assertEqual(editor.compilation.entries[0].removed, ["readme.txt"])
        self.assertEqual(self.tiles(editor), ["net", "shortcut"])
        self.assertEqual(editor.grid.where.get_label(), "Drivers")  # still there
        self.assertEqual(self.tree(editor), [(0, "Drivers"), (1, "net"),
                                             (1, "shortcut")])
        self.assertTrue(os.path.exists(self.path("Drivers/readme.txt")))
        editor.grid.up.emit("clicked")
        editor.grid.selection.select_item(0, True)
        self.yes = True
        self.press_delete(editor)
        wait_until(lambda: not self.names(editor))
        # Something in it was deleted, so it was asked first.
        self.assertEqual(self.asked, ["Remove from the list?"])
        self.assertEqual(self.tiles(editor), [])

    def test_what_is_added_shows_in_the_grid_at_once(self):
        editor = self.grid_of_drivers()
        editor.grid.view.emit("activate", 0)
        editor.add_paths([self.file("a.txt")])
        self.assertEqual(self.tiles(editor), ["Drivers", "a.txt"])

    def test_the_view_chosen_stays_for_the_next_compilation(self):
        self.grid_of_drivers()
        editor = self.editor()
        self.assertTrue(editor.grid_button.get_active())
        editor.list_button.set_active(True)
        self.assertIsNot(editor.views.get_visible_child(), editor.grid)
        self.assertTrue(self.editor().list_button.get_active())

    def test_removing_from_a_saved_compilation_is_a_change_to_save(self):
        compilation = Compilation()
        compilation.add(self.file("a.txt"))
        compilation.save(self.path("full.gpyro"))
        self.window.open_file(self.path("full.gpyro"))
        editor = self.window.page
        self.assertFalse(editor.dirty)
        editor.selection.select_item(0, True)
        self.press_delete(editor)
        self.assertTrue(editor.dirty)

    def test_compact_view_has_small_icons_in_columns(self):
        editor = self.grid_of_drivers()
        editor.grid.view.emit("activate", 0)
        editor.compact_button.set_active(True)
        # The same folder stays shown, now filling columns top to bottom.
        self.assertIs(editor.views.get_visible_child(), editor.grid)
        self.assertEqual(self.tiles(editor), ["net", "readme.txt", "shortcut"])
        self.assertEqual(editor.grid.view.get_orientation(),
                         Gtk.Orientation.HORIZONTAL)
        editor.grid_button.set_active(True)
        self.assertEqual(editor.grid.view.get_orientation(),
                         Gtk.Orientation.VERTICAL)

    def test_a_compact_tile_has_its_name_beside_a_small_icon(self):
        big, small = Tile(), Tile(compact=True)
        self.assertEqual(
            [(t.get_orientation(), t.icon.get_pixel_size()) for t in (big, small)],
            [(Gtk.Orientation.VERTICAL, 96), (Gtk.Orientation.HORIZONTAL, 24)])

    def test_compact_view_is_remembered_and_removes(self):
        self.grid_of_drivers().compact_button.set_active(True)
        editor = self.editor()
        self.assertTrue(editor.compact_button.get_active())
        editor.add_paths([self.file("a.txt")])
        editor.grid.selection.select_item(0, True)
        self.press_delete(editor)
        self.assertEqual((self.names(editor), self.asked), ([], []))

    def test_adding_more_leaves_open_folders_open(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers()])
        self.rows(editor)[1].set_expanded(True)
        editor.add_paths([self.file("a.txt")])
        self.assertIn((2, "eth.bin"), self.tree(editor))

    def drivers(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers()])
        wait_until(lambda: "counting" not in editor.total.get_label())
        return editor

    def lines(self, editor):
        """The line of each row, as the list would show it."""
        lines = []
        for row in self.rows(editor):
            line = TreeLine(editor.measure, editor.act)
            line.show_row(row)
            lines.append(line)
        return lines

    def test_a_part_of_a_folder_is_struck_through_and_can_be_put_back(self):
        editor = self.drivers()
        whole = editor.total.get_label()
        readme = self.lines(editor)[2]
        self.assertEqual(readme.name.get_label(), "readme.txt")
        self.assertEqual(readme.tick.get_active(), True)
        flip(readme)
        readme = self.lines(editor)[2]
        self.assertTrue(readme.has_css_class("left-out"))
        self.assertIn("strikethrough", readme.name.get_attributes().to_string())
        self.assertEqual((readme.tick.get_active(), readme.tick.get_tooltip_text()),
                         (False, "Off the disc"))
        wait_until(lambda: editor.total.get_label() != whole)
        self.assertTrue(editor.dirty)
        flip(readme)
        self.assertEqual(editor.total.get_label(), whole)
        self.assertFalse(self.lines(editor)[2].has_css_class("left-out"))
        self.assertIsNone(self.lines(editor)[2].name.get_attributes())

    def test_something_in_an_unticked_folder_can_be_ticked(self):
        editor = self.drivers()
        flip(self.lines(editor)[0])  # untick Drivers
        self.rows(editor)[1].set_expanded(True)
        lines = self.lines(editor)
        self.assertEqual([line.tick.get_active() for line in lines], [False] * 5)
        self.assertTrue(all(line.tick.get_sensitive() for line in lines))
        flip(lines[2])  # eth.bin, in net
        lines = self.lines(editor)
        self.assertEqual(
            [(line.name.get_label(), line.tick.get_active(),
              line.tick.get_inconsistent(), line.note.get_label()) for line in lines],
            [("Drivers", False, True, "1 of 3"), ("net", True, False, ""),
             ("eth.bin", True, False, ""), ("readme.txt", False, False, ""),
             ("shortcut", False, False, "")])
        wait_until(lambda: "counting" not in editor.total.get_label())
        self.assertIn("1 item, 5 bytes.", editor.total.get_label())
        flip(lines[0])  # the dash ticks everything
        self.assertEqual([line.tick.get_active() for line in self.lines(editor)],
                         [True] * 5)
        self.assertFalse(self.lines(editor)[0].tick.get_inconsistent())

    def test_a_tile_shows_the_dash_and_the_count_too(self):
        editor = self.drivers()
        flip(self.lines(editor)[2])  # untick readme.txt
        tile = Tile()
        tile.show_node(self.rows(editor)[0].get_item())
        self.assertTrue(tile.tick.get_inconsistent())
        self.assertEqual(tile.note.get_label(), "2 of 3")

    def test_the_bin_works_on_whatever_is_selected(self):
        editor = self.drivers()
        button = self.window.delete_button
        self.assertFalse(button.get_sensitive())
        flip(self.lines(editor)[2])  # unticked readme.txt
        for position in (2, 1):  # unticked, then ticked
            editor.selection.select_item(position, True)
            self.assertTrue(button.get_sensitive())
            editor.selection.unselect_all()
            self.assertFalse(button.get_sensitive())
        editor.selection.select_item(2, True)
        button.emit("clicked")
        self.assertEqual(self.tree(editor), [(0, "Drivers"), (1, "net"),
                                             (1, "shortcut")])
        self.assertFalse(button.get_sensitive())
        self.assertTrue(editor.dirty)
        editor.grid_button.set_active(True)
        editor.grid.selection.select_item(0, True)
        self.assertTrue(button.get_sensitive())
        self.window.show_burn(files=["a=/a"], volume="A", size=1)
        self.assertFalse(button.get_visible() and button.get_sensitive())
        self.window.go_back()
        self.assertTrue(button.get_sensitive())

    def test_saying_no_keeps_the_folder_and_what_was_chosen(self):
        editor = self.drivers()
        flip(self.lines(editor)[2])
        self.yes = False
        editor.selection.select_item(0, True)
        self.press_delete(editor)
        wait_until(lambda: self.asked)
        pump = GLib.MainContext.default()
        while pump.iteration(False):
            pass
        self.assertEqual(self.names(editor), ["Drivers"])
        self.assertFalse(self.lines(editor)[2].tick.get_active())

    def test_the_sizes_are_of_what_goes_on_the_disc(self):
        editor = self.drivers()
        folder = self.rows(editor)[0].get_item()
        whole = folder.size_text
        flip(self.lines(editor)[2])
        wait_until(lambda: folder.size_text != whole)
        editor.burn.emit("clicked")
        # Without readme.txt: the other file, and the link itself.
        self.assertEqual(self.window.page.size, sum(
            os.lstat(self.path(f"Drivers/{name}")).st_size
            for name in ("net/eth.bin", "shortcut")))

    def test_what_was_added_is_struck_through_too_and_can_be_put_back(self):
        editor = self.drivers()
        whole = editor.total.get_label()
        top = self.lines(editor)[0]
        size = top.size.get_label()
        flip(top)
        top, readme = self.lines(editor)[0], self.lines(editor)[2]
        self.assertEqual(self.names(editor), ["Drivers"])
        self.assertTrue(top.has_css_class("left-out"))
        self.assertFalse(top.tick.get_active())
        self.assertEqual(top.size.get_label(), size)  # what would go back
        self.assertTrue(readme.has_css_class("left-out"))
        self.assertFalse(readme.tick.get_active())  # unticked with it
        self.assertFalse(editor.burn.get_sensitive())  # nothing to burn
        self.assertFalse(editor.hint.get_visible())  # the list is not empty
        self.assertTrue(editor.dirty)
        flip(top)
        self.assertEqual(editor.total.get_label(), whole)
        self.assertTrue(editor.burn.get_sensitive())
        self.assertFalse(self.lines(editor)[0].has_css_class("left-out"))

    def test_every_line_starts_with_its_tick(self):
        editor = self.drivers()
        line = self.lines(editor)[0]
        self.assertIs(line.get_child().get_first_child(), line.tick)
        for tile in (Tile(), Tile(compact=True)):
            node = Node("a", "/a", Gio.FileType.REGULAR)
            tile.show_node(node)
            self.assertTrue(tile.tick.get_active())
            self.assertEqual(tile.tick.get_halign() == Gtk.Align.START
                             or tile.get_first_child() is tile.tick, True)

    def test_a_tile_on_show_follows_what_is_done_to_its_file(self):
        editor = self.drivers()
        editor.grid_button.set_active(True)
        node = editor.grid.selection.get_item(0)
        tile = Tile(act=editor.act)
        tile.show_node(node)
        editor.act(node)  # as the Delete key does
        self.assertTrue(tile.has_css_class("left-out"))
        self.assertFalse(tile.tick.get_active())
        flip(tile)
        self.assertFalse(tile.has_css_class("left-out"))
        tile.forget_node()
        editor.act(node)
        self.assertFalse(tile.has_css_class("left-out"))  # it shows another now

    def test_showing_a_row_does_not_click_its_tick(self):
        clicked = []
        line = TreeLine(lambda node: None, clicked.append)
        editor = self.drivers()
        flip(self.lines(editor)[0])
        for row in self.rows(editor)[:3]:  # one widget, reused
            line.show_row(row)
            line.forget_row()
        self.assertEqual(clicked, [])

    def test_no_scrollbar_floats_over_the_buttons(self):
        editor = self.window.page
        self.assertFalse(editor.list_scroll.get_overlay_scrolling())
        self.assertFalse(editor.grid.scroll.get_overlay_scrolling())

    def test_adding_again_what_is_crossed_out_lists_it_once(self):
        editor = self.drivers()
        flip(self.lines(editor)[0])
        editor.add_paths([self.path("Drivers")])
        self.assertEqual(self.names(editor), ["Drivers"])
        self.assertFalse(self.lines(editor)[0].has_css_class("left-out"))
        self.assertEqual(self.asked, [])

    def test_what_was_left_out_shows_after_opening_again(self):
        compilation = Compilation()
        compilation.add(self.folder_of_drivers()).leave_out("readme.txt")
        compilation.save(self.path("part.gpyro"))
        self.window.open_file(self.path("part.gpyro"))
        editor = self.window.page
        wait_until(lambda: "counting" not in editor.total.get_label())
        self.assertEqual(self.rows(editor)[2].get_item().state, "left")
        self.assertFalse(editor.dirty)

    def saved(self, name):
        path = self.path(name)
        Compilation("SAVED").save(path)
        return path

    def menu(self):
        """The menu as it opens."""
        popover = self.window.menu_button.get_popover()
        popover.fill()
        return popover

    def recents(self):
        """(name, size, disc) of each file the menu offers."""
        return [tuple(label.get_label() for label in row.labels)
                for row in self.menu().recents]

    def test_the_menu_starts_and_opens_and_leads_to_the_rest(self):
        menu = self.menu()
        self.assertEqual(
            [(button.label, button.get_action_name()) for button in menu.entries],
            [("New", "win.new"), ("Open…", "win.open"), ("Language", None),
             ("About gPyro", "app.about"), ("Quit", "app.quit")])
        self.assertEqual(self.recents(), [])
        self.assertFalse(menu.recent_part.get_visible())

    def test_language_opens_in_the_menu_and_back(self):
        menu = self.menu()
        self.assertEqual(menu.stack.get_visible_child_name(), "main")
        menu.entries[2].emit("clicked")
        self.assertEqual(menu.stack.get_visible_child_name(), "language")
        self.assertEqual(
            [choice.get_label() for choice in menu.languages],
            ["Automatic (system language)", "English", "Deutsch", "Français",
             "Русский", "Български"])
        menu.back.emit("clicked")
        self.assertEqual(menu.stack.get_visible_child_name(), "main")

    def test_a_saved_compilation_is_offered_with_its_size_and_disc(self):
        editor = self.editor()
        editor.add_paths([self.big("one", 500_000_000),
                          self.big("two", 100_000_000)])
        wait_until(editor.burn.get_sensitive)
        self.save_as(editor, "Holiday.gpyro")
        self.assertEqual(
            self.recents(),
            [("Holiday", GLib.format_size(600_000_000), "on a CD")])
        # What is counted after a change counts once it is saved.
        editor.add_paths([self.big("three", 300_000_000)])
        wait_until(editor.burn.get_sensitive)
        self.assertEqual(self.recents()[0][1], GLib.format_size(600_000_000))
        self.save_as(editor, "Holiday.gpyro")
        self.assertEqual(self.recents()[0][1], GLib.format_size(900_000_000))
        self.assertEqual(self.recents()[0][2], "on a DVD")

    def test_a_recent_file_is_opened_from_the_menu(self):
        saved = self.saved("c.gpyro")
        image = self.file("rescue.iso", "abc")
        self.open_from_menu(saved)
        self.open_from_menu(image)
        self.assertEqual([row[0] for row in self.recents()], ["rescue.iso", "c"])
        row = self.menu().recents[1]
        self.assertEqual(row.get_action_name(), "win.open-recent")
        self.window.activate_action("win.open-recent",
                                    row.get_action_target_value())
        self.assertIsInstance(self.window.page, EditorPage)
        self.assertEqual(self.window.page.path, saved)
        self.assertEqual([row[0] for row in self.recents()], ["c", "rescue.iso"])

    def test_a_compilation_not_taken_is_not_remembered(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.yes = False  # keep the changes
        self.open_from_menu(self.saved("c.gpyro"))
        self.assertEqual(self.recents(), [])

    def test_nothing_is_opened_from_the_menu_during_a_burn(self):
        self.open_from_menu(self.saved("c.gpyro"))
        self.window.set_busy(True)
        self.assertFalse(self.window.lookup_action("open-recent").get_enabled())
        self.window.set_busy(False)
        self.assertTrue(self.window.lookup_action("open-recent").get_enabled())

    def test_another_language_keeps_the_burn_page_and_the_compilation(self):
        self.addCleanup(i18n.set_language, "en")
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.window.show_burn(image=self.file("a.iso"))
        i18n.set_language("fr")
        self.window.relocalize()
        page = self.window.page
        self.assertIs(self.window.stack.get_visible_child(), page)
        wait_until(page.start.get_sensitive)
        self.assertEqual(page.start.get_label(), "Graver")
        self.window.go_back()
        self.assertEqual(self.window.page.burn.get_label(), "Graver…")
        self.assertEqual(self.names(self.window.page), ["a.txt"])
        self.assertTrue(self.window.page.dirty)

    def test_it_starts_with_an_empty_compilation(self):
        self.assertIsInstance(self.window.page, EditorPage)
        self.assertEqual(self.names(self.window.page), [])
        self.assertFalse(self.window.back.get_visible())

    def test_open_in_the_menu_takes_a_compilation_or_an_image(self):
        self.open_from_menu(self.saved("c.gpyro"))
        self.assertEqual(self.window.page.volume.get_text(), "SAVED")
        self.open_from_menu(self.file("a.ISO"))
        self.assertIsInstance(self.window.page, BurnPage)
        # From the burn page, another compilation can be opened.
        self.open_from_menu(self.saved("d.gpyro"))
        self.assertIsInstance(self.window.page, EditorPage)
        self.assertEqual(len(self.window.pages), 1)

    def test_new_and_open_ask_before_unsaved_changes_are_lost(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.yes = False
        self.window.lookup_action("new").activate(None)
        self.open_from_menu(self.saved("c.gpyro"))
        wait_until(lambda: len(self.asked) == 2)
        GLib.MainContext.default().iteration(False)
        self.assertIs(self.window.page, editor)
        self.yes = True
        self.window.lookup_action("new").activate(None)
        wait_until(lambda: self.window.page is not editor)
        self.assertEqual(self.names(self.window.page), [])

    def test_files_and_folders_dropped_on_an_empty_compilation_are_added(self):
        os.mkdir(self.path("photos.iso"))  # a folder, whatever its name
        for names in (["photos.iso"], ["a.txt"], ["b.iso", "c.gpyro"]):
            paths = [self.path(n) if n == "photos.iso" else self.file(n)
                     for n in names]
            editor = self.editor()
            drop(editor.drop_area, *paths)
            self.assertEqual(self.names(self.window.page), names)

    def test_a_compilation_dropped_on_an_empty_one_is_opened(self):
        drop(self.window.page.drop_area, self.saved("c.gpyro"))
        self.assertEqual(self.window.page.volume.get_text(), "SAVED")

    def test_an_image_dropped_on_an_empty_compilation_goes_to_the_burn_page(self):
        drop(self.window.page.drop_area, self.file("a.img"))
        self.assertIsInstance(self.window.page, BurnPage)
        self.assertFalse(self.window.page.busy)

    def test_an_image_dropped_among_files_is_one_of_them(self):
        editor = self.editor()
        drop(editor.drop_area, self.file("a.txt"))
        drop(editor.drop_area, self.file("b.iso"))
        self.assertEqual(self.names(editor), ["a.txt", "b.iso"])

    def test_a_bad_compilation_is_said(self):
        self.window.open_compilation(self.file("bad.gpyro", "nonsense"))
        self.assertEqual(self.errors[0][0], "Cannot load the compilation")

    def test_files_are_added_counted_and_removed(self):
        editor = self.editor()
        self.picked = [[Gio.File.new_for_path(self.file("a.txt"))]]
        self.window.lookup_action("add-files").activate(None)
        wait_until(lambda: "counting" not in editor.total.get_label())
        self.assertIn("1 item, 3 bytes.", editor.total.get_label())
        editor.selection.select_item(0, True)
        self.press_delete(editor)
        self.assertEqual(self.names(editor), [])
        self.assertFalse(editor.burn.get_sensitive())
        self.assertTrue(editor.hint.get_visible())

    def test_each_row_shows_its_own_size(self):
        editor = self.editor()
        editor.add_paths([self.file("a", "a"), self.file("b", "bbbbb")])
        wait_until(lambda: "counting" not in editor.total.get_label())
        sizes = [self.shown(row)[2] for row in self.rows(editor)]
        self.assertEqual(sizes, ["1 byte", "5 bytes"])

    def test_what_cannot_be_added_is_said(self):
        editor = self.editor()
        path = self.file("a.txt")
        editor.add_paths([path, path])
        self.assertEqual(self.names(editor), ["a.txt"])
        self.assertIn("already on the disc", self.errors[0][1])

    def save_as(self, editor, name):
        self.picked = [Gio.File.new_for_path(self.path(name))]
        self.window.save_button.emit("clicked")

    def test_save_is_an_icon_in_the_header_for_the_compilation(self):
        button = self.window.save_button
        self.assertEqual((button.get_icon_name(), button.get_action_name()),
                         ("document-save-symbolic", "win.save"))
        self.assertEqual(list(buttons(self.window.page, "Save compilation…")), [])
        save = self.window.lookup_action("save")
        self.window.show_burn(image=self.file("a.iso"))
        self.assertFalse(save.get_enabled())  # there is nothing to save there
        self.assertFalse(button.get_visible())
        self.window.go_back()
        self.assertTrue(save.get_enabled() and button.get_visible())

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

    def test_closing_with_unsaved_changes_asks(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        self.yes = False
        self.assertTrue(self.window.emit("close-request"))
        wait_until(lambda: self.asked)

    def burn(self):
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        wait_until(lambda: "DVD+RW" in page.disc.get_label())
        page.start.emit("clicked")
        return page

    def test_a_disc_put_in_is_shown_without_a_refresh(self):
        # No disc at first; the user puts one in and closes the tray, and gPyro
        # reads it on its own, the kernel status having changed.
        self.file("pyro.disc", "no disc, or one the drive cannot identify")
        present = [media.CDS_DISC_OK - 3]  # a "no disc" status, not disc-ok
        with mock.patch.object(drivepage, "POLL_MS", 30), \
                mock.patch.object(drivepage.media, "status", lambda device: present[0]):
            self.window.show_burn(image=self.file("a.iso"))
            page = self.window.page
            wait_until(lambda: "Insert a disc" in page.verdict.get_label())
            os.remove(self.path("pyro.disc"))  # a disc is now in the drive
            present[0] = media.CDS_DISC_OK     # and the tray is closed
            wait_until(lambda: "DVD+RW" in page.disc.get_label())

    def test_the_disc_watch_stops_once_the_burn_page_is_left(self):
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        self.assertTrue(page._watch_media())   # it keeps watching while shown
        self.window.go_back()
        self.assertIsInstance(self.window.page, EditorPage)
        self.assertFalse(page._watch_media())  # and stops once the page is gone

    def test_a_burn_shows_how_it_ends(self):
        for status, said in ((0, "Burned and verified"),
                             (1, "Failed: pyro stopped unexpectedly")):
            self.file("pyro.status", str(status))
            page = self.burn()
            self.assertTrue(self.window.emit("close-request"))  # refused
            self.assertEqual(self.errors[-1][0], "A burn is running")
            self.assertEqual(self.icons[-1], "dialog-information")
            self.assertFalse(self.window.back.get_sensitive())
            for name in ("new", "open"):
                self.assertFalse(self.window.lookup_action(name).get_enabled())
            wait_until(lambda: not page.busy)
            self.assertIn(said, page.status.get_label())
            if status == 0:
                self.assertEqual(page.spiral.burnt.written, 100)
            self.assertTrue(self.window.back.get_sensitive())
            log = page.log.get_buffer()
            self.assertIn("closing...", log.get_text(log.get_start_iter(),
                                                     log.get_end_iter(), False))
            page.done.emit("clicked")
            self.assertFalse(self.window.back.get_visible())  # nowhere to go back to

    def data_disc(self, disc):
        """The burn page of a compilation, once the disc has been read."""
        self.file("pyro.disc", f"{disc}, blank, 700 MiB free\n")
        editor = self.editor()
        editor.add_paths([self.file(f"{disc}.txt")])
        wait_until(editor.burn.get_sensitive)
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
        self.assertFalse(page.settings.get_visible())
        wait_until(page.start.get_sensitive)
        self.assertIsNone(page.format)

    def image_page(self, disc=None, size=3):
        if disc:
            self.file("pyro.disc", disc + "\n")
        self.window.show_burn(image=self.file("a.iso", "x" * size))
        page = self.window.page
        wait_until(lambda: page.verdict.get_label() or page.start.get_sensitive())
        return page

    def test_settings_are_offered_only_when_the_disc_can_take_the_job(self):
        page = self.image_page("CD-R, complete, 0 MiB free")
        self.assertIn("closed", page.verdict.get_label())
        self.assertFalse(page.settings.get_visible())
        self.assertFalse(page.start.get_sensitive())
        self.file("pyro.disc", "CD-R, blank, 700 MiB free\n")
        page.refresh.emit("clicked")
        wait_until(page.start.get_sensitive)
        self.assertTrue(page.settings.get_visible())
        self.assertEqual(page.status.get_label(), "Ready to burn")
        self.assertFalse(page.verdict.get_visible())

    def erasing(self, disc="CD-RW, complete, 0 MiB free"):
        page = self.image_page(disc)
        wait_until(page.start.get_sensitive)
        return page

    def test_a_disc_to_be_erased_says_so_before_anything_happens(self):
        page = self.erasing()
        self.assertEqual(page.start.get_label(), "Erase and burn")
        self.assertEqual(page.verdict.get_label(),
                         "The CD-RW will be erased first.")
        self.assertFalse(page.simulate.get_visible())  # erasing is no test
        self.assertEqual(self.asked, [])
        self.assertFalse(os.path.exists(self.path("pyro.blank")))

    def test_the_disc_is_erased_and_then_burned_after_one_yes(self):
        page = self.erasing()
        page.start.emit("clicked")
        wait_until(lambda: not page.busy and page.done.get_visible())
        self.assertEqual(self.asked, ["Erase this disc?"])
        self.assertEqual(self.icons, ["dialog-warning"])
        with open(self.path("pyro.blank")) as blank:
            self.assertEqual(blank.read(), "-d /dev/sr9 blank\n")
        with open(self.path("pyro.args")) as burned:
            self.assertIn(" burn ", burned.read())
        self.assertEqual(page.status.get_label(), "Burned and verified")

    def test_no_to_erasing_leaves_the_disc_and_the_settings(self):
        self.yes = False
        page = self.erasing()
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertFalse(os.path.exists(self.path("pyro.args")))
        self.assertTrue(page.options.get_visible())

    def test_a_disc_that_cannot_be_erased_is_not_burned(self):
        self.file("pyro.stuck", "")
        page = self.erasing()
        page.start.emit("clicked")
        wait_until(lambda: not page.busy and page.done.get_visible())
        self.assertEqual(page.status.get_label(), "Failed: the drive gave up")
        self.assertFalse(os.path.exists(self.path("pyro.args")))

    def test_a_dvd_rw_left_open_afterwards_is_blanked_fully(self):
        page = self.erasing("DVD-RW (sequential), complete, 0 MiB free")
        page.keep_open.set_active(True)
        page.start.emit("clicked")
        wait_until(lambda: not page.busy and page.done.get_visible())
        with open(self.path("pyro.blank")) as blank:
            self.assertEqual(blank.read(), "-d /dev/sr9 blank --full\n")

    def burned(self, disc="CD-RW, appendable, 600 MiB free", size=3):
        """Burn files onto a disc; returns what pyro burn was given."""
        self.file("pyro.disc", disc + "\n")
        self.window.show_burn(files=["/x=/x"], volume="DATA", size=size)
        page = self.window.page
        wait_until(page.start.get_sensitive)
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        if not os.path.exists(self.path("pyro.args")):
            return None
        with open(self.path("pyro.args")) as file:
            return file.read()

    def test_files_on_the_disc_are_kept_if_chosen(self):
        self.assertIn("--append ", self.burned())
        # The one question; pyro's own is answered with it.
        self.assertEqual(self.asked, ["This disc already has files"])
        self.assertEqual(self.offered, [[("Keep the old files", True),
                                         ("Erase the disc first", True)]])
        self.assertFalse(os.path.exists(self.path("pyro.blank")))
        self.assertTrue(self.window.page.done.get_visible())

    def test_the_disc_is_erased_first_if_chosen(self):
        self.choice = 1
        self.assertNotIn("--append", self.burned())
        self.assertEqual(self.asked, ["This disc already has files"])
        with open(self.path("pyro.blank")) as blank:
            self.assertEqual(blank.read(), "-d /dev/sr9 blank\n")
        self.assertEqual(self.window.page.spiral.burnt.capacity, 703 * 512)

    def test_a_disc_written_once_can_show_only_the_new_files(self):
        self.choice = 1
        self.assertNotIn("--append", self.burned("CD-R, appendable, 600 MiB free"))
        self.assertEqual(self.offered[0][1], ("Show only the new files", True))
        self.assertEqual(self.asked, ["This disc already has files"])

    def test_cancelling_leaves_the_disc_alone(self):
        self.choice = None
        self.assertIsNone(self.burned())
        self.assertTrue(self.window.page.options.get_visible())

    def test_what_fits_only_an_erased_disc_offers_just_that(self):
        self.choice = 1
        self.burned("CD-RW, appendable, 1 MiB free", size=5 << 20)
        self.assertEqual(self.offered[0][0], ("Keep the old files", False))
        self.assertTrue(os.path.exists(self.path("pyro.blank")))

    def test_a_blank_disc_or_a_test_write_asks_nothing_about_files(self):
        self.burned("CD-RW, blank, 700 MiB free")
        self.assertEqual(self.offered, [])

    def test_losing_udf_by_keeping_is_still_asked(self):
        self.file("pyro.warn", "The disc has UDF and what is added will not.\n")
        self.burned()
        self.assertEqual(self.asked,
                         ["This disc already has files", "Write to the disc?"])

    def test_the_refresh_button_says_refresh(self):
        self.assertEqual(self.image_page().refresh.get_tooltip_text(), "Refresh")

    def test_what_does_not_fit_is_not_offered(self):
        page = self.image_page("CD-R, blank, 0 MiB free")
        self.assertIn("does not fit", page.verdict.get_label())
        self.assertFalse(page.start.get_sensitive())

    def test_a_drive_that_cannot_write_is_said(self):
        table = self.file("drives.txt", "drive name:\tsr9\nCan write CD-R:\t0\n")
        with mock.patch.object(burn, "DRIVE_TABLE", table):
            page = self.image_page("CD-R, blank, 700 MiB free")
        self.assertIn("This drive cannot write", page.verdict.get_label())

    def test_only_settings_the_disc_allows_are_shown(self):
        page = self.image_page("DVD+RW, blank, 4483 MiB free")
        self.assertFalse(page.simulate.get_visible())
        self.assertFalse(page.keep_open.get_visible())
        self.file("pyro.disc", "CD-R, blank, 700 MiB free\n")
        page.refresh.emit("clicked")
        wait_until(page.simulate.get_visible)
        self.assertTrue(page.keep_open.get_visible())
        page.simulate.set_active(True)
        self.file("pyro.disc", "DVD+R, blank, 4483 MiB free\n")
        page.refresh.emit("clicked")
        wait_until(lambda: "DVD+R" in page.disc.get_label())
        self.assertFalse(page.simulate.get_visible())
        self.assertFalse(page.simulate.get_active())  # nor left ticked
        self.assertTrue(page.keep_open.get_visible())

    def mounted(self, error=""):
        """The disc of the fake drive is mounted; unmounting it gives `error`."""
        table = self.file("mounts", "/dev/sr9 /media/me/OLD udf ro 0 0\n")
        unmounted = []

        def unmount(point, on_done):
            unmounted.append(point)
            if not error:
                self.file("mounts", "")
            GLib.idle_add(lambda: on_done(error) and False)

        for name, value in (("TABLE", table), ("unmount", unmount)):
            patch = mock.patch.object(mounts, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        return unmounted

    def test_a_mounted_disc_is_unmounted_when_the_user_agrees(self):
        unmounted = self.mounted()
        page = self.burn()
        wait_until(lambda: os.path.exists(self.path("pyro.args")) and not page.busy)
        self.assertEqual(unmounted, ["/media/me/OLD"])
        self.assertEqual(self.asked, ["Unmount the disc?", "Write to the disc?"])
        self.assertEqual(page.status.get_label(), "Burned and verified")

    def test_a_disc_left_mounted_is_not_written(self):
        unmounted, self.yes = self.mounted(), False
        page = self.burn()
        wait_until(lambda: self.asked)
        GLib.MainContext.default().iteration(False)
        self.assertEqual((unmounted, page.busy), ([], False))
        self.assertTrue(page.start.get_sensitive())
        self.assertFalse(os.path.exists(self.path("pyro.args")))

    def test_a_disc_that_cannot_be_unmounted_is_said(self):
        self.mounted("target is busy")
        page = self.burn()
        wait_until(lambda: self.errors)
        self.assertEqual(self.errors, [("Cannot unmount the disc", "target is busy")])
        self.assertTrue(page.start.get_sensitive())
        self.assertFalse(os.path.exists(self.path("pyro.args")))

    def test_with_several_drives_one_is_chosen_first(self):
        self.file("pyro.drives", "/dev/sr8  FIRST\n/dev/sr9  SECOND\n")
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        self.assertEqual(page.drive.get_selected_item().get_string(), "Choose a drive…")
        self.assertFalse(page.settings.get_visible())
        self.assertFalse(page.start.get_sensitive())
        page.drive.set_selected(2)
        wait_until(page.start.get_sensitive)
        self.assertIn("-d /dev/sr9 ", self.written_with(page))
        page.refresh.emit("clicked")
        self.assertEqual(page.drive.get_selected(), 2)

    def test_the_slowest_speed_is_written_and_always_verified(self):
        page = self.data_disc("DVD+RW")
        args = self.written_with(page)
        self.assertIn("--speed 1385 ", args)
        self.assertNotIn("--no-verify", args)

    def test_the_drives_slowest_speed_is_used(self):
        self.file("pyro.disc",
                  "DVD+RW, blank, 4483 MiB free\nWrite speeds: 3324, 5540 kB/s\n")
        page = self.burn()
        wait_until(lambda: not page.busy)
        with open(self.path("pyro.args")) as file:
            self.assertIn("--speed 3324 ", file.read())

    def test_a_verification_can_be_cancelled(self):
        self.file("pyro.verify", "slow")
        page = self.burn()
        wait_until(lambda: page.cancel.get_label() == "Cancel verification")
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertEqual(page.status.get_label(),
                         "Written, but the verification was cancelled.")
        os.remove(self.path("pyro.verify"))
        wait_until(page.start.get_sensitive)
        page.start.emit("clicked")
        self.assertEqual(page.cancel.get_label(), "Cancel burn")
        wait_until(lambda: not page.busy)

    def test_a_disc_that_differs_is_said(self):
        self.file("pyro.verify", "bad")
        page = self.burn()
        wait_until(lambda: not page.busy)
        self.assertEqual(page.status.get_label(),
                         "Verification failed: the disc does not hold what was sent.")

    def test_no_at_the_question_goes_back_to_the_settings(self):
        self.yes = False
        page = self.burn()
        wait_until(lambda: not page.busy)
        self.assertEqual(self.icons, ["dialog-warning"])  # data can be lost
        self.assertTrue(page.options.get_visible())
        self.assertFalse(page.progress.get_visible() or page.done.get_visible())
        wait_until(page.start.get_sensitive)
        self.assertEqual(page.status.get_label(), "Ready to burn")

    def test_an_old_pyro_is_not_used(self):
        self.file("pyro.version", "pyro 0.0.2\n")
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        self.assertIn("pyro 0.0.5 or later is needed", page.status.get_label())
        self.assertFalse(page.start.get_sensitive())

    def fit(self, disc="DVD+RW, blank, 4483 MiB free", files=(("a.txt", "abc"),)):
        """An editor that has seen the drive and counted its files."""
        self.file("pyro.disc", disc + "\n")
        editor = self.editor()
        editor.add_paths([self.file(*each) for each in files])
        wait_until(lambda: "counting" not in editor.total.get_label())
        return editor

    def stops(self, editor):
        """The discs under the bar, and the one in use."""
        buttons = editor.fit.stops
        return (next(i for i, b in enumerate(buttons) if b.get_active()),
                [b.get_child().get_first_child().get_label() for b in buttons])

    def used(self, editor):
        lit, names = self.stops(editor)
        return names[lit]

    def big(self, name, size):
        path = self.path(name)
        with open(path, "wb") as file:
            file.truncate(size)
        return path

    def add(self, editor, name, size):
        editor.add_paths([self.big(name, size)])
        wait_until(lambda: "counting" not in editor.total.get_label())

    def test_the_disc_grows_with_the_files(self):
        editor = self.editor()
        self.assertEqual(self.stops(editor),
                         (0, ["CD", "DVD", "DVD DL", "BD", "BD DL", "BD XL"]))
        self.assertIn(f"Room for {GLib.format_size(737_280_000)} on a CD.",
                      editor.total.get_label())
        for name, size, kind in (("a", 10**9, "DVD"), ("b", 6 * 10**9, "DVD DL"),
                                 ("c", 10 * 10**9, "BD"),
                                 ("d", 20 * 10**9, "BD DL"),
                                 ("e", 40 * 10**9, "BD XL")):
            self.add(editor, name, size)
            self.assertEqual(self.used(editor), kind)
            self.assertIn(f"Fits on a {kind}, ", editor.total.get_label())
            self.assertTrue(editor.burn.get_sensitive())

    def test_more_than_the_biggest_disc_holds(self):
        editor = self.editor()
        self.add(editor, "all", 101 * 10**9)
        self.assertEqual(self.used(editor), "BD XL")
        self.assertIn("too big for a BD XL.", editor.total.get_label())
        self.assertTrue(editor.total.has_css_class("error"))
        self.assertFalse(editor.burn.get_sensitive())

    def test_a_disc_clicked_is_kept_until_clicked_again(self):
        editor = self.editor()
        editor.fit.stops[0].emit("clicked")
        self.add(editor, "a", 10**9)
        self.assertEqual(self.used(editor), "CD")
        self.assertIn("too big for a CD (kept).", editor.total.get_label())
        self.assertFalse(editor.burn.get_sensitive())
        editor.fit.stops[3].emit("clicked")
        self.assertEqual(self.used(editor), "BD")
        self.assertIn("Fits on a BD (kept)", editor.total.get_label())
        self.assertTrue(editor.burn.get_sensitive())
        self.assertIn("Kept", editor.fit.stops[3].get_tooltip_text())
        editor.fit.stops[3].emit("clicked")
        self.assertEqual(self.used(editor), "DVD")
        self.assertNotIn("kept", editor.total.get_label())

    def test_files_that_exactly_fill_a_disc_fit(self):
        editor = self.editor()
        self.add(editor, "full", 737_280_000)
        self.assertIn("Fits on a CD, 0 bytes free", editor.total.get_label())
        self.assertTrue(editor.burn.get_sensitive())
        self.assertFalse(editor.total.has_css_class("error"))

    def test_what_was_added_has_a_colour_of_its_own(self):
        editor = self.editor()
        editor.add_paths([self.folder_of_drivers(), self.file("a.txt")])
        colours = []
        for row in self.rows(editor):
            line = TreeLine(lambda node: None, lambda node: None)
            line.show_row(row)
            colours.append(line.swatch.get_css_classes()
                           if line.swatch.get_visible() else None)
        self.assertEqual(colours, [["swatch", "swatch-0"], None, None, None, ["swatch", "swatch-1"]])

    def test_the_empty_compilation_says_what_to_do(self):
        editor = self.editor()
        self.assertEqual(list(buttons(editor.hint, "Open…")), [])
        self.assertEqual(editor.hint.heading.get_label(),
                         "Drop files and folders here")
        self.assertEqual(editor.hint.drive.position, 0)  # the tray is in

    def test_the_tray_opens_while_files_are_dragged_over(self):
        editor = self.editor()
        target = next(c for c in editor.drop_area.observe_controllers()
                      if isinstance(c, Gtk.DropTarget))
        target.emit("enter", 0, 0)
        self.assertEqual(
            (editor.hint.heading.get_label(), editor.hint.drive.position,
             editor.drop_area.has_css_class("dragging")),
            ("Let go to add them", 1, True))
        target.emit("leave")
        self.assertEqual(
            (editor.hint.heading.get_label(), editor.hint.drive.position,
             editor.drop_area.has_css_class("dragging")),
            ("Drop files and folders here", 0, False))
        # A drop ends the dragging too.
        target.emit("enter", 0, 0)
        drop(editor.drop_area, self.file("a.txt"))
        self.assertFalse(editor.drop_area.has_css_class("dragging"))

    def test_add_takes_files_or_folders(self):
        editor = self.editor()
        os.mkdir(self.path("folder"))
        self.picked = [[Gio.File.new_for_path(self.path("folder"))]]
        self.window.lookup_action("add-folders").activate(None)
        self.assertEqual(self.names(editor), ["folder"])

    def facts(self, page):
        return [(big.get_label(), small.get_label())
                for big, small in page.view.facts]

    def finished_burn(self):
        page = self.burn()
        wait_until(lambda: not page.busy)
        return page

    def test_while_burning_only_the_disc_and_its_figures_are_shown(self):
        self.file("pyro.verify", "slow")
        page = self.burn()
        wait_until(lambda: page.spiral.burnt.verified)
        self.assertFalse(page.options.get_visible())  # the settings are gone
        self.assertFalse(page.start.get_visible() or page.done.get_visible())
        burnt = page.spiral.burnt
        self.assertEqual((burnt.written, burnt.verified, burnt.head), (100, 40, 40))
        size = GLib.format_size(3)
        self.assertEqual(self.facts(page)[0],
                         (GLib.format_size(1), f"of {size} verified"))
        self.assertEqual(self.facts(page)[3], ("0", "problems"))
        self.assertEqual(page.status.get_label(), "Verifying")
        # pyro does not lock the tray to read the disc back.
        self.assertIn("Do not open the tray.", page.detail.get_label())
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)

    def test_the_file_system_counts_against_the_disc_in_the_drive(self):
        # 2 bytes of files, but an image of 2 MiB; the disc has 1 MiB.
        self.file("pyro.sectors", "1024 sectors\n")
        self.file("pyro.disc", "CD-R, blank, 1 MiB free\n")
        editor = self.editor()
        editor.add_paths([self.file("a.txt", "ab")])
        wait_until(editor.burn.get_sensitive)
        editor.burn.emit("clicked")
        page = self.window.page
        wait_until(page.verdict.get_visible)
        self.assertEqual(page.verdict.get_label(),
                         "It does not fit: 2 MiB are needed and the CD-R has "
                         "1 MiB free.")
        self.assertFalse(page.start.get_sensitive())

    def test_another_disc_format_is_measured_again(self):
        self.file("pyro.sectors", "100 sectors\n")
        editor = self.editor()
        editor.add_paths([self.file("a.txt", "ab")])
        wait_until(editor.burn.get_sensitive)
        editor.burn.emit("clicked")
        page = self.window.page
        wait_until(page.start.get_sensitive)
        with open(self.path("pyro.iso")) as asked:
            self.assertIn("--udf-version 1.02 ", asked.read())
        self.file("pyro.sectors", "9000000 sectors\n")
        page.format.set_selected(0)  # no UDF
        wait_until(page.verdict.get_visible)
        self.assertIn("It does not fit", page.verdict.get_label())
        with open(self.path("pyro.iso")) as asked:
            self.assertNotIn("--udf", asked.read())

    def test_the_bar_counts_the_file_system_too(self):
        # A CD holds 360000 sectors; the image is one more than that.
        self.file("pyro.sectors", "360001 sectors\n")
        editor = self.editor()
        editor.add_paths([self.file("a.txt", "ab")])
        wait_until(lambda: editor.fit.stops[1].get_active())  # DVD
        self.assertIn("2 bytes. Fits on a DVD", editor.total.get_label())
        editor.fit.stops[0].emit("clicked")  # keep the CD
        wait_until(lambda: not editor.burn.get_sensitive())
        self.assertIn("too big for a CD", editor.total.get_label())

    def test_the_burn_screen_fits_a_short_window(self):
        def needs():
            return self.window.measure(Gtk.Orientation.VERTICAL, -1)[0]

        page = self.finished_burn()
        self.assertLess(needs(), 360)  # the disc and figures scroll
        page.back_to_settings()
        wait_until(page.start.get_sensitive)
        self.assertLess(needs(), 360)

    def test_done_after_an_image_returns_to_an_empty_compilation(self):
        page = self.finished_burn()
        self.assertEqual((page.status.get_label(), page.done.get_label()),
                         ("Burned and verified", "Done"))
        self.assertTrue(page.done.get_visible())
        self.assertFalse(page.start.get_visible() or page.options.get_visible())
        self.assertEqual(page.spiral.burnt.verified, 100)
        self.assertIsNone(page.spiral.burnt.head)
        self.assertEqual(self.facts(page)[2], ("0 min", "left"))
        self.assertFalse(page.details.get_expanded())
        old = self.window.page
        page.done.emit("clicked")
        self.assertIsNot(self.window.page, old)
        self.assertEqual(len(self.window.pages), 1)
        self.assertEqual(self.names(self.window.page), [])

    def test_done_after_a_compilation_returns_to_it(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt", "abc")])
        wait_until(editor.burn.get_sensitive)
        editor.burn.emit("clicked")
        page = self.window.page
        wait_until(page.start.get_sensitive)
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        page.done.emit("clicked")
        self.assertIs(self.window.page, editor)

    def test_done_keeps_a_compilation_that_is_not_saved(self):
        editor = self.editor()
        editor.add_paths([self.file("a.txt")])
        page = self.finished_burn()  # an image, over the compilation
        page.done.emit("clicked")
        self.assertIs(self.window.page, editor)

    def test_back_after_a_burn_returns_to_the_settings(self):
        page = self.finished_burn()
        self.window.back.emit("clicked")
        self.assertIs(self.window.page, page)
        self.assertTrue(page.options.get_visible())
        self.assertFalse(page.done.get_visible())
        wait_until(page.start.get_sensitive)
        self.assertEqual((page.status.get_label(), page.start.get_label()),
                         ("Ready to burn", "Burn"))
        self.window.back.emit("clicked")
        self.assertIsNot(self.window.page, page)

    def test_bad_sectors_are_marked_and_counted(self):
        self.file("pyro.verify", "bad")
        page = self.finished_burn()
        self.assertEqual(page.spiral.burnt.bad, [(16, 16)])
        self.assertEqual(self.facts(page)[3], ("0", "problems"))
        self.assertIn("Verification failed", page.status.get_label())
        self.assertTrue(page.details.get_expanded())  # nothing else says why
        self.assertTrue(page.done.get_visible())

    def test_a_test_write_is_not_verified(self):
        self.file("pyro.disc", "CD-R, blank, 700 MiB free\n")
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        wait_until(page.start.get_sensitive)
        page.simulate.set_active(True)
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertEqual(page.status.get_label(), "Test write finished")
        self.assertEqual(page.spiral.burnt.verified, 0)

    def test_the_figures_and_the_disc_follow_the_writing(self):
        # The fake waits for the answer, so the events can be given by hand.
        self.window.show_burn(image=self.big("a.iso", 1_000_000))
        page = self.window.page
        wait_until(page.start.get_sensitive)
        with mock.patch.object(dialogs, "confirm"):
            page.start.emit("clicked")
            wait_until(lambda: page.job.asking)
            page._on_event(("message", "Writing from sector 1000."))
            page._on_event(("progress", 42, 97, 420, 1000))
            burnt = page.spiral.burnt
            self.assertEqual((burnt.start, burnt.written, burnt.head),
                             (1000, 420, 1420))
            self.assertEqual(burnt.capacity, 1000 + 4483 * 512)
            self.assertEqual(
                [self.facts(page)[i] for i in (0, 3)],
                [(GLib.format_size(420_000),
                  f"of {GLib.format_size(1_000_000)} written"), ("97%", "buffer")])
            self.assertEqual(page.status.get_label(), "Writing at 1x")
            self.assertIn("The tray is locked.", page.detail.get_label())
            page.cancel.emit("clicked")
            wait_until(lambda: not page.busy)
        self.assertEqual(burnt.verified, 0)

    def key(self, page):
        """The colours the figures are marked with, as a key to the disc."""
        return [next((c for c in chip.get_css_classes() if c != "chip"), None)
                if chip.get_visible() else None for chip in page.view.chips]

    def test_the_figures_are_the_key_to_the_disc(self):
        self.window.show_burn(image=self.big("a.iso", 1_000_000))
        page = self.window.page
        wait_until(page.start.get_sensitive)
        with mock.patch.object(dialogs, "confirm"):
            page.start.emit("clicked")
            wait_until(lambda: page.job.asking)
            self.assertFalse(page.view.old.get_visible())  # nothing was there before
            page._on_event(("progress", 10, 97, 100, 1000))
            self.assertEqual(self.key(page), ["chip-written", None, None, None])
            page._on_event(("message", "Writing from sector 12410."))
            self.assertTrue(page.view.old.get_visible())
            self.assertEqual(page.view.old_size.get_label(), GLib.format_size(12410 * 2048))
            self.assertTrue(page.view.old_chip.has_css_class("chip-old"))
            page._on_event(("message", "Verifying..."))
            page._on_event(("verifying", 10, 100, 1000))
            self.assertEqual(self.key(page),
                             ["chip-verified", None, None, None])
            page._on_event(("bad", 12500, 16))
            page._on_event(("verifying", 20, 200, 1000))
            page._on_event(("message", "unreadable: a"))
            self.assertEqual(self.key(page),
                             ["chip-verified", None, None, "chip-bad"])
            page.cancel.emit("clicked")
            wait_until(lambda: not page.busy)

    def test_a_low_buffer_is_pointed_out_until_the_writing_ends(self):
        self.window.show_burn(image=self.big("a.iso", 1_000_000))
        page = self.window.page
        wait_until(page.start.get_sensitive)

        def shown():
            return (self.facts(page)[3], page.spiral.burnt.low,
                    page.view.warning.has_css_class("low-buffer"),
                    "The buffer is low" in page.detail.get_label())

        with mock.patch.object(dialogs, "confirm"):
            page.start.emit("clicked")
            wait_until(lambda: page.job.asking)
            page._on_event(("progress", 10, 97, 100, 1000))
            self.assertEqual(shown(), (("97%", "buffer"), False, False, False))
            page._on_event(("progress", 20, 8, 200, 1000))
            self.assertEqual(shown(), (("8%", "buffer low"), True, True, True))
            page._on_event(("message", "closing..."))
            self.assertFalse(page.spiral.burnt.low
                             or page.view.warning.has_css_class("low-buffer"))
            page.cancel.emit("clicked")
            wait_until(lambda: not page.busy)

    def test_the_speed_of_writing_and_reading_back_is_measured(self):
        self.window.show_burn(image=self.big("a.iso", 4_000_000))
        page = self.window.page
        wait_until(page.start.get_sensitive)
        clock = [0]

        def at(seconds, *event):
            clock[0] = seconds * 1_000_000
            page._on_event(event)

        with mock.patch.object(dialogs, "confirm"), \
                mock.patch.object(burn.GLib, "get_monotonic_time",
                                  lambda: clock[0]):
            page.start.emit("clicked")
            wait_until(lambda: page.job.asking)
            self.assertEqual(page.view.facts[1][0].get_label(), "–")
            at(1, "progress", 10, 97, 100, 1000)
            at(2, "progress", 20, 97, 2804, 10000)  # 2704 sectors: 4x
            self.assertEqual(page.view.facts[1][0].get_label(), "4.0×")
            self.assertEqual(page.graph.burnt.chosen, 1)  # 1x was asked for
            at(3, "message", "Verifying...")
            self.assertEqual(page.view.facts[1][0].get_label(), "–")
            at(4, "verifying", 10, 100, 10000)
            at(5, "verifying", 20, 5509, 10000)
            self.assertEqual(page.view.facts[1][0].get_label(), "8.0×")
            page._end(0)
            self.assertEqual(page.view.facts[1][0].get_label(), "–")
            self.assertEqual(
                page._result(0, "")[1],
                "Written at 4.0×, read back at 8.0×. "
                "The disc holds exactly what was sent.")
            page.cancel.emit("clicked")
            wait_until(lambda: not page.busy)

    def check_page(self, disc="DVD+R, complete, 0 MiB free"):
        self.file("pyro.disc", disc + "\n")
        editor = self.editor()
        editor.add_paths([self.file("a.txt", "x" * 4_096_000)])
        wait_until(editor.check.get_sensitive)
        editor.check.emit("clicked")
        page = self.window.page
        wait_until(lambda: disc.split(",")[0] in page.disc.get_label())
        return page

    def checked(self, **pyro):
        for name, text in pyro.items():
            self.file(f"pyro.{name}", text)
        page = self.check_page()
        page.start.emit("clicked")
        wait_until(lambda: not page.busy)
        return page

    def read_so_far(self, page):
        return page.view.facts[0][0].get_label()

    def saved_list(self, page):
        self.picked = [Gio.File.new_for_path(self.path("list.txt"))]
        page.save_list.emit("clicked")
        with open(self.path("list.txt")) as saved:
            return saved.read()

    def pyro_says(self, page, text):
        for event in pyro.Parser().feed(text):
            page._on_event(event)

    def test_there_is_a_disc_to_check_once_there_is_something_to_compare(self):
        editor = self.editor()
        self.assertFalse(editor.check.get_sensitive())
        editor.add_paths([self.big("huge", 200 * 10**9)])  # too big to burn
        wait_until(editor.check.get_sensitive)  # once it is counted

    def test_a_disc_that_matches_is_said(self):
        page = self.checked()
        self.assertEqual(
            (page.status.get_label(), page.detail.get_label()),
            ("The disc matches DATA", "All 3 files are there and read the same."))
        with open(self.path("pyro.checked")) as asked:
            self.assertEqual(asked.read(), f"-d /dev/sr9 check --each --map "
                             f"{self.path('a.txt')} /a.txt\n")
        self.assertFalse(os.path.exists(self.path("pyro.args")))  # no burn
        self.assertFalse(page.view.listing.get_visible())
        self.assertFalse(page.save_list.get_visible())
        # Everything is read, and nothing is left to wait for.
        size = GLib.format_size(2000 * 2048)
        self.assertEqual(self.facts(page), [
            (size, f"of {size} checked"), ("–", "speed"), ("0 min", "left"),
            ("0", "problems")])
        page.done.emit("clicked")
        self.assertIsInstance(self.window.page, EditorPage)

    def test_what_differs_is_listed(self):
        page = self.checked(differences="missing: b\nunreadable: c/d\n"
                                        "differs: a.txt\nonly on the disc: e\n")
        self.assertEqual(page.status.get_label(), "The disc differs from DATA")
        self.assertEqual(page.detail.get_label(), "2 of 3 files match.")
        self.assertEqual(self.facts(page)[3], ("3", "problems"))
        self.assertEqual(self.problems(page), [
            ("b", "missing"), ("c/d", "cannot be read"), ("a.txt", "different")])
        self.assertTrue(page.progress.get_visible())  # the disc stays
        self.assertEqual(
            self.saved_list(page),
            "b: missing\nc/d: cannot be read\na.txt: different\n"
            "e: only on the disc\n")

    def test_files_only_on_the_disc_are_listed_and_it_still_matches(self):
        page = self.checked(differences="only on the disc: old.txt\n")
        self.assertEqual(page.status.get_label(), "The disc matches DATA")
        self.assertEqual(self.facts(page)[3], ("0", "problems"))
        self.assertTrue(page.view.listing.get_visible())
        self.assertEqual(self.saved_list(page), "old.txt: only on the disc\n")

    def test_a_check_that_cannot_be_made_is_said(self):
        page = self.checked(stuck="")
        self.assertEqual((page.status.get_label(), page.detail.get_label()),
                         ("The disc could not be checked", "the drive gave up"))

    def test_a_check_shows_how_far_it_is_and_can_be_cancelled(self):
        self.file("pyro.slow", "")
        page = self.check_page()
        page.start.emit("clicked")
        wait_until(lambda: self.read_so_far(page) == GLib.format_size(800 * 2048))
        self.assertEqual(page.spiral.burnt.verified, 800)  # of 2000 sectors
        self.assertTrue(self.window.emit("close-request"))
        self.assertEqual(self.errors[-1][0], "A check is running")
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertEqual(page.status.get_label(), "The check was cancelled.")
        self.window.back.emit("clicked")
        self.assertTrue(page.options.get_visible())

    def test_checking_draws_the_same_speed_chart_as_burning(self):
        page = self.check_page()
        clock = [0]
        self.file("pyro.slow", "")

        def at(seconds, percent):
            clock[0] = seconds * 1_000_000
            page._on_event(("reading", percent, percent * 20, 2000))

        with mock.patch.object(checkpage.GLib, "get_monotonic_time",
                               lambda: clock[0]):
            page.start.emit("clicked")
            self.assertTrue(page.graph.get_visible())
            self.assertIs(page.graph.burnt, page.spiral.burnt)
            self.assertEqual(self.facts(page)[1], ("–", "speed"))
            at(1, 10)
            at(2, 44)  # 680 sectors of 2048 bytes in a second, 1x DVD is 676
            self.assertEqual(self.facts(page)[1], ("1.0×", "speed"))
            self.assertEqual(page.graph.burnt.reading.samples,
                             [(880, page.graph.burnt.reading.latest)])
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)

    def test_a_check_moves_by_the_sectors_pyro_names(self):
        self.file("pyro.slow", "")
        page = self.check_page()
        page.start.emit("clicked")
        for event in pyro.Parser().feed("\rreading   0%  sector 7/9000\r"):
            page._on_event(event)
        self.assertEqual((page.spiral.burnt.verified, page.graph.burnt.capacity),
                         (7, 9000))
        self.assertEqual(self.facts(page)[2], ("–", "left"))  # too early
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)

    def test_the_chart_stays_after_the_check_with_the_average(self):
        page = self.checked(differences="differs: a.txt\n")
        self.assertTrue(page.graph.get_visible())
        self.assertTrue(page.view.listing.get_visible())
        page.spiral.burnt.reading = meter = rate.Meter(676 * 2048)
        meter.see(0, 0)
        meter.see(1352, 2)
        self.assertEqual(page._average(), " Read at 1.0× on average.")

    def problems(self, page):
        return [tuple(label.get_label() for label in (row.name, row.note))
                for row in page.view.problems]

    def test_a_check_shows_the_file_at_the_laser_and_the_problems_so_far(self):
        self.file("pyro.slow", "")
        page = self.check_page()
        page.start.emit("clicked")
        wait_until(lambda: self.read_so_far(page) == GLib.format_size(800 * 2048))
        self.assertEqual(page.spiral.burnt.head, 800)  # the laser, as burning
        # Nothing takes room for problems until there is one.
        view = page.view
        self.assertTrue(view.file_line.get_visible())
        self.assertFalse(view.listing.get_visible())
        self.assertEqual(page.graph.get_content_height(), passview.GRAPH)
        self.pyro_says(page,
                       "\nfile: a/1.jpg\n\nunreadable: a/1.jpg\n\nfile: a/2.jpg\n"
                       "\nonly on the disc: x\n\ndiffers: b\n")
        self.assertEqual(view.current.get_label(), "a/2.jpg")
        self.assertTrue(view.listing.get_visible())
        self.assertEqual(page.graph.get_content_height(), passview.LOW_GRAPH)
        self.assertEqual(self.facts(page)[3], ("2", "problems"))
        self.assertEqual(self.problems(page), [("a/1.jpg", "cannot be read"),
                                               ("b", "different")])
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertTrue(view.listing.get_visible())  # what was found stays
        self.assertTrue(page.save_list.get_visible())
        self.assertFalse(view.file_line.get_visible())
        self.assertIsNone(page.spiral.burnt.head)

    def test_a_second_check_begins_with_no_problems(self):
        page = self.checked(differences="differs: a.txt\n")
        self.assertIsNone(page.spiral.burnt.head)
        self.file("pyro.slow", "")
        os.remove(self.path("pyro.differences"))
        page.refresh.emit("clicked")
        page._start_over()
        wait_until(page.start.get_sensitive)
        page.start.emit("clicked")
        self.assertEqual((self.problems(page), page.view.current.get_label()),
                         ([], ""))
        self.assertFalse(page.view.listing.get_visible())
        self.assertFalse(page.save_list.get_visible())
        self.assertEqual(page.graph.get_content_height(), passview.GRAPH)
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)

    def test_the_disc_and_the_graph_share_the_height_three_to_two(self):
        page = self.check_page()
        view = page.view
        view.set_visible(True)
        for height in (500, 800):
            view.measure(Gtk.Orientation.VERTICAL, 600)
            view.allocate(600, height, -1, None)
            disc = page.spiral.get_height()
            graph = page.graph.get_height() + page.graph.get_margin_top()
            self.assertAlmostEqual(disc / graph, 1.5, delta=0.02)

    def test_verifying_shows_the_file_and_the_problems_as_a_check_does(self):
        self.file("pyro.verify", "slow")
        self.file("pyro.each", "file: a/1.jpg\n\nunreadable: a/1.jpg\n\n"
                               "file: a/2.jpg\n\ndiffers structure\n")
        page = self.burn()
        wait_until(lambda: len(page.view.problems) == 2)
        self.assertEqual(page.view.current.get_label(), "a/2.jpg")
        self.assertEqual(self.facts(page)[3], ("2", "problems"))
        self.assertEqual(self.problems(page), [
            ("a/1.jpg", "cannot be read"),
            ("The disc’s list of files", "different")])
        log = page.log.get_buffer()
        said = log.get_text(*log.get_bounds(), False)
        self.assertIn("unreadable: a/1.jpg", said)
        self.assertNotIn("file: ", said)
        page.cancel.emit("clicked")
        wait_until(lambda: not page.busy)
        self.assertFalse(page.view.file_line.get_visible())

    def burned_with(self, each):
        self.file("pyro.each", each)
        self.file("pyro.verify", "bad")
        return self.finished_burn()

    def test_files_that_cannot_be_read_back_are_listed_and_can_be_saved(self):
        page = self.burned_with("unreadable: a\n\nunreadable: b\n")
        self.assertEqual(
            (page.status.get_label(), page.detail.get_label()),
            ("The disc is not readable",
             "2 files cannot be read back. Burn them to another disc."))
        self.assertFalse(page.details.get_expanded())  # the list says it
        made, make = [], dialogs.file_dialog
        with mock.patch.object(
                dialogs, "file_dialog",
                lambda *args: made.append(make(*args)) or made[-1]):
            self.assertEqual(self.saved_list(page),
                             "a: cannot be read\nb: cannot be read\n")
        self.assertEqual(made[0].get_initial_name(),
                         "a-differences.txt")  # as the image
        figure = page.view.facts[3][0]
        self.assertTrue(figure.has_css_class("error"))  # red
        os.remove(self.path("pyro.each"))
        os.remove(self.path("pyro.verify"))
        page.back_to_settings()
        wait_until(page.start.get_sensitive)
        page.start.emit("clicked")
        self.assertFalse(figure.has_css_class("error"))  # the buffer again
        wait_until(lambda: not page.busy)
        self.assertFalse(figure.has_css_class("error"))  # no problems

    def test_a_file_that_differs_is_not_called_unreadable(self):
        page = self.burned_with("differs: a\n")
        self.assertEqual(
            (page.status.get_label(), page.detail.get_label()),
            ("The disc does not hold what was sent",
             "1 file is not as sent. Burn it to another disc."))

    def test_bad_sectors_of_an_image_that_names_no_files_are_listed(self):
        page = self.burned_with("unreadable sectors 16 16\n")
        self.assertEqual(self.problems(page),
                         [("16 sectors from 16", "cannot be read")])
        self.assertEqual(page.status.get_label(),
                         "Verification failed: the disc does not hold what was sent.")

    def test_a_blank_disc_or_an_old_pyro_is_not_checked(self):
        page = self.check_page("CD-R, blank, 700 MiB free")
        self.assertIn("blank", page.verdict.get_label())
        self.assertFalse(page.start.get_sensitive())
        self.file("pyro.version", "pyro 0.0.4\n")
        self.file("pyro.disc", "CD-R, complete, 0 MiB free\n")
        page.refresh.emit("clicked")
        wait_until(lambda: "0.0.5 or later" in page.status.get_label()
                   + page.verdict.get_label())
        self.assertFalse(page.start.get_sensitive())

    def test_the_header_adds_files_or_folders_to_the_compilation(self):
        buttons = self.window.add_buttons
        self.assertEqual(
            [(b.get_icon_name(), b.get_action_name()) for b in buttons],
            [("document-new-symbolic", "win.add-files"),
             ("folder-new-symbolic", "win.add-folders")])
        box = buttons[0].get_parent()
        actions = [self.window.lookup_action(n) for n in ("add-files", "add-folders")]
        self.window.show_burn(image=self.file("a.iso"))
        self.assertFalse(box.get_visible() or any(a.get_enabled() for a in actions))
        self.window.go_back()
        self.assertTrue(box.get_visible() and all(a.get_enabled() for a in actions))

    def speed_buttons(self, page):
        child, found = page.speeds.row.get_first_child(), []
        while child:
            lines = child.get_child()
            found.append((lines.get_first_child().get_label(),
                          lines.get_last_child().get_label(), child.get_active()))
            child = child.get_next_sibling()
        return found

    def speed_page(self):
        self.file("pyro.disc",
                  "DVD+RW, blank, 4483 MiB free\nWrite speeds: 5540, 3324 kB/s\n")
        self.window.show_burn(image=self.file("a.iso"))
        page = self.window.page
        wait_until(page.start.get_sensitive)
        return page

    def test_the_speeds_are_a_row_of_buttons_with_the_slowest_chosen(self):
        page = self.speed_page()
        self.assertEqual(self.speed_buttons(page),
                         [("2.4x", "1 min", True), ("4x", "1 min", False)])
        self.assertEqual(page.speeds.note.get_label(), "Slowest, the safest choice.")

    def test_a_faster_speed_chosen_is_written_and_not_remembered(self):
        page = self.speed_page()
        page.speeds.row.get_last_child().set_active(True)
        self.assertIn("Faster speeds", page.speeds.note.get_label())
        self.assertIn("--speed 5540 ", self.written_with(page))
        wait_until(lambda: not page.busy)
        self.window.go_back()  # to the settings
        wait_until(page.start.get_sensitive)
        self.assertEqual([chosen for _, _, chosen in self.speed_buttons(page)],
                         [True, False])

    def test_a_drive_that_offers_no_speed_is_said(self):
        page = self.image_page("CD-R, blank, 700 MiB free")
        self.assertEqual(self.speed_buttons(page), [("1x", "1 min", True)])
        self.assertIn("does not say", page.speeds.note.get_label())


if __name__ == "__main__":
    unittest.main()
