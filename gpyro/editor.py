"""The page that collects the files of a data disc."""

import os
import threading

from gi.repository import Gio, GLib, Gtk

from gpyro import dialogs, grid, tree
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
        self._waiting = {}  # path -> nodes whose size is being counted

        top = Gtk.Box(spacing=8)
        top.append(Gtk.Label(label="Disc name"))
        self.volume = Gtk.Entry(text=self.compilation.volume, max_length=32,
                                hexpand=True)
        self.volume.connect("changed", self._on_volume)
        top.append(self.volume)
        self.append(top)

        tools = Gtk.Box(spacing=8)
        for label, callback in (
                ("Add files…", lambda: self._choose("Add files", "open_multiple")),
                ("Add folder…", lambda: self._choose("Add folders",
                                                     "select_multiple_folders")),
                ("Remove", self._remove)):
            button = Gtk.Button(label=label)
            button.connect("clicked", lambda _, f=callback: f())
            tools.append(button)
        self.remove = button
        self.remove.set_tooltip_text("Removes what you added, not parts of it")
        self.append(tools)
        self.append(self._views())
        tools.append(self._switch())

        bottom = Gtk.Box(spacing=8)
        self.total = Gtk.Label(xalign=0, hexpand=True)
        bottom.append(self.total)
        self.burn = Gtk.Button(label="Burn…")
        self.burn.add_css_class("suggested-action")
        self.burn.connect("clicked", self._on_burn)
        bottom.append(self.burn)
        self.append(bottom)

        self._add_nodes(self.compilation.entries)

    def _views(self):
        """The files of the disc, as a list or as tiles; files can be dropped on it."""
        self.top = Gio.ListStore.new(tree.Node)  # what the user added
        self.views = Gtk.Stack()
        self.views.add_child(self._tree())
        self.grid = grid.Grid(self.top, self._allow_remove)
        self.views.add_child(self.grid)
        frame = Gtk.Frame(child=self.views, vexpand=True)
        self.drop_area = Gtk.Overlay(child=frame)
        self.hint = Gtk.Label(
            label="Add files and folders, or drop them here.\n"
                  "A compilation or disc image dropped here is opened.",
            justify=Gtk.Justification.CENTER, can_target=False)
        self.drop_area.add_overlay(self.hint)
        dialogs.accept_files(self.drop_area, self._on_drop)
        return self.drop_area

    def _tree(self):
        model = Gtk.TreeListModel.new(self.top, False, False, tree.children)
        self.selection = Gtk.MultiSelection.new(model)
        self.selection.connect("selection-changed", lambda *_: self._allow_remove())
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", lambda _, item: item.set_child(
            tree.TreeLine(self.measure)))
        factory.connect("bind", lambda _, item: item.get_child().show_row(item.get_item()))
        factory.connect("unbind", lambda _, item: item.get_child().forget_row())
        view = Gtk.ListView.new(self.selection, factory)
        self.list_scroll = Gtk.ScrolledWindow(child=view, vexpand=True)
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
        self._allow_remove()

    def _on_drop(self, paths):
        if self.compilation.entries:
            self.add_paths(paths)
        else:
            self.window.open_dropped(paths)

    def add_paths(self, paths):
        entries, errors = [], []
        for path in paths:
            try:
                entries.append(self.compilation.add(path))
                self.dirty = True
            except CompilationError as error:
                errors.append(str(error))
        self._add_nodes(entries)
        if errors:
            dialogs.error(self.window, "Not everything was added", "\n".join(errors))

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

    def _choose(self, title, method):
        dialog = Gtk.FileDialog(title=title, modal=True)
        dialogs.choose(getattr(dialog, method), getattr(dialog, f"{method}_finish"),
                       self.window, self._chosen)

    def _chosen(self, files: Gio.ListModel):
        self.add_paths([f.get_path() for f in files if f.get_path()])

    def _selected(self):
        """What is selected in the view shown, of what can be removed."""
        listed = self.window.view == "list"
        model = self.selection if listed else self.grid.selection
        items = (model.get_item(i) for i in range(model.get_n_items())
                 if model.is_selected(i))
        nodes = (item.get_item() if listed else item
                 for item in items)
        return [node for node in nodes if node.entry]

    def _allow_remove(self):
        self.remove.set_sensitive(bool(self._selected()))

    def _remove(self):
        for node in self._selected():
            self.compilation.entries.remove(node.entry)
            self.top.remove(self.top.find(node)[1])
            self.dirty = True
        self.grid.home()
        self._allow_remove()
        self._show_total()

    def _on_burn(self, *_):
        try:
            files = self.compilation.arguments()
        except CompilationError as error:
            dialogs.error(self.window, "Cannot burn", str(error))
            return
        self.window.show_burn(files=files, volume=self.compilation.volume,
                              size=sum(self._sizes[e.source]
                                       for e in self.compilation.entries))

    def _add_nodes(self, entries):
        """Show new entries, opened; what was open stays so."""
        for entry in entries:
            node = tree.added(entry)
            self.top.append(node)
            row = self.selection.get_model().get_child_row(self.top.get_n_items() - 1)
            row.set_expanded(True)
            self.measure(node)
        self.grid.home()
        self._allow_remove()
        self._show_total()

    def measure(self, node):
        """Fill in the size of a folder or an added file, off the main loop."""
        size = self._sizes.get(node.path)
        if size is not None:
            node.size_text = GLib.format_size(size)
            return
        waiting = self._waiting.setdefault(node.path, [])
        waiting.append(node)
        if len(waiting) > 1:
            return  # being counted already

        def work(path):
            GLib.idle_add(self._measured, path, size_of(path))

        threading.Thread(target=work, args=(node.path,), daemon=True).start()

    def _measured(self, path, size):
        self._sizes[path] = size
        for node in self._waiting.pop(path, []):
            node.size_text = GLib.format_size(size)
        self._show_total()
        return GLib.SOURCE_REMOVE

    def _show_total(self):
        sizes = [self._sizes.get(e.source) for e in self.compilation.entries]
        total = "counting…" if None in sizes else GLib.format_size(sum(sizes))
        self.burn.set_sensitive(bool(sizes) and None not in sizes)
        self.hint.set_visible(not sizes)
        items = "item" if len(sizes) == 1 else "items"
        self.total.set_label(f"{len(sizes)} {items}, {total}")
