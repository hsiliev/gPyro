"""Import before Gtk: windows then open on a display nobody sees.

A window that pops up takes the keys of whoever is at the machine, who may
close it or press its buttons. Without gtk4-broadwayd the screen is used.
"""
import atexit
import ctypes
import os
import shutil
import signal
import subprocess
import tempfile
import time


def _end_with_parent():
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def _start(program, number):
    """A broadway server on display `number`, or None if it did not come up."""
    folder = tempfile.TemporaryDirectory()
    # A socket of its own for browsers, so that no network port is opened.
    server = subprocess.Popen(
        [program, "-u", os.path.join(folder.name, "web"), f":{number}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        preexec_fn=_end_with_parent)
    ready = os.path.join(os.environ["XDG_RUNTIME_DIR"],
                         f"broadway{number + 1}.socket")
    for _ in range(100):
        time.sleep(0.02)
        if server.poll() is not None:
            break
        if os.path.exists(ready):
            atexit.register(folder.cleanup)
            atexit.register(server.terminate)
            return server
    server.kill()
    folder.cleanup()
    return None


def hide():
    program = shutil.which("gtk4-broadwayd")
    if not program or "XDG_RUNTIME_DIR" not in os.environ:
        return
    first = 100 + os.getpid() % 800
    for number in range(first, first + 5):
        if _start(program, number):
            os.environ.update(GDK_BACKEND="broadway",
                              BROADWAY_DISPLAY=f":{number}")
            return


hide()
