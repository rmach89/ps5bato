"""Game updates and DLC from /userdata/updates_dlc/ps5-content, hard-linked where AnyPS5 and the emulators read them.

update/  decrypted game updates: folders with sce_sys/param.json (an application) and the changed files.
dlc/     decrypted DLC: folders with sce_sys/param.json (additional content, no applicationCategoryType).

Updates are hard-linked over the game's files; the files they replace are kept in the game's .ps5bato-original
folder. DLC is hard-linked into one folder per entitlement label, which SharpEmu reads (SHARPEMU_ADDCONT_DIR) and
Kyty gets with --addcont, and AnyPS5 games list its labels in anyps5-entitlements.ini.
"""

import errno
import json
import os
import re
import shutil
from pathlib import Path

USERDATA = Path(os.environ.get("ANYPS5_USERDATA", "/userdata"))
CONTENT = USERDATA / "updates_dlc/ps5-content"
UPDATES = CONTENT / "update"
DLC = CONTENT / "dlc"
ORIGINALS = ".ps5bato-original"
RECORD = ".ps5bato-update.json"
ENTITLEMENTS = "anyps5-entitlements.ini"
BEGIN, END = "# --- added by PS5 on Batocera ---", "# --- end of PS5 on Batocera ---"
CONTENT_ID = re.compile(r"^[A-Z]{2}\d{4}-([A-Z]{4}\d{5})_\d{2}-([A-Z0-9]{16})$")


INFO = {
    "update": """PS5 game updates
================

Put decrypted PS5 game updates here, one folder each, as they were dumped.
Each folder needs its sce_sys/param.json, for example:

    update/Astro Bot 1.05/eboot.bin
    update/Astro Bot 1.05/sce_sys/param.json
    update/Astro Bot 1.05/...

Then open the AnyPS5 converter (F1 > Applications > batocera.linux) and choose
"Add updates and DLC to AnyPS5 games" or "Add updates and DLC to emulator games".
It lists the updates that are newer than your games, matched by the game's ID.

The update's files are hard-linked over the game's files, so they take no extra
space on the same drive. The files they replace are kept in the game's
.ps5bato-original folder. AnyPS5 games are converted again afterwards.

Packages (.pkg) cannot be used: updates have to be decrypted, like the games.
Keep the folders here after adding them: the games use the same files.
""",
    "dlc": """PS5 DLC
=======

Put decrypted PS5 DLC here, one folder each, as it was dumped.
Each folder needs its sce_sys/param.json, for example:

    dlc/Astro Bot costume pack/sce_sys/param.json
    dlc/Astro Bot costume pack/...

Then open the AnyPS5 converter (F1 > Applications > batocera.linux) and choose
"Add updates and DLC to AnyPS5 games" or "Add updates and DLC to emulator games".
It lists the DLC for your games, matched by the game's ID.

- KytyPS5, KytyPlus and SharpEmu: the DLC is hard-linked where they read it,
  so it takes no extra space on the same drive.
- AnyPS5: the DLC is listed in the game's anyps5-entitlements.ini. AnyPS5 only
  checks that a DLC is owned, so DLC that adds new content may not work there.

Packages (.pkg) cannot be used: DLC has to be decrypted, like the games.
Keep the folders here after adding them: the games use the same files.
""",
}


def make_folders():
    for folder in (UPDATES, DLC):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            info = folder / "info.txt"
            if not info.is_file() or info.read_text(encoding="utf-8", errors="replace") != INFO[folder.name]:
                info.write_text(INFO[folder.name], encoding="utf-8")
        except OSError:
            pass


def read_param(folder):
    try:
        data = json.loads((folder / "sce_sys/param.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def title_of(data, fallback):
    localized = data.get("localizedParameters") or {}
    language = localized.get("defaultLanguage") if isinstance(localized, dict) else None
    entries = [localized.get(language), localized.get("en-US"), *localized.values()] if isinstance(localized, dict) else []
    names = [e.get("titleName") for e in entries if isinstance(e, dict) and isinstance(e.get("titleName"), str)]
    return " ".join(next((n for n in names if n.strip()), fallback).split())


def version_key(text):
    return tuple(int(part) for part in re.findall(r"\d+", text or "")) or (0,)


def holders(top):
    """The folders under top that hold sce_sys/param.json, without looking inside them."""
    found, level = [], [top] if top.is_dir() else []
    for _ in range(4):
        following = []
        for folder in level:
            if (folder / "sce_sys/param.json").is_file():
                found.append(folder)
                continue
            try:
                following += [p for p in sorted(folder.iterdir())
                              if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")]
            except OSError:
                pass
        level = following[:500]
    return found


class Update:
    def __init__(self, folder, data):
        self.folder, self.title_id = folder, str(data.get("titleId") or "")
        self.version = str(data.get("contentVersion") or data.get("masterVersion") or "")
        self.title = title_of(data, folder.name)


class Addon:
    def __init__(self, folder, data, title_id, label):
        self.folder, self.title_id, self.label = folder, title_id, label
        self.title = title_of(data, label)


def updates():
    found = []
    for folder in holders(UPDATES):
        data = read_param(folder)
        if data and data.get("applicationCategoryType") is not None and data.get("titleId"):
            found.append(Update(folder, data))
    return found


def addons():
    found = {}
    for folder in holders(DLC):
        data = read_param(folder)
        match = CONTENT_ID.match(str((data or {}).get("contentId") or ""))
        if data and data.get("applicationCategoryType") is None and match:
            found.setdefault((match.group(1), match.group(2)), Addon(folder, data, match.group(1), match.group(2)))
    return sorted(found.values(), key=lambda a: (a.title_id, a.label))


# ------------------------------------------------------------------ linking
class Counter:
    def __init__(self):
        self.linked = self.copied = 0


def place(source, target, counter):
    """target becomes a hard link to source, or a copy when they are on different drives."""
    temporary = target.with_name(target.name + ".ps5bato-new")
    if temporary.exists() or temporary.is_symlink():
        temporary.unlink()
    try:
        os.link(source, temporary)
        counter.linked += 1
    except OSError as error:
        if error.errno not in (errno.EXDEV, errno.EPERM, errno.EMLINK, errno.ENOTSUP):
            raise
        shutil.copy2(source, temporary)
        counter.copied += 1
    os.replace(temporary, target)


def files_of(folder):
    for directory, names, filenames in os.walk(folder):
        names.sort()
        for filename in sorted(filenames):
            path = Path(directory, filename)
            if path.is_file() and not path.is_symlink():
                yield path.relative_to(folder)


def game_version(game):
    data = read_param(game) or {}
    return str(data.get("contentVersion") or data.get("masterVersion") or "")


def needs(update, game):
    """Whether this update is newer than what the game folder (the one with eboot.bin) has."""
    return version_key(update.version) > version_key(game_version(game))


def apply_update(update, game, report=None):
    """Hard-links the update's files over the game's (the folder with eboot.bin and sce_sys)."""
    counter, keep = Counter(), game / ORIGINALS
    files = list(files_of(update.folder))
    for number, relative in enumerate(files):
        if report:
            report.check()
            report.percent(100 * number / max(len(files), 1))
        target = game / relative
        if target.is_file() and not (keep / relative).exists():
            # the first version is kept, so the game can go back to it
            (keep / relative).parent.mkdir(parents=True, exist_ok=True)
            os.link(target, keep / relative) if same_drive(target, keep) else shutil.copy2(target, keep / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        place(update.folder / relative, target, counter)
    (game / RECORD).write_text(json.dumps({"version": update.version, "from": str(update.folder)}, indent=1) + "\n")
    return counter


def same_drive(path, other):
    try:
        other.mkdir(parents=True, exist_ok=True)
        return path.stat().st_dev == other.stat().st_dev
    except OSError:
        return False


def link_addon(addon, folder, counter):
    """A copy of the DLC made of hard links, in folder/<label>, the layout SharpEmu reads."""
    target = folder / addon.label
    for relative in files_of(addon.folder):
        (target / relative).parent.mkdir(parents=True, exist_ok=True)
        if not (target / relative).exists() or (target / relative).stat().st_ino != (addon.folder / relative).stat().st_ino:
            place(addon.folder / relative, target / relative, counter)
    return target


def labels_in(folder, title_id):
    """The DLC labels in an addcont folder that belong to the game."""
    found = []
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        data = read_param(path)
        match = CONTENT_ID.match(str((data or {}).get("contentId") or ""))
        if match and match.group(1) == title_id and match.group(2) == path.name:
            found.append(path.name)
    return found


def write_entitlements(game, labels):
    """Lists the labels in the AnyPS5 game's anyps5-entitlements.ini, keeping lines written by hand."""
    path = game / ENTITLEMENTS
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    ours = []
    if BEGIN in lines and END in lines[lines.index(BEGIN):]:
        start = lines.index(BEGIN)
        end = lines.index(END, start)
        ours = [line.strip() for line in lines[start + 1:end] if line.strip()]
        lines = lines[:start] + lines[end + 1:]
    own = {line.split("#")[0].split(";")[0].strip() for line in lines}
    added = [label for label in labels if label not in own and label not in ours]
    ours = [label for label in ours + added if label not in own]
    if ours:
        lines += [BEGIN, *ours, END]
    path.write_text("\n".join(lines) + "\n" if lines else "", encoding="utf-8")
    return added
