"""What goes on a data disc: a name and the files and folders to add."""

import json
import os
import tempfile
from dataclasses import dataclass, field

SUFFIX = ".gpyro"
IMAGE_SUFFIXES = (".iso", ".img")


class CompilationError(Exception):
    pass


@dataclass
class Entry:
    source: str  # an absolute path on this computer
    target: str  # the name in the root folder of the disc
    # Parts of the folder that stay off the disc, as "folder/name" in it.
    left_out: list = field(default_factory=list)
    off: bool = False  # crossed out: listed, and not on the disc

    def leave_out(self, part):
        if part not in self.left_out:
            self.left_out.append(part)

    def put_back(self, part):
        self.left_out.remove(part)

    def is_inside_left_out(self, part):
        """Whether a folder above `part` is left out."""
        return any(part.startswith(f"{other}/") for other in self.left_out)

    def outermost(self):
        """What is left out, without what goes with a folder above it."""
        return [part for part in self.left_out
                if not self.is_inside_left_out(part)]


@dataclass
class Compilation:
    volume: str = "DATA"
    entries: list = field(default_factory=list)
    # An empty folder, for pyro to make one of: made when first needed.
    _empty: object = field(default=None, repr=False, compare=False)

    def on_disc(self):
        return [entry for entry in self.entries if not entry.off]

    def add(self, path):
        """Add a file or folder and return its Entry. It takes the place of
        a crossed out one of the same name."""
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
        same = [e for e in self.entries if e.target == target]
        if same and not same[0].off:
            raise CompilationError(f"{target} is already on the disc")
        for old in same:
            self.entries.remove(old)
        entry = Entry(source, target)
        self.entries.append(entry)
        return entry

    def arguments(self):
        """The entries as pyro takes them."""
        wanted = self.on_disc()
        missing = [e.source for e in wanted if not os.path.lexists(e.source)]
        if missing:
            raise CompilationError("no longer there: " + ", ".join(missing))
        return [f"{source}=/{target}" for entry in wanted
                for source, target in self._pieces(
                    entry, entry.source, entry.target, "")]

    def _pieces(self, entry, source, target, part):
        """[(source, target)] that put `part` of the entry on the disc."""
        if not any(out == part or out.startswith(f"{part}/") or not part
                   for out in entry.left_out):
            return [(source, target)]
        pieces = []
        for name, path, kind in _inside(source):
            below = f"{part}/{name}" if part else name
            if below in entry.left_out:
                continue
            pieces += self._pieces(entry, path,
                                   f"{target}/{name.replace('=', '_')}", below)
        # Nothing of it is wanted, but the folder itself is.
        return pieces or [(self._an_empty_folder(), target)]

    def _an_empty_folder(self):
        self._empty = self._empty or tempfile.TemporaryDirectory(prefix="gpyro-")
        return self._empty.name

    def save(self, path):
        entries = [_saved(entry) for entry in self.entries]
        data = {"version": _version(self.entries), "volume": self.volume,
                "entries": entries}
        temporary = f"{path}.part"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        os.replace(temporary, path)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
            # Version 1 also stored a file system; the disc decides that now.
            if data["version"] not in (1, 2, 3, 4):
                raise CompilationError(f"{path}: made by a newer gPyro")
            entries = [Entry(e["source"], e["target"], e.get("left_out", []),
                             e.get("off", False))
                       for e in data["entries"]]
            result = cls(data["volume"], entries)
            if (not isinstance(result.volume, str)
                    or not all(_valid(e) for e in entries)
                    or len({e.target for e in entries}) < len(entries)):
                raise ValueError("bad value")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise CompilationError(f"{path}: not a compilation ({error})") from error
        return result


def _saved(entry):
    """An entry as the file has it, with only what is not the usual."""
    saved = {"source": entry.source, "target": entry.target}
    if entry.left_out:
        saved["left_out"] = entry.left_out
    if entry.off:
        saved["off"] = True
    return saved


def _version(entries):
    """The lowest version that says it all, so that an older gPyro opens what
    it can and no more."""
    if any(entry.off for entry in entries):
        return 4
    return 3 if any(entry.left_out for entry in entries) else 2


def _valid(entry):
    return (isinstance(entry.source, str) and os.path.isabs(entry.source)
            and isinstance(entry.target, str) and entry.target not in ("", ".", "..")
            and "/" not in entry.target and "=" not in entry.target
            and isinstance(entry.off, bool)
            and isinstance(entry.left_out, list)
            and all(map(_is_part, entry.left_out)))


def _is_part(part):
    """Whether it names something inside a folder, and nothing outside."""
    return (isinstance(part, str)
            and not {"", ".", ".."}.intersection(part.split("/")))


def _inside(folder):
    """What a folder holds, to give to pyro; unlike for showing it, nothing
    may be lost without a word."""
    try:
        os.listdir(folder)
    except OSError as error:
        raise CompilationError(f"cannot read {folder}: {error}") from error
    found = list_folder(folder)
    for _, path, _ in found:
        try:
            path.encode()
        except UnicodeEncodeError:
            raise CompilationError(f"{path!r}: the name is not valid UTF-8")
    return found


def is_image(path):
    return path.lower().endswith(IMAGE_SUFFIXES) and os.path.isfile(path)


def list_folder(path):
    """[(name, path, "folder", "file" or "link")] as the disc will have them."""
    try:
        with os.scandir(path) as found:
            listed = [(e.name, e.path, _kind(e)) for e in found]
    except OSError:
        return []  # pyro says what it cannot read, when it burns.
    return sorted(listed, key=lambda item: (item[2] != "folder", item[0].lower()))


def _kind(found):
    if found.is_symlink():
        return "link"
    return "folder" if found.is_dir() else "file"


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
