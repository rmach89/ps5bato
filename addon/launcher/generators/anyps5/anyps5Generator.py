# The PS5 add-on as an emulator for emulatorlauncher (Batocera 43 and older).
# SPDX-License-Identifier: GPL-2.0-or-later
import os

from ... import Command
from ..Generator import Generator


class Anyps5Generator(Generator):

    def getHotkeysContext(self):
        return {"name": "anyps5", "keys": {"exit": os.environ["ANYPS5_STOP"]}}

    def generate(self, system, rom, playersControllers, *_):
        environment = {}
        try:
            from configgen.controller import generate_sdl_game_controller_config
            environment["SDL_GAMECONTROLLERCONFIG"] = generate_sdl_game_controller_config(playersControllers)
        except Exception:
            # this version has another function for it; the add-on then makes the mappings itself
            pass
        return Command.Command(array=["python3", os.environ["ANYPS5_SCRIPT"], "run"], env=environment)

    def supportsInternalBezels(self):
        # PS5 games fill the screen
        return True

    def getInGameRatio(self, *_):
        return 16 / 9
