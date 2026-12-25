"""When a drive's buffer is low enough to point out; no GTK."""

LOW = 10  # percent
FILLED = 80  # until the buffer has been above this, it is only filling
END = 0.99  # of the disc: after this it only empties
HOLD = 3  # seconds a warning stays, so a short dip can be seen


class Watch:
    """Follows the buffer through one writing."""

    def __init__(self):
        self._filled = False
        self._until = 0
        self._lowest = None

    def see(self, percent, share, now):
        """The lowest percentage of the dip to warn of, or None.

        share is how much of the disc is written, now is in seconds.
        """
        self._filled = self._filled or percent > FILLED
        if share >= END:
            return None
        if self._filled and percent < LOW:
            held = now < self._until
            self._lowest = min(percent, self._lowest) if held else percent
            self._until = now + HOLD
        return self._lowest if now < self._until else None
