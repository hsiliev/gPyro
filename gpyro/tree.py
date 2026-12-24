"""The files of a data disc as a tree: what a row is and how it looks."""

import os

from gi.repository import Gio, GLib, GObject, Gtk, Pango

from gpyro.compilation import list_folder

ICONS = {"folder": "folder-symbolic", "file": "text-x-generic-symbolic",
         "link": "emblem-symbolic-link"}


class Node(GObject.Object):
    """One file or folder. `entry` is set for what was added to the disc."""

    size_text = GObject.Property(type=str, default="…")

    def __init__(self, name, path, kind, entry=None):
        super().__init__()
        # A name that is not UTF-8 cannot be shown as it is.
        self.name = name.encode(errors="replace").decode()
        self.path, self.kind, self.entry = path, kind, entry
        if kind != "folder":
            try:
                self.size_text = GLib.format_size(os.lstat(path).st_size)
            except OSError:
                self.size_text = "?"


def added(entry):
    """The node of something the user added."""
    kind = "folder" if os.path.isdir(entry.source) else "file"
    return Node(entry.target, entry.source, kind, entry)


def children(node):
    """What TreeListModel shows below a node; None for what cannot be opened."""
    if node.kind != "folder":
        return None
    store = Gio.ListStore.new(Node)
    for name, path, kind in list_folder(node.path):
        store.append(Node(name, path, kind))
    return store


class TreeLine(Gtk.TreeExpander):
    """The widget of a row. `measure` is asked for the size of a folder."""

    def __init__(self, measure):
        super().__init__()
        self._measure = measure
        self._binding = None
        line = Gtk.Box(spacing=8, margin_top=2, margin_bottom=2, margin_end=8)
        self.icon = Gtk.Image()
        self.name = Gtk.Label(xalign=0)
        self.source = Gtk.Label(xalign=0, hexpand=True,
                                ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.source.add_css_class("dim-label")
        self.size = Gtk.Label()
        for widget in (self.icon, self.name, self.source, self.size):
            line.append(widget)
        self.set_child(line)

    def show_row(self, row):
        node = row.get_item()
        self.set_list_row(row)
        self.icon.set_from_icon_name(ICONS[node.kind])
        self.name.set_label(node.name)
        self.source.set_label(node.path if node.entry else "")
        self._binding = node.bind_property("size-text", self.size, "label",
                                           GObject.BindingFlags.SYNC_CREATE)
        if node.kind == "folder":
            self._measure(node)

    def forget_row(self):
        """The widget is about to show another row."""
        self._binding.unbind()
        self.set_list_row(None)
