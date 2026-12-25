"""What is ticked goes on the disc and nothing else: real images, built by pyro
and read back by isoinfo. Skipped without the two."""

import os
import random
import shutil
import subprocess
import tempfile
import unittest

from gpyro import pyro
from gpyro.compilation import Compilation

PROGRAM = str(pyro.CHECKOUT) if pyro.CHECKOUT.is_file() else shutil.which("pyro")
FILES = ["top/a", "top/a b", "top/.hidden", "top/ü", "top/d/e", "top/d/f/g",
         "top/d/f/h", "top/da/k", "top/x=y/m", "top/x=y/n", "top/x_y/o",
         "top/v=/w=1", "single"]


@unittest.skipUnless(PROGRAM and shutil.which("isoinfo"), "needs pyro and isoinfo")
class ImageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = os.path.realpath(folder.name)
        self.source = f"{self.root}/source"
        for name in FILES:
            os.makedirs(os.path.dirname(f"{self.source}/{name}"), exist_ok=True)
            with open(f"{self.source}/{name}", "w") as file:
                file.write(name)
        os.makedirs(f"{self.source}/top/hollow/deeper")
        os.symlink("a", f"{self.source}/top/link")
        self.every = {os.path.relpath(os.path.join(folder, name), self.source)
                      for folder, folders, files in os.walk(self.source)
                      for name in folders + files}
        self.keeps_equals = pyro.keeps_equals(PROGRAM)

    def read(self, *arguments):
        return subprocess.run(["isoinfo", "-R", *arguments], check=True,
                              capture_output=True,
                              env={**os.environ, "LC_ALL": "C.UTF-8"}).stdout

    def check(self, compilation, expected, told):
        """The image holds `expected`, paths in the source, with their bytes."""
        image = f"{self.root}/image.iso"
        subprocess.run([PROGRAM, "iso", "-o", image, *compilation.arguments(
            self.keeps_equals)], check=True, capture_output=True)
        found = self.read("-f", "-i", image).decode().splitlines()
        self.assertEqual(sorted(found), sorted(f"/{p}" for p in expected), told)
        for path in expected:
            source = f"{self.source}/{path}"
            if os.path.isfile(source) and not os.path.islink(source):
                with open(source, "rb") as file:
                    self.assertEqual(self.read("-i", image, "-x", f"/{path}"),
                                     file.read(), told)

    def test_random_ticks_and_deletes(self):
        if not self.keeps_equals:
            self.skipTest("this pyro cannot keep a name with =")
        for seed in range(60):
            self.run_sequence(random.Random(seed), seed)

    def run_sequence(self, rng, seed):
        compilation = Compilation()
        entries = {name: compilation.add(f"{self.source}/{name}")
                   for name in ("top", "single")}
        there, ticked, done = set(self.every), set(self.every), []
        for _ in range(rng.randint(1, 12)):
            if not there:
                break
            path = rng.choice(sorted(there))
            name, _, part = path.partition("/")
            inside = {p for p in there if p.startswith(f"{path}/")}
            above = {path.rsplit("/", up)[0] for up in range(path.count("/") + 1)}
            if part and rng.random() < 0.15:
                done.append(("delete", path))
                entries[name].remove(part)
                there -= {path} | inside
            elif path in ticked and not inside - ticked:
                done.append(("untick", path))
                entries[name].untick(part)
                ticked -= {path} | inside
            else:
                done.append(("tick", path))
                entries[name].tick(part)
                ticked |= above | inside
        if there & ticked:
            self.check(compilation, there & ticked, (seed, done))
        else:
            self.assertEqual(compilation.arguments(self.keeps_equals), [],
                             (seed, done))


if __name__ == "__main__":
    unittest.main()
