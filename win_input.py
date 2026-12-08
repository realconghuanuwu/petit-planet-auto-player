"""
Windows input helpers using standard Win32 SendInput via ctypes.
Zero external dependencies.
"""

import ctypes
from ctypes import wintypes
import time

user32 = ctypes.WinDLL("user32", use_last_error=True)

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

# Hardware scan codes for A S D F J K L
KEY_SCANCODES = {
    "A": 0x1E,
    "S": 0x1F,
    "D": 0x20,
    "F": 0x21,
    "J": 0x24,
    "K": 0x25,
    "L": 0x26,
}

VK_F9 = 0x78
VK_F10 = 0x79
VK_LBUTTON = 0x01
VK_ESCAPE = 0x1B

ULONG_PTR = wintypes.WPARAM


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _INPUT_UNION),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def key_down(letter: str) -> None:
    """Press and hold a hardware scan-code key for one of A S D F J K L."""
    sc = KEY_SCANCODES.get(letter.upper())
    if sc is None:
        return
    down = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(ki=KEYBDINPUT(0, sc, KEYEVENTF_SCANCODE, 0, 0)),
    )
    user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))


def key_up(letter: str) -> None:
    """Release a hardware scan-code key for one of A S D F J K L."""
    sc = KEY_SCANCODES.get(letter.upper())
    if sc is None:
        return
    up = INPUT(
        type=INPUT_KEYBOARD,
        union=_INPUT_UNION(ki=KEYBDINPUT(0, sc, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0, 0)),
    )
    user32.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))


def press_key(letter: str, hold_sec: float = 0.035) -> None:
    """Send a hardware scan-code keypress for one of A S D F J K L."""
    key_down(letter)
    time.sleep(hold_sec)
    key_up(letter)


def mouse_down_at(x: int, y: int) -> None:
    """Move cursor to (x, y) and press/hold the left mouse button."""
    user32.SetCursorPos(int(x), int(y))
    down = INPUT(
        type=INPUT_MOUSE,
        union=_INPUT_UNION(mi=MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTDOWN, 0, 0)),
    )
    user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))


def mouse_up() -> None:
    """Release the left mouse button."""
    up = INPUT(
        type=INPUT_MOUSE,
        union=_INPUT_UNION(mi=MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTUP, 0, 0)),
    )
    user32.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))


def click_at(x: int, y: int, hold_sec: float = 0.03) -> None:
    """Move cursor to (x, y) and perform a left click."""
    mouse_down_at(x, y)
    time.sleep(hold_sec)
    mouse_up()


def get_cursor_pos() -> tuple[int, int]:
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def is_vk_pressed(vk_code: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk_code) & 0x8000)


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False
