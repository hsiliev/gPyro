import os

from gi.repository import Gio, Gtk

from gpyro import dialogs, pyro
from gpyro.burn import BurnPage
from gpyro.compilation import (IMAGE_SUFFIXES, SUFFIX, Compilation,
                               CompilationError, is_image)
from gpyro.editor import EditorPage
from gpyro.start import StartPage


class MainWindow(Gtk.ApplicationWindow):
    """A stack of pages: start, then the editor and/or the burn page."""

    def __init__(self, program=None, **kwargs):
        super().__init__(title="gPyro", default_width=800, default_height=600, **kwargs)
        self.program = program or pyro.find_program()

        menu = Gio.Menu()
        menu.append("About gPyro", "app.about")
        menu.append("Quit", "app.quit")

        header = Gtk.HeaderBar()
        self.back = Gtk.Button(icon_name="go-previous-symbolic", tooltip_text="Back")
        self.back.connect("clicked", lambda *_: self.go_back())
        header.pack_start(self.back)
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu))
        self.set_titlebar(header)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.start_page = StartPage(self.new_disc, self.load, self.open_dropped)
        self.stack.add_child(self.start_page)
        self.set_child(self.stack)
        self.pages = [self.start_page]
        self.back.set_visible(False)
        self.connect("close-request", self._on_close_request)

    @property
    def page(self):
        return self.pages[-1]

    def new_disc(self):
        self._push(EditorPage(self))

    def load(self):
        dialog = dialogs.file_dialog("Load", "Compilations and disc images",
                                     [SUFFIX, *IMAGE_SUFFIXES])
        dialogs.choose(dialog.open, dialog.open_finish, self,
                       lambda file: self.open_file(file.get_path()))

    def open_file(self, path):
        """An image is to be burned; anything else is taken for a compilation."""
        if is_image(path):
            self.show_burn(image=path)
        else:
            self.open_compilation(path)

    def open_dropped(self, paths):
        """One compilation or image is opened; other files make a new disc."""
        only = paths[0] if len(paths) == 1 else ""
        if is_image(only) or (only.endswith(SUFFIX) and os.path.isfile(only)):
            self.open_file(only)
        else:
            self.new_disc()
            self.page.add_paths(paths)

    def open_compilation(self, path):
        try:
            compilation = Compilation.load(path)
        except CompilationError as error:
            dialogs.error(self, "Cannot load the compilation", str(error))
            return
        self._push(EditorPage(self, compilation, path))

    def show_burn(self, **source):
        self._push(BurnPage(self, self.program, **source))

    def set_busy(self, busy):
        """While burning there is no leaving the page."""
        self.back.set_sensitive(not busy)

    def go_back(self):
        if len(self.pages) > 1:
            self._unless_unsaved(self.page, self._pop)

    def _push(self, page):
        self.stack.add_child(page)
        self.stack.set_visible_child(page)
        self.pages.append(page)
        self.back.set_visible(True)

    def _pop(self):
        page = self.pages.pop()
        self.stack.set_visible_child(self.page)
        self.stack.remove(page)
        self.back.set_visible(len(self.pages) > 1)

    def _unless_unsaved(self, page, proceed):
        if not (isinstance(page, EditorPage) and page.dirty):
            proceed()
            return
        dialogs.confirm(self, "Discard the changes?",
                        "The compilation has changes that are not saved.",
                        "Discard", lambda yes: yes and proceed())

    def _on_close_request(self, *_):
        """Returns True to keep the window open."""
        if any(isinstance(p, BurnPage) and p.busy for p in self.pages):
            dialogs.error(self, "A burn is running",
                          "Wait for it to finish, or cancel it first.")
            return True
        dirty = next((p for p in self.pages
                      if isinstance(p, EditorPage) and p.dirty), None)
        if dirty:
            self._unless_unsaved(dirty, self.destroy)
            return True
        return False
