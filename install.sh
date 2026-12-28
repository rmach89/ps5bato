#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Installs, updates or removes the PS5 add-on: AnyPS5, KytyPS5, KytyPlus and SharpEmu, all experimental.
#
#   curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash
#   curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash -s -- --with kytyplus,sharpemu
#   curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash -s -- --uninstall
#
# SBUA's and BUA's menus run it with --from-sbua or --from-bua: they update the add-on then, and the converter does not.
#
# AnyPS5 and KytyPS5 are installed; KytyPlus and SharpEmu are optional. From SBUA's and BUA's menus only AnyPS5 is
# installed and KytyPS5 is optional too. --with adds optional ones, and so does
# "Optional emulators" in the converter.
#
# The converter's "Update" runs it with --from-app: everything is updated to the newest version, and
# EmulationStation is left running.
#
# Installs to /userdata/system/add-ons/ps5, adds a PlayStation 5 system to EmulationStation, and adds
# the AnyPS5 converter and the emulators' own windows to F1 > Applications.
# Games go in /userdata/roms/ps5. Running it again updates the add-on and keeps games, saves and settings.
# Removing it keeps the games, the saves in /userdata/saves/ps5 and the PS5 options in batocera.conf.

set -euo pipefail

ADDON=/userdata/system/add-ons/ps5
# where earlier versions lived
OLD_ADDONS="/userdata/system/add-ons/anyps5 /userdata/system/anyps5"
# SBUA's own KytyPS5 add-on
SBUA_KYTY=/userdata/system/add-ons/kytyps5
SERVICES=/userdata/system/services
ES_CONFIG=/userdata/system/configs/emulationstation
REPOSITORY=rmach89/ps5bato
SOURCE=https://github.com/$REPOSITORY/archive/refs/heads/main.tar.gz

# EmulationStation reloads its systems and game lists without restarting, so the F1 menu keeps working.
# Only when it does not answer is it restarted.
reload_es() {
    if curl -fs --noproxy '*' --max-time 5 http://127.0.0.1:1234/reloadgames >/dev/null 2>&1; then
        echo "EmulationStation is reloading the game lists."
    elif pidof emulationstation >/dev/null 2>&1; then
        echo "Restarting EmulationStation..."
        killall -9 emulationstation || true
    fi
}

fail() {
    echo "$1" >&2
    exit 1
}

# Earlier versions lived in add-ons/anyps5, and before that outside add-ons/
move_old_install() {
    local old
    [ -e "$ADDON" ] && return
    for old in $OLD_ADDONS; do
        [ -f "$old/anyps5.py" ] || continue
        echo "Moving the add-on from $old to $ADDON..."
        batocera-services stop anyps5 || true
        batocera-services stop ps5 || true
        python3 "$old/anyps5.py" artwork --remove || true
        mkdir -p "$(dirname "$ADDON")"
        mv "$old" "$ADDON"
        return
    done
}

copy_files() {
    local from="$1" file name
    for file in "$from"/addon/*; do
        name=$(basename "$file")
        case "$name" in
            service) continue ;;
            launcher | mix | buttons)
                # mix: the combined picture templates; ones the user added stay
                mkdir -p "$ADDON/$name"
                cp -r "$file/." "$ADDON/$name/"
                continue
                ;;
            anyps5.conf) [ -e "$ADDON/anyps5.conf" ] && continue ;;
        esac
        # nothing else comes as a folder; a stray one such as __pycache__ is left out
        [ -d "$file" ] && continue
        cp "$file" "$ADDON/$name"
    done
    chmod 755 "$ADDON/anyps5.py" "$ADDON/anyps5-converter"
}

install() {
    local old
    [ -e "$ADDON" ] && return
    for old in $OLD_ADDONS; do
        [ -f "$old/anyps5.py" ] || continue
        echo "Moving the add-on from $old to $ADDON..."
        batocera-services stop anyps5 || true
        batocera-services stop ps5 || true
        python3 "$old/anyps5.py" artwork --remove || true
        mkdir -p "$(dirname "$ADDON")"
        mv "$old" "$ADDON"
        return
    done
}

copy_files() {
    local from="$1" file name
    for file in "$from"/addon/*; do
        name=$(basename "$file")
        case "$name" in
            service) continue ;;
            launcher | mix | buttons)
                # mix: the combined picture templates; ones the user added stay
                mkdir -p "$ADDON/$name"
                cp -r "$file/." "$ADDON/$name/"
                continue
                ;;
            anyps5.conf) [ -e "$ADDON/anyps5.conf" ] && continue ;;
        esac
        # nothing else comes as a folder; a stray one such as __pycache__ is left out
        [ -d "$file" ] && continue
        cp "$file" "$ADDON/$name"
    done
    chmod 755 "$ADDON/anyps5.py" "$ADDON/anyps5-converter"
}

# The PS5 system and its options. Another add-on's file is kept beside ours.
link_es_file() {
    local name="$1"
    local target="$ES_CONFIG/$name"
    if [ -e "$target" ] && [ ! -L "$target" ] && ! cmp -s "$target" "$ADDON/$name"; then
        if ! grep -qE "system/(add-ons/)?(anyps5|ps5)/" "$target"; then
            mv "$target" "$target.before-anyps5"
            echo "Note: another add-on's $name was replaced. Uninstalling puts it back."
        fi
    fi
    ln -sfn "$ADDON/$name" "$target" 2>/dev/null || cp "$ADDON/$name" "$target"
}

install() {
    local here="" from_app="${1:-}" with="${2:-}" store="${3:-}" es_before es_after commit=""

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
        echo "Downloading PS5 on Batocera..."
        here=$(mktemp -d /tmp/anyps5-install.XXXXXX)
        # the newest commit, so the converter can tell later when there is a newer one
        commit=$(curl -fsSL --max-time 20 -H "Accept: application/vnd.github.sha" \
            "https://api.github.com/repos/$REPOSITORY/commits/main" 2>/dev/null || true)
        if [[ "$commit" =~ ^[0-9a-f]{40}$ ]]; then
            SOURCE="https://github.com/$REPOSITORY/archive/$commit.tar.gz"
        else
            commit=""
        fi
        curl -fsSL "$SOURCE" | tar xz -C "$here" --strip-components=1 || fail "Failed to download the add-on."
    elif command -v git >/dev/null && git -C "$here" rev-parse HEAD >/dev/null 2>&1; then
        commit=$(git -C "$here" rev-parse HEAD)
    fi

    move_old_install
    es_before=$( (cat "$ES_CONFIG"/es_*_ps5.cfg 2>/dev/null || true) | md5sum)
    mkdir -p "$ADDON" "$SERVICES" "$ES_CONFIG" /userdata/saves/ps5
    # The ROM folder may be a link to another drive, which can be unplugged
    [ -L /userdata/roms/ps5 ] || mkdir -p /userdata/roms/ps5
    copy_files "$here"
    if [ -n "$commit" ]; then
        echo "$commit" >"$ADDON/.commit"
    fi

    # whose menu it was installed from, if any: that one updates it
    if [ -n "$store" ]; then
        echo "$store" >"$ADDON/.managed-by"
    elif [ -z "$from_app" ]; then
        rm -f "$ADDON/.managed-by"
    fi

    echo "Checking this computer:"
    python3 "$ADDON/anyps5.py" check || echo "Continuing, but games will not run until the problems above are solved."
    echo

    if [ -n "$from_app" ]; then
        python3 "$ADDON/anyps5.py" setup --update --local "$here"
    else
        if [ -n "$store" ]; then
            # an update from that menu runs this again, so it gets the newest versions; what follows adds
            # anything that is too new for this Batocera in the version the add-on names
            python3 "$ADDON/anyps5.py" setup --update --local "$here"
        fi
        python3 "$ADDON/anyps5.py" setup --local "$here" --with "$with"
    fi

    # KytyPS5 became the default emulator: once, switch over the default the add-on set itself
    if [ ! -e "$ADDON/.default-kytyps5" ] && [ -f /userdata/system/batocera.conf ]; then
        sed -i 's/^ps5\.emulator=anyps5$/ps5.emulator=kytyps5/; s/^ps5\.core=anyps5$/ps5.core=kytyps5/' \
            /userdata/system/batocera.conf
    fi
    touch "$ADDON/.default-kytyps5"

    # the service was called anyps5 before
    if [ -f "$SERVICES/anyps5" ]; then
        # only stopped while its add-on folder is still there; a moved one was stopped before the move
        if grep -q "$ADDON/" "$SERVICES/anyps5" || [ -f /userdata/system/add-ons/anyps5/anyps5.py ] \
            || [ -f /userdata/system/anyps5/anyps5.py ]; then
            batocera-services stop anyps5 >/dev/null 2>&1 || true
        fi
        batocera-services disable anyps5 || true
        rm -f "$SERVICES/anyps5"
    fi
    cp "$here/addon/service" "$SERVICES/ps5"
    chmod 755 "$SERVICES/ps5"
    batocera-services enable ps5
    batocera-services restart ps5
    # show game folders that are already there as one game each
    python3 "$ADDON/anyps5.py" tidy || true

    echo
    if [ -n "$from_app" ]; then
        es_after=$( (cat "$ES_CONFIG"/es_*_ps5.cfg 2>/dev/null || true) | md5sum)
        echo "PS5 on Batocera is up to date."
        if [ "$es_before" != "$es_after" ]; then
            reload_es
        fi
        return
    fi
    echo "PS5 on Batocera is installed. Put your PS5 games in /userdata/roms/ps5."
    echo "F1 > Applications > batocera.linux has the AnyPS5 converter."
    if [ -n "$store" ]; then
        echo "KytyPS5, KytyPlus and SharpEmu, which run games without converting them, are optional:"
    else
        echo "KytyPlus and SharpEmu are optional:"
    fi
    echo "add them under Optional emulators in the converter."
    if [ -d "$SBUA_KYTY" ] && [ -f "$ADDON/emulators/kytyps5/kyty_emulator" ]; then
        echo "Note: SBUA's own KytyPS5 is installed too. This add-on includes KytyPS5 and uses the same saves,"
        echo "so you can uninstall that one in SBUA."
    fi
    echo "If a game exits right away, check its log in /userdata/system/logs."
    reload_es
}

# Removes our PS5 file from EmulationStation and puts another add-on's back
remove_es_file() {
    local dir="$1" name="$2"
    local file="${ES_CONFIG:?}/${name:?}"
    if [ "$(readlink "${file}" 2>/dev/null)" = "${dir}/${name}" ] || cmp -s "${file}" "${dir}/${name}"; then
        rm -f "${ES_CONFIG:?}/${name:?}"
        if [ -e "${file}.before-anyps5" ]; then
            if [ ! -d "$SBUA_KYTY" ] && grep -q 'emulator name="kyty"' "${file}.before-anyps5"; then
                # SBUA's KytyPS5 was uninstalled in the meantime
                rm -f "${file}.before-anyps5"
            else
                mv "${file}.before-anyps5" "${file}"
            fi
        fi
    fi
}

# Takes back what the add-on set up, then removes its folder
remove_folder() {
    local dir="$1"
    [ -d "${dir}" ] || return
    if [ -f "${dir}/anyps5.py" ]; then
        python3 "${dir}/anyps5.py" stop >/dev/null 2>&1
        python3 "${dir}/anyps5.py" unlink
        python3 "${dir}/anyps5.py" artwork --remove
        python3 "${dir}/anyps5.py" tidy --remove
    fi
    # only programs started from that folder, not a terminal or editor that mentions it
    pkill -f "^([^ ]*python3 )?${dir}/" >/dev/null 2>&1
    remove_es_file "${dir}" es_systems_ps5.cfg
    remove_es_file "${dir}" es_features_ps5.cfg
    rm -rf "${dir:?}"
}

uninstall() {
    local old service
    # remove as much as possible, even if one step fails
    set +e
    echo "Removing PS5 on Batocera..."
    remove_folder "$ADDON"
    # an install from before the add-on moved to add-ons/ps5
    for old in $OLD_ADDONS; do
        remove_folder "$old"
    done

    if [ -f /userdata/system/batocera.conf ]; then
        if [ -d "$SBUA_KYTY" ]; then
            # SBUA's KytyPS5 stays: give it back its default
            sed -i 's/^\(ps5\.emulator\|ps5\.core\)=kytyps5$/\1=kyty/' /userdata/system/batocera.conf
        fi
        sed -i '/^ps5\.emulator=\(anyps5\|kytyps5\)$/d; /^ps5\.core=\(anyps5\|kytyps5\)$/d' /userdata/system/batocera.conf
    fi

    for service in ps5 anyps5; do
        if [ -f "/userdata/system/services/$service" ]; then
            batocera-services disable "$service"
            rm -f "/userdata/system/services/$service"
        fi
    done
    rm -f /userdata/system/logs/anyps5.log /userdata/system/logs/anyps5-convert.log \
        /userdata/system/logs/anyps5-update.log /userdata/system/logs/kytyps5.log \
        /userdata/system/logs/kytyplus.log /userdata/system/logs/sharpemu.log

    echo "PS5 on Batocera has been removed. Games in /userdata/roms/ps5 and saves in /userdata/saves/ps5 were kept."
    reload_es
}

main() {
    local from_app="" with="" store=""
    while [ $# -gt 0 ]; do
        case "$1" in
            --uninstall)
                uninstall
                return
                ;;
            --with)
                with="${2:?--with needs names, such as kytyplus,sharpemu}"
                shift
                ;;
            --from-app) from_app=from-app ;;
            --from-sbua) store=SBUA ;;
            --from-bua) store=BUA ;;
            *) fail "Usage: install.sh [--with kytyplus,sharpemu] [--from-sbua | --from-bua | --from-app] | --uninstall" ;;
        esac
        shift
    done
    install "$from_app" "$with" "$store"
}

# Everything is in functions, so a download that breaks off halfway runs nothing
main "$@" </dev/null
