"""The files of a data disc as a tree: what a row is and how it looks."""

import os

from gi.repository import Gio, GLib, GObject, Gtk, Pango

from gpyro.compilation import list_folder
from gpyro.gauge import COLOURS



class Node(GObject.Object):
    """One file or folder. `entry` is set for what was added to the disc;
    `owner` is that entry and `part` the path in it, for what is inside."""

    size_text = GObject.Property(type=str, default="…")
    state = GObject.Property(type=str, default="")  # see `state`

    def __init__(self, name, path, kind, entry=None, colour=0, owner=None,
                 part=""):
        super().__init__()
        # A name that is not UTF-8 cannot be shown as it is.
        self.name = name.encode(errors="replace").decode()
        self.path, self.kind, self.entry = path, kind, entry
        self.owner, self.part = owner or entry, part
        self.state = state(self)
        self.colour = colour  # of what was added, as in the gauge
        if kind != "folder":
            try:
                self.size_text = GLib.format_size(os.lstat(path).st_size)
            except OSError:
                self.size_text = "?"


def state(node):
    """"left" if crossed out itself, "inside" if a folder above it is, else ""."""
    if node.entry:
        return "left" if node.entry.off else ""
    if not node.owner:
        return ""
    if node.owner.off or node.owner.is_inside_left_out(node.part):
        return "inside"
    return "left" if node.part in node.owner.left_out else ""


def row_button(node, act):
    """The cross that takes a row or tile off the disc, or puts it back."""
    button = Gtk.Button(valign=Gtk.Align.CENTER)
    button.add_css_class("flat")
    button.add_css_class("row-button")
    button.connect("clicked", lambda *_: act(node()))
    return button


def dress(widget, button, node):
    """Show on a row or tile whether it goes on the disc."""
    left = node.state != ""
    struck = None
    if left:
        struck = Pango.AttrList()
        struck.insert(Pango.attr_strikethrough_new(True))
    widget.name.set_attributes(struck)
    (widget.add_css_class if left else widget.remove_css_class)("left-out")
    back = node.state == "left"
    button.set_icon_name("edit-undo-symbolic" if back
                         else "window-close-symbolic")
    button.set_tooltip_text("Put back" if back else "Remove from the disc")
    button.set_sensitive(node.state != "inside")
    (button.add_css_class if back else button.remove_css_class)("shown")
    button.add_css_class("put-back" if back else "remove")
    button.remove_css_class("remove" if back else "put-back")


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
        part = f"{node.part}/{name}" if node.part else name
        store.append(Node(name, path, kind, owner=node.owner, part=part))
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
    """The widget of a row. `measure` is asked for the size of a folder, `act`
    is called when the button at the end of the row is clicked."""

    def __init__(self, measure, act):
        super().__init__()
        self._measure = measure
        self._binding = self._node = self._watch = None
        line = Gtk.Box(spacing=8, margin_top=4, margin_bottom=4, margin_end=8)
        self.swatch = Gtk.Box(width_request=10, height_request=10,
                              valign=Gtk.Align.CENTER)
        self.icon = Gtk.Image()
        self.name = Gtk.Label(xalign=0, hexpand=True,
                              ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.size = Gtk.Label()
        self.size.add_css_class("dim-label")
        self.action = row_button(lambda: self._node, act)
        for widget in (self.swatch, self.icon, self.name, self.size,
                       self.action):
            line.append(widget)
        self.set_child(line)

    def show_row(self, row):
        node = row.get_item()
        self.set_list_row(row)
        self._node = node
        self._watch = node.connect(
            "notify::state", lambda *_: dress(self, self.action, node))
        dress(self, self.action, node)
        self.swatch.set_visible(bool(node.entry))
        self.swatch.set_css_classes(["swatch", f"swatch-{node.colour % len(COLOURS)}"])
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
        self._node.disconnect(self._watch)
        self.set_list_row(None)
