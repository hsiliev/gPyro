"""The saved settings, a small JSON file under the user's config directory.

The chosen language, and the files used last (`recent`). No GTK, so it can be read before the display
is up. The language is a code ("de", …), or "auto" to follow the system.
"""

import json
import os

from gpyro import i18n


def _path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "gpyro", "settings.json")


def load():
    try:
        with open(_path(), encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(settings):
    path = _path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = f"{path}.part"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)
    os.replace(temporary, path)


def language():
    """The saved language preference, "auto" until one is chosen."""
    chosen = load().get("language", i18n.SYSTEM)
    return chosen if chosen in i18n.CODES or chosen == i18n.SYSTEM else i18n.SYSTEM


def set_language(preference):
    settings = load()
    settings["language"] = preference
    save(settings)
