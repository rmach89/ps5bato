# Combined pictures ("mixes") from the user's templates.
# SPDX-License-Identifier: GPL-2.0-or-later
"""A template is a folder with template.xml in Skraper's mix format and the pictures it names, such as the
console in front. Each <layerN> is drawn in order: background (the fan art, or a screenshot without one), the box,
the logo, the disc, or a picture file of the template. custom_<part>_x/y/width/height say where each goes."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

PARTS = {"screenshot": "screenshot", "fanart": "fanart", "boxart": "box", "marquee": "logo", "cartridge": "disc"}


def templates(*folders):
    """{name: folder} for every template, the user's own included. A name found twice keeps the first."""
    found = {}
    for folder in folders:
        for xml in sorted(Path(folder).glob("*/template.xml")) if Path(folder).is_dir() else ():
            found.setdefault(xml.parent.name, xml.parent)
    return found


def sample(folder):
    """The template's own example picture, if it has one."""
    try:
        name = (ET.parse(Path(folder) / "template.xml").getroot().findtext("element/sample") or "").strip()
    except (OSError, ET.ParseError):
        return None
    path = Path(folder) / name
    return path if name and path.is_file() and path.parent == Path(folder) else None


def number(element, name, default=0):
    try:
        return int(float((element.findtext(name) or "").strip()))
    except ValueError:
        return default


def render(folder, pictures, target):
    """pictures: {"fanart"|"screenshot"|"box"|"logo"|"disc": file}. Writes a PNG; returns False when the template
    cannot be used or no picture of the game was there."""
    from PIL import Image

    folder = Path(folder)
    element = ET.parse(folder / "template.xml").getroot().find("element")
    if element is None:
        return False
    size = (number(element, "custom_background_width", 745), number(element, "custom_background_height", 497))
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    layers = sorted(((int(item.tag[5:]), (item.text or "").strip()) for item in element
                     if item.tag.startswith("layer") and item.tag[5:].isdigit()), key=lambda item: item[0])
    used = 0
    for _, layer in layers:
        if not layer:
            continue
        if layer in PARTS:
            kind = PARTS[layer]
            if kind == "screenshot" and pictures.get("fanart") and element.find("item[@fanart]") is not None:
                kind, layer = "fanart", "fanart"  # the template prefers fan art behind everything
            file = pictures.get(kind)
            if not file:
                continue
            box = [number(element, f"custom_{layer}_{side}") for side in ("x", "y", "width", "height")]
            if box[2] <= 0 or box[3] <= 0:
                continue
            with Image.open(file) as picture:
                picture = picture.convert("RGBA")
                if kind in ("fanart", "screenshot"):
                    picture = cover(picture, box[2:])
                    position = (box[0], box[1])
                else:
                    picture.thumbnail(box[2:], Image.LANCZOS)
                    # the box stands on the bottom left; the logo and the disc are centred
                    if kind == "box":
                        position = (box[0], box[1] + box[3] - picture.height)
                    else:
                        position = (box[0] + (box[2] - picture.width) // 2, box[1] + (box[3] - picture.height) // 2)
            canvas.alpha_composite(picture, position)
            used += 1
        elif layer.lower().endswith(".png"):
            path = folder / Path(layer).name
            if path.is_file():
                with Image.open(path) as picture:
                    canvas.alpha_composite(picture.convert("RGBA").resize(size, Image.LANCZOS))
    if not used:
        return False
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(target)
    return True


def cover(picture, size):
    """Fills size, cutting off what does not fit, as a background does."""
    from PIL import Image

    width, height = size
    scale = max(width / picture.width, height / picture.height)
    picture = picture.resize((max(width, round(picture.width * scale)), max(height, round(picture.height * scale))),
                             Image.LANCZOS)
    left, top = (picture.width - width) // 2, (picture.height - height) // 2
    return picture.crop((left, top, left + width, top + height))
