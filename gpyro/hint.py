"""What an empty compilation shows: the drive, waiting for files."""

from gi.repository import Gtk

from gpyro import drive
from gpyro.i18n import _

REST = "Drop files and folders here"
OVER = "Let go to add them"
INSTEAD = "A compilation or disc image is opened instead"


class Hint(Gtk.Box):
    def __init__(self):
        # Nothing here is clicked: the drop goes to what is below.
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                         halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                         can_target=False)
        self.drive = drive.Drive()
        self.append(self.drive)
        self.heading = Gtk.Label(label=_(REST))
        self.heading.add_css_class("title-3")
        self.append(self.heading)
        self.line = Gtk.Stack()
        self.line.add_named(_line(
            _("or add them with"), "document-new-symbolic", _("and"),
            "folder-new-symbolic", _("above")), "rest")
        self.line.add_named(_line(_(INSTEAD)), "over")
        self.append(self.line)

    def hover(self, over):
        """Files are being dragged over, or no longer."""
        self.drive.set_open(over)
        self.heading.set_label(_(OVER if over else REST))
        self.line.set_visible_child_name("over" if over else "rest")


def _line(*parts):
    """A dim line of words and the icons named among them."""
    box = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
    box.add_css_class("dim-label")
    for part in parts:
        box.append(Gtk.Image(icon_name=part) if part.endswith("-symbolic")
                   else Gtk.Label(label=part))
    return box
