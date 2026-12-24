"""What goes on a data disc: a name and the files and folders to add."""

import json
import os
from dataclasses import dataclass, field

SUFFIX = ".gpyro"
UDF_VERSIONS = (None, "1.02", "2.50", "2.60")


class CompilationError(Exception):
    pass


@dataclass
class Entry:
    source: str  # an absolute path on this computer
    target: str  # the name in the root folder of the disc


@dataclass
class Compilation:
    volume: str = "DATA"
    udf: str | None = None
    entries: list = field(default_factory=list)

    def add(self, path):
        """Add a file or folder and return its Entry."""
        chosen = os.path.abspath(path)
        # pyro would put a link on the disc, not what it points to.
        source = os.path.realpath(chosen)
        try:
            source.encode()
        except UnicodeEncodeError:
            raise CompilationError(f"{source!r}: the name is not valid UTF-8")
        name = os.path.basename(chosen)
        if not name:
            raise CompilationError("the whole file system cannot be added")
        # pyro reads SOURCE=TARGET, so a target cannot hold "=".
        target = name.replace("=", "_")
        if any(e.target == target for e in self.entries):
            raise CompilationError(f"{target} is already on the disc")
        entry = Entry(source, target)
        self.entries.append(entry)
        return entry

    def arguments(self):
        """The entries as pyro takes them."""
        missing = [e.source for e in self.entries if not os.path.lexists(e.source)]
        if missing:
            raise CompilationError("no longer there: " + ", ".join(missing))
        return [f"{e.source}=/{e.target}" for e in self.entries]

    def save(self, path):
        data = {"version": 1, "volume": self.volume, "udf": self.udf,
                "entries": [vars(e) for e in self.entries]}
        temporary = f"{path}.part"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        os.replace(temporary, path)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
            if data["version"] != 1:
                raise CompilationError(f"{path}: made by a newer gPyro")
            entries = [Entry(e["source"], e["target"]) for e in data["entries"]]
            result = cls(data["volume"], data["udf"], entries)
            if (not isinstance(result.volume, str) or result.udf not in UDF_VERSIONS
                    or not all(_valid(e) for e in entries)
                    or len({e.target for e in entries}) < len(entries)):
                raise ValueError("bad value")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise CompilationError(f"{path}: not a compilation ({error})") from error
        return result


def _valid(entry):
    return (isinstance(entry.source, str) and os.path.isabs(entry.source)
            and isinstance(entry.target, str) and entry.target not in ("", ".", "..")
            and "/" not in entry.target and "=" not in entry.target)


def size_of(path):
    """The bytes of a file or of everything in a folder; links are not followed."""
    if not os.path.isdir(path) or os.path.islink(path):
        try:
            return os.lstat(path).st_size
        except OSError:
            return 0
    total = 0
    for folder, _, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass  # pyro reports unreadable files when it burns.
    return total
