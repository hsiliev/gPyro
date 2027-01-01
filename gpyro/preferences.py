"""The preferences window, reached from the menu: the language for now.

A change takes effect at once (`on_change` relocalises the windows) and is
saved, so it is there at the next start too.
"""

from gi.repository import GLib, Gtk

from gpyro import config, dialogs, i18n
from gpyro.i18n import _


class Preferences(Gtk.Window):
    """Choose the language. The first choice follows the system's language."""

    def __init__(self, parent, on_change):
        super().__init__(transient_for=parent, modal=True, resizable=False,
                         destroy_with_parent=True)
        self._on_change = on_change
        # "auto", then each language by its native name.
        self._codes = [i18n.SYSTEM] + [code for code, _name in i18n.languages()]
        self._names = Gtk.StringList.new(
            [""] + [name for _code, name in i18n.languages()])

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.add_css_class("dialog-body")
        row = Gtk.Box(spacing=16)
        self.label = Gtk.Label(xalign=0, valign=Gtk.Align.CENTER)
        row.append(self.label)
        self.language = Gtk.DropDown(model=self._names, hexpand=True,
                                     halign=Gtk.Align.END)
        row.append(self.language)
        box.append(row)
        self.note = Gtk.Label(xalign=0)
        self.note.add_css_class("dim-label")
        box.append(self.note)
        self.close_button = Gtk.Button(width_request=86, halign=Gtk.Align.END)
        self.close_button.connect("clicked", lambda *_: self.close())
        box.append(self.close_button)
        self.set_child(box)

        self._retranslate()
        self._name_automatic()
        self.language.set_selected(self._codes.index(config.language()))
        self._handler = self.language.connect("notify::selected", self._chosen)

    def _retranslate(self):
        self.set_title(_("Preferences"))
        self.label.set_label(_("Language"))
        self.note.set_label(_("The language changes right away."))
        self.close_button.set_label(_("Close"))

    def _name_automatic(self):
        """Name the first choice, keeping what is chosen."""
        selected = self.language.get_selected()
        self._names.splice(0, 1, [_("Automatic (system language)")])
        self.language.set_selected(selected)
        return GLib.SOURCE_REMOVE

    def _rename_automatic(self):
        with self.language.handler_block(self._handler):
            return self._name_automatic()

    def _chosen(self, *_args):
        preference = self._codes[self.language.get_selected()]
        i18n.set_language(i18n.resolve(preference))
        self._retranslate()
        # The list must not change while it is telling of its selection.
        GLib.idle_add(self._rename_automatic)
        self._on_change()
        try:
            config.set_language(preference)
        except OSError as error:
            dialogs.error(self, _("Cannot save"), str(error))
