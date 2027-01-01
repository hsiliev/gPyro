import ast
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gpyro import config, i18n
from gpyro.translations import CATALOGS

SOURCES = sorted((Path(__file__).parents[1] / "gpyro").glob("*.py"))
# Translated where shown, from a name rather than a literal.
NAMED = {"CHOOSE", "REST", "OVER", "INSTEAD", "SLOWEST", "FASTER", "UNKNOWN",
         "FOLLOWS", "KEPT", "FORMATS", "KINDS", "NOTES"}


def strings(node):
    return {each.value for each in ast.walk(node)
            if isinstance(each, ast.Constant) and isinstance(each.value, str)}


def wanted():
    """Every string the code asks to have translated."""
    found = {"Add files", "Add folders", "On the disc", "Off the disc",
             "Partly on the disc"}
    for path in SOURCES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_"
                    and isinstance(node.args[0], ast.Constant)):
                found.add(node.args[0].value)
            if isinstance(node, ast.Assign):
                names = {n.id for t in node.targets for n in ast.walk(t)
                         if isinstance(n, ast.Name)}
                if names & NAMED:
                    # KINDS pairs pyro's word with a heading: only those.
                    said = ([pair.elts[1] for pair in node.value.elts]
                            if "KINDS" in names else
                            node.value.values if "NOTES" in names
                            else [node.value])
                    found |= {s for each in said for s in strings(each)
                              if not re.fullmatch(r"[\d.]+", s)}
    return found


def fields(text):
    return sorted(re.findall(r"\{\w+\}", text))


COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def stores_it(node):
    return any(isinstance(n, ast.Name) and n.id == "_"
               and isinstance(n.ctx, ast.Store) for n in ast.walk(node))


def binds_it(node):
    """Whether `_` means something else inside this function or comprehension."""
    if isinstance(node, COMPREHENSIONS):
        return any(stores_it(each.target) for each in node.generators)
    if not isinstance(node, (ast.FunctionDef, ast.Lambda)):
        return False
    if any(isinstance(n, ast.arg) and n.arg == "_" for n in ast.walk(node.args)):
        return True
    # A comprehension keeps its own names to itself.
    within = {id(n) for each in ast.walk(node)
              if isinstance(each, ast.comprehension)
              for n in ast.walk(each.target)}
    return any(isinstance(n, ast.Name) and n.id == "_" and id(n) not in within
               and isinstance(n.ctx, ast.Store) for n in ast.walk(node))


def calls_it(node):
    return any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_"
               for n in ast.walk(node))


class CatalogueTest(unittest.TestCase):
    def test_every_language_says_everything(self):
        for code, catalogue in CATALOGS.items():
            self.assertEqual(wanted() - set(catalogue), set(), code)
            self.assertEqual(set(catalogue) - wanted(), set(), code)

    def test_the_placeholders_are_kept(self):
        for code, catalogue in CATALOGS.items():
            for english, said in catalogue.items():
                self.assertEqual(fields(said), fields(english), (code, english))

    def test_no_function_hides_the_translator(self):
        # `*_` or `_, x = ...` where _() is called makes _ something else.
        hidden = [(path.name, node.lineno) for path in SOURCES
                  for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                  if binds_it(node) and calls_it(node)]
        self.assertEqual(hidden, [])


class LanguageTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, "en")

    def system(self, **environment):
        with mock.patch.dict(os.environ, environment, clear=True):
            return i18n.resolve(i18n.SYSTEM)

    def test_it_follows_the_system_unless_one_is_chosen(self):
        self.assertEqual(self.system(LANG="bg_BG.UTF-8"), "bg")
        self.assertEqual(self.system(LANG="en_US.UTF-8",
                                     LANGUAGE="pt_BR:de"), "de")
        self.assertEqual(self.system(LANG="de_DE.UTF-8",
                                     LC_MESSAGES="fr_FR.UTF-8"), "fr")
        self.assertEqual(self.system(LANG="C.UTF-8", LANGUAGE="de"), "en")
        self.assertEqual(self.system(LANG="ja_JP.UTF-8"), "en")
        self.assertEqual(self.system(), "en")
        self.assertEqual(i18n.resolve("ru"), "ru")

    def test_what_has_no_translation_stays_english(self):
        i18n.set_language("de")
        self.assertEqual((i18n._("Quit"), i18n._("no such text")),
                         ("Beenden", "no such text"))
        self.assertEqual(i18n.set_language("xx"), "en")

    def test_the_choice_is_saved(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": folder}):
            self.assertEqual(config.language(), "auto")
            config.set_language("fr")
            self.assertEqual(config.language(), "fr")
            Path(folder, "gpyro", "settings.json").write_text("nonsense")
            self.assertEqual(config.language(), "auto")


if __name__ == "__main__":
    unittest.main()
