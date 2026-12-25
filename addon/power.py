# Batocera's own power and video mode options, for games that are started without Batocera's launcher.
# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import contextlib
import os
import re
import subprocess
import time
from pathlib import Path

SYS = Path(os.environ.get("ANYPS5_SYS", "/sys"))
CPU = SYS / "devices/system/cpu"
TDP_TOOL = "batocera-amd-tdp"
# Batocera's control center notes here that it changed something during the game
LIVE_CHANGES = Path("/var/run/batocera-perf.changes")
NAMES = ("powermode", "batterymode", "cpucluster", "tdp", "platformprofile", "videomode")
# mode -> (governors, energy preferences), best first
MODES = {
    "highperformance": (("performance",), ("performance",)),
    "balanced": (("schedutil", "ondemand", "conservative", "powersave"), ("default", "performance")),
    "conservative": (("conservative", "schedutil", "ondemand", "powersave"),
                     ("balance_power", "default", "performance")),
    "powersaver": (("powersave",), ("power",)),
}


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def write(path, value):
    with contextlib.suppress(OSError):
        path.write_text(value)


def run(*command):
    """The tool's first line of output, or nothing when it is missing or fails."""
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, errors="replace", timeout=15, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (result.stdout.strip().splitlines() or [""])[0].strip()


def set_best(files, choices_name, wanted):
    """Writes the first wanted value that each file accepts."""
    for path in files:
        offered = read(path.parent / choices_name).split()
        value = next((item for item in wanted if item in offered), None)
        if value and value != read(path):
            write(path, value)


def on_battery():
    """True when a battery is powering the computer, as on a handheld that is not plugged in."""
    for supply in SYS.glob("class/power_supply/*"):
        if read(supply / "type") == "Battery" and read(supply / "status") == "Discharging":
            return True
    return False


def fast_cores():
    """The processors that are not slow efficiency cores, or None when all are alike."""
    speeds = {}
    for path in CPU.glob("cpu[0-9]*/cpu_capacity"):
        if read(path).isdigit():
            speeds[int(path.parent.name[3:])] = int(read(path))
    fast = {cpu for cpu, speed in speeds.items() if speed >= 0.6 * max(speeds.values())}
    return fast if 2 <= len(fast) < len(speeds) else None


def watts(limit, percentage):
    try:
        return str(round(float(limit) * min(max(float(percentage), 10), 120) / 100))
    except (ValueError, OverflowError):
        return None


@contextlib.contextmanager
def applied(settings, shared):
    """Applies the options while a game runs and puts everything back afterwards.

    settings are the PS5 and game values, shared the ones for all of Batocera. Yields the processors
    the game may use, or None for all of them."""
    before, video, tdp_changed = [], None, False
    limit = shared.get("system.cpu.tdp", "")
    try:
        with contextlib.suppress(OSError):
            LIVE_CHANGES.unlink()
        profiles = sorted(SYS.glob("class/platform-profile/platform-profile-*/profile"))
        governors = sorted(CPU.glob("cpufreq/policy*/scaling_governor"))
        preferences = sorted(CPU.glob("cpufreq/policy*/energy_performance_preference"))
        # noted first, because changing one can change the next
        before = [(path, read(path)) for path in profiles + governors + preferences]
        if settings.get("platformprofile"):
            set_best(profiles, "choices", (settings["platformprofile"],))
        profile_changed = any(read(path) != value for path, value in before)
        # on battery, Batocera's battery mode takes the place of the power mode
        mode = (settings.get("batterymode") or shared.get("global.batterymode")) if on_battery() else None
        mode = mode if mode in MODES else settings.get("powermode")
        if mode in MODES:
            wanted_governors, wanted_preferences = MODES[mode]
            set_best(governors, "scaling_available_governors", wanted_governors)
            set_best(preferences, "energy_performance_available_preferences", wanted_preferences)
        power = watts(limit, settings["tdp"]) if limit and settings.get("tdp") else None
        if power:
            if profile_changed:
                # the firmware sets its own limits shortly after a profile change
                time.sleep(2)
            run(TDP_TOOL, power)
            tdp_changed = True
        mode = settings.get("videomode") or shared.get("global.videomode", "")
        if re.fullmatch(r"[A-Za-z0-9][\w.:-]*", mode) and mode not in ("default", "auto"):
            current = run("batocera-resolution", "currentMode")
            if current and current != mode:
                video = current
                run("batocera-resolution", "setMode", mode)
        yield fast_cores() if settings.get("cpucluster") == "fast" else None
    finally:
        if video:
            run("batocera-resolution", "setMode", video)
        # the governor decides which preferences are accepted, so the same order as before
        for path, value in before:
            if value and read(path) != value:
                write(path, value)
        if limit and (tdp_changed or LIVE_CHANGES.exists()):
            power = watts(limit, shared.get("global.tdp") or "100")
            if power:
                run(TDP_TOOL, power)
        with contextlib.suppress(OSError):
            LIVE_CHANGES.unlink()
