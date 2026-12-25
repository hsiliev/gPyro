import unittest
import warnings

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from gpyro import dialogs  # noqa: E402


def widgets(widget, kind):
    if isinstance(widget, kind):
        yield widget
        return
    child = widget.get_first_child()
    while child:
        yield from widgets(child, kind)
        child = child.get_next_sibling()


def pump():
    while GLib.MainContext.default().iteration(False):
        pass


@unittest.skipUnless(Gtk.init_check(), "no display available")
class DialogTest(unittest.TestCase):
    def setUp(self):
        self.parent, self.answers = Gtk.Window(), []
        self.addCleanup(self.parent.destroy)

    def shown(self):
        found = [w for w in Gtk.Window.list_toplevels()
                 if isinstance(w, dialogs.Dialog) and w.get_visible()]
        for dialog in found:
            self.addCleanup(dialog.destroy)
        return found

    def ask(self, **options):
        before = self.shown()
        dialogs.confirm(self.parent, "Write?", "All will be lost.", "Burn",
                        self.answers.append, **options)
        pump()
        return next(d for d in self.shown() if d not in before)

    def texts(self, dialog):
        return [label.get_label() for label in widgets(dialog.get_child(), Gtk.Label)
                if not isinstance(label.get_parent(), Gtk.Button)]

    def icon(self, dialog):
        return next(widgets(dialog.get_child(), Gtk.Image)).get_icon_name()

    def button(self, dialog, label):
        return next(b for b in widgets(dialog.get_child(), Gtk.Button)
                    if b.get_label() == label)

    def test_a_question_looks_as_mint_draws_it(self):
        dialog = self.ask()
        self.assertEqual(self.texts(dialog), ["Write?", "All will be lost."])
        self.assertEqual(self.icon(dialog), "dialog-question")
        self.assertEqual(
            [b.get_label() for b in widgets(dialog.get_child(), Gtk.Button)],
            ["Cancel", "Burn"])
        self.assertFalse(dialog.get_titlebar().get_visible())  # no title bar
        self.assertTrue(dialog.get_modal())
        self.assertIs(dialog.get_transient_for(), self.parent)
        self.assertEqual(self.icon(self.ask(icon="dialog-warning")),
                         "dialog-warning")

    def test_long_text_wraps_beside_the_icon(self):
        dialog = self.ask()
        for label in widgets(dialog.get_child(), Gtk.Label):
            if not isinstance(label.get_parent(), Gtk.Button):
                self.assertEqual((label.get_xalign(), label.get_wrap()), (0, True))
        self.assertFalse(dialog.get_resizable())
        self.assertTrue(dialog.get_destroy_with_parent())

    def test_cancel_has_the_focus(self):
        dialog = self.ask()
        self.assertIs(dialog.get_focus(), self.button(dialog, "Cancel"))

    def test_only_the_action_button_is_a_yes(self):
        for label in ("Cancel", "Burn"):
            dialog = self.ask()
            self.button(dialog, label).emit("clicked")
            self.assertFalse(dialog.get_visible())
        self.assertEqual(self.answers, [False, True])

    def test_closing_or_escape_is_a_no(self):
        dialog = self.ask()
        keys = [c.get_item(i).get_trigger().to_string()
                for c in dialog.observe_controllers()
                if isinstance(c, Gtk.ShortcutController)
                for i in range(c.get_n_items())]
        self.assertIn("Escape", keys)
        dialog.close()
        pump()
        self.assertEqual(self.answers, [False])
        self.assertFalse(dialog.get_visible())

    CHOICES = (
        dialogs.Choice("Keep them", "Both are shown.", "Burn", possible=False),
        dialogs.Choice("Erase first", "Gone for good.", "Erase and burn",
                       destructive=True),
        dialogs.Choice("Hide them", "Still use space.", "Burn"))

    def pick(self):
        before = self.shown()
        dialogs.pick(self.parent, "It has files", "What now?", self.CHOICES,
                     self.answers.append)
        pump()
        dialog = next(d for d in self.shown() if d not in before)
        return dialog, list(widgets(dialog.get_child(), Gtk.CheckButton))

    def test_a_choice_names_the_button_and_marks_what_destroys(self):
        dialog, radios = self.pick()
        self.assertEqual([r.get_sensitive() for r in radios], [False, True, True])
        self.assertEqual([r.get_active() for r in radios], [False, True, False])
        action = self.button(dialog, "Erase and burn")
        self.assertTrue(action.has_css_class("destructive-action"))
        radios[2].set_active(True)
        self.assertEqual(action.get_label(), "Burn")
        self.assertFalse(action.has_css_class("destructive-action"))
        self.assertIs(dialog.get_focus(), self.button(dialog, "Cancel"))
        action.emit("clicked")
        self.assertEqual(self.answers, [2])

    def test_asking_to_choose_warns_of_nothing(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.pick()
        self.assertEqual([str(w.message) for w in caught
                          if w.category is not DeprecationWarning], [])

    def test_cancelling_a_choice_picks_nothing(self):
        dialog, _ = self.pick()
        self.button(dialog, "Cancel").emit("clicked")
        self.assertEqual(self.answers, [None])

    def test_an_error_only_has_to_be_closed(self):
        dialogs.error(self.parent, "Cannot save", "The folder is full.")
        pump()
        dialog = self.shown()[0]
        self.assertEqual(self.texts(dialog), ["Cannot save", "The folder is full."])
        self.assertEqual(self.icon(dialog), "dialog-error")
        self.button(dialog, "Close").emit("clicked")
        self.assertFalse(dialog.get_visible())


if __name__ == "__main__":
    unittest.main()
