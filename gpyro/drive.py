"""The drive of the icon, its tray in or out, and sliding between."""

import os
import xml.etree.ElementTree as ET

from gi.repository import Gdk, GLib, Gtk

from gpyro import APP_ID

ICON = os.path.join(os.path.dirname(__file__), "icons/hicolor/scalable/apps",
                    f"{APP_ID}.svg")
# How far up the parts named in the icon go when the tray is in.
TRAVEL = {"tray": 78, "shadow": 53, "ground": 53}
PIXELS = 300  # drawn at twice the size shown, to stay sharp
MICROSECONDS = 450_000
STEPS = 24  # drawings from closed to open, each made once

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)


def drawing(position):
    """The icon as SVG text; position 0 has the tray in, 1 has it out."""
    root = ET.parse(ICON).getroot()
    root.set("width", str(PIXELS))
    root.set("height", str(PIXELS))
    for part, travel in TRAVEL.items():
        node = root.find(f".//*[@id='{part}']")
        node.set("transform", f"translate(0 {(position - 1) * travel:.1f})")
    _clip_to_slot(root)
    return ET.tostring(root, encoding="unicode")


def _clip_to_slot(root):
    """What is in the drive does not show above its slot."""
    parent = root.find(".//*[@id='tray']/..")
    tray = parent.find("*[@id='tray']")
    window = ET.Element(f"{{{SVG}}}g", {"clip-path": "url(#slot)"})
    parent.insert(list(parent).index(tray), window)
    parent.remove(tray)
    window.append(tray)
    slot = ET.SubElement(root, f"{{{SVG}}}clipPath", {"id": "slot"})
    ET.SubElement(slot, f"{{{SVG}}}rect",
                  {"x": "0", "y": "126", "width": "256", "height": "130"})


def _eased(part):
    """Out quickly, a little too far, and back."""
    part -= 1
    return 1 + 2.3 * part ** 3 + 1.3 * part ** 2


class Drive(Gtk.Image):
    def __init__(self, size=150):
        super().__init__(pixel_size=size, halign=Gtk.Align.CENTER)
        self.position = 0
        self._textures = {}
        self._tick = None
        self._show(0)

    def set_open(self, out):
        target = 1 if out else 0
        if self._tick is not None:
            self.remove_tick_callback(self._tick)
            self._tick = None
        if not (self.get_mapped()
                and self.get_settings().props.gtk_enable_animations):
            self._show(target)
            return
        start, begun = self.position, GLib.get_monotonic_time()

        def step(*_):
            part = min((GLib.get_monotonic_time() - begun) / MICROSECONDS, 1)
            self._show(start + (target - start) * _eased(part))
            if part < 1:
                return GLib.SOURCE_CONTINUE
            self._tick = None
            return GLib.SOURCE_REMOVE

        self._tick = self.add_tick_callback(step)

    def _show(self, position):
        self.position = position
        key = round(position * STEPS)
        if key not in self._textures:
            data = GLib.Bytes.new(drawing(key / STEPS).encode())
            self._textures[key] = Gdk.Texture.new_from_bytes(data)
        self.set_from_paintable(self._textures[key])
