import unittest
from unittest import mock

import tests.hidden  # noqa: F401  (before Gtk)

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from gpyro import dialogs  # noqa: E402


class ConfirmTest(unittest.TestCase):
    """The question asked before anything is written or thrown away."""

    def ask(self, **answer):
        asked, answers = [], []

        def choose(dialog, _parent, _cancellable, callback):
            asked.append(dialog)
            callback(dialog, None)

        with mock.patch.object(Gtk.AlertDialog, "choose", choose), \
                mock.patch.object(Gtk.AlertDialog, "choose_finish", **answer):
            dialogs.confirm(None, "Write?", "All will be lost.", "Burn",
                            answers.append)
        return asked[0], answers[0]

    def test_cancel_is_the_default(self):
        dialog, _ = self.ask(return_value=0)
        self.assertEqual(list(dialog.get_buttons()), ["Cancel", "Burn"])
        self.assertEqual((dialog.get_default_button(), dialog.get_cancel_button()),
                         (0, 0))
        self.assertTrue(dialog.get_modal())

    def test_only_the_action_button_is_a_yes(self):
        self.assertFalse(self.ask(return_value=0)[1])
        self.assertTrue(self.ask(return_value=1)[1])
        self.assertFalse(self.ask(side_effect=GLib.Error("dismissed"))[1])


if __name__ == "__main__":
    unittest.main()
