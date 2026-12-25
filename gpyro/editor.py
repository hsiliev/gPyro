"""The page that collects the files of a data disc."""

import os
import threading

from gi.repository import Gdk, Gio, GLib, Gtk

from gpyro import dialogs, disc, fit, grid, hint, pyro, tree
from gpyro.compilation import SUFFIX, Compilation, CompilationError, size_of


class EditorPage(Gtk.Box):
    def __init__(self, window, compilation=None, path=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                         margin_top=12, margin_bottom=12,
                         margin_start=12, margin_end=12)
        self.window = window
        self.compilation = compilation or Compilation()
        self.path = path
        self.dirty = False
        self._sizes = {}  # path -> bytes, filled in by threads
        self._counting = set()  # the paths being counted
        self._removed = []  # (position, node) of the last removal
        self._undo_ends = 0  # the timer that takes "Undo" away
        self._measured_for = None  # what pyro was last asked the size of
        self._extra = 0  # bytes of the file system around those files
        self._colours = 0  # given out so far

        tools = Gtk.Box(spacing=8)
        self.volume = Gtk.Entry(text=self.compilation.volume, max_length=32,
                                hexpand=True, tooltip_text="Disc name",
                                placeholder_text="Disc name")
        self.volume.connect("changed", self._on_volume)
        tools.append(self.volume)
        self.append(tools)
        views = self._views()
        self.fit = fit.Fit(self._show_total)
        self.total = self.fit.total
        self.burn = Gtk.Button(label="Burn…")
        self.burn.add_css_class("suggested-action")
        self.burn.connect("clicked", self._on_burn)
        self.fit.line.append(self.burn)
        self.append(views)
        self.append(self.fit)
        tools.append(self._switch())

        self._add_nodes(self.compilation.entries)
        self._show_total()

    def _views(self):
        """The files of the disc, as a list or as tiles; files can be dropped on it."""
        self.top = Gio.ListStore.new(tree.Node)  # what the user added
        self.views = Gtk.Stack()
        self.views.add_child(self._tree())
        self.grid = grid.Grid(self.top, self.act)
        self.views.add_child(self.grid)
        frame = Gtk.Frame(child=self.views, vexpand=True)
        self.drop_area = Gtk.Overlay(child=frame)
        self.hint = hint.Hint()
        self.drop_area.add_overlay(self.hint)
        self.drop_area.add_overlay(self._undo_bar())
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.views.add_controller(keys)
        dialogs.accept_files(self.drop_area, self._on_drop, self._on_hover)
        return self.drop_area

    def _on_hover(self, over):
        if over:
            self.drop_area.add_css_class("dragging")
        else:
            self.drop_area.remove_css_class("dragging")
        self.hint.hover(over)

    def _tree(self):
        model = Gtk.TreeListModel.new(self.top, False, False, tree.children)
        self.selection = Gtk.MultiSelection.new(model)
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", lambda _, item: item.set_child(
            tree.TreeLine(self.measure, self.act)))
        factory.connect("bind", lambda _, item: item.get_child().show_row(item.get_item()))
        factory.connect("unbind", lambda _, item: item.get_child().forget_row())
        view = Gtk.ListView.new(self.selection, factory)
        # A floating scrollbar would cover the buttons at the ends of the rows.
        self.list_scroll = Gtk.ScrolledWindow(child=view, vexpand=True,
                                              overlay_scrolling=False)
        return self.list_scroll

    def _switch(self):
        """The buttons that say how the files are shown."""
        box = Gtk.Box(halign=Gtk.Align.END, hexpand=True)
        box.add_css_class("linked")
        buttons = {}
        for view, icon, tooltip in (
                ("grid", "view-grid-symbolic", "Icon view"),
                ("list", "view-list-symbolic", "List view"),
                ("compact", "view-compact-symbolic", "Compact view")):
            button = Gtk.ToggleButton(icon_name=icon, tooltip_text=tooltip,
                                      group=buttons.get("grid"))
            button.connect("toggled", self._on_view, view)
            box.append(button)
            buttons[view] = button
        self.grid_button, self.list_button, self.compact_button = buttons.values()
        buttons[self.window.view].set_active(True)
        return box

    def _on_view(self, button, view):
        if not button.get_active():
            return
        self.window.view = view
        if view == "list":
            self.views.set_visible_child(self.list_scroll)
        else:
            self.grid.set_compact(view == "compact")
            self.views.set_visible_child(self.grid)

    def _on_drop(self, paths):
        if self.compilation.entries:
            self.add_paths(paths)
        else:
            self.window.open_dropped(paths)

    def add_paths(self, paths):
        self.undo.set_visible(False)  # its place may be taken now
        entries, errors = [], []
        for path in paths:
            try:
                entries.append(self.compilation.add(path))
                self.dirty = True
            except CompilationError as error:
                errors.append(str(error))
        self._add_nodes(entries)
        if errors:
            dialogs.error(self.window, "Not everything was added",
                          "\n".join(errors), icon="dialog-warning")

    def save(self):
        dialog = dialogs.file_dialog("Save compilation", "gPyro compilations",
                                     [f"*{SUFFIX}"])
        dialog.set_initial_name(
            GLib.path_get_basename(self.path) if self.path
            else f"{self.compilation.volume or 'compilation'}{SUFFIX}")

        dialogs.choose(dialog.save, dialog.save_finish, self.window,
                       lambda file: self._save_as(file.get_path()))

    def _save_as(self, path):
        if path.endswith(SUFFIX):
            self._write(path)  # The file dialog has asked about replacing.
            return
        path += SUFFIX
        if not os.path.exists(path):
            self._write(path)
            return
        dialogs.confirm(self.window, f"Replace {os.path.basename(path)}?",
                        "A compilation with this name is already there.",
                        "Replace", lambda yes: yes and self._write(path))

    def _write(self, path):
        try:
            self.compilation.save(path)
        except OSError as error:
            dialogs.error(self.window, "Cannot save", str(error))
            return
        self.path, self.dirty = path, False

    def _on_volume(self, entry):
        self.compilation.volume, self.dirty = entry.get_text(), True

    def choose(self, title, method):
        """Ask for files or folders with a method of Gtk.FileDialog."""
        dialog = Gtk.FileDialog(title=title, modal=True)
        dialogs.choose(getattr(dialog, method), getattr(dialog, f"{method}_finish"),
                       self.window, self._chosen)

    def _chosen(self, files: Gio.ListModel):
        self.add_paths([f.get_path() for f in files if f.get_path()])

    def _undo_bar(self):
        self.undo = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER,
                            valign=Gtk.Align.END, visible=False)
        self.undo.add_css_class("undo-bar")
        self.undone = Gtk.Label()
        self.undo_button = Gtk.Button(label="Undo")
        self.undo_button.connect("clicked", lambda *_: self._bring_back())
        self.undo.append(self.undone)
        self.undo.append(self.undo_button)
        return self.undo

    def _selected(self):
        """The nodes selected in the view shown."""
        listed = self.window.view == "list"
        model = self.selection if listed else self.grid.selection
        items = (model.get_item(i) for i in range(model.get_n_items())
                 if model.is_selected(i))
        return [item.get_item() if listed else item for item in items]

    def _on_key(self, _controller, key, _code, _modifiers):
        if key not in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
            return False
        nodes = self._selected()
        for node in nodes:
            if not node.entry and not node.state:
                self._leave_out(node)
        added = [node for node in nodes if node.entry]
        if added:
            self._remove(added)
        else:
            self._changed()
        return True

    def act(self, node):
        """The button of a row or tile."""
        if node.entry:
            self._remove([node])
            return
        if node.state == "left":
            node.owner.put_back(node.part)
        else:
            self._leave_out(node)
        self._changed()

    def _leave_out(self, node):
        node.owner.leave_out(node.part)
        self._count(node.path)

    def _remove(self, nodes):
        """Take away what was added, for a while with a way back."""
        self._removed = sorted(((self.top.find(node)[1], node) for node in nodes),
                               key=lambda pair: pair[0])
        for position, _ in reversed(self._removed):
            del self.compilation.entries[position]
            self.top.remove(position)
        self.grid.home()
        self._changed()
        self.undone.set_label(
            f"Removed {self._removed[0][1].name}" if len(self._removed) == 1
            else f"Removed {len(self._removed)} items")
        self.undo.set_visible(True)
        if self._undo_ends:
            GLib.source_remove(self._undo_ends)
        self._undo_ends = GLib.timeout_add_seconds(6, self._end_undo)

    def _end_undo(self):
        self._undo_ends = 0
        self.undo.set_visible(False)
        return GLib.SOURCE_REMOVE

    def _bring_back(self):
        for position, node in self._removed:
            self.compilation.entries.insert(position, node.entry)
            self.top.insert(position, node)
            self._open(node)
        self.undo.set_visible(False)
        self.grid.home()
        self._changed()

    def _changed(self):
        """What goes on the disc is not what it was."""
        self.dirty = True
        self._describe_shown()
        self.grid.reload()
        self._show_total()

    def _on_burn(self, *_):
        try:
            files = self.compilation.arguments()
        except CompilationError as error:
            dialogs.error(self.window, "Cannot burn", str(error))
            return
        self.window.show_burn(files=files, volume=self.compilation.volume,
                              size=sum(map(self._bytes,
                                           self.compilation.entries)))

    def _add_nodes(self, entries):
        """Show new entries, opened; what was open stays so."""
        for entry in entries:
            node = tree.added(entry, self._colours)
            self._colours += 1
            self.top.append(node)
            self._open(node)
            self.measure(node)
            for part in entry.left_out:
                self._count(os.path.join(entry.source, part))
        self.grid.home()
        self._show_total()

    def _open(self, node):
        """Open the row of something added."""
        model = self.selection.get_model()
        model.get_child_row(self.top.find(node)[1]).set_expanded(True)

    def measure(self, node):
        """Fill in the size of a folder or an added file."""
        self._count(node.path)
        self._describe(node)

    def _count(self, path):
        """Count a path off the main loop, once."""
        if path in self._sizes or path in self._counting:
            return
        self._counting.add(path)

        def work():
            GLib.idle_add(self._measured, path, size_of(path))

        threading.Thread(target=work, daemon=True).start()

    def _measured(self, path, size):
        self._counting.discard(path)
        self._sizes[path] = size
        self._describe_shown()
        self._show_total()
        return GLib.SOURCE_REMOVE

    def _bytes(self, entry, part=""):
        """What of an entry, or of a folder in it, goes on the disc; None
        while it is counted."""
        below = [out for out in entry.outermost()
                 if not part or out.startswith(f"{part}/")]
        counted = [self._sizes.get(os.path.join(entry.source, each) if each
                                   else entry.source)
                   for each in (part, *below)]
        return None if None in counted else counted[0] - sum(counted[1:])

    def _describe(self, node):
        node.state = tree.state(node)
        size = self._bytes(node.owner, node.part)
        if size is not None:
            node.size_text = GLib.format_size(size)

    def _describe_shown(self):
        for i in range(self.selection.get_n_items()):
            node = self.selection.get_item(i).get_item()
            if node.kind == "folder" or node.entry:
                self._describe(node)
            else:
                node.state = tree.state(node)

    def _show_total(self):
        items = [(self._bytes(node.entry), node.colour) for node in self.top]
        self.burn.set_sensitive(self.fit.show_files(items, self._extra))
        self.hint.set_visible(not items)
        self._measure_image([size for size, _ in items])

    def _measure_image(self, sizes):
        """Ask pyro what the file system adds, once the files are counted."""
        if None in sizes:
            return
        try:
            files = self.compilation.arguments() if sizes else []
        except CompilationError:
            return  # said when "Burn" is clicked
        total = sum(sizes)
        asked = (tuple(files), disc.planned_udf(total))
        if asked == self._measured_for:
            return
        self._measured_for, self._extra = asked, 0

        def measured(size):
            if asked == self._measured_for and size:
                self._extra = max(size - total, 0)
                self._show_total()

        if files:
            pyro.image_size(self.window.program, files, asked[1], measured)
