import unittest
from unittest.mock import patch

from bitcraft_preview.win32 import activation


class _FakeUser32:
    def __init__(self, foreground, threads):
        self.foreground = foreground
        self.threads = threads
        self.attach_calls = []
        self.bring_calls = []
        self.set_foreground_calls = []
        self.set_focus_calls = []

    def GetForegroundWindow(self):
        return self.foreground

    def GetWindowThreadProcessId(self, hwnd, out):
        return self.threads.get(hwnd, 0)

    def AttachThreadInput(self, attach, attach_to, enabled):
        self.attach_calls.append((attach, attach_to, enabled))
        return True

    def BringWindowToTop(self, hwnd):
        self.bring_calls.append(hwnd)

    def SetForegroundWindow(self, hwnd):
        self.set_foreground_calls.append(hwnd)
        self.foreground = hwnd
        return True

    def SetFocus(self, hwnd):
        self.set_focus_calls.append(hwnd)


class _FakeKernel32:
    def GetCurrentThreadId(self):
        return 100


class AttachAndFocusTests(unittest.TestCase):
    def _focus(self, fake_user32):
        with (
            patch.object(activation, "user32", fake_user32),
            patch.object(activation, "kernel32", _FakeKernel32()),
        ):
            return activation._attach_and_focus(222)

    def test_attaches_only_to_foreground_thread_and_never_calls_set_focus(self):
        fake_user32 = _FakeUser32(
            foreground=111,
            threads={111: 200, 222: 300},
        )

        self.assertTrue(self._focus(fake_user32))

        self.assertEqual(fake_user32.attach_calls, [(100, 200, True), (100, 200, False)])
        self.assertEqual(fake_user32.bring_calls, [222])
        self.assertEqual(fake_user32.set_foreground_calls, [222])
        self.assertEqual(fake_user32.set_focus_calls, [])

    def test_skips_attach_when_foreground_is_owned_by_current_thread(self):
        fake_user32 = _FakeUser32(
            foreground=111,
            threads={111: 100, 222: 300},
        )

        self.assertTrue(self._focus(fake_user32))

        self.assertEqual(fake_user32.attach_calls, [])
        self.assertEqual(fake_user32.set_foreground_calls, [222])
        self.assertEqual(fake_user32.set_focus_calls, [])

    def test_returns_true_without_changes_when_already_foreground(self):
        fake_user32 = _FakeUser32(
            foreground=222,
            threads={222: 300},
        )

        self.assertTrue(self._focus(fake_user32))

        self.assertEqual(fake_user32.attach_calls, [])
        self.assertEqual(fake_user32.bring_calls, [])
        self.assertEqual(fake_user32.set_foreground_calls, [])


if __name__ == "__main__":
    unittest.main()
