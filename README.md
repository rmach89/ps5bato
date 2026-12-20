# PS5 on Batocera

A personal, unofficial add-on that puts PlayStation 5 in EmulationStation. It installs:

| | What it does | Project |
|---|---|---|
| AnyPS5 | Converts a game into a native Linux program | https://github.com/boykopovar/AnyPS5 |
| KytyPS5 | Runs the game folder directly | https://github.com/KytyPS5/KytyPS5 |
| KytyPlus | A KytyPS5 variant tuned for integrated graphics | https://github.com/Coder787-source/KytyPlus |
| SharpEmu | Runs the game folder directly | https://github.com/sharpemu/sharpemu |

All four are experimental, and most games do not run properly yet. Everything lives in `/userdata`.
Batocera's own files are not changed.

You need an x86_64 PC with AVX2 and Vulkan 1.3, a recent Batocera, and games that are already extracted and
decrypted. No games, firmware or keys are included.

## Install

Over SSH or in a terminal on Batocera:

    cd /userdata/system
    curl -L https://github.com/rmach89/ps5bato/archive/refs/heads/main.tar.gz | tar xz
    bash ps5bato-main/install.sh

This downloads about 350 MB from the projects' official releases and checks each file against its checksum.
Run the same commands again to update the add-on itself.

## Play

1. Press F1, then Applications > batocera.linux > AnyPS5 converter.
2. Choose **Convert a game folder**, or **Add a game without converting** to use it with the emulators only.
   Pick the folder with `eboot.bin`. Games on the same drive are linked, so they take no extra space.
3. Close the file manager. The game is under PlayStation 5.

`.zar` files (KytyPS5, KytyPlus, SharpEmu), and `.exfat` and unencrypted `.pkg` files (SharpEmu), can go straight
into `/userdata/roms/ps5`.

**Choosing an emulator:** hold the button on a game > Advanced game options > Emulator. Automatic uses AnyPS5
for converted games and KytyPS5 for the rest. The same menu has each emulator's display, graphics and other
options.

KytyPS5, KytyPlus and SharpEmu have their own F1 entries, which open their own windows. Settings made there
apply to games started there. Games started from EmulationStation use the options in EmulationStation.

## Updates

At each boot the service looks for new official releases of all four, checks them, and converts your games again
when AnyPS5 changed. 
**Stable or nightly AnyPS5:** the default is the project's official releases. *Switch AnyPS5 between stable and
nightly* in the AnyPS5 converter changes to builds of the newest source, which this repository makes every night
(see its Actions tab and Releases). They have the latest fixes but are untested. KytyPS5, KytyPlus and SharpEmu
always use their official releases.

A release that needs a newer Batocera is skipped. **Go back to the previous AnyPS5** undoes
an AnyPS5 update. Turn updates off with `AUTO_UPDATE=no` in `/userdata/system/anyps5/anyps5.conf`.

## Themes

Every installed theme that has PS4 or older PlayStation artwork, and none for PS5, gets PS5 artwork in the same
places. A theme's own PS5 artwork is never replaced. After installing a theme, choose
**Add PS5 artwork to my themes**, or restart. Replace the `ps5-*` files in `/userdata/system/anyps5` to use
other pictures.

## Scraping

ScreenScraper has PlayStation 5, but Batocera's scraper does not ask for it yet. Until it does, PS5 games are
looked up as PS4 games: games released on both consoles are found, usually with PS4 box art, and PS5-only games
are not. When Batocera adds PS5 under the name `ps5`, both will be searched without changing anything here.

## Where things are

| What | Where |
|---|---|
| Add-on, converter and emulators | `/userdata/system/anyps5` |
| Service that recreates the symlinks at boot | `/userdata/system/services/anyps5` |
| PS5 system and its options | `es_systems_ps5.cfg` and `es_features_ps5.cfg` in `/userdata/system/configs/emulationstation` |
| Games | `/userdata/roms/ps5` |
| Saves | `/userdata/saves/ps5` |
| Logs | `anyps5*.log` and the emulators' logs in `/userdata/system/logs` |

Games run as root on Batocera, with no sandbox. Only run games you trust.

## Remove

    bash /userdata/system/ps5bato-main/install.sh --uninstall

Games and saves are kept.

## Licence

The add-on is GPL-2.0-only. `unwrap_self.py` comes from AnyPS5. The emulators' icons belong to their projects.
Brotli is under the MIT licence (`libbrotli-LICENSE.txt`). PlayStation and PS5 are trademarks of Sony Interactive
Entertainment, which has nothing to do with this project.
