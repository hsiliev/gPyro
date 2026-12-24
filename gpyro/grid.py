"""The files of a data disc as tiles, one folder at a time."""

from gi.repository import Gio, Gtk, Pango

from gpyro import tree

ICON_SIZE = 96


class Tile(Gtk.Box):
    """A picture of the kind of file, with its name below."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                         margin_top=6, margin_bottom=6,
                         margin_start=6, margin_end=6)
        self.icon = Gtk.Image(pixel_size=ICON_SIZE)
        self.name = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                              lines=2, ellipsize=Pango.EllipsizeMode.END,
                              justify=Gtk.Justification.CENTER,
                              width_chars=14, max_width_chars=14)
        self.append(self.icon)
        self.append(self.name)

    def show_node(self, node):
        if node.kind == "file":
            content = Gio.content_type_guess(node.name, None)[0]
            self.icon.set_from_gicon(Gio.content_type_get_icon(content))
        else:
            self.icon.set_from_icon_name(
                "folder" if node.kind == "folder" else tree.ICONS["link"])
        self.name.set_label(node.name)
        self.set_tooltip_text(node.path if node.entry else None)


class Grid(Gtk.Box):
    """`top` holds what was added; folders are gone into and left again."""

    def __init__(self, top, on_selection):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._top = top
        self._inside = []  # the folders gone into, outermost first
        self.bar = Gtk.Box(spacing=8, margin_top=4, margin_start=4)
        self.up = Gtk.Button(icon_name="go-up-symbolic", tooltip_text="Back up")
        self.up.connect("clicked", lambda *_: self._show(self._inside[:-1]))
        self.where = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.START)
        self.bar.append(self.up)
        self.bar.append(self.where)
        self.append(self.bar)
        self.selection = Gtk.MultiSelection.new(top)
        self.selection.connect("selection-changed", lambda *_: on_selection())
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", lambda _, item: item.set_child(Tile()))
        factory.connect("bind", lambda _, item: item.get_child().show_node(item.get_item()))
        self.view = Gtk.GridView(model=self.selection, factory=factory,
                                 max_columns=20)
        self.view.connect("activate", self._on_activate)
        self.append(Gtk.ScrolledWindow(child=self.view, vexpand=True))
        self.home()

    def home(self):
        """Show what was added."""
        self._show([])

    def _on_activate(self, _view, position):
        node = self.selection.get_item(position)
        if node.kind == "folder":
            self._show(self._inside + [node])

    def _show(self, inside):
        self._inside = inside
        self.selection.set_model(tree.children(inside[-1]) if inside else self._top)
        self.where.set_label(" / ".join(node.name for node in inside))
        self.bar.set_visible(bool(inside))
