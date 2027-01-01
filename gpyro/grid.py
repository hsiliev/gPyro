"""The files of a data disc as tiles, one folder at a time: big or compact."""

from gi.repository import Gtk, Pango

from gpyro import tree
from gpyro.i18n import _

ICON_SIZE = 96
COMPACT_ICON_SIZE = 24


class Tile(Gtk.Box):
    """A picture of the kind of file, with its name below, or beside it."""

    def __init__(self, compact=False, act=None):
        super().__init__(spacing=6, margin_top=2 if compact else 6,
                         margin_bottom=2 if compact else 6,
                         margin_start=6, margin_end=6)
        self.icon = Gtk.Image()
        self.name = Gtk.Label(ellipsize=Pango.EllipsizeMode.END,
                              width_chars=24 if compact else 14,
                              max_width_chars=24 if compact else 14)
        if compact:
            self.add_css_class("compact")
            self.icon.set_pixel_size(COMPACT_ICON_SIZE)
            self.name.set_xalign(0)
        else:
            self.set_orientation(Gtk.Orientation.VERTICAL)
            self.icon.set_pixel_size(ICON_SIZE)
            self.name.set_wrap(True)
            self.name.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            self.name.set_lines(2)
            self.name.set_justify(Gtk.Justification.CENTER)
        self.note = Gtk.Label(visible=False)
        self.note.add_css_class("dim-label")
        self._node = self._watch = None
        self.tick = tree.tick_box(lambda: self._node, act)
        if compact:
            for widget in (self.tick, self.icon, self.name, self.note):
                self.append(widget)
        else:
            # The box sits in the picture's corner.
            picture = Gtk.Overlay(child=self.icon)
            self.tick.set_halign(Gtk.Align.START)
            self.tick.set_valign(Gtk.Align.START)
            picture.add_overlay(self.tick)
            self.append(picture)
            self.append(self.name)
            self.append(self.note)

    def show_node(self, node):
        self._node = node
        self._watch = node.connect(
            "notify", lambda *_: tree.dress(self, self.tick, node))
        tree.dress(self, self.tick, node)
        tree.set_icon(self.icon, node)
        self.name.set_label(node.name)
        self.set_tooltip_text(node.path if node.entry else None)

    def forget_node(self):
        """The tile is about to show another node."""
        self._node.disconnect(self._watch)


class Grid(Gtk.Box):
    """`top` holds what was added; folders are gone into and left again."""

    def __init__(self, top, act):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._top, self._act = top, act
        self._inside = []  # the folders gone into, outermost first
        self.bar = Gtk.Box(spacing=8, margin_top=4, margin_start=4)
        self.up = Gtk.Button(icon_name="go-up-symbolic", tooltip_text=_("Back up"))
        self.up.connect("clicked", lambda *_: self._show(self._inside[:-1]))
        self.where = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.START)
        self.bar.append(self.up)
        self.bar.append(self.where)
        self.append(self.bar)
        self.selection = Gtk.MultiSelection.new(top)
        # In compact view these are the most rows, not columns.
        self.view = Gtk.GridView(model=self.selection, max_columns=200)
        self.set_compact(False)
        self.view.connect("activate", self._on_activate)
        self.scroll = Gtk.ScrolledWindow(child=self.view, vexpand=True,
                                         overlay_scrolling=False)
        self.append(self.scroll)
        self.home()

    def set_compact(self, compact):
        """Big tiles fill rows; compact ones fill columns, top to bottom."""
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", lambda _, item: item.set_child(
            Tile(compact, self._act)))
        factory.connect("bind", lambda _, item: item.get_child().show_node(item.get_item()))
        factory.connect("unbind", lambda _, item: item.get_child().forget_node())
        self.view.set_orientation(Gtk.Orientation.HORIZONTAL if compact
                                  else Gtk.Orientation.VERTICAL)
        self.view.set_factory(factory)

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
