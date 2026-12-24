"""The first screen: what to do."""

from gi.repository import Gtk


class StartPage(Gtk.Box):
    def __init__(self, on_new, on_load, on_image):
        super().__init__(spacing=18, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                         homogeneous=True)
        self.buttons = [
            self._button("media-optical-symbolic", "New data disk", on_new),
            self._button("document-open-symbolic", "Load compilation", on_load),
            self._button("media-optical-cd-audio-symbolic", "Burn image", on_image),
        ]
        for button in self.buttons:
            self.append(button)

    def _button(self, icon, label, callback):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                          valign=Gtk.Align.CENTER)
        content.append(Gtk.Image(icon_name=icon, pixel_size=64))
        content.append(Gtk.Label(label=label))
        button = Gtk.Button(child=content, width_request=190, height_request=170)
        button.connect("clicked", lambda *_: callback())
        return button
