"""How fast a pass over the disc goes, from the sectors pyro says; no GTK."""

SECTOR = 2048
GAP = 0.5  # seconds a reading takes: progress lines arrive in bunches


class Meter:
    """The speed of one writing or reading back, in multiples of 1x."""

    def __init__(self, single=1):
        self.single = single  # 1x in bytes a second
        self.samples = []  # (sector reached, speed since the reading before)
        self._first = self._last = None  # (sector, seconds)

    def see(self, sector, now):
        if self._last is None:
            self._first = self._last = (sector, now)
            return
        before, then = self._last
        # The same line can be read twice: only a sector further on counts.
        if sector > before and now - then >= GAP:
            self.samples.append((sector, self._speed(self._last, sector, now)))
            self._last = (sector, now)

    def _speed(self, since, sector, now):
        return (sector - since[0]) * SECTOR / (now - since[1]) / self.single

    @property
    def latest(self):
        return self.samples[-1][1] if self.samples else None

    @property
    def average(self):
        return self._speed(self._first, *self._last) if self.samples else None
