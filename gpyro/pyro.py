"""Run the `pyro` command of libpyro from the GTK application.

pyro is a separate process, so a crash of the window does not stop a burn
halfway. It has no machine readable output: this module reads the text it
prints. Its question "Type yes to continue:" is passed on to the user, so
the warning shown is pyro's own.
"""

import codecs
import os
import re
import shutil
import signal
from pathlib import Path

from gi.repository import Gio, GLib

from gpyro.i18n import _

NEEDED = (0, 0, 3)  # the first pyro that says how far verification has got
QUESTION = "Type yes to continue:"
# How far a burn has got, by the event it gives. An older pyro of the same
# version does not say the sector: done and total are then None.
SECTOR = r"(?:\s+sector (\d+)/(\d+))?"
PROGRESS = {
    "progress": re.compile(r"writing\s+(\d+)%\s+buffer\s+(\d+)%" + SECTOR),
    "verifying": re.compile(r"verifying\s+(\d+)%" + SECTOR),
    "reading": re.compile(r"reading\s+(\d+)%\s+sector (\d+)/(\d+)")}
BAD = re.compile(r"bad sectors (\d+) (\d+)")
# `target/release/pyro` of a libpyro checkout next to this one.
CHECKOUT = Path(__file__).resolve().parents[2] / "libpyro/target/release/pyro"


class PyroError(Exception):
    pass


def find_program():
    found = os.environ.get("PYRO") or shutil.which("pyro")
    if found:
        return found
    return str(CHECKOUT) if CHECKOUT.is_file() else "pyro"


class Parser:
    """Turns what pyro prints during a job into events.

    ("message", text), ("progress", percent, buffer, done, total),
    ("verifying", percent, done, total), ("reading", percent, done, total),
    where done and total count sectors,
    ("bad", first sector, count) and ("question", text), where text holds the
    lines that lead up to the question.
    """

    def __init__(self):
        self._pending = ""
        self._context = []

    def feed(self, text):
        *lines, self._pending = re.split(r"[\r\n]", self._pending + text)
        events = [e for e in map(self._line, lines) if e]
        # Neither a question nor the progress ends its line.
        tail = self._pending.strip()
        if tail.startswith(QUESTION):
            events.append(("question", "\n".join(self._context)))
            self._context, self._pending = [], ""
        elif event := _progress(tail):
            events.append(event)
        return events

    def close(self):
        line, self._pending = self._pending, ""
        event = self._line(line)
        return [event] if event else []

    def _line(self, line):
        line = line.strip()
        if not line:
            return None
        if event := _progress(line):
            return event
        # Only a whole line: half of one would name the wrong sectors.
        if match := BAD.fullmatch(line):
            return ("bad", *map(int, match.groups()))
        self._context.append(line)
        return ("message", line)


def _progress(text):
    """The event of a progress line, or None."""
    for kind, pattern in PROGRESS.items():
        if match := pattern.fullmatch(text):
            return (kind, *(None if figure is None else int(figure)
                            for figure in match.groups()))
    return None


def require(program, least=NEEDED):
    """Raise PyroError unless `program` is a pyro new enough to use."""
    try:
        process = Gio.Subprocess.new(
            [program, "--version"],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        out = process.communicate_utf8(None, None)[1]
    except GLib.Error as error:
        raise PyroError(error.message) from error
    match = re.fullmatch(r"pyro (\d+)\.(\d+)\.(\d+)", out.strip())
    if match and tuple(map(int, match.groups())) >= least:
        return
    found = (_("is {version}").format(version=".".join(match.groups()))
             if match else _("does not tell its version"))
    needed = ".".join(map(str, least))
    raise PyroError(_("pyro {needed} or later is needed; {program} {found}")
                    .format(needed=needed, program=program, found=found))


def list_drives(program):
    """[(device, name)]. Blocks, but pyro only reads sysfs for this.

    Every use of pyro starts here, so an old one is refused here.
    """
    require(program)
    try:
        process = Gio.Subprocess.new(
            [program, "drives"],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
        _ok, out, err = process.communicate_utf8(None, None)
    except GLib.Error as error:
        raise PyroError(error.message) from error
    if not process.get_successful():
        raise PyroError(err.strip() or _("cannot list the drives"))
    drives = []
    for line in out.splitlines():
        device, _gap, name = line.partition("  ")
        drives.append((device, " ".join(name.split())))
    return drives


def _ask(program, args, on_done):
    """Run pyro; calls on_done(succeeded, output, errors) from the main loop,
    or at once if it cannot be run."""
    def finished(process, result):
        _, out, err = process.communicate_utf8_finish(result)
        on_done(process.get_successful(), out, err)

    try:
        process = Gio.Subprocess.new(
            [program, *args],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
    except GLib.Error as error:
        on_done(False, "", error.message)
        return
    process.communicate_utf8_async(None, None, finished)


def disc_info(program, device, on_done):
    """Ask what is in the drive; calls on_done(text) from the main loop."""
    def answered(succeeded, out, err):
        # The first line names the drive, which the user has chosen.
        on_done("\n".join(out.strip().splitlines()[1:]) if succeeded
                else err.strip().removeprefix("pyro: "))

    _ask(program, ["-d", device, "info"], answered)


def image_size(program, files, udf, on_done):
    """Ask how large an image of the files would be, file system and all;
    calls on_done(bytes), or on_done(None) if pyro cannot say."""
    def answered(succeeded, out, _err):
        match = re.fullmatch(r"(\d+) sectors", out.strip())
        on_done(int(match[1]) * 2048 if succeeded and match else None)

    udf = ["--udf-version", udf] if udf else []
    _ask(program, ["iso", "--size", *udf, *files], answered)


def check_args(device, files):
    """The arguments of `pyro check` against the files of a compilation."""
    return ["-d", device, "check", "--each", *files]


def blank_args(device, full=False):
    """The arguments of `pyro blank`."""
    return ["-d", device, "blank", *(["--full"] if full else [])]


def burn_args(device, *, image=None, files=(), volume=None, udf=None,
              simulate=False, keep_open=False, append=False, speed=0):
    """The arguments of `pyro burn`, for an image file or else for files."""
    args = ["-d", device, "burn"]
    if simulate:
        args.append("--simulate")
    if keep_open:
        args.append("--keep-open")
    if append:
        args.append("--append")
    if speed:
        args += ["--speed", str(speed)]
    if image:
        return args + ["--image", str(image)]
    if volume:
        args += ["--volume", volume]
    if udf:
        args += ["--udf-version", udf]
    return args + list(files)


class Job:
    """A running pyro command.

    on_event(event) gets the events of Parser; on_done(status, error) gets
    the exit status (0 done) and pyro's message.
    """

    def __init__(self, program, args, on_event, on_done, merged=False):
        """`merged` reads what pyro prints as results along with the rest."""
        self._on_event, self._on_done = on_event, on_done
        self._parser = Parser()
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self._error = ""
        self.asking = False
        flags = Gio.SubprocessFlags.STDIN_PIPE | (
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE
            if merged else
            Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_PIPE)
        try:
            self._process = Gio.Subprocess.new([program, *args], flags)
        except GLib.Error as error:
            raise PyroError(error.message) from error
        self._read(self._process.get_stdout_pipe() if merged
                   else self._process.get_stderr_pipe())

    def answer(self, yes):
        self.asking = False
        stdin = self._process.get_stdin_pipe()
        try:
            stdin.write_all(b"yes\n" if yes else b"no\n", None)
            stdin.flush(None)
        except GLib.Error:
            pass  # pyro has gone; on_done reports why.

    def cancel(self):
        """Ask pyro to stop; it ends the burn and unlocks the drive first."""
        if self.asking:
            self.answer(False)  # Nothing has been written yet.
        else:
            self._process.send_signal(signal.SIGINT)

    def _read(self, pipe):
        pipe.read_bytes_async(4096, GLib.PRIORITY_DEFAULT, None, self._received)

    def _received(self, pipe, result):
        data = pipe.read_bytes_finish(result).get_data()
        if not data:
            self._dispatch(self._parser.close())
            self._process.wait_async(None, self._finished)
            return
        self._dispatch(self._parser.feed(self._decoder.decode(data)))
        self._read(pipe)

    def _dispatch(self, events):
        for event in events:
            if event[0] == "question":
                self.asking = True
            elif event[0] == "message" and event[1].startswith("pyro: "):
                self._error = event[1].removeprefix("pyro: ")
                continue
            elif event[0] == "message" and event[1].startswith("VERIFY FAILED"):
                self._error = event[1]  # pyro says this without "pyro: ".
            self._on_event(event)

    def _finished(self, process, result):
        process.wait_finish(result)
        status = process.get_exit_status() if process.get_if_exited() else -1
        error = self._error
        if status != 0 and not error:
            error = _("pyro stopped unexpectedly")
        self._on_done(status, error)
