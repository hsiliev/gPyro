import os
import stat
import tempfile
import unittest
from unittest import mock

from gi.repository import GLib

from gpyro.engine import Engine, EngineError


def program(body):
    """A stand-in for pyro written in shell."""
    handle, path = tempfile.mkstemp()
    os.write(handle, ("#!/bin/sh\n" + body).encode())
    os.close(handle)
    os.chmod(path, stat.S_IRWXU)
    return path


def run(engine, args, on_event=None):
    """Run a job on a main loop, as the UI would, and return what arrived."""
    events, results = [], []
    loop = GLib.MainLoop()

    def event(e):
        events.append(e)
        if on_event:
            on_event(job, e)

    def done(ok):
        results.append(ok)
        loop.quit()

    job = engine.start(args, event, done)
    GLib.timeout_add_seconds(20, loop.quit)
    loop.run()
    return events, results


class EngineTest(unittest.TestCase):
    def engine(self, body):
        path = program(body)
        self.addCleanup(os.remove, path)
        return Engine(path)

    def test_events_arrive_in_order_with_the_arguments_passed(self):
        engine = self.engine(
            'printf \'{"type":"log","message":"%s"}\\n\' "$*"\n'
            "echo '{\"type\":\"done\"}'\n")
        events, results = run(engine, ["burn", "-d", "/dev/sr9", "a b.iso"])
        self.assertEqual([e["type"] for e in events], ["log", "done"])
        self.assertEqual(events[0]["message"], "burn -json -d /dev/sr9 a b.iso")
        self.assertEqual(results, [True])

    def test_failure_is_reported(self):
        engine = self.engine("echo '{\"type\":\"error\",\"message\":\"no\"}'\nexit 1\n")
        events, results = run(engine, ["erase"])
        self.assertEqual(events[-1]["message"], "no")
        self.assertEqual(results, [False])

    def test_a_crash_becomes_an_error_event(self):
        events, results = run(self.engine("echo 'panic: boom' >&2\nexit 2\n"), ["erase"])
        self.assertEqual(events[-1]["type"], "error")
        self.assertIn("boom", events[-1]["message"])
        self.assertEqual(results, [False])

    def test_cancel_interrupts_the_job(self):
        engine = self.engine(
            "trap 'echo \"{\\\"type\\\":\\\"error\\\",\\\"message\\\":\\\"cancelled\\\"}\"; exit 1' INT\n"
            "echo '{\"type\":\"step\"}'\n"
            "while true; do sleep 0.05; done\n")
        events, results = run(engine, ["burn"], lambda job, e: e["type"] == "step" and job.cancel())
        self.assertEqual(events[-1]["message"], "cancelled")
        self.assertEqual(results, [False])

    def test_drives(self):
        engine = self.engine('echo \'[{"drive":{"device":"/dev/sr9"},"disc":{"media":"CD-R"}}]\'\n')
        self.assertEqual(engine.drives()[0]["disc"]["media"], "CD-R")

    def test_program_is_pyro_unless_PYRO_says_otherwise(self):
        with mock.patch.dict(os.environ, {"PYRO": "/opt/pyro"}):
            self.assertEqual(Engine().program, "/opt/pyro")
        with mock.patch.dict(os.environ, {"PATH": "/nonexistent"}, clear=True):
            self.assertEqual(Engine().program, "pyro")

    def test_missing_program(self):
        with self.assertRaises(EngineError):
            Engine("/nonexistent/pyro").drives()


if __name__ == "__main__":
    unittest.main()
