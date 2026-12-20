#!/bin/bash
# Kept for the older instructions. The installer is anyps5.sh, the uninstaller is anyps5_uninstall.sh.
HERE=$(cd "$(dirname "$0")" && pwd)
if [ "${1:-}" = "--uninstall" ]; then
    exec bash "$HERE/anyps5_uninstall.sh"
fi
exec bash "$HERE/anyps5.sh"
