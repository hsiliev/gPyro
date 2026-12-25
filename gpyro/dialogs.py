"""Small helpers around the GTK dialogs."""

from gi.repository import Gdk, Gio, GLib, Gtk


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


def accept_files(widget, on_paths, on_hover=lambda over: None):
    """Let files be dropped on `widget`; calls on_paths([path, ...]).

    on_hover(True) while files are dragged over it, on_hover(False) after.
    """
    def dropped(_target, files, _x, _y):
        paths = [f.get_path() for f in files.get_files() if f.get_path()]
        on_hover(False)
        if paths:
            on_paths(paths)
        return bool(paths)

    target = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
    target.connect("drop", dropped)

    def entered(*_):
        on_hover(True)
        return Gdk.DragAction.COPY

    target.connect("enter", entered)
    target.connect("leave", lambda *_: on_hover(False))
    widget.add_controller(target)


def file_dialog(title, filter_name, suffixes):
    named, everything = Gtk.FileFilter(name=filter_name), Gtk.FileFilter(name="All files")
    for suffix in suffixes:
        named.add_suffix(suffix.lstrip("."))  # in any case of letters
    everything.add_pattern("*")
    filters = Gio.ListStore.new(Gtk.FileFilter)
    filters.append(named)
    filters.append(everything)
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
