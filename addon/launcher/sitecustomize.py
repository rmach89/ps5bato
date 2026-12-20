# Lets emulatorlauncher (Batocera 43 and older) find the PS5 add-on. Only on the path while a PS5 game starts.
# SPDX-License-Identifier: GPL-2.0-or-later
import os
import sys

if any(os.path.basename(argument) == "emulatorlauncher" for argument in sys.orig_argv[:3]):
    try:
        import configgen.generators
        configgen.generators.__path__.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "generators"))
    except Exception:
        pass
