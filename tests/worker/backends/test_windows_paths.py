"""Tests for Windows non-ASCII path conversion helpers.

These helpers ensure Docker bind mounts work when the Windows user profile
path contains non-ASCII characters (e.g. Cyrillic).
"""

import sys
import unittest
from unittest.mock import patch, MagicMock


class TestToWinShortPath(unittest.TestCase):
    """Tests for _to_win_short_path() in base.py."""

    def _get_fn(self):
        from gpustack.worker.backends.base import _to_win_short_path

        return _to_win_short_path

    def test_noop_on_non_windows(self):
        fn = self._get_fn()
        with patch.object(sys, "platform", "linux"):
            self.assertEqual(fn("/home/user/models"), "/home/user/models")

    def test_noop_for_empty_string(self):
        fn = self._get_fn()
        self.assertEqual(fn(""), "")

    def test_ascii_path_unchanged(self):
        fn = self._get_fn()
        with patch.object(sys, "platform", "win32"):
            path = "C:\\Users\\admin\\models"
            self.assertEqual(fn(path), path)

    @patch.object(sys, "platform", "win32")
    def test_non_ascii_calls_win32_api(self):
        fn = self._get_fn()
        cyrillic_path = "C:\\Users\\\u043f\u043a\\models"
        short_path = "C:\\Users\\SHORT~1\\models"

        mock_kernel32 = MagicMock()
        mock_fn = MagicMock()
        mock_fn.return_value = len(short_path)

        import ctypes

        with patch.object(ctypes, "windll", create=True) as mock_windll, \
             patch.object(ctypes, "create_unicode_buffer") as mock_buf:
            mock_windll.kernel32.GetShortPathNameW = mock_fn
            mock_buf.return_value = MagicMock(value=short_path)
            result = fn(cyrillic_path)
            self.assertEqual(result, short_path)

    @patch.object(sys, "platform", "win32")
    def test_non_ascii_fallback_on_error(self):
        fn = self._get_fn()
        cyrillic_path = "C:\\Users\\\u043f\u043a\\models"

        import ctypes

        with patch.object(ctypes, "windll", create=True) as mock_windll:
            mock_windll.kernel32.GetShortPathNameW.side_effect = OSError("fail")
            result = fn(cyrillic_path)
            self.assertEqual(result, cyrillic_path)


class TestWinToContainerPath(unittest.TestCase):
    """Tests for _win_to_container_path() in custom.py."""

    def _get_fn(self):
        from gpustack.worker.backends.custom import _win_to_container_path

        return _win_to_container_path

    def test_noop_on_non_windows(self):
        fn = self._get_fn()
        with patch.object(sys, "platform", "linux"):
            self.assertEqual(fn("/home/user/models"), "/home/user/models")

    def test_noop_for_empty_string(self):
        fn = self._get_fn()
        self.assertEqual(fn(""), "")

    @patch.object(sys, "platform", "win32")
    def test_drive_letter_conversion(self):
        fn = self._get_fn()
        # Mock _to_win_short_path to be a no-op (ASCII path)
        with patch(
            "gpustack.worker.backends.custom._to_win_short_path",
            side_effect=lambda p: p,
        ):
            result = fn("C:\\Users\\admin\\models\\llama")
            self.assertEqual(result, "/c/Users/admin/models/llama")

    @patch.object(sys, "platform", "win32")
    def test_drive_letter_d(self):
        fn = self._get_fn()
        with patch(
            "gpustack.worker.backends.custom._to_win_short_path",
            side_effect=lambda p: p,
        ):
            result = fn("D:\\data\\models")
            self.assertEqual(result, "/d/data/models")

    @patch.object(sys, "platform", "win32")
    def test_cyrillic_path_converted(self):
        fn = self._get_fn()
        with patch(
            "gpustack.worker.backends.custom._to_win_short_path",
            return_value="C:\\Users\\SHORT~1\\models",
        ):
            result = fn("C:\\Users\\\u043f\u043a\\models")
            self.assertEqual(result, "/c/Users/SHORT~1/models")


if __name__ == "__main__":
    unittest.main()
