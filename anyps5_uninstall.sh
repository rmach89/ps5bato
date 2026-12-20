#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Uninstaller for the PS5 add-on, installed by anyps5.sh.
# Removes AnyPS5, KytyPS5, KytyPlus and SharpEmu, the PS5 system from EmulationStation, the F1 entries,
# the service, the theme artwork it added and the logs. Games in /userdata/roms/ps5, saves in
# /userdata/saves/ps5 and the PS5 options in batocera.conf are kept.

APP_NAME="AnyPS5"
es_config_dir="/userdata/system/configs/emulationstation"

# Removes our PS5 file from EmulationStation and puts another add-on's back
remove_es_file() {
    local dir="$1" name="$2"
    local file="${es_config_dir:?}/${name:?}"
    if [ "$(readlink "${file}" 2>/dev/null)" = "${dir}/${name}" ] || cmp -s "${file}" "${dir}/${name}"; then
        rm -f "${es_config_dir:?}/${name:?}"
        if [ -e "${file}.before-anyps5" ]; then
            mv "${file}.before-anyps5" "${file}"
        fi
    fi
}

# Takes back what the add-on set up outside its own folder
undo_setup() {
    local dir="$1"
    [ -f "${dir}/anyps5.py" ] || return
    python3 "${dir}/anyps5.py" stop >/dev/null 2>&1
    python3 "${dir}/anyps5.py" unlink
    python3 "${dir}/anyps5.py" artwork --remove
    python3 "${dir}/anyps5.py" tidy --remove
    # only programs started from that folder, not a terminal or editor that mentions it
    pkill -f "^([^ ]*python3 )?${dir}/" >/dev/null 2>&1
    remove_es_file "${dir}" es_systems_ps5.cfg
    remove_es_file "${dir}" es_features_ps5.cfg
}

main() {
    echo "Removing ${APP_NAME}..."
    undo_setup /userdata/system/add-ons/anyps5
    rm -rf /userdata/system/add-ons/anyps5
    # an install from before the add-on moved to add-ons/
    undo_setup /userdata/system/anyps5
    rm -rf /userdata/system/anyps5

    if [ -f /userdata/system/batocera.conf ]; then
        sed -i '/^ps5\.emulator=anyps5$/d; /^ps5\.core=anyps5$/d' /userdata/system/batocera.conf
    fi

    if [ -f /userdata/system/services/anyps5 ]; then
        batocera-services disable anyps5
        rm -f /userdata/system/services/anyps5
    fi
    rm -f /userdata/system/logs/anyps5.log /userdata/system/logs/anyps5-convert.log \
        /userdata/system/logs/anyps5-update.log /userdata/system/logs/kytyps5.log \
        /userdata/system/logs/kytyplus.log /userdata/system/logs/sharpemu.log

    echo "${APP_NAME} has been removed. Games in /userdata/roms/ps5 and saves in /userdata/saves/ps5 were kept."
    killall -9 emulationstation
}

main "$@" </dev/null
