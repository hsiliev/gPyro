"""The files of a data disc as a tree: what a row is and how it looks."""

import os

from gi.repository import Gio, GLib, GObject, Gtk, Pango

from gpyro.compilation import list_folder
from gpyro.gauge import COLOURS



class Node(GObject.Object):
    """One file or folder. `entry` is set for what was added to the disc."""

    size_text = GObject.Property(type=str, default="…")

    def __init__(self, name, path, kind, entry=None, colour=0):
        super().__init__()
        # A name that is not UTF-8 cannot be shown as it is.
        self.name = name.encode(errors="replace").decode()
        self.path, self.kind, self.entry = path, kind, entry
        self.colour = colour  # of what was added, as in the gauge
        if kind != "folder":
            try:
                self.size_text = GLib.format_size(os.lstat(path).st_size)
            except OSError:
                self.size_text = "?"


def added(entry, colour):
    """The node of something the user added."""
    kind = "folder" if os.path.isdir(entry.source) else "file"
    return Node(entry.target, entry.source, kind, entry, colour)


def children(node):
    """What TreeListModel shows below a node; None for what cannot be opened."""
    if node.kind != "folder":
        return None
    store = Gio.ListStore.new(Node)
    for name, path, kind in list_folder(node.path):
        store.append(Node(name, path, kind))
    return store


def set_icon(image, node):
    """The theme's picture of what the node is, the same in every view."""
    if node.kind == "file":
        content = Gio.content_type_guess(node.name, None)[0]
        image.set_from_gicon(Gio.content_type_get_icon(content))
    else:
        image.set_from_icon_name(
            "folder" if node.kind == "folder" else "emblem-symbolic-link")


class TreeLine(Gtk.TreeExpander):
    """The widget of a row. `measure` is asked for the size of a folder."""

    def __init__(self, measure):
        super().__init__()
        self._measure = measure
        self._binding = None
        line = Gtk.Box(spacing=8, margin_top=4, margin_bottom=4, margin_end=8)
        self.swatch = Gtk.Box(width_request=10, height_request=10,
                              valign=Gtk.Align.CENTER)
        self.icon = Gtk.Image()
        self.name = Gtk.Label(xalign=0, hexpand=True,
                              ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.size = Gtk.Label()
        self.size.add_css_class("dim-label")
        for widget in (self.swatch, self.icon, self.name, self.size):
            line.append(widget)
        self.set_child(line)

    def show_row(self, row):
        node = row.get_item()
        self.set_list_row(row)
        self.swatch.set_visible(bool(node.entry))
        self.swatch.set_css_classes([f"swatch-{node.colour % len(COLOURS)}"])
        set_icon(self.icon, node)
        self.name.set_label(node.name)
        self.set_tooltip_text(node.path if node.entry else None)
        self._binding = node.bind_property("size-text", self.size, "label",
                                           GObject.BindingFlags.SYNC_CREATE)
        if node.kind == "folder":
            self._measure(node)

    def forget_row(self):
        """The widget is about to show another row."""
        self._binding.unbind()
        self.set_list_row(None)
