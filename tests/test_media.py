"""The cheap kernel drive status, where it can be asked without a real drive."""

import os
import tempfile
import unittest

from gpyro import media


class MediaTest(unittest.TestCase):
    def test_a_device_that_is_not_there_is_not_asked(self):
        self.assertIsNone(media.status("/dev/does-not-exist"))

    def test_something_that_is_not_an_optical_drive_says_nothing(self):
        # A plain file opens but has no drive status: None, not a crash.
        with tempfile.NamedTemporaryFile() as file:
            self.assertIsNone(media.status(file.name))


if __name__ == "__main__":
    unittest.main()
