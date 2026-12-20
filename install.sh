#!/bin/bash
# Installs the AnyPS5 add-on into /userdata, or removes it with: bash install.sh --uninstall
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
ADDON=/userdata/system/anyps5
SERVICES=/userdata/system/services
ES_CONFIG=/userdata/system/configs/emulationstation
ES_FILES="es_systems_ps5.cfg es_features_ps5.cfg"

if ! command -v batocera-services >/dev/null || [ ! -d /userdata/system ]; then
    echo "This installer only runs on Batocera (version 38 or newer, with services)." >&2
    exit 1
fi

if [ "${1:-}" = "--uninstall" ]; then
    batocera-services stop anyps5 || true
    batocera-services disable anyps5
    python3 "$ADDON/anyps5.py" artwork --remove || true
    python3 "$ADDON/anyps5.py" tidy --remove || true
    for name in $ES_FILES; do
        if [ "$(readlink "$ES_CONFIG/$name" 2>/dev/null)" = "$ADDON/$name" ] || cmp -s "$ES_CONFIG/$name" "$ADDON/$name"; then
            rm -f "$ES_CONFIG/$name"
            [ -e "$ES_CONFIG/$name.before-anyps5" ] && mv "$ES_CONFIG/$name.before-anyps5" "$ES_CONFIG/$name"
        fi
    done
    rm -f "$SERVICES/anyps5"
    rm -rf "$ADDON"
    echo "Removed. Your games (/userdata/roms/ps5) and saves (/userdata/saves/ps5) were kept."
    exit 0
fi

if [ "$(uname -m)" != x86_64 ]; then
    echo "AnyPS5 needs an x86_64 PC." >&2
    exit 1
fi

mkdir -p "$ADDON" "$SERVICES" "$ES_CONFIG" /userdata/saves/ps5
# the PS5 folder may be a link to a drive that is not connected right now
[ -L /userdata/roms/ps5 ] || mkdir -p /userdata/roms/ps5

for file in "$HERE"/addon/*; do
    name=$(basename "$file")
    case "$name" in
        service) continue ;;
        anyps5.conf) [ -e "$ADDON/anyps5.conf" ] && continue ;;
    esac
    cp "$file" "$ADDON/$name"
done
rm -f "$ADDON/ps5-logo-dark.png"
chmod 755 "$ADDON/anyps5.py" "$ADDON/anyps5-converter"

echo "Checking this computer:"
python3 "$ADDON/anyps5.py" check || echo "Continuing, but games will not run until the problems above are solved."
echo

python3 "$ADDON/anyps5.py" setup --local "$HERE"

for name in $ES_FILES; do
    target="$ES_CONFIG/$name"
    if [ -e "$target" ] && [ ! -L "$target" ] && ! cmp -s "$target" "$ADDON/$name"; then
        if ! grep -q "system/anyps5/" "$target"; then
            mv "$target" "$target.before-anyps5"
            echo "Note: another add-on's $name was replaced. It is kept as $name.before-anyps5 and uninstalling puts it back."
        fi
    fi
    ln -sfn "$ADDON/$name" "$target" 2>/dev/null || cp "$ADDON/$name" "$target"
done

cp "$HERE/addon/service" "$SERVICES/anyps5"
chmod 755 "$SERVICES/anyps5"
batocera-services enable anyps5
batocera-services restart anyps5

echo
echo "Installed. Press F1, then Applications, then batocera.linux: AnyPS5 converter, KytyPS5, KytyPlus and SharpEmu."
echo "Restart EmulationStation once (Main menu, Quit, Restart EmulationStation) to load the PS5 options."
