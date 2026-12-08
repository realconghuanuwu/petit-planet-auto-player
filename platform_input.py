"""
Cross-platform input backend (Windows via win_input, macOS/Linux via pynput).
"""

import sys
import time

if sys.platform == "win32":
    from win_input import (
        VK_ESCAPE,
        VK_F9,
        VK_F10,
        VK_LBUTTON,
        click_at,
        get_cursor_pos,
        is_admin,
        is_vk_pressed,
        key_down,
        key_up,
        mouse_down_at,
        mouse_up,
        press_key,
    )
else:
    from pynput import keyboard as _kb
    from pynput import mouse as _ms

    VK_F9 = 0x78
    VK_F10 = 0x79
    VK_LBUTTON = 0x01
    VK_ESCAPE = 0x1B

    _kb_ctrl = _kb.Controller()
    _ms_ctrl = _ms.Controller()
    _pressed: set[int] = set()
    _listeners_started = False

    def _ensure_listeners() -> None:
        global _listeners_started
        if _listeners_started:
            return
        _listeners_started = True

        def _on_key_press(key) -> None:
            if key == _kb.Key.f9:
                _pressed.add(VK_F9)
            elif key == _kb.Key.f10:
                _pressed.add(VK_F10)
            elif key == _kb.Key.esc:
                _pressed.add(VK_ESCAPE)

        def _on_key_release(key) -> None:
            if key == _kb.Key.f9:
                _pressed.discard(VK_F9)
            elif key == _kb.Key.f10:
                _pressed.discard(VK_F10)
            elif key == _kb.Key.esc:
                _pressed.discard(VK_ESCAPE)

        def _on_click(_x, _y, button, pressed) -> None:
            if button == _ms.Button.left:
                if pressed:
                    _pressed.add(VK_LBUTTON)
                else:
                    _pressed.discard(VK_LBUTTON)

        _kb.Listener(on_press=_on_key_press, on_release=_on_key_release, daemon=True).start()
        _ms.Listener(on_click=_on_click, daemon=True).start()

    def is_admin() -> bool:
        return True

    def is_vk_pressed(vk_code: int) -> bool:
        _ensure_listeners()
        return vk_code in _pressed

    def get_cursor_pos() -> tuple[int, int]:
        x, y = _ms_ctrl.position
        return int(x), int(y)

    def key_down(key: str) -> None:
        _kb_ctrl.press(key.lower())

    def key_up(key: str) -> None:
        _kb_ctrl.release(key.lower())

    def press_key(key: str, hold_sec: float = 0.03) -> None:
        key_down(key)
        time.sleep(hold_sec)
        key_up(key)

    def mouse_down_at(x: int, y: int) -> None:
        _ms_ctrl.position = (x, y)
        time.sleep(0.005)
        _ms_ctrl.press(_ms.Button.left)

    def mouse_up() -> None:
        _ms_ctrl.release(_ms.Button.left)

    def click_at(x: int, y: int, hold_sec: float = 0.03) -> None:
        mouse_down_at(x, y)
        time.sleep(hold_sec)
        mouse_up()
