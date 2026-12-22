from gi.repository import Gio, Gtk


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(title="gPyro", default_width=800, default_height=560, **kwargs)

        menu = Gio.Menu()
        menu.append("About gPyro", "app.about")
        menu.append("Quit", "app.quit")

        header = Gtk.HeaderBar()
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu))
        self.set_titlebar(header)

        label = Gtk.Label(label="Welcome to gPyro")
        label.add_css_class("title-1")
        self.set_child(label)
