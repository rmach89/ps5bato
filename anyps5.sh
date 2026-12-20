#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Installer for the PS5 add-on: AnyPS5, KytyPS5, KytyPlus and SharpEmu, all experimental.
# Installs to /userdata/system/add-ons/anyps5, adds a PlayStation 5 system to EmulationStation, and adds
# the AnyPS5 converter and the emulators' own windows to F1 > Applications.
# Games go in /userdata/roms/ps5. Running it again updates the add-on and keeps games, saves and settings.
# Remove it with anyps5_uninstall.sh.

set -euo pipefail

ADDON=/userdata/system/add-ons/anyps5
OLD_ADDON=/userdata/system/anyps5
SERVICES=/userdata/system/services
ES_CONFIG=/userdata/system/configs/emulationstation
SOURCE=https://github.com/rmach89/ps5bato/archive/refs/heads/main.tar.gz

fail() {
    echo "$1" >&2
    exit 1
}

# Earlier versions lived outside add-ons/
move_old_install() {
    if [ ! -f "$OLD_ADDON/anyps5.py" ] || [ -e "$ADDON" ]; then
        return
    fi
    echo "Moving the add-on to $ADDON..."
    batocera-services stop anyps5 || true
    python3 "$OLD_ADDON/anyps5.py" artwork --remove || true
    mkdir -p "$(dirname "$ADDON")"
    mv "$OLD_ADDON" "$ADDON"
}

copy_files() {
    local from="$1" file name
    for file in "$from"/addon/*; do
        name=$(basename "$file")
        case "$name" in
            service) continue ;;
            launcher)
                mkdir -p "$ADDON/launcher"
                cp -r "$file/." "$ADDON/launcher/"
                continue
                ;;
            anyps5.conf) [ -e "$ADDON/anyps5.conf" ] && continue ;;
        esac
        cp "$file" "$ADDON/$name"
    done
    chmod 755 "$ADDON/anyps5.py" "$ADDON/anyps5-converter"
}

# The PS5 system and its options. Another add-on's file is kept beside ours.
link_es_file() {
    local name="$1"
    local target="$ES_CONFIG/$name"
    if [ -e "$target" ] && [ ! -L "$target" ] && ! cmp -s "$target" "$ADDON/$name"; then
        if ! grep -qE "system/(add-ons/)?anyps5/" "$target"; then
            mv "$target" "$target.before-anyps5"
            echo "Note: another add-on's $name was replaced. Uninstalling puts it back."
        fi
    fi
    ln -sfn "$ADDON/$name" "$target" 2>/dev/null || cp "$ADDON/$name" "$target"
}

main() {
    local here=""

    if [ "$(uname -m)" != x86_64 ]; then
        fail "This add-on only has x86_64 builds. This machine is $(uname -m)."
    fi
    if ! command -v batocera-services >/dev/null || [ ! -d /userdata/system ]; then
        fail "This installer only runs on Batocera (version 38 or newer, with services)."
    fi

    # The add-on's files are beside this script, or downloaded when it was piped into bash
    if [ -n "${BASH_SOURCE[0]:-}" ]; then
        here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
    fi
    if [ -z "$here" ] || [ ! -f "$here/addon/anyps5.py" ]; then
        echo "Downloading the add-on..."
        here=$(mktemp -d /tmp/anyps5-install.XXXXXX)
        curl -fsSL "$SOURCE" | tar xz -C "$here" --strip-components=1 || fail "Failed to download the add-on."
    fi

    move_old_install
    mkdir -p "$ADDON" "$SERVICES" "$ES_CONFIG" /userdata/saves/ps5
    # The ROM folder may be a link to another drive, which can be unplugged
    [ -L /userdata/roms/ps5 ] || mkdir -p /userdata/roms/ps5
    copy_files "$here"

    echo "Checking this computer:"
    python3 "$ADDON/anyps5.py" check || echo "Continuing, but games will not run until the problems above are solved."
    echo

    python3 "$ADDON/anyps5.py" setup --local "$here"
    link_es_file es_systems_ps5.cfg
    link_es_file es_features_ps5.cfg

    cp "$here/addon/service" "$SERVICES/anyps5"
    chmod 755 "$SERVICES/anyps5"
    batocera-services enable anyps5
    batocera-services restart anyps5
    # show game folders that are already there as one game each
    python3 "$ADDON/anyps5.py" tidy || true

    echo
    echo "Installation complete. Put your PS5 games in /userdata/roms/ps5."
    echo "F1 > Applications > batocera.linux has the AnyPS5 converter, KytyPS5, KytyPlus and SharpEmu."
    echo "If a game exits right away, check its log in /userdata/system/logs."
    echo "Restarting EmulationStation to load the PS5 system..."
    killall -9 emulationstation || true
}

# Everything is in functions, so a download that breaks off halfway runs nothing
main "$@" </dev/null
