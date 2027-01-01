"""Small helpers around the GTK dialogs."""

from dataclasses import dataclass

from gi.repository import Gdk, Gio, GLib, Gtk

from gpyro.i18n import _


@dataclass
class Choice:
    """One answer of `pick`."""

    name: str
    explanation: str
    button: str  # what the button that carries it out says
    destructive: bool = False
    possible: bool = True


class Dialog(Gtk.Window):
    """A message as Linux Mint 27 draws it; GTK 4's own alert does not.

    No title bar, a large icon, the title and detail beside it, and separate
    buttons at the bottom right. The first button is the safe one: it has the
    focus, and closing the dialog answers it.
    """

    def __init__(self, parent, icon, title, detail, buttons,
                 on_answer=lambda index: None, extra=None):
        super().__init__(title=title, transient_for=parent, modal=True,
                         resizable=False, destroy_with_parent=True)
        self.set_titlebar(Gtk.Box(visible=False))
        self._on_answer = on_answer
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=26)
        box.add_css_class("dialog-body")
        box.append(_message(icon, title, detail))
        if extra:
            box.append(extra)
        row = self.row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        for index, label in enumerate(buttons):
            button = Gtk.Button(label=label, width_request=86)
            button.connect("clicked", lambda _, i=index: self._answer(i))
            row.append(button)
        box.append(row)
        self.set_child(box)
        self.connect("close-request", lambda _: self._answer(0))
        keys = Gtk.ShortcutController()
        keys.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"),
            Gtk.NamedAction.new("window.close")))
        self.add_controller(keys)
        self.present()
        row.get_first_child().grab_focus()

    def _answer(self, index):
        self.destroy()
        self._on_answer(index)


def _message(icon, title, detail):
    """The icon with the title and detail beside it."""
    row = Gtk.Box(spacing=18)
    row.append(Gtk.Image(icon_name=icon, pixel_size=48, valign=Gtk.Align.START))
    words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    for text, style in ((title, "dialog-title"), (detail, "dialog-detail")):
        label = Gtk.Label(label=text, xalign=0, wrap=True,
                          width_chars=32, max_width_chars=48)
        label.add_css_class(style)
        words.append(label)
    row.append(words)
    return row


def error(parent, title, detail, icon="dialog-error"):
    Dialog(parent, icon, title, detail, [_("Close")])


def confirm(parent, title, detail, action, on_answer, icon="dialog-question"):
    """Ask before doing `action`; calls on_answer(bool)."""
    Dialog(parent, icon, title, detail, [_("Cancel"), action],
           lambda index: on_answer(index == 1))


def pick(parent, title, detail, choices, on_answer):
    """Ask which of the choices to carry out; calls on_answer(index), or
    on_answer(None) if cancelled. The first possible one is preselected."""
    radios, box = _radios(choices)
    chosen = next(i for i, choice in enumerate(choices) if choice.possible)

    def answered(button):
        on_answer(next(i for i, radio in enumerate(radios) if radio.get_active())
                  if button else None)

    dialog = Dialog(parent, "dialog-warning", title, detail,
                    [_("Cancel"), choices[chosen].button], answered, extra=box)
    action = dialog.row.get_last_child()

    def show(radio, choice):
        if radio.get_active():
            action.set_label(choice.button)
            (action.add_css_class if choice.destructive
             else action.remove_css_class)("destructive-action")

    for radio, choice in zip(radios, choices):
        radio.connect("toggled", show, choice)
    radios[chosen].set_active(True)


def _radios(choices):
    """A radio button for each choice, with its explanation below the name."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                  margin_start=66)
    radios = []
    for choice in choices:
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=6)
        for text in (choice.name, choice.explanation):
            words.append(Gtk.Label(label=text, xalign=0, wrap=True,
                                   max_width_chars=48))
        words.get_last_child().add_css_class("dim-label")
        radio = Gtk.CheckButton(child=words, sensitive=choice.possible,
                                group=radios[0] if radios else None)
        radios.append(radio)
        box.append(radio)
    return radios, box


def accept_files(widget, on_paths, on_hover=lambda over: None):
    """Let files be dropped on `widget`; calls on_paths([path, ...]).

    on_hover(True) while files are dragged over it, on_hover(False) after.
    """
    def dropped(_target, files, _x, _y):
        paths = [f.get_path() for f in files.get_files() if f.get_path()]
        on_hover(False)
        if paths:
            on_paths(paths)
        return bool(paths)

    target = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
    target.connect("drop", dropped)

    def entered(*_):
        on_hover(True)
        return Gdk.DragAction.COPY

    target.connect("enter", entered)
    target.connect("leave", lambda *_: on_hover(False))
    widget.add_controller(target)


def file_dialog(title, filter_name, suffixes):
    named, everything = Gtk.FileFilter(name=filter_name), Gtk.FileFilter(name=_("All files"))
    for suffix in suffixes:
        named.add_suffix(suffix.lstrip("."))  # in any case of letters
    everything.add_pattern("*")
    filters = Gio.ListStore.new(Gtk.FileFilter)
    filters.append(named)
    filters.append(everything)
    return Gtk.FileDialog(title=title, modal=True, filters=filters)


def choose(start, finish, parent, on_chosen):
    """Run a Gtk.FileDialog method; on_chosen is not called if it is dismissed."""
    def done(_, result):
        try:
            chosen = finish(result)
        except GLib.Error:
            return
        on_chosen(chosen)

    start(parent, None, done)
