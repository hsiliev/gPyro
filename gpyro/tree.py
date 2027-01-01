"""The files of a data disc as a tree: what a row is and how it looks."""

import os

from gi.repository import Gio, GLib, GObject, Gtk, Pango

from gpyro.compilation import list_folder
from gpyro.gauge import COLOURS
from gpyro.i18n import _



class Node(GObject.Object):
    """One file or folder. `entry` is set for what was added to the disc;
    `owner` is that entry and `part` the path in it, for what is inside."""

    size_text = GObject.Property(type=str, default="…")
    state = GObject.Property(type=str, default="")  # see `state`
    note = GObject.Property(type=str, default="")  # see `note`
    store = None  # the list it is in
    below = None  # the list of what is in it, once read

    def __init__(self, name, path, kind, entry=None, colour=0, owner=None,
                 part=""):
        super().__init__()
        # A name that is not UTF-8 cannot be shown as it is.
        self.name = name.encode(errors="replace").decode()
        self.path, self.kind, self.entry = path, kind, entry
        self.owner, self.part = owner or entry, part
        self.note, self.state = note(self), state(self)
        self.colour = colour  # of what was added, as in the gauge
        if kind != "folder":
            try:
                self.size_text = GLib.format_size(os.lstat(path).st_size)
            except OSError:
                self.size_text = "?"


def state(node):
    """"left" if unticked, "mixed" if something in it is, else ""."""
    if not node.owner:
        return ""
    if node.owner.is_off(node.part):
        return "left"
    return "mixed" if node.owner.is_mixed(node.part) else ""


def note(node):
    """How much of a folder partly ticked is: "1 of 3", else ""."""
    if state(node) != "mixed":
        return ""
    entry = node.owner
    parts = (f"{node.part}/{name}" if node.part else name
             for name, _, _ in list_folder(node.path))
    listed = [part for part in parts if part not in entry.removed]
    ticked = sum(part not in entry.left_out for part in listed)
    return _("{ticked} of {total}").format(ticked=ticked, total=len(listed))


def tick_box(node, act):
    """Ticked goes on the disc; clicking it calls act(node())."""
    box = Gtk.CheckButton(valign=Gtk.Align.CENTER)
    box.add_css_class("on-disc")

    def toggled(*_):
        # Also ticked when a row is shown: only a click disagrees with the node.
        if box.get_active() != (node().state == ""):
            act(node())

    box.connect("toggled", toggled)
    return box


def dress(widget, box, node):
    """Show on a row or tile whether it goes on the disc."""
    left = node.state == "left"
    struck = None
    if left:
        struck = Pango.AttrList()
        struck.insert(Pango.attr_strikethrough_new(True))
    widget.name.set_attributes(struck)
    (widget.add_css_class if left else widget.remove_css_class)("left-out")
    box.set_active(node.state == "")
    box.set_inconsistent(node.state == "mixed")  # a dash
    box.set_tooltip_text(_({"": "On the disc", "left": "Off the disc",
                            "mixed": "Partly on the disc"}[node.state]))
    widget.note.set_label(node.note)
    widget.note.set_visible(bool(node.note))


def added(entry, colour):
    """The node of something the user added."""
    kind = "folder" if os.path.isdir(entry.source) else "file"
    return Node(entry.target, entry.source, kind, entry, colour)


def children(node):
    """What TreeListModel shows below a node; None for what cannot be opened.
    It is read once, so that the list and the tiles show the same nodes."""
    if node.kind != "folder":
        return None
    if node.below is None:
        node.below = Gio.ListStore.new(Node)
        for name, path, kind in list_folder(node.path):
            part = f"{node.part}/{name}" if node.part else name
            if part not in node.owner.removed:
                child = Node(name, path, kind, owner=node.owner, part=part)
                child.store = node.below
                node.below.append(child)
    return node.below


def walk(store):
    """Every node of a list, and all that has been read below them."""
    for node in store:
        yield node
        if node.below is not None:
            yield from walk(node.below)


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
    is called when the tick box at the start of the row is clicked."""

    def __init__(self, measure, act):
        super().__init__()
        self._measure = measure
        self._binding = self._node = self._watch = None
        line = Gtk.Box(spacing=8, margin_top=4, margin_bottom=4, margin_end=8)
        self.swatch = Gtk.Box(width_request=10, height_request=10,
                              valign=Gtk.Align.CENTER)
        self.icon = Gtk.Image()
        self.name = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.note = Gtk.Label(xalign=0, visible=False)
        self.note.add_css_class("dim-label")
        self.size = Gtk.Label()
        self.size.add_css_class("dim-label")
        self.tick = tick_box(lambda: self._node, act)
        # Keeps the size at the end.
        spacer = Gtk.Box(hexpand=True)
        for widget in (self.tick, self.swatch, self.icon, self.name, self.note,
                       spacer, self.size):
            line.append(widget)
        self.set_child(line)

    def show_row(self, row):
        node = row.get_item()
        self.set_list_row(row)
        self._node = node
        self._watch = node.connect(
            "notify", lambda *_: dress(self, self.tick, node))
        dress(self, self.tick, node)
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
