# Controllers in the AnyPS5 converter's windows.
# SPDX-License-Identifier: GPL-2.0-or-later
"""Reads every game controller and types the keys that work the windows:

  Cross, Circle, Square, Triangle   press the window's button with that symbol
  D-pad or left stick               move
  L1 / R1                           go to the previous / next part of the window
  Options (Start)                   tick or untick the highlighted box

The buttons carry shortcut letters (Alt+letter); SYMBOLS says which letter each symbol has in the window that is
open now, or what to do instead (a function). Needs python-evdev (Batocera has it, for evmapy) and /dev/uinput; without them nothing happens."""

from __future__ import annotations

import select
import threading
import time

SYMBOLS: dict[str, str] = {}
WAITING: list[str] = []  # keys to type when the loop next runs, such as "tab"
NAME = "AnyPS5 converter controller"
FIRST_REPEAT, REPEAT = 0.4, 0.12


def tab():
    """Types Tab once, for a window that opens with nothing in it chosen."""
    WAITING.append("tab")


def start():
    threading.Thread(target=run, name="controllers", daemon=True).start()


def run():
    try:
        import evdev
        from evdev import ecodes as e
    except ImportError:
        return
    letters = [getattr(e, f"KEY_{c}") for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    try:
        keyboard = evdev.UInput({e.EV_KEY: [e.KEY_UP, e.KEY_DOWN, e.KEY_LEFT, e.KEY_RIGHT, e.KEY_TAB, e.KEY_ENTER,
                                            e.KEY_ESC, e.KEY_SPACE, e.KEY_LEFTALT, e.KEY_LEFTSHIFT, *letters]},
                                name=NAME)
    except (OSError, evdev.UInputError):
        return

    def press(*keys):
        for key in keys:
            keyboard.write(e.EV_KEY, key, 1)
        keyboard.syn()
        for key in reversed(keys):
            keyboard.write(e.EV_KEY, key, 0)
        keyboard.syn()

    def symbol(name, otherwise):
        letter = SYMBOLS.get(name)
        if callable(letter):
            letter()
        elif letter:
            press(e.KEY_LEFTALT, getattr(e, f"KEY_{letter.upper()}"))
        elif otherwise:
            press(otherwise)

    buttons = {e.BTN_SOUTH: lambda: symbol("cross", e.KEY_ENTER), e.BTN_EAST: lambda: symbol("circle", e.KEY_ESC),
               e.BTN_WEST: lambda: symbol("square", e.KEY_ESC), e.BTN_NORTH: lambda: symbol("triangle", None),
               e.BTN_TL: lambda: press(e.KEY_LEFTSHIFT, e.KEY_TAB), e.BTN_TR: lambda: press(e.KEY_TAB),
               e.BTN_START: lambda: press(e.KEY_SPACE)}
    arrows = {(0, -1): e.KEY_UP, (0, 1): e.KEY_DOWN, (-1, 0): e.KEY_LEFT, (1, 0): e.KEY_RIGHT}
    dpad = {e.BTN_DPAD_UP: (0, -1), e.BTN_DPAD_DOWN: (0, 1), e.BTN_DPAD_LEFT: (-1, 0), e.BTN_DPAD_RIGHT: (1, 0)}
    devices, scanned = {}, 0.0
    held = {}  # device path: [(dx, dy), next repeat time]
    hats, sticks = {}, {}

    while True:
        while WAITING:
            if WAITING.pop(0) == "tab":
                press(e.KEY_TAB)
        if time.monotonic() - scanned > 3:
            scanned = time.monotonic()
            for path in evdev.list_devices():
                if path in devices:
                    continue
                try:
                    device = evdev.InputDevice(path)
                    keys = device.capabilities().get(e.EV_KEY, [])
                    if device.name != NAME and (e.BTN_SOUTH in keys or e.BTN_GAMEPAD in keys):
                        devices[path] = device
                    else:
                        device.close()
                except OSError:
                    pass
        try:
            ready, _, _ = select.select(list(devices.values()), [], [], 0.05)
        except (OSError, ValueError):
            ready = []
            for path, device in list(devices.items()):
                try:
                    device.fileno()
                except (OSError, ValueError):
                    devices.pop(path, None)
        for device in ready:
            try:
                events = list(device.read())
            except OSError:
                devices.pop(device.path, None)
                continue
            for event in events:
                if event.type == e.EV_KEY and event.value == 1 and event.code in buttons:
                    buttons[event.code]()
                elif event.type == e.EV_KEY and event.code in dpad:
                    direction = dpad[event.code] if event.value else (0, 0)
                    hats[device.path] = direction
                elif event.type == e.EV_ABS and event.code in (e.ABS_HAT0X, e.ABS_HAT0Y):
                    x, y = hats.get(device.path, (0, 0))
                    hats[device.path] = (event.value, y) if event.code == e.ABS_HAT0X else (x, event.value)
                elif event.type == e.EV_ABS and event.code in (e.ABS_X, e.ABS_Y):
                    info = device.absinfo(event.code)
                    middle, reach = (info.max + info.min) / 2, (info.max - info.min) / 2 or 1
                    part = (event.value - middle) / reach
                    step = -1 if part < -0.6 else 1 if part > 0.6 else 0
                    x, y = sticks.get(device.path, (0, 0))
                    sticks[device.path] = (step, y) if event.code == e.ABS_X else (x, step)
            # one direction at a time; the d-pad wins over the stick
            direction = hats.get(device.path, (0, 0))
            if direction == (0, 0):
                direction = sticks.get(device.path, (0, 0))
            if direction[0] and direction[1]:
                direction = (0, direction[1])
            before = held.get(device.path, [(0, 0), 0])[0]
            if direction != before:
                held[device.path] = [direction, time.monotonic() + FIRST_REPEAT]
                if direction in arrows:
                    press(arrows[direction])
        for path, (direction, due) in list(held.items()):
            if direction in arrows and time.monotonic() >= due:
                press(arrows[direction])
                held[path][1] = time.monotonic() + REPEAT
