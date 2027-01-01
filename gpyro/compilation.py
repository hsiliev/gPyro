"""What goes on a data disc: a name and the files and folders to add."""

import json
import os
import tempfile
from dataclasses import dataclass, field

from gpyro.i18n import _

SUFFIX = ".gpyro"
IMAGE_SUFFIXES = (".iso", ".img")


class CompilationError(Exception):
    pass


@dataclass
class Entry:
    """A part of an entry is "" for itself, else "folder/name" in the folder."""

    source: str  # an absolute path on this computer
    target: str  # the name in the root folder of the disc
    left_out: list = field(default_factory=list)  # unticked parts
    off: bool = False  # unticked itself
    removed: list = field(default_factory=list)  # parts deleted from the list

    def leave_out(self, part):
        if part not in self.left_out:
            self.left_out.append(part)

    def untick(self, part=""):
        if part:
            self.leave_out(part)
        else:
            self.off = True

    def tick(self, part=""):
        """Put `part` on the disc with all that is in it, and the folders
        above it; what else is in those stays as it was, off."""
        chain = _chain(part)
        marked = [i for i, each in enumerate(chain) if self._unticked(each)]
        if marked:
            self._open_way(chain[marked[0]:])
        self.left_out = [out for out in self.left_out if not below(out, part)]

    def _open_way(self, chain):
        """Tick the folders of the chain alone: the rest in them is left out."""
        self._clear(chain[0])
        for folder, onward in zip(chain, chain[1:]):
            self._clear(onward)
            for name, _, _ in list_folder(self.path(folder)):
                child = f"{folder}/{name}" if folder else name
                if child != onward and child not in self.removed:
                    self.leave_out(child)

    def _clear(self, part):
        if not part:
            self.off = False
        elif part in self.left_out:
            self.left_out.remove(part)

    def _unticked(self, part):
        return part in self.left_out if part else self.off

    def remove(self, part):
        """Take `part` off the list, and so off the disc."""
        self.left_out = [o for o in self.left_out
                         if o != part and not below(o, part)]
        self.removed = [o for o in self.removed if not below(o, part)] + [part]

    def path(self, part):
        return os.path.join(self.source, part) if part else self.source

    def is_off(self, part):
        """Whether it, or a folder above it, is unticked."""
        return any(map(self._unticked, _chain(part)))

    def is_mixed(self, part):
        """Whether it is ticked, with something in it that is not."""
        return (not self.is_off(part)
                and any(below(out, part) for out in self.left_out))

    def has_choices(self, part):
        """Whether something in it was unticked or deleted."""
        return any(below(each, part) for each in self.left_out + self.removed)

    def excluded(self):
        """The parts that stay off the disc, without those in another."""
        return outermost(self.left_out + self.removed)


def outermost(parts):
    return [part for part in parts
            if not any(below(part, other) for other in parts)]


def below(part, folder):
    """Whether `part` is inside `folder`."""
    return part != folder and (not folder or part.startswith(f"{folder}/"))


def _chain(part):
    """The part and the folders above it, the entry itself first."""
    names = part.split("/") if part else []
    return ["/".join(names[:i]) for i in range(len(names) + 1)]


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
            raise CompilationError(
                _("{name}: the name is not valid UTF-8").format(name=repr(source)))
        name = os.path.basename(chosen)
        if not name:
            raise CompilationError(_("the whole file system cannot be added"))
        same = [e for e in self.entries if e.target == name]
        if same and not same[0].off:
            raise CompilationError(
                _("{name} is already on the disc").format(name=name))
        for old in same:
            self.entries.remove(old)
        entry = Entry(source, name)
        self.entries.append(entry)
        return entry

    def arguments(self):
        """The entries as pyro takes them."""
        wanted = self.on_disc()
        missing = [e.source for e in wanted if not os.path.lexists(e.source)]
        if missing:
            raise CompilationError(_("no longer there: {names}").format(
                names=", ".join(missing)))
        return [argument for entry in wanted
                for source, target in self._pieces(
                    entry, entry.source, entry.target, "")
                # Two arguments of its own: nothing in a name is read.
                for argument in ("--map", source, f"/{target}")]

    def _pieces(self, entry, source, target, part):
        """[(source, target)] that put `part` of the entry on the disc."""
        out = entry.excluded()
        if not any(below(each, part) for each in out):
            return [(source, target)]
        pieces = []
        for name, path, _ in _inside(source):
            inner = f"{part}/{name}" if part else name
            if inner not in out:
                pieces += self._pieces(entry, path, f"{target}/{name}", inner)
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
                raise CompilationError(
                    _("{path}: made by a newer gPyro").format(path=path))
            entries = [Entry(e["source"], e["target"], e.get("left_out", []),
                             e.get("off", False), e.get("removed", []))
                       for e in data["entries"]]
            result = cls(data["volume"], entries)
            if (not isinstance(result.volume, str)
                    or not all(_valid(e) for e in entries)
                    or len({e.target for e in entries}) < len(entries)):
                raise ValueError("bad value")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise CompilationError(_("{path}: not a compilation ({error})").format(
                path=path, error=error)) from error
        return result


def _saved(entry):
    """An entry as the file has it, with only what is not the usual."""
    saved = {"source": entry.source, "target": entry.target}
    if entry.left_out:
        saved["left_out"] = entry.left_out
    if entry.off:
        saved["off"] = True
    if entry.removed:
        saved["removed"] = entry.removed
    return saved


def _version(entries):
    """The lowest version that says it all, so that an older gPyro opens what
    it can and no more."""
    if any(entry.off or entry.removed for entry in entries):
        return 4
    return 3 if any(entry.left_out for entry in entries) else 2


def _valid(entry):
    return (isinstance(entry.source, str) and os.path.isabs(entry.source)
            and isinstance(entry.target, str) and entry.target not in ("", ".", "..")
            and "/" not in entry.target
            and isinstance(entry.off, bool)
            and _are_parts(entry.left_out) and _are_parts(entry.removed))


def _are_parts(parts):
    return isinstance(parts, list) and all(map(_is_part, parts))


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
        raise CompilationError(_("cannot read {folder}: {error}").format(
            folder=folder, error=error)) from error
    found = list_folder(folder)
    for _name, path, _kind_of in found:
        try:
            path.encode()
        except UnicodeEncodeError:
            raise CompilationError(
                _("{name}: the name is not valid UTF-8").format(name=repr(path)))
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


def _reraise(error):
    raise error


def size_of(path):
    """The bytes of a file or of everything in a folder; links are not
    followed. Raises OSError if a folder cannot be read through, so that a
    partial walk (a drive that went busy, say) is not taken for the real
    size and cached as too small."""
    if not os.path.isdir(path) or os.path.islink(path):
        try:
            return os.lstat(path).st_size
        except OSError:
            return 0  # a file that is gone: pyro says so at the burn.
    total = 0
    for folder, _, files in os.walk(path, onerror=_reraise):
        for name in files:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass  # pyro reports unreadable files when it burns.
    return total
