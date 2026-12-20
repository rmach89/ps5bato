# Reads what was saved in the KytyPS5 and KytyPlus windows, for games started from EmulationStation.
# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import os
import re
from pathlib import Path

ESCAPES = {"a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", "0": "\0"}
TOKEN = re.compile(r'\\x([0-9a-fA-F]{1,4})|\\(.)|(")|(,)|([^\\",]+)')
# our option -> Kyty's name for it
SWITCHES = {"stretch": "stretch_enabled", "hdr": "hdr_enabled", "overlay": "perf_overlay_enabled",
            "shader_cache": "shader_cache_enabled", "tessellation": "tessellation_enabled",
            "relaxed_float": "relaxed_shader_float", "occlusion": "occlusion_queries_enabled",
            "pro": "pro_enabled", "skip_notices": "skip_notice_screen", "psn": "psn_emulation_enabled",
            "trophies": "trophy_enabled"}
# settings without a place in EmulationStation: Kyty's name, option, accepted values
PER_GAME = (("user_name", "--user-name", r".+"), ("user_id", "--user-id", r"\d+"),
            ("audio_input_device", "--mic", r".+"), ("gpu_index", "--gpu", r"\d+"),
            ("trophy_duration_seconds", "--trophy-duration", r"\d+"))
CONTROLLER = (("controller_color", "--controller-color", r"#[0-9a-fA-F]{6}"),
              ("controller_speaker_volume", "--controller-volume", r"\d+"),
              ("controller_vibration_intensity", "--controller-vibration", r"\d+"),
              ("controller_keyboard_player", "--keyboard-player", r"\d+"))


def values(raw):
    """One line of a Qt settings file as a list of texts."""
    items, quoted = [""], False
    for code, escaped, quote, comma, text in TOKEN.findall(raw.strip()):
        if quote:
            quoted = not quoted
        elif comma and not quoted:
            items.append("")
        elif not text or quoted:
            items[-1] += chr(int(code, 16)) if code else ESCAPES.get(escaped, escaped) if escaped else comma or text
        else:
            items[-1] += text.strip() if not items[-1] else text
    if items in (["@Invalid()"], [""]):
        return []
    return [item[8:-1] if item.startswith("@String(") else item for item in items]


def read(path):
    sections, section = {}, {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("[") and line.rstrip().endswith("]"):
            section = sections.setdefault(line.strip()[1:-1], {})
        elif "=" in line and not line.startswith(";"):
            key, value = line.split("=", 1)
            section[key.strip()] = values(value)
    return sections


def saved(emulator_folder, home, game, title_id):
    """(values for our own options, extra arguments). Both are empty when Kyty's window was never used."""
    path = next((p for p in (emulator_folder / "Kyty.ini", home / ".config/Kyty/Kyty.ini") if p.is_file()), None)
    if path is None:
        return {}, []
    try:
        sections = read(path)
    except OSError:
        return {}, []
    shared = sections.get("GlobalConfiguration", {})
    own = {}
    for key, value in sections.get("GameConfigurations", {}).items():
        number, _, name = key.partition("\\")
        own.setdefault(number, {})[name] = value
    # a game's own settings replace the shared ones as a whole
    chosen = next((entry for entry in own.values() for name in ("game_path", "basedir")
                   if entry.get(name) and os.path.realpath(entry[name][0]) == str(game)), shared)

    def one(source, name):
        return (source.get(name) or [""])[0]

    options = {ours: "1" if one(chosen, theirs) == "true" else "0"
               for ours, theirs in SWITCHES.items() if one(chosen, theirs)}
    size = re.search(r"(\d+)\s*[xX]\s*(\d+)", one(chosen, "screen_resolution"))
    if size:
        options["resolution"] = f"{size[1]}x{size[2]}"
    if one(chosen, "present_mode") in ("Mailbox", "Fifo", "Immediate"):
        options["present_mode"] = one(chosen, "present_mode")
    if one(chosen, "vblank_frequency").isdigit():
        options["vblank"] = one(chosen, "vblank_frequency")
    if one(chosen, "console_language").isdigit():
        options["language"] = one(chosen, "console_language")
    if "true" in (one(chosen, "readback_linear_images"), one(chosen, "readback_tiled_images")):
        options["readback"] = "1"

    arguments = []
    for source, table in ((chosen, PER_GAME), (shared, CONTROLLER)):
        for name, option, accepted in table:
            if re.fullmatch(accepted, one(source, name)):
                arguments += [option, one(source, name)]
    for binding in shared.get("host_input_mapping", []):
        if binding:
            arguments += ["--keymap", binding]
    folder = one(sections.get("Launcher", {}), "addons_dir")
    if folder:
        arguments += ["--addcont-dir", folder]
    for entry in sections.get("AdditionalContent", {}).get(title_id, []) if title_id else []:
        if entry:
            arguments += ["--addcont", entry]
    patch = emulator_folder / "_Patches" / f"{title_id}.json"
    if title_id and patch.is_file():
        arguments += ["--game-patch", str(patch)]
    return options, arguments
