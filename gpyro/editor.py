"""The page that collects the files of a data disc."""

import os
import threading

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

from gpyro import dialogs
from gpyro.compilation import (SUFFIX, UDF_VERSIONS, Compilation,
                               CompilationError, size_of)

# The choices for UDF_VERSIONS, in its order.
FORMATS = ("Standard (ISO 9660)", "DVD (UDF 1.02)", "Blu-ray (UDF 2.50)",
           "Newest (UDF 2.60)")


class EditorPage(Gtk.Box):
    def __init__(self, window, compilation=None, path=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                         margin_top=12, margin_bottom=12,
                         margin_start=12, margin_end=12)
        self.window = window
        self.compilation = compilation or Compilation()
        self.path = path
        self.dirty = False
        self._sizes = {}  # source -> bytes, filled in by threads

        top = Gtk.Box(spacing=8)
        top.append(Gtk.Label(label="Disc name"))
        self.volume = Gtk.Entry(text=self.compilation.volume, max_length=32,
                                hexpand=True)
        self.volume.connect("changed", self._on_volume)
        top.append(self.volume)
        top.append(Gtk.Label(label="Disc format"))
        self.udf = Gtk.DropDown.new_from_strings(FORMATS)
        self.udf.set_tooltip_text(
            "Standard suits most data discs. The others add a UDF file system "
            "beside ISO 9660, over the same files.")
        self.udf.set_selected(UDF_VERSIONS.index(self.compilation.udf))
        self.udf.connect("notify::selected", self._on_udf)
        top.append(self.udf)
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
        self.append(tools)

        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.MULTIPLE)
        self.list.set_placeholder(Gtk.Label(
            label="Add files and folders, or drop them here",
            margin_top=48, margin_bottom=48))
        scroller = Gtk.ScrolledWindow(child=self.list, vexpand=True, has_frame=True)
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self._on_drop)
        scroller.add_controller(drop)
        self.append(scroller)

        bottom = Gtk.Box(spacing=8)
        self.total = Gtk.Label(xalign=0, hexpand=True)
        bottom.append(self.total)
        save = Gtk.Button(label="Save compilation…")
        save.connect("clicked", lambda *_: self.save())
        bottom.append(save)
        self.burn = Gtk.Button(label="Burn…")
        self.burn.add_css_class("suggested-action")
        self.burn.connect("clicked", self._on_burn)
        bottom.append(self.burn)
        self.append(bottom)

        self._refresh()

    def add_paths(self, paths):
        errors = []
        for path in paths:
            try:
                self.compilation.add(path)
                self.dirty = True
            except CompilationError as error:
                errors.append(str(error))
        self._refresh()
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

    def _on_udf(self, *_):
        self.compilation.udf = UDF_VERSIONS[self.udf.get_selected()]
        self.dirty = True

    def _on_drop(self, _target, files, _x, _y):
        self.add_paths([f.get_path() for f in files.get_files() if f.get_path()])
        return True

    def _choose(self, title, method):
        dialog = Gtk.FileDialog(title=title, modal=True)
        dialogs.choose(getattr(dialog, method), getattr(dialog, f"{method}_finish"),
                       self.window, self._chosen)

    def _chosen(self, files: Gio.ListModel):
        self.add_paths([f.get_path() for f in files if f.get_path()])

    def _remove(self):
        gone = [row.entry for row in self.list.get_selected_rows()]
        if gone:
            self.compilation.entries = [
                e for e in self.compilation.entries if e not in gone]
            self.dirty = True
            self._refresh()

    def _on_burn(self, *_):
        try:
            files = self.compilation.arguments()
        except CompilationError as error:
            dialogs.error(self.window, "Cannot burn", str(error))
            return
        self.window.show_burn(files=files, volume=self.compilation.volume,
                              udf=self.compilation.udf)

    def _refresh(self):
        self.list.remove_all()
        for entry in self.compilation.entries:
            line = Gtk.Box(spacing=8, margin_top=4, margin_bottom=4,
                           margin_start=8, margin_end=8)
            is_folder = GLib.file_test(entry.source, GLib.FileTest.IS_DIR)
            line.append(Gtk.Image(
                icon_name="folder-symbolic" if is_folder else "text-x-generic-symbolic"))
            line.append(Gtk.Label(label=entry.target, xalign=0))
            source = Gtk.Label(label=entry.source, xalign=0, hexpand=True,
                               ellipsize=Pango.EllipsizeMode.MIDDLE)
            source.add_css_class("dim-label")
            line.append(source)
            size = Gtk.Label(label=self._size_text(entry.source))
            line.append(size)
            row = Gtk.ListBoxRow(child=line)
            row.entry, row.size = entry, size
            self.list.append(row)
            if entry.source not in self._sizes:
                self._measure(entry.source)
        self.burn.set_sensitive(bool(self.compilation.entries))
        self._show_total()

    def _measure(self, source):
        self._sizes[source] = None

        def work():
            GLib.idle_add(self._measured, source, size_of(source))

        threading.Thread(target=work, daemon=True).start()

    def _measured(self, source, size):
        self._sizes[source] = size
        index = 0
        while row := self.list.get_row_at_index(index):
            if row.entry.source == source:
                row.size.set_label(self._size_text(source))
            index += 1
        self._show_total()
        return GLib.SOURCE_REMOVE

    def _size_text(self, source):
        size = self._sizes.get(source)
        return "…" if size is None else GLib.format_size(size)

    def _show_total(self):
        sizes = [self._sizes.get(e.source) for e in self.compilation.entries]
        total = "counting…" if None in sizes else GLib.format_size(sum(sizes))
        self.total.set_label(f"{len(sizes)} items, {total}")
