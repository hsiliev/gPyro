"""Run the Go burning engine (cmd/pyro, on libpyro) from the GTK application.

The engine is a separate process, so a crash of the window does not stop a
burn halfway. It reports with one JSON object per line.
"""

import json
import os
import shutil
import signal
import subprocess

from gi.repository import Gio, GLib


class EngineError(Exception):
    pass


class Engine:
    def __init__(self, program=None):
        self.program = (program or os.environ.get("PYRO")
                        or shutil.which("pyro") or "pyro")

    def drives(self):
        """List drives and discs. Blocks: it only asks the drives."""
        try:
            done = subprocess.run([self.program, "drives", "-json"],
                                  capture_output=True, check=True, timeout=60)
            return json.loads(done.stdout)
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            raise EngineError(f"cannot list drives: {error}") from error

    def start(self, args, on_event, on_done):
        """Start a command, such as ["burn", "-d", "/dev/sr0", "a.iso"].

        on_event(dict) and, at the end, on_done(success) are called from the
        GLib main loop.
        """
        command = [self.program, args[0], "-json", *args[1:]]
        try:
            return Job(command, on_event, on_done)
        except GLib.Error as error:
            raise EngineError(error.message) from error


class Job:
    def __init__(self, command, on_event, on_done):
        self._on_event, self._on_done = on_event, on_done
        self._reported_error = False
        self._errors = []
        flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
        self._process = Gio.Subprocess.new(command, flags)
        self._open_pipes = 2
        self._read(self._process.get_stdout_pipe(), self._event)
        self._read(self._process.get_stderr_pipe(), self._errors.append)

    def cancel(self):
        """Ask the engine to stop; it recovers the drive before it exits."""
        self._process.send_signal(signal.SIGINT)

    def _read(self, pipe, handle):
        lines = Gio.DataInputStream.new(pipe)

        def next_line(stream, result):
            line, _ = stream.read_line_finish_utf8(result)
            if line is None:
                self._pipe_closed()
                return
            handle(line)
            stream.read_line_async(GLib.PRIORITY_DEFAULT, None, next_line)

        lines.read_line_async(GLib.PRIORITY_DEFAULT, None, next_line)

    def _event(self, line):
        try:
            event = json.loads(line)
        except ValueError:
            self._errors.append(line)
            return
        self._reported_error = self._reported_error or event.get("type") == "error"
        self._on_event(event)

    def _pipe_closed(self):
        self._open_pipes -= 1
        if self._open_pipes == 0:
            self._process.wait_async(None, self._finished)

    def _finished(self, process, result):
        process.wait_finish(result)
        ok = process.get_successful()
        if not ok and not self._reported_error:
            message = "\n".join(self._errors[-5:]) or "the burning engine stopped"
            self._on_event({"type": "error", "message": message})
        self._on_done(ok)
