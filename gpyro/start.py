"""The first screen: what to do."""

from gi.repository import Gtk

from gpyro import dialogs


class StartPage(Gtk.Box):
    def __init__(self, on_new, on_load, on_drop):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=24,
                         valign=Gtk.Align.FILL, halign=Gtk.Align.FILL)
        choices = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER, vexpand=True,
                          valign=Gtk.Align.END, homogeneous=True)
        self.buttons = [
            self._button("media-optical-symbolic", "New", on_new),
            self._button("document-open-symbolic", "Load", on_load),
        ]
        for button in self.buttons:
            choices.append(button)
        self.append(choices)
        hint = Gtk.Label(label="Or drop files, folders, a compilation or a disc image here",
                         wrap=True, vexpand=True, valign=Gtk.Align.START)
        hint.add_css_class("dim-label")
        self.append(hint)
        dialogs.accept_files(self, on_drop)

    def _button(self, icon, label, callback):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                          valign=Gtk.Align.CENTER)
        content.append(Gtk.Image(icon_name=icon, pixel_size=64))
        content.append(Gtk.Label(label=label))
        button = Gtk.Button(child=content, width_request=190, height_request=170)
        button.connect("clicked", lambda *_: callback())
        return button
