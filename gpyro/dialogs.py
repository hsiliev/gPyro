"""Small helpers around the GTK dialogs."""

from gi.repository import Gio, GLib, Gtk


def error(parent, title, detail):
    Gtk.AlertDialog(message=title, detail=detail, modal=True).show(parent)


def confirm(parent, title, detail, action, on_answer):
    """Ask before doing `action`; calls on_answer(bool)."""
    dialog = Gtk.AlertDialog(message=title, detail=detail, modal=True,
                             buttons=["Cancel", action],
                             cancel_button=0, default_button=0)

    def chosen(dialog, result):
        try:
            on_answer(dialog.choose_finish(result) == 1)
        except GLib.Error:
            on_answer(False)

    dialog.choose(parent, None, chosen)


def file_dialog(title, filter_name, patterns):
    filters = Gio.ListStore.new(Gtk.FileFilter)
    for name, globs in ((filter_name, patterns), ("All files", ["*"])):
        file_filter = Gtk.FileFilter(name=name)
        for pattern in globs:
            file_filter.add_pattern(pattern)
        filters.append(file_filter)
    return Gtk.FileDialog(title=title, modal=True, filters=filters)


def choose(start, finish, parent, on_chosen):
    """Run a Gtk.FileDialog method; on_chosen is not called if it is dismissed."""
    def done(_, result):
        try:
            chosen = finish(result)
        except GLib.Error:
            return
        on_chosen(chosen)

    start(parent, None, done)
