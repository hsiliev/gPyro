import os
import stat
import subprocess
import tempfile
import unittest

from gi.repository import GLib

from gpyro import pyro
from gpyro.compilation import Compilation


def program(test, body):
    """A stand-in for pyro written in shell."""
    handle, path = tempfile.mkstemp()
    os.write(handle, ("#!/bin/sh\n" + body).encode())
    os.close(handle)
    os.chmod(path, stat.S_IRWXU)
    test.addCleanup(os.remove, path)
    return path


# What `pyro burn` prints on stderr.
BURN = r"""
printf 'Writing 1 MiB to the DVD+RW.\nEverything on the disc will be lost.\n' >&2
printf 'Type yes to continue: ' >&2
read answer
[ "$answer" = yes ] || { printf '\npyro: cancelled.\n' >&2; exit 1; }
printf '\rwriting  40%%  buffer  90%%  sector 40/100\rwriting 100%%  buffer 100%%  sector 100/100\nclosing...\n' >&2
printf 'Verifying...\nVerified: the disc holds what was sent.\n' >&2
"""


def run(path, reply=True, cancel_on=None):
    """Run a job on a main loop, as the UI would, and return what arrived."""
    events, results = [], []
    loop = GLib.MainLoop()

    def event(e):
        events.append(e)
        if e[0] == cancel_on:
            job.cancel()
        elif e[0] == "question":
            job.answer(reply)

    def done(status, error):
        results.append((status, error))
        loop.quit()

    job = pyro.Job(path, ["burn"], event, done)
    timeout = GLib.timeout_add_seconds(20, loop.quit)
    loop.run()
    GLib.source_remove(timeout)
    return events, results


class ParserTest(unittest.TestCase):
    def test_a_line_of_reading_cut_off_before_its_sector_waits(self):
        parser = pyro.Parser()
        self.assertEqual(parser.feed("\rreading  40%"), [])
        self.assertEqual(parser.feed("  sector 800/2000"),
                         [("reading", 40, 800, 2000)])

    def test_output_split_anywhere(self):
        parser = pyro.Parser()
        text = ("Writing.\nType yes to continue: \rwriting  40%  buffer  90%  sector 4/9"
                "\nclosing...\n")
        events = [e for c in text for e in parser.feed(c)]
        self.assertEqual(
            [e for i, e in enumerate(events) if e not in events[:i]],
            [("message", "Writing."), ("question", "Writing."),
             ("progress", 40, 90, 4, 9), ("message", "closing...")])


class SectorTest(unittest.TestCase):
    def test_pyro_says_which_sector_it_has_reached(self):
        parser = pyro.Parser()
        self.assertEqual(
            parser.feed("\rwriting  40%  buffer  90%  sector 1234/3000\n"
                        "\rverifying  41%  sector 1240/3000"),
            [("progress", 40, 90, 1234, 3000), ("verifying", 41, 1240, 3000)])

    def test_bad_sectors_are_told_once_the_line_is_whole(self):
        parser = pyro.Parser()
        self.assertEqual(parser.feed("\nbad sectors 320 1"), [])
        self.assertEqual(parser.feed("6\n"), [("bad", 320, 16)])


class VerifyProgressTest(unittest.TestCase):
    def test_how_far_the_verification_got_is_read(self):
        parser = pyro.Parser()
        events = parser.feed("Verifying...\n\rverifying  40%  sector 40/100")
        events += parser.feed("\rverifying 100%  sector 100/100\nVerified.\n")
        self.assertEqual(
            [e for i, e in enumerate(events) if e not in events[:i]],
            [("message", "Verifying..."), ("verifying", 40, 40, 100),
             ("verifying", 100, 100, 100),
             ("message", "Verified.")])


class JobTest(unittest.TestCase):
    def test_a_burn_after_a_yes(self):
        events, results = run(program(self, BURN))
        question = next(e for e in events if e[0] == "question")
        self.assertIn("will be lost", question[1])
        self.assertIn(("progress", 100, 100, 100, 100), events)
        self.assertEqual(results, [(0, "")])

    def test_no_and_cancel_at_the_question(self):
        for options in ({"reply": False}, {"cancel_on": "question"}):
            _, results = run(program(self, BURN), **options)
            self.assertEqual(results, [(1, "cancelled.")])

    def test_cancel_after_a_yes_interrupts_the_write(self):
        body = ("trap 'printf \"\\npyro: cancelled.\\n\" >&2; exit 1' INT\n"
                "printf 'Type yes to continue: ' >&2\nread answer\n"
                "printf '\\rwriting   1%%  buffer   1%%  sector 1/100' >&2\n"
                "while true; do sleep 0.05; done\n")
        _, results = run(program(self, body), cancel_on="progress")
        self.assertEqual(results, [(1, "cancelled.")])

    def test_cancel_while_writing_interrupts(self):
        body = ("trap 'printf \"\\npyro: cancelled.\\n\" >&2; exit 1' INT\n"
                "printf '\\rwriting   1%%  buffer   1%%  sector 1/100' >&2\n"
                "while true; do sleep 0.05; done\n")
        _, results = run(program(self, body), cancel_on="progress")
        self.assertEqual(results, [(1, "cancelled.")])

    def test_a_crash_is_reported(self):
        _, results = run(program(self, "exit 101\n"))
        self.assertEqual(results, [(101, "pyro stopped unexpectedly")])

    def test_drives(self):
        answers = "[ \"$1\" = --version ] && exec echo 'pyro 0.0.5'\n"
        path = program(self, answers + "echo '/dev/sr9  ACME BURNER   1 X1'\n")
        self.assertEqual(pyro.list_drives(path), [("/dev/sr9", "ACME BURNER 1 X1")])
        with self.assertRaises(pyro.PyroError):
            pyro.list_drives("/nonexistent/pyro")
        failing = program(self, answers + "echo 'pyro: no sysfs' >&2\nexit 1\n")
        with self.assertRaisesRegex(pyro.PyroError, "no sysfs"):
            pyro.list_drives(failing)

    def test_arguments(self):
        # Unless asked: a real write, a closed disc; verification is never left out.
        self.assertEqual(pyro.burn_args("/dev/sr9", image="a.iso"),
                         ["-d", "/dev/sr9", "burn", "--each", "--image", "a.iso"])
        self.assertEqual(
            pyro.burn_args("/dev/sr9", image="a.iso", speed=706),
            ["-d", "/dev/sr9", "burn", "--each", "--speed", "706",
             "--image", "a.iso"])
        self.assertEqual(
            pyro.burn_args("/dev/sr9", files=["a=/a"], append=True),
            ["-d", "/dev/sr9", "burn", "--each", "--append", "a=/a"])
        self.assertEqual(
            pyro.burn_args("/dev/sr9", files=["/a=/a"], volume="V", udf="2.50"),
            ["-d", "/dev/sr9", "burn", "--each", "--volume", "V", "--udf-version", "2.50",
             "/a=/a"])


class VersionTest(unittest.TestCase):
    def test_pyro_must_be_new_enough(self):
        for version in ("0.0.5", "0.1.0", "1.0.0"):
            pyro.require(program(self, f"echo 'pyro {version}'\n"))
        for body, found in (("echo 'pyro 0.0.4'\n", "is 0.0.4"),
                            ("exit 2\n", "does not tell its version")):
            old = program(self, body)
            with self.assertRaisesRegex(pyro.PyroError,
                                        f"0.0.5 or later is needed; {old} {found}"):
                pyro.require(old)
        with self.assertRaises(pyro.PyroError):
            pyro.require("/nonexistent/pyro")


@unittest.skipUnless(os.path.isfile(pyro.find_program()), "pyro is not built")
class RealPyroTest(unittest.TestCase):
    """Builds an image file, so no drive is touched."""

    def test_the_size_pyro_tells_is_that_of_the_image(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(f"{folder}/a", "w") as file:
                file.write("a" * 5000)
            tool, told = pyro.find_program(), []
            pyro.image_size(tool, [f"{folder}/a=/a"], "1.02", told.append)
            context = GLib.MainContext.default()
            while not told:
                context.iteration(True)
            if told == [None]:
                self.skipTest("this pyro cannot say how large an image is")
            subprocess.run([tool, "iso", "-o", f"{folder}/x.iso", "--udf",
                            f"{folder}/a=/a"], check=True)
            self.assertEqual(told, [os.path.getsize(f"{folder}/x.iso")])

    def test_pyro_places_the_files_as_the_compilation_says(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(f"{folder}/a=b")
            for name in ("a=b/inside", "x.iso", "n=1"):
                with open(f"{folder}/{name}", "w") as file:
                    file.write(name)
            compilation = Compilation()
            for name in ("a=b", "x.iso", "n=1"):
                compilation.add(f"{folder}/{name}")
            tool, image = pyro.find_program(), f"{folder}/out.iso"
            subprocess.run([tool, "iso", "-o", image, *compilation.arguments()],
                           check=True)
            listed = subprocess.run([tool, "ls", "--image", image], check=True,
                                    capture_output=True, text=True).stdout
            for path in ("a=b/inside", "x.iso", "n=1"):
                self.assertIn(path, listed)


if __name__ == "__main__":
    unittest.main()
