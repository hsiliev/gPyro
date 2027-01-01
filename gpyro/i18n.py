"""Translating the interface; no GTK, so the model may use it too.

`_(text)` gives the text in the language set now, or the English source if
there is no translation. The catalogues live in `translations.py`, keyed by the
English source, so a wrapped string is its own fallback. The language is one
code at a time, held here; `app` sets it at startup from the saved preference
and `preferences` changes it while the program runs.
"""

import os

from gpyro.translations import CATALOGS

# Code and native name, in the order the preferences offer them. English needs
# no catalogue, so it is not in CATALOGS.
LANGUAGES = (("en", "English"), ("de", "Deutsch"), ("fr", "Français"),
             ("ru", "Русский"), ("bg", "Български"))
CODES = {code for code, _name in LANGUAGES}
# What a saved preference of "auto" means: follow the system, then English.
SYSTEM = "auto"

_current = "en"


def languages():
    return LANGUAGES


def current():
    return _current


def set_language(code):
    """Set the language to a known code, or English for anything else."""
    global _current
    _current = code if code in CODES else "en"
    return _current


def resolve(preference):
    """The code a saved preference means: itself if known, the system language
    for "auto" (English if it is none of ours), else English."""
    if preference in CODES:
        return preference
    return system_language() if preference == SYSTEM else "en"


def system_language():
    """The language of the desktop, from the usual locale variables, if it is
    one gPyro has; else English. Linux Mint sets these from its chosen language.
    As in gettext, LANGUAGE lists preferences, unless the locale is "C"."""
    locale = next(filter(None, map(os.environ.get,
                                   ("LC_ALL", "LC_MESSAGES", "LANG"))), "")
    wanted = os.environ.get("LANGUAGE", "").split(":")
    if locale.split(".")[0] in ("C", "POSIX"):
        wanted = []
    for name in [*wanted, locale]:
        code = name.split(".")[0].split("_")[0].split("@")[0]
        if code in CODES:
            return code
    return "en"


def _(text):
    """The text in the current language, or the English source as a fallback."""
    return CATALOGS.get(_current, {}).get(text, text)
