import os

from gi.repository import Gio, Gtk

from gpyro import dialogs, pyro
from gpyro.burn import BurnPage
from gpyro.checkpage import CheckPage
from gpyro.i18n import _
from gpyro.compilation import (IMAGE_SUFFIXES, SUFFIX, Compilation,
                               CompilationError, is_image)
from gpyro.editor import EditorPage


class MainWindow(Gtk.ApplicationWindow):
    """The compilation, with the burn page over it when burning."""

    def __init__(self, program=None, **kwargs):
        super().__init__(title="gPyro", default_width=800, default_height=600, **kwargs)
        self.program = program or pyro.find_program()

        save = Gio.SimpleAction.new("save", None)
        save.connect("activate", lambda *_: self.page.save())
        self.add_action(save)
        for name, title, method in (
                ("add-files", "Add files", "open_multiple"),
                ("add-folders", "Add folders", "select_multiple_folders")):
            action = Gio.SimpleAction.new(name, None)
            # The title becomes the file dialog's, translated each time it opens.
            action.connect("activate",
                           lambda *_args, t=title, m=method: self.page.choose(_(t), m))
            self.add_action(action)
        for name, callback in (("new", self.new_compilation),
                               ("open", self.open)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, f=callback: f())
            self.add_action(action)

        delete = Gio.SimpleAction.new("delete", None)
        delete.connect("activate", lambda *_: self.page.delete_selected())
        delete.set_enabled(False)
        self.add_action(delete)

        header = Gtk.HeaderBar()
        self.back = Gtk.Button(icon_name="go-previous-symbolic")
        self.back.connect("clicked", lambda *_: self.go_back())
        header.pack_start(self.back)
        self._adding = Gtk.Box()
        self._adding.add_css_class("linked")
        self.add_buttons = [
            Gtk.Button(icon_name=icon, action_name=action)
            for icon, action in (
                ("document-new-symbolic", "win.add-files"),
                ("folder-new-symbolic", "win.add-folders"))]
        for button in self.add_buttons:
            self._adding.append(button)
        header.pack_start(self._adding)
        self.delete_button = Gtk.Button(
            icon_name="user-trash-symbolic", action_name="win.delete")
        header.pack_start(self.delete_button)
        self.menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic",
                                          menu_model=self._build_menu())
        header.pack_end(self.menu_button)
        self.save_button = Gtk.Button(icon_name="document-save-symbolic",
                                      action_name="win.save")
        header.pack_end(self.save_button)
        self._retranslate_header()
        self.set_titlebar(header)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.view = "list"  # how the files are shown, for this run
        self.pages = []
        root = EditorPage(self)
        self.stack.add_child(root)
        self.set_child(self.stack)
        self.pages.append(root)
        self.back.set_visible(False)
        self.connect("close-request", self._on_close_request)

    def _build_menu(self):
        """The hamburger menu, in the current language; a line between sections."""
        files = Gio.Menu()
        files.append(_("New"), "win.new")
        files.append(_("Open…"), "win.open")
        menu = Gio.Menu()
        menu.append_section(None, files)
        settings = Gio.Menu()
        settings.append(_("Preferences…"), "app.preferences")
        menu.append_section(None, settings)
        for label, action in ((_("About gPyro"), "app.about"),
                              (_("Quit"), "app.quit")):
            section = Gio.Menu()
            section.append(label, action)
            menu.append_section(None, section)
        return menu

    def _retranslate_header(self):
        self.back.set_tooltip_text(_("Back"))
        for button, tooltip in zip(self.add_buttons,
                                   (_("Add files"), _("Add folders"))):
            button.set_tooltip_text(tooltip)
        self.delete_button.set_tooltip_text(_("Remove from the list (Delete)"))
        self.save_button.set_tooltip_text(_("Save compilation (Ctrl+S)"))

    def relocalize(self):
        """Show the current language. Pages are made anew, but one that works
        on a disc, or shows how that ended, is left as it is."""
        self.menu_button.set_menu_model(self._build_menu())
        self._retranslate_header()
        root = self.pages[0]
        editor = EditorPage(self, root.compilation, root.path)
        editor.dirty = root.dirty
        self._swap(0, editor)
        for number, page in enumerate(self.pages[1:], 1):
            if not page.busy and not page.progress.get_visible():
                self._swap(number, page.fresh())
        self.update_delete()

    def _swap(self, number, page):
        """Put `page` where another of the same kind is."""
        old, self.pages[number] = self.pages[number], page
        self.stack.add_child(page)
        if self.stack.get_visible_child() is old:
            self.stack.set_visible_child(page)
        self.stack.remove(old)

    @property
    def page(self):
        return self.pages[-1]

    def update_delete(self):
        """The bin works when something of a compilation is selected."""
        page = self.page if self.pages else None
        self.lookup_action("delete").set_enabled(
            isinstance(page, EditorPage) and bool(page.selected()))

    def new_compilation(self):
        self._unless_unsaved(lambda: self._replace(EditorPage(self)))

    def open(self):
        dialog = dialogs.file_dialog(_("Open"), _("Compilations and disc images"),
                                     [SUFFIX, *IMAGE_SUFFIXES])
        dialogs.choose(dialog.open, dialog.open_finish, self,
                       lambda file: self.open_file(file.get_path()))

    def open_file(self, path):
        """An image is to be burned; anything else is taken for a compilation."""
        if is_image(path):
            self._to_compilation()
            self.show_burn(image=path)
        else:
            self.open_compilation(path)

    def open_from_desktop(self, path):
        """Anything but a compilation or an image, or any file while a burn
        runs, leaves the window as it is."""
        known = is_image(path) or path.endswith(SUFFIX)
        if known and self.lookup_action("open").get_enabled():
            self.open_file(path)

    def open_dropped(self, paths):
        """Dropped on an empty compilation: one compilation or image is opened."""
        only = paths[0] if len(paths) == 1 else ""
        if is_image(only) or (only.endswith(SUFFIX) and os.path.isfile(only)):
            self.open_file(only)
        else:
            self.page.add_paths(paths)

    def open_compilation(self, path):
        try:
            compilation = Compilation.load(path)
        except CompilationError as error:
            dialogs.error(self, "Cannot load the compilation", str(error))
            return
        self._unless_unsaved(
            lambda: self._replace(EditorPage(self, compilation, path)))

    def show_burn(self, **source):
        self._push(BurnPage(self, self.program, **source))

    def show_check(self, files, volume):
        self._push(CheckPage(self, self.program, files, volume))

    def set_busy(self, busy):
        """While burning there is no leaving the page."""
        self.back.set_sensitive(not busy)
        for name in ("new", "open"):
            self.lookup_action(name).set_enabled(not busy)

    def go_back(self):
        """Back from a burn to its settings, and from those to the compilation."""
        if len(self.pages) > 1 and not self.page.back_to_settings():
            self._leave()

    def finished(self, image):
        """Done with a burn: to the compilation, or after an image, which has
        none, to an empty one. A compilation that is not saved is kept."""
        self._leave()
        if image and not self.pages[0].dirty:
            self._replace(EditorPage(self))

    def _leave(self):
        """Take the burn page away."""
        if len(self.pages) > 1:
            page = self.pages.pop()
            self.stack.set_visible_child(self.page)
            self.stack.remove(page)
            self.back.set_visible(False)
            self._allow_editing(True)

    def _allow_editing(self, allowed):
        """Only the compilation is added to and saved, not what is over it."""
        for name in ("save", "add-files", "add-folders"):
            self.lookup_action(name).set_enabled(allowed)
        self.save_button.set_visible(allowed)
        self._adding.set_visible(allowed)
        self.delete_button.set_visible(allowed)
        self.update_delete()

    def _to_compilation(self):
        while len(self.pages) > 1:
            self._leave()

    def _replace(self, editor):
        """Put another compilation in place of the one there is."""
        self._to_compilation()
        old, self.pages[0] = self.pages[0], editor
        self.stack.add_child(editor)
        self.stack.set_visible_child(editor)
        self.stack.remove(old)
        self.update_delete()

    def _push(self, page):
        self.stack.add_child(page)
        self.stack.set_visible_child(page)
        self.pages.append(page)
        self.back.set_visible(True)
        self._allow_editing(False)

    def _unless_unsaved(self, proceed):
        if not self.pages[0].dirty:
            proceed()
            return
        dialogs.confirm(self, _("Discard the changes?"),
                        _("The compilation has changes that are not saved."),
                        _("Discard"), lambda yes: yes and proceed())

    def _on_close_request(self, *_args):
        """Returns True to keep the window open."""
        if busy := next((p for p in self.pages[1:] if p.busy), None):
            dialogs.error(self, _("A check is running")
                          if isinstance(busy, CheckPage) else _("A burn is running"),
                          _("Wait for it to finish, or cancel it first."),
                          icon="dialog-information")
            return True
        if self.pages[0].dirty:
            self._unless_unsaved(self.destroy)
            return True
        return False
