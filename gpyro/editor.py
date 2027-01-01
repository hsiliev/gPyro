"""The page that collects the files of a data disc."""

import os
import threading

from gi.repository import Gdk, Gio, GLib, Gtk

from gpyro import dialogs, disc, fit, grid, hint, pyro, recent, tree
from gpyro.compilation import (SUFFIX, Compilation, CompilationError, below,
                               outermost, size_of)
from gpyro.i18n import _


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
        self._retries = {}  # path -> tries, when a reading failed
        self._measured_for = None  # what pyro was last asked the size of
        self._extra = 0  # bytes of the file system around those files
        self._colours = 0  # given out so far

        tools = Gtk.Box(spacing=8)
        self.volume = Gtk.Entry(text=self.compilation.volume, max_length=32,
                                hexpand=True, tooltip_text=_("Disc name"),
                                placeholder_text=_("Disc name"))
        self.volume.connect("changed", self._on_volume)
        tools.append(self.volume)
        self.append(tools)
        views = self._views()
        self.fit = fit.Fit(self._show_total)
        self.total = self.fit.total
        self.burn = Gtk.Button(label=_("Burn…"))
        self.burn.add_css_class("suggested-action")
        self.burn.connect("clicked", self._on_burn)
        self.check = Gtk.Button(label=_("Check a disc…"))
        self.check.connect("clicked", self._on_check)
        self.fit.line.append(self.check)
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
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.views.add_controller(keys)
        for model in (self.selection, self.grid.selection):
            for signal in ("selection-changed", "items-changed"):
                model.connect(signal, lambda *_: self.window.update_delete())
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
        # A floating scrollbar would cover the sizes at the ends of the rows.
        self.list_scroll = Gtk.ScrolledWindow(child=view, vexpand=True,
                                              overlay_scrolling=False)
        return self.list_scroll

    def _switch(self):
        """The buttons that say how the files are shown."""
        box = Gtk.Box(halign=Gtk.Align.END, hexpand=True)
        box.add_css_class("linked")
        buttons = {}
        for view, icon, tooltip in (
                ("grid", "view-grid-symbolic", _("Icon view")),
                ("list", "view-list-symbolic", _("List view")),
                ("compact", "view-compact-symbolic", _("Compact view"))):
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
        self.window.update_delete()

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
        self._drop_replaced()
        self._add_nodes(entries)
        if errors:
            dialogs.error(self.window, _("Not everything was added"),
                          "\n".join(errors), icon="dialog-warning")

    def save(self):
        dialog = dialogs.file_dialog(_("Save compilation"), _("gPyro compilations"),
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
        dialogs.confirm(self.window,
                        _("Replace {name}?").format(name=os.path.basename(path)),
                        _("A compilation with this name is already there."),
                        _("Replace"), lambda yes: yes and self._write(path))

    def _write(self, path):
        try:
            self.compilation.save(path)
        except OSError as error:
            dialogs.error(self.window, _("Cannot save"), str(error))
            return
        self.path, self.dirty = path, False
        recent.opened(path)
        self._remember([size for size, _ in self._items()])

    def _on_volume(self, entry):
        self.compilation.volume, self.dirty = entry.get_text(), True

    def choose(self, title, method):
        """Ask for files or folders with a method of Gtk.FileDialog."""
        dialog = Gtk.FileDialog(title=title, modal=True)
        dialogs.choose(getattr(dialog, method), getattr(dialog, f"{method}_finish"),
                       self.window, self._chosen)

    def _chosen(self, files: Gio.ListModel):
        self.add_paths([f.get_path() for f in files if f.get_path()])

    def _drop_replaced(self):
        """Take off the list what something added has taken the place of."""
        for position in reversed(range(self.top.get_n_items())):
            if self.top.get_item(position).entry not in self.compilation.entries:
                self.top.remove(position)

    def selected(self):
        """The nodes selected in the view shown."""
        listed = self.window.view == "list"
        model = self.selection if listed else self.grid.selection
        items = (model.get_item(i) for i in range(model.get_n_items())
                 if model.is_selected(i))
        return [item.get_item() if listed else item for item in items]

    def _on_key(self, _controller, key, _code, _modifiers):
        if key not in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete):
            return False
        self.delete_selected()
        return True

    def delete_selected(self):
        """Take what is selected off the list; ask if choices go with it."""
        nodes = self.selected()
        # What is in a selected folder goes with it.
        nodes = [node for node in nodes if not any(
            other.owner is node.owner and below(node.part, other.part)
            for other in nodes)]
        if not any(node.owner.has_choices(node.part) for node in nodes):
            self._delete(nodes)
            return
        dialogs.confirm(
            self.window, _("Remove from the list?"),
            _("What you unticked or removed inside it is forgotten. Your files "
              "stay on this computer."), _("Remove"),
            lambda yes: yes and self._delete(nodes), icon="dialog-warning")

    def _delete(self, nodes):
        for node in nodes:
            node.store.remove(node.store.find(node)[1])
            if node.entry:
                self.compilation.entries.remove(node.entry)
            else:
                node.owner.remove(node.part)
        if nodes:
            if self.window.view == "list":
                self.grid.home()  # the folder it was in may be gone
            self._changed()

    def act(self, node):
        """The tick box of a row or tile."""
        if node.state == "":
            node.owner.untick(node.part)
        else:
            node.owner.tick(node.part)
        self._changed()

    def _changed(self):
        """What goes on the disc is not what it was."""
        self.dirty = True
        for entry in self.compilation.entries:
            self._count_excluded(entry)
        self._describe_shown()
        self._show_total()

    def _files(self, cannot):
        """The compilation as pyro takes it, or None, having said why not."""
        try:
            return self.compilation.arguments()
        except CompilationError as error:
            dialogs.error(self.window, cannot, str(error))
            return None

    def _on_disc_bytes(self):
        return sum(map(self._bytes, self.compilation.on_disc()))

    def _on_check(self, *_args):
        if files := self._files(_("Cannot check")):
            self.window.show_check(files=files, volume=self.compilation.volume,
                                   size=self._on_disc_bytes())

    def _on_burn(self, *_args):
        if (files := self._files(_("Cannot burn"))) is not None:
            self.window.show_burn(files=files, volume=self.compilation.volume,
                                  size=self._on_disc_bytes())

    def _add_nodes(self, entries):
        """Show new entries, opened; what was open stays so."""
        for entry in entries:
            node = tree.added(entry, self._colours)
            self._colours += 1
            node.store = self.top
            self.top.append(node)
            self._open(node)
            self.measure(node)
            self._count_excluded(entry)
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

    def _count_excluded(self, entry):
        """What is left out has to be counted to be taken off the sizes."""
        for part in entry.left_out + entry.removed:
            self._count(entry.path(part))

    def _count(self, path):
        """Count a path off the main loop, once."""
        if path in self._sizes or path in self._counting:
            return
        self._counting.add(path)

        def work():
            try:
                size = size_of(path)
            except OSError:
                size = None  # the drive was busy; try again shortly.
            GLib.idle_add(self._measured, path, size)

        threading.Thread(target=work, daemon=True).start()

    def _measured(self, path, size):
        self._counting.discard(path)
        if size is None:
            self._retry(path)
        else:
            self._sizes[path] = size
            self._retries.pop(path, None)
        self._describe_shown()
        self._show_total()
        return GLib.SOURCE_REMOVE

    def _retry(self, path):
        """Count again after a reading failed, backing off a little each time,
        so a drive that is briefly busy is not left showing nothing. A path
        that stays unreadable is given up on; pyro names it at the burn."""
        tries = self._retries.get(path, 0)
        if tries >= 5:
            return
        self._retries[path] = tries + 1
        GLib.timeout_add(500 * (tries + 1), self._count_again, path)

    def _count_again(self, path):
        self._count(path)
        return GLib.SOURCE_REMOVE

    def _bytes(self, entry, part=""):
        """What of an entry, or of a folder in it, goes on the disc; None
        while it is counted. For what is unticked: what a tick would add."""
        marks = entry.removed
        if not entry.is_off(part):
            marks = marks + entry.left_out
        parts = [part] + [out for out in outermost(marks) if below(out, part)]
        counted = [self._sizes.get(entry.path(each)) for each in parts]
        return None if None in counted else counted[0] - sum(counted[1:])

    def _describe(self, node):
        node.note = tree.note(node)
        node.state = tree.state(node)
        size = self._bytes(node.owner, node.part)
        if size is not None:
            node.size_text = GLib.format_size(size)

    def _describe_shown(self):
        for node in tree.walk(self.top):
            if node.kind == "folder" or node.entry:
                self._describe(node)
            else:
                node.state = tree.state(node)

    def _items(self):
        """[(bytes or None while counted, colour)] of what goes on the disc."""
        return [(self._bytes(node.entry), node.colour) for node in self.top
                if not node.entry.off]

    def _remember(self, sizes):
        """Note for the menu what the saved compilation takes of a disc."""
        if self.path and not self.dirty and None not in sizes:
            recent.measured(self.path, sizes)

    def _show_total(self):
        items = self._items()
        self.burn.set_sensitive(self.fit.show_files(items, self._extra))
        # The chart of a check needs the size, once it is counted.
        self.check.set_sensitive(
            bool(items) and None not in [size for size, _ in items])
        self.hint.set_visible(not self.top.get_n_items())
        sizes = [size for size, _ in items]
        self._remember(sizes)
        self._measure_image(sizes)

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
