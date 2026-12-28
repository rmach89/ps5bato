# The PS5 emulators this add-on installs, and the options EmulationStation shows for each.
# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import ctypes.util
import os
import re
from pathlib import Path
from xml.sax.saxutils import quoteattr

import power

ON_OFF = (("On", "1"), ("Off", "0"))
LANGUAGES = (
    ("Japanese", "0"),
    ("English (United States)", "1"),
    ("French (France)", "2"),
    ("Spanish (Spain)", "3"),
    ("German", "4"),
    ("Italian", "5"),
    ("Dutch", "6"),
    ("Portuguese (Portugal)", "7"),
    ("Russian", "8"),
    ("Korean", "9"),
    ("Chinese (Traditional)", "10"),
    ("Chinese (Simplified)", "11"),
    ("Finnish", "12"),
    ("Swedish", "13"),
    ("Danish", "14"),
    ("Norwegian", "15"),
    ("Polish", "16"),
    ("Portuguese (Brazil)", "17"),
    ("English (United Kingdom)", "18"),
    ("Turkish", "19"),
    ("Spanish (Latin America)", "20"),
    ("Arabic", "21"),
    ("French (Canada)", "22"),
    ("Czech", "23"),
    ("Hungarian", "24"),
    ("Greek", "25"),
    ("Romanian", "26"),
    ("Thai", "27"),
    ("Vietnamese", "28"),
    ("Indonesian", "29"))
PRESENT = (("Mailbox (low latency)", "Mailbox"), ("VSync", "Fifo"), ("Immediate (may tear)", "Immediate"))

# key -> (submenu, name, description, choices). The key is also the name in batocera.conf.
KYTY_OPTIONS = {
    "resolution": ("DISPLAY", "SCREEN RESOLUTION", "Size the game is shown at.",
                   (("1280x720", "1280x720"), ("1920x1080", "1920x1080"), ("2560x1440", "2560x1440"),
                    ("3840x2160", "3840x2160"))),
    "stretch": ("DISPLAY", "STRETCH TO FILL", "Fill the screen instead of keeping the picture's shape.", ON_OFF),
    "present_mode": ("DISPLAY", "PRESENT MODE", "How frames reach the screen.", PRESENT),
    "vblank": ("DISPLAY", "REFRESH RATE", "Speed of the console's virtual display.",
               (("30 Hz", "30"), ("60 Hz", "60"), ("90 Hz", "90"), ("120 Hz", "120"), ("144 Hz", "144"))),
    "hdr": ("DISPLAY", "HDR", "HDR10 output, when the display supports it.", ON_OFF),
    "overlay": ("DISPLAY", "PERFORMANCE OVERLAY", "Show frame rate and timings.", ON_OFF),
    "shader_cache": ("GRAPHICS", "SHADER CACHE", "Keep compiled shaders, so later starts stutter less.", ON_OFF),
    "tessellation": ("GRAPHICS", "TESSELLATION", "Draw tessellated geometry. Needed by some games.", ON_OFF),
    "relaxed_float": ("GRAPHICS", "FAST SHADER MATHS", "Faster, but can cause graphical errors.", ON_OFF),
    "occlusion": ("GRAPHICS", "OCCLUSION QUERIES", "Count hidden samples on the GPU. Needed by some games.", ON_OFF),
    "readback": ("GRAPHICS", "READ BACK IMAGES", "Fixes missing effects in some games, at a cost in speed.", ON_OFF),
    "pro": ("EMULATION", "PS5 PRO MODE", "Experimental. For games with a PS5 Pro patch.", ON_OFF),
    "skip_notices": ("EMULATION", "SKIP START-UP NOTICES", "Skip logos and notices in supported games.", ON_OFF),
    "psn": ("EMULATION", "SIMULATE PSN SIGN-IN", "For games that refuse to start offline. Nothing goes online.", ON_OFF),
    "trophies": ("EMULATION", "TROPHY NOTIFICATIONS", "Show a message when a trophy is earned.", ON_OFF),
    "language": ("EMULATION", "CONSOLE LANGUAGE", "Games use it for their own language.", LANGUAGES),
    "amd_cpu": ("EMULATION", "AMD CPU PATCHES", "Automatic turns this on for AMD processors.", ON_OFF),
}
KYTY_FLAGS = {"stretch": "--stretch", "hdr": "--hdr", "overlay": "--perf-overlay", "shader_cache": "--shader-cache",
              "tessellation": "--tessellation", "relaxed_float": "--relaxed-shader-float",
              "occlusion": "--occlusion-queries", "pro": "--trinity", "skip_notices": "--skip-notice-screen",
              "psn": "--emulate-psn"}
# KytyPlus wants true or false after these, KytyPS5 wants nothing
KYTYPLUS_WITH_VALUE = ("--skip-notice-screen", "--readback-linear-images", "--readback-tiled-images")

SHARP_OPTIONS = {
    "resolution": KYTY_OPTIONS["resolution"],
    "scaling": ("DISPLAY", "SCALING", "How the picture fits the screen.",
                (("Fit", "fit"), ("Cover", "cover"), ("Stretch", "stretch"), ("Whole numbers", "integer"))),
    "vsync": ("DISPLAY", "VSYNC", "Prevents tearing.", (("On", "on"), ("Off", "off"))),
    "hdr": ("DISPLAY", "HDR", "HDR output, when the display supports it.",
            (("Automatic", "auto"), ("On", "on"), ("Off", "off"))),
    "overlay": ("DISPLAY", "PERFORMANCE OVERLAY", "Show frame rate and timings.", (("On", "on"), ("Off", "off"))),
    "console": ("EMULATION", "CONSOLE MODEL", "The console the game sees.", (("PS5", "ps5"), ("PS5 Pro", "ps5pro"))),
    "strict": ("EMULATION", "STRICT MODE", "Stop at the first missing function. For testing.",
               (("On", "on"), ("Off", "off"))),
}

ANYPS5_OPTIONS = {
    "upscale": ("GRAPHICS", "FSR UPSCALING", "Sharper picture when the game renders below screen size.",
                (("On", "fsr"),)),
    "sharpness": ("GRAPHICS", "FSR SHARPNESS", "Only with FSR upscaling.",
                  (("Sharpest", "0.0"), ("Default", "0.2"), ("Softer", "1.0"), ("Softest", "2.0"))),
    "aspect": ("DISPLAY", "ASPECT RATIO", "Keep the picture's shape or fill the screen.",
               (("Keep", "keep"), ("Stretch", "stretch"))),
    "present_mode": ("DISPLAY", "PRESENT MODE", "How frames reach the screen. Automatic waits for the display.",
                     (("Latest ready", "fifo_latest_ready"), ("Mailbox (low latency)", "mailbox"),
                      ("Immediate (may tear)", "immediate"))),
    "fps_limit": ("DISPLAY", "FRAME RATE LIMIT", "Highest frame rate to show.",
                  (("30", "30"), ("40", "40"), ("60", "60"), ("120", "120"))),
    "overlay": ("DISPLAY", "PERFORMANCE OVERLAY", "Show frame rate and timings.",
                (("Simple", "1"), ("Detailed", "2"), ("Off", "0"))),
    "mimalloc": ("EMULATION", "FAST MEMORY ALLOCATOR", "Can be faster, but uses more memory.", ON_OFF),
    "rumble": ("CONTROLS", "VIBRATION STRENGTH", "How strongly the controller vibrates.",
               (("Off", "0"), ("25%", "25"), ("50%", "50"), ("75%", "75"), ("100%", "100"))),
}
ANYPS5_VARIABLES = {"upscale": "ANYPS5_UPSCALE", "sharpness": "ANYPS5_FSR_SHARPNESS", "aspect": "ANYPS5_ASPECT",
                    "present_mode": "ANYPS5_PRESENT_MODE", "fps_limit": "ANYPS5_FPS_LIMIT",
                    "overlay": "ANYPS5_OVERLAY", "mimalloc": "APS5_MIMALLOC", "rumble": "ANYPS5_RUMBLE"}
OPTIONS = {"anyps5": ANYPS5_OPTIONS, "kytyps5": KYTY_OPTIONS, "kytyplus": KYTY_OPTIONS, "sharpemu": SHARP_OPTIONS}


class Emulator:
    def __init__(self, name, repo, tag, asset, pattern, digest, program, window, archives, saves):
        self.name, self.repo, self.tag, self.asset = name, repo, tag, asset
        self.pattern, self.digest = re.compile(pattern), digest
        self.program, self.window = program, window
        self.archives, self.saves = archives, saves


EMULATORS = {
    "kytyps5": Emulator(
        "KytyPS5", "KytyPS5/KytyPS5", "KytyPS5-2026-12-04-d3e3251", "KytyPS5-2026-12-04-d3e3251-Linux-x86_64.tar.gz",
        r"KytyPS5-.*Linux-x86_64\.tar\.gz", "7587680a2eb97ab91e5a6fb66173252ff26b38dc78bc993a9787356ab92dfd25",
        "kyty_emulator", "kyty_launcher", (".zar",), ("_SaveData", "_Trophies", "_DownloadData")),
    "kytyplus": Emulator(
        "KytyPlus", "Coder787-source/KytyPlus", "v8.2", "KytyPlus-v8.2-Linux-x86_64.tar.gz",
        r"KytyPlus-.*Linux-x86_64\.tar\.gz", "aa1aab38f9398284044e6baed05c0b8ed8be3921803e12e568015314c95b47a7",
        "kyty_emulator", "kyty_launcher", (".zar",), ("_SaveData", "_Trophies", "_DownloadData")),
    # 0.0.9-violet needs glibc 2.43; the updater moves on when Batocera has it
    "sharpemu": Emulator(
        "SharpEmu", "sharpemu/sharpemu", "v0.0.8-release.2", "sharpemu-0.0.8-release.2-linux-x64.tar.gz",
        r"sharpemu-.*linux-x64\.tar\.gz", "fffdf8744670b7bf8477ee28af18c909a95fb4ac355a7784f6570ab59f70c070",
        "SharpEmu", "SharpEmu", (".zar", ".exfat", ".pkg"), ("user",)),
}
# installed only when asked for, and what the choice says about them. KytyPS5 is optional only when the add-on was
# installed from SBUA or BUA (see optional() in anyps5.py)
OPTIONAL = {"kytyps5": "runs game folders without converting them",
            "kytyplus": "a KytyPS5 variant tuned for integrated graphics",
            "sharpemu": "also opens .exfat and unencrypted .pkg games"}
# what EmulationStation lists: our own types, then the ones of batocera-unofficial-addons' PS5 add-on
ARCHIVES = (".zar", ".exfat", ".pkg")
PROGRAMS = (".elf", ".bin", ".self")
EXTENSIONS = (".ps5", *ARCHIVES, *PROGRAMS, ".json")
# names other add-ons use for the same emulators
ALIASES = {"kyty": "kytyps5"}


def command(key, folder, target, settings, amd):
    """The command line for a game. target is a game folder or an archive."""
    program = [str(folder / EMULATORS[key].program)]
    if key == "sharpemu":
        arguments = ["--window-mode=borderless", "--no-log-file"]
        arguments += [f"--{name}={settings[name]}" for name in SHARP_OPTIONS if settings.get(name)]
        return [*program, *arguments, str(target / "eboot.bin" if target.is_dir() else target)]
    arguments = ["--game", str(target), "--fullscreen", "--no-splash", "--hide-cursor"]
    if re.fullmatch(r"\d+x\d+", settings.get("resolution", "")):
        width, height = settings["resolution"].split("x")
        arguments += ["--screen-width", width, "--screen-height", height]
    if settings.get("present_mode"):
        arguments += ["--present-mode", settings["present_mode"]]
    if settings.get("vblank"):
        arguments += ["--vblank-frequency", settings["vblank"]]
    # compiled shaders are worth keeping unless the user says otherwise
    chosen = {"shader_cache": "1", **settings}
    flags = [flag for name, flag in KYTY_FLAGS.items() if chosen.get(name) == "1"]
    if settings.get("readback") == "1":
        flags += ["--readback-linear-images", "--readback-tiled-images"]
    for flag in flags:
        arguments.append(flag)
        if key == "kytyplus" and flag in KYTYPLUS_WITH_VALUE:
            arguments.append("true")
    if settings.get("language"):
        arguments += ["--console-language", settings["language"]]
    if settings.get("trophies") == "0":
        arguments += ["--trophy-notifications", "false"] if key == "kytyplus" else ["--no-trophy-notifications"]
    if settings.get("amd_cpu", "1" if amd else "0") == "1":
        arguments.append("--amd-cpu")
    return program + arguments


def only_known(command_line):
    """Leaves out options this Kyty version does not have, because it would refuse to start with them."""
    try:
        known = set(re.findall(rb"--[a-z0-9][a-z0-9-]*", Path(command_line[0]).read_bytes()))
    except OSError:
        return command_line
    if b"--game" not in known:
        return command_line
    kept, skip = command_line[:1], False
    for argument in command_line[1:]:
        if argument.startswith("--"):
            skip = argument.encode() not in known
        if not skip:
            kept.append(argument)
    return kept


def environment(key):
    """Both Kyty versions and SharpEmu are most reliable under X11, which Batocera always has."""
    values = {"QT_QPA_PLATFORM": "xcb", "SDL_VIDEODRIVER": "x11"}
    if key == "sharpemu" and not ctypes.util.find_library("icuuc"):
        values["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"
    return values


def read_shared(path):
    """The settings for all of Batocera from batocera.conf."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if Path(path).is_file() else []
    pairs = (line.split("=", 1) for line in lines if line.startswith(("global.", "system.cpu.")) and "=" in line)
    return {key.strip(): value.strip() for key, value in pairs}


# Batocera's system language -> the console language Kyty uses
BATOCERA_LANGUAGES = {"ja_JP": "0", "en_US": "1", "fr_FR": "2", "es_ES": "3", "de_DE": "4", "it_IT": "5",
                      "nl_NL": "6", "pt_PT": "7", "ru_RU": "8", "ko_KR": "9", "zh_TW": "10", "zh_CN": "11",
                      "fi_FI": "12", "sv_SE": "13", "da_DK": "14", "nb_NO": "15", "nn_NO": "15", "pl_PL": "16",
                      "pt_BR": "17", "en_GB": "18", "tr_TR": "19", "es_MX": "20", "fr_CA": "22", "cs_CZ": "23",
                      "hu_HU": "24", "el_GR": "25", "ro_RO": "26", "th_TH": "27", "vi_VN": "28", "id_ID": "29"}


def system_language(path):
    """Batocera's own language as a Kyty console language, or "" when there is none to match."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if Path(path).is_file() else []
    locale = next((line.split("=", 1)[1].strip() for line in lines if line.startswith("system.language=")), "")
    locale = locale.split(".")[0]
    if locale in BATOCERA_LANGUAGES:
        return BATOCERA_LANGUAGES[locale]
    if locale.startswith("ar"):
        return "21"
    # another country with the same language, such as es_AR
    same = [value for key, value in BATOCERA_LANGUAGES.items() if key.split("_")[0] == locale.split("_")[0]]
    return same[0] if locale and same else ""


def read_game(path, system, rom):
    """Only the settings made for this one game in batocera.conf."""
    game = os.path.basename(rom.rstrip("/")).replace("=", "").replace("#", "")
    prefix = f'{system}["{game}"].'
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if Path(path).is_file() else []
    pairs = (line[len(prefix):].split("=", 1) for line in lines if line.startswith(prefix) and "=" in line[len(prefix):])
    return {key.strip(): value.strip() for key, value in pairs}


def read_all(path, system, rom):
    """Everything in batocera.conf for a game: the system's values, then the game's own on top."""
    game = os.path.basename(rom.rstrip("/")).replace("=", "").replace("#", "")
    prefixes = (f"{system}.", f'{system}["{game}"].')
    layers = ({}, {})
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if Path(path).is_file() else []:
        for layer, prefix in zip(layers, prefixes):
            if line.startswith(prefix) and "=" in line[len(prefix):]:
                key, value = line[len(prefix):].split("=", 1)
                layer[key.strip()] = value.strip()
    return {**layers[0], **layers[1]}


def read_settings(path, system, rom, emulator):
    """The emulator's own options from batocera.conf, without values it does not know."""
    merged = read_all(path, system, rom)
    options = {name: merged.get(f"{emulator}_{name}", "") for name in OPTIONS[emulator]}
    allowed = {name: {value for _, value in spec[3]} for name, spec in OPTIONS[emulator].items()}
    return {name: value for name, value in options.items() if value in allowed[name]}


def features_xml(names=tuple(OPTIONS)):
    """es_features_ps5.cfg: what EmulationStation shows under Advanced Game Options, for the emulators in names."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<features>"]
    for emulator, options in OPTIONS.items():
        if emulator not in names:
            continue
        lines.append(f'  <emulator name="{emulator}">')
        # Batocera's own options; power.py applies them
        lines += [f'    <sharedFeature value="{name}"/>' for name in power.NAMES]
        for name, (submenu, title, description, choices) in options.items():
            lines.append(f"    <feature name={quoteattr(title)} submenu={quoteattr(submenu)} "
                         f'value="{emulator}_{name}" description={quoteattr(description)}>')
            lines += [f"      <choice name={quoteattr(label)} value={quoteattr(value)}/>" for label, value in choices]
            lines.append("    </feature>")
        lines.append("  </emulator>")
    return "\n".join(lines) + "\n</features>\n"


def systems_xml(names=tuple(OPTIONS)):
    cores, listed = [], [name for name in OPTIONS if name in names]
    for name in listed:
        default = ' default="true"' if name == ("kytyps5" if "kytyps5" in listed else listed[0]) else ""
        cores += [f'      <emulator name="{name}">', "        <cores>", f"          <core{default}>{name}</core>",
                  "        </cores>", "      </emulator>"]
    cores = "\n".join(cores)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<systemList>
  <system>
    <fullname>PlayStation 5</fullname>
    <name>ps5</name>
    <manufacturer>Sony</manufacturer>
    <release>2020</release>
    <hardware>console</hardware>
    <path>/userdata/roms/ps5</path>
    <extension>{" ".join(EXTENSIONS)}</extension>
    <command>python3 /userdata/system/add-ons/ps5/anyps5.py launch %CONTROLLERSCONFIG% -system %SYSTEM% -rom %ROM% -gameinfoxml %GAMEINFOXML% -systemname %SYSTEMNAME% -emulator %EMULATOR%</command>
    <platform>ps5</platform>
    <theme>ps5</theme>
    <emulators>
{cores}
    </emulators>
  </system>
</systemList>
'''
