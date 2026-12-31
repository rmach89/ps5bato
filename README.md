# PS5 on Batocera

An unofficial add-on that puts PlayStation 5 in EmulationStation. AnyPS5 and KytyPS5 come with it; KytyPlus and
SharpEmu are optional. Installed from SBUA or BUA, only AnyPS5 comes with it (see *BUA and SBUA*).

| | What it does | Project |
|---|---|---|
| AnyPS5 | Converts a game into a native Linux program | https://github.com/boykopovar/AnyPS5 |
| KytyPS5 | Runs the game folder directly | https://github.com/KytyPS5/KytyPS5 |
| KytyPlus (optional) | A KytyPS5 variant tuned for integrated graphics | https://github.com/Coder787-source/KytyPlus |
| SharpEmu (optional) | Runs the game folder directly | https://github.com/sharpemu/sharpemu |

All four are experimental, and most games do not run properly yet. Everything lives in `/userdata`.
Batocera's own files are not changed.

You need an x86_64 PC with AVX2 and Vulkan 1.3, Batocera 44 (43 may work), and games that are already
extracted and decrypted. No games, firmware or keys are included. With AMD or Intel graphics, AnyPS5 is faster when
Batocera has `/dev/udmabuf`; the installer says whether yours does.

**AnyPS5 does not work on Batocera 42 and older.** There the installer leaves AnyPS5 out and sets up everything
else: KytyPS5, the optional emulators, the PlayStation 5 system and the artwork tools, with the PS5 Scraper icon. The
convert choices are hidden. After moving to Batocera 43 or newer, **Update everything** (or an update from SBUA or BUA)
adds AnyPS5.

**About `/dev/udmabuf`:** it is part of the Linux kernel, so this add-on cannot add it. Batocera 44 does not have it;
Batocera 45 butterfly does. Without it, AnyPS5 on AMD and Intel
graphics copies memory instead of sharing it, which is slower and can make some games draw wrongly. NVIDIA's own
driver does not use it, and KytyPS5, KytyPlus and SharpEmu do not need it.

**Tested** on Batocera 44 with a Ryzen 9 7950X and AMD graphics: Silent Hill plays in KytyPS5 (it starts in AnyPS5 but
is not playable yet); Destruction AllStars stops in AnyPS5. Expect most games not to work yet.

## Install

Over SSH or in a terminal on Batocera:

    curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash

To add the optional emulators right away, name them (or use `all`):

    curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash -s -- --with kytyplus,sharpemu

You can add or remove them at any time with **Optional emulators** in the converter. Only installed emulators are shown
in EmulationStation and the F1 menu. An update keeps the ones you have.

This downloads from the projects' official releases and checks each file against its checksum.
EmulationStation reloads its game lists at the end, without restarting, so the F1 menu keeps working. The command is
only needed once: after that, **Update everything** in the AnyPS5 converter updates the add-on, AnyPS5 and the
emulators.

## The AnyPS5 converter

Press F1, then Applications > batocera.linux > AnyPS5 converter. Its menu:

| Choice | What it does |
|---|---|
| Convert a game folder | Converts a game for AnyPS5 |
| Convert games again | For games converted with an older AnyPS5 |
| Add updates and DLC to AnyPS5 games | See *Game updates and DLC* |
| Add updates and DLC to emulator games | The same, for KytyPS5, KytyPlus and SharpEmu |
| Unpack game files | Unpacks exFAT images and fake packages in `/userdata/roms/ps5` (see *exFAT images and fake packages*) |
| Unpack updates and DLC | The same, for the update and DLC folders |
| Get artwork and details for my games | Pictures, descriptions and dates (see below) |
| Show the last game log | The newest game log, and **Send to the developer** |
| Check this computer | What the PC has and lacks for PS5 games |
| Add PS5 artwork to my themes | See *Themes* |
| Optional emulators | Adds or removes KytyPlus and SharpEmu, and KytyPS5 when installed from SBUA or BUA; saves are kept |
| Update everything | The add-on, AnyPS5 and the installed emulators (not shown when SBUA or BUA installed it) |
| Settings | Artwork sites and logins, combined picture style, window style, stable or nightly AnyPS5, and going back to the previous AnyPS5 |

The version is under the logo, with **Update available** when there is something new. The windows work with a
mouse, a keyboard or a controller.

## Play

1. In the AnyPS5 converter, choose **Convert a game folder** and pick the folder with `eboot.bin`. Games on the same
   drive are linked, so they take no extra space.
2. Close the file manager. The game is under PlayStation 5. A converted game is saved as `Title [ID] AnyPS5.ps5` and
   listed as "Title (AnyPS5)", so it stays apart from the game folder itself, which can be in the list too. When the
   conversion is done you can type another name for the list; you can also rename the folder or change the name later
   in EmulationStation, and the add-on leaves both alone. Converted games start in AnyPS5, others in KytyPS5
   when it is installed.

You can also right-click a game folder and choose **Convert PS5 game with AnyPS5**, in Batocera's file manager (F1) or
in Dolphin, under *Batocera*, with the KDE Plasma desktop from BUA or SBUA.

**To play a game without converting it,** copy its folder straight into `/userdata/roms/ps5`, with any name. At the
next boot, or when you open the AnyPS5 converter, it shows as one game with its own name and icon, and starts in
KytyPS5, or in another installed emulator when there is no KytyPS5. With none installed, a message says so. Your folder is not moved or renamed: a `.ps5` link is put beside it, and the files inside it are hidden in the
game list.

| File type | Opened by |
|---|---|
| `.ps5` (a game folder) | KytyPS5 (default when installed), KytyPlus, SharpEmu; AnyPS5 once converted |
| `.elf` `.bin` `.self` (a program, such as `eboot.bin`) | KytyPS5, KytyPlus, SharpEmu |
| `.json` (a game's `param.json`) | Starts the game it belongs to |
| `.zar` | KytyPS5, KytyPlus, SharpEmu |
| `.exfat`, unencrypted `.pkg` | SharpEmu |

**Choosing an emulator:** a converted game starts in AnyPS5, any other game in KytyPS5 (or in another installed
emulator when there is no KytyPS5). Only installed emulators can be chosen. To use another one for a game,
hold the button on it > Advanced game options > Emulator; that choice is always kept. To change the default for games
that are not converted, use the PlayStation 5 system's advanced options. The same menu has each emulator's display,
graphics and other options, and Batocera's own power mode, battery mode (on handhelds), CPU cores, thermal profile,
Ryzen TDP and video mode. Those apply only while the game runs and are put back afterwards. Options your PC or Batocera
version does not support are not shown. KytyPS5 and KytyPlus use Batocera's language as the console language unless
you choose another one.

SharpEmu has its own F1 entry once installed, and KytyPS5 and KytyPlus share one called Kyty, which asks which one to open
(or opens the only one installed). They open the emulators' own windows. What you set
in a Kyty window, controls included, also applies to games started from EmulationStation, unless EmulationStation's
own options say otherwise. SharpEmu's window settings apply only to games started there.

**How games start:** through Batocera's own launcher, like its built-in emulators, so its controller setup, screen and
power options, overlay and start/stop scripts apply. If that launcher cannot start a game, the add-on starts it itself.
`BATOCERA_LAUNCHER=no` in `anyps5.conf` always does the latter.

Dumps without PlayGo files (`sce_sys/playgo-chunk.dat` or `playgo-scenario.json`) are reported to AnyPS5 as fully
installed. Set `APS5_PLAYGO_UNLISTED_CHUNKS` in `anyps5.conf` to change that; other `ANYPS5_`, `APS5_` and `SDL_`
settings there are passed to every game too.

The AnyPS5 converter's progress bars take the colours of the PlayStation buttons. **Settings > Window style** makes
its windows dark or light; the default follows Batocera.

## Updates

This is for an add-on installed directly; SBUA and BUA update theirs themselves (see *BUA and SBUA*).

At each boot the service looks for new official releases of AnyPS5 and the installed emulators, checks them, and converts your games again
when AnyPS5 changed. **Update everything** in the AnyPS5 converter updates them straight away, and PS5 on
Batocera itself, and opens the converter again as the new version; if AnyPS5 changed, choose **Convert games again**
afterwards. The converter shows **Update available** under
its version when any of them has a newer version (it asks GitHub each time it opens; unchanged answers do not count
against GitHub's limit).

**Stable or nightly AnyPS5:** the default is the project's official releases. **Settings > Switch AnyPS5 between
stable and nightly** changes to builds of the newest source, which this repository makes every night (see its Actions
tab and Releases), once a day when AnyPS5 changed. They have the latest fixes but are untested, and show as *Nightly*
with their date under the logo. KytyPS5, KytyPlus and SharpEmu always use their official releases.

A release that needs a newer Batocera is skipped. **Settings > Go back to the previous AnyPS5** undoes
an AnyPS5 update. Turn updates off with `AUTO_UPDATE=no` in `/userdata/system/add-ons/ps5/anyps5.conf`.

## Game updates and DLC

Put decrypted game updates in `/userdata/updates_dlc/ps5-content/update` and decrypted DLC in
`/userdata/updates_dlc/ps5-content/dlc`, one folder each, as dumped (with its `sce_sys/param.json`).
`/userdata/updates_dlc/ps5-content/info.txt` says the same. Then choose
**Add updates and DLC to AnyPS5 games** or **Add updates and DLC to emulator games** in the converter. It lists what
it found for your games, by their ID, and you tick what to add.

- **Updates** are hard-linked over the game's files, so they take no extra space on the same drive. The files they
  replace are kept in the game's `.ps5bato-original` folder. AnyPS5 games are converted again afterwards.
- **DLC** for the emulators is hard-linked into the add-on's `addcont` folder: SharpEmu reads it, and KytyPS5 and
  KytyPlus get it when a game starts. For AnyPS5 games, the DLC is listed in the game's `anyps5-entitlements.ini`.
  AnyPS5 only checks that a DLC is owned, so DLC that adds new content may not work there.

exFAT images and fake packages can be unpacked first with **Unpack updates and DLC** (see *exFAT images and fake packages*).

## exFAT images and fake packages

A game kept as an exFAT disk image (`.exfat`) or a fake package (fPKG, `.pkg` or `.fpkg`) is unpacked into a normal game folder
that every emulator can use:

- **Games:** put the file in `/userdata/roms/ps5` and choose **Unpack game files**. Each one is unpacked there into
  a game folder named `Title [ID].ps5` and added to the game list. Afterwards you can delete the file, or keep it hidden
  in the list.
- **Updates and DLC:** put them in `/userdata/updates_dlc/ps5-content/update` or `.../dlc` and choose
  **Unpack updates and DLC**. Each one is unpacked into a folder beside it; then add them as above.

The game in an exFAT image has to be decrypted already. Retail packages from the PlayStation Store or a disc are encrypted
with the console's keys and cannot be unpacked. Unpacking needs free space for everything in the file. Compressed images
have to be decompressed first.

exFAT images are read by the add-on itself (`addon/exfat.py`), without mounting them or changing anything in them. For packages, the extractor, `ps5-pkg-extract`, uses SharpEmu's package
reader (GPL-2.0-or-later); its source is in `tools/pkg-extract`, GitHub builds it, and the add-on downloads it,
checked against GitHub's checksum, the first time it is needed.

## Themes

Every installed theme that has PS4 or older PlayStation artwork, and none for PS5, gets PS5 artwork in the same
places. A theme's own PS5 artwork is never replaced. After installing a theme, choose
**Add PS5 artwork to my themes**, or restart. Replace the `ps5-*` files in `/userdata/system/add-ons/ps5` to use
other pictures.

## Controllers

The converter's windows work with a controller. Each button shows its PlayStation symbol: **Cross** goes ahead
(Open, OK, Save, Send), **Circle** cancels, **Square** closes, and **Triangle** does the window's other thing
(Check all, Send to the developer). The D-pad or the left stick moves, L1 and R1 go to the previous or next part of
a window, and Options ticks or unticks a box. The main menu's list is ready for the D-pad as soon as it opens, and
**Check all** opens its list again in the same place. The keyboard and mouse work as before.

## Sending a log

**Show the last game log** has **Send to the developer**. It asks what happened, then shows everything that will be
sent: the game logs, the conversion log and a description of the computer. Logins, network addresses and email
addresses are blanked first, because the log becomes a public issue on GitHub. It goes through a small relay
(`relay/`), so no GitHub account is needed.

A game that does not run in AnyPS5 cannot be fixed by this add-on: that is up to
[AnyPS5](https://github.com/boykopovar/AnyPS5) itself. Logs are for problems with the add-on: installing,
converting, starting games, artwork or the menus.

## Game artwork and details

Batocera's own scraper does not know PlayStation 5, so the AnyPS5 converter has one. **Get artwork and details for my
games** fetches screenshots, box art, logos, backgrounds, discs, descriptions, ratings and dates from eight sites:
ScreenScraper, LaunchBox, IGDB, TheGamesDB, SteamGridDB, RAWG, Giant Bomb and MobyGames. Each is asked for PS5 games
only (SteamGridDB, which is not sorted by console, by the exact name), and what one does not have is filled in from
the next. A game without a clear match is left alone; choose
it by itself to search for another name. The game's own pictures (its backgrounds and icon, in its `sce_sys` folder)
are offered too, as *From the game*, so a game no site knows yet still gets artwork. Disc pictures are saved as the
game's cartridge. Genres are also saved as EmulationStation's own genre numbers, so its genre filter finds the games.

Artwork is only fetched when you ask: the converter shows **N games without artwork** under its version when games
have none yet, and **Save and get artwork** at the end of a conversion opens the artwork window for that game.

**Kid mode:** each game is marked as a kid game, or not, from the age rating in its own details: rated 10 or younger
shows in EmulationStation's Kid mode, anything older does not. This happens when the converter opens and at each boot,
once per game, so changing a game's *Kidgame* in EmulationStation's metadata editor is kept.

You can pick the artwork yourself: for each game, a window shows every picture the sites have, with a preview and
where it comes from, so you can take the box front from one site and the box back from another. You choose for each
place EmulationStation can show: picture, box front, box back, 3D box, logo, fan art, title screen, disc, video and
manual (ScreenScraper has PDF manuals for a few games). The
artwork a game already has is listed first and stays unless you tick something else for its place. With several
games you can also let it pick automatically. (EmulationStation has no place for a spine.)
**Box in the game list**, under **Settings > Artwork sites and logins**, sets which box EmulationStation shows by
default: the box front (the default) or the 3D box when a site has one.

**Combined picture** puts the game's artwork into one picture with a PS5 in front, from a template: Playstation 5,
Playstation 5 Pro or Playstation 5 Slim. Choose the default under **Settings > Combined picture style**, which shows
each one's example, or None; a game's artwork window offers every template again. The background is the fan art (or a
screenshot), with the box (the 3D box when that is chosen), the logo and the disc in front. It is saved as the game's
`mix` picture and becomes the picture EmulationStation shows for it; choosing None for a game puts its own picture
back. Templates use Skraper's mix format; add your own as a folder with a `template.xml` and its pictures in
`/userdata/system/add-ons/ps5/mix`.

| Site | What it needs, under **Settings > Artwork sites and logins** |
|---|---|
| ScreenScraper | Nothing: it works through the add-on's own developer ID. Your free ScreenScraper account (user name and password) is optional and gives you your own daily limit; a developer ID of your own can still be entered |
| LaunchBox | Nothing. Downloads its database (about 110 MB) at most every two weeks |
| IGDB | Nothing: it works through the add-on's own login. A client ID and secret of your own from https://dev.twitch.tv/console/apps are optional |
| TheGamesDB | Nothing: it works through the add-on's own key. A key of your own from TheGamesDB is optional and gives you your own monthly limit |
| SteamGridDB | A free API key: sign in at https://www.steamgriddb.com with Steam, then Preferences > API |
| RAWG | Nothing: it works through the add-on's own key. A free key of your own from https://rawg.io/apidocs is optional and gives you your own monthly limit |
| Giant Bomb | A free API key from https://www.giantbomb.com/api/ |
| MobyGames | A paid API key, from your profile at https://www.mobygames.com |

Logins are kept in `/userdata/system/add-ons/ps5/scraper.conf`, which only root can read, and are sent only to the site
they belong to. The one exception: without a developer ID of your own, your ScreenScraper user name and password go to
ScreenScraper through the add-on's relay (`relay/`), which adds its developer ID and does not store them. Your ScreenScraper and IGDB logins from Batocera's own scraper settings are found and
used by themselves; one entered in the converter comes first. If ScreenScraper refuses your login, or its daily limit is
used up, the add-on carries on without it.

SteamGridDB is not sorted by console, so it is matched by the game's name alone; its covers, wide backgrounds and
logos are made by its community. Details and pictures from RAWG come from [rawg.io](https://rawg.io).

## Where things are

| What | Where |
|---|---|
| Add-on, converter and emulators | `/userdata/system/add-ons/ps5` |
| Service that recreates the symlinks at boot, tidies new game folders and updates | `/userdata/system/services/ps5` |
| PS5 system and its options | `es_systems_ps5.cfg` and `es_features_ps5.cfg` in `/userdata/system/configs/emulationstation` |
| Games | `/userdata/roms/ps5` |
| Game updates and DLC to add | `/userdata/updates_dlc/ps5-content` |
| Saves | `/userdata/saves/ps5` |
| Logs | `anyps5*.log` and the emulators' logs in `/userdata/system/logs` |
| Settings | `anyps5.conf` (add-on) and `scraper.conf` (artwork) in `/userdata/system/add-ons/ps5` |
| Combined picture templates | `/userdata/system/add-ons/ps5/mix` |
| Relay for logs and artwork sites (Cloudflare Worker) | `relay/` in this repository |

Games run as root on Batocera, with no sandbox. Only run games you trust.

## BUA and SBUA

**Installed from SBUA or BUA:** that menu then updates the add-on, AnyPS5 and the emulators. The converter's **Update
everything**, its "Update available" note and the updates at boot are off. They are on when the add-on is installed
with the command above. Running that command, or installing from the menu, switches between the two.

From those menus only AnyPS5 is installed, and KytyPS5 is a choice under **Optional emulators** like the other two. Until
an emulator is added, only converted games start. (On Batocera 42 and older, where AnyPS5 does not work, KytyPS5 is
installed.) Emulators you already have are kept.
After an update brings a newer AnyPS5, choose **Convert games again** so your converted games use it.

**SBUA's own KytyPS5 add-on:** if it is installed first, this add-on uses its KytyPS5 instead of installing a second one.
SBUA then updates it, and **Update everything** leaves it alone. If you uninstall it, this add-on installs its own copy
the next time the converter opens or Batocera starts (this needs the internet), or, when it was itself installed from
SBUA or BUA, offers it under **Optional emulators**. If this add-on already has its own copy, it keeps using that one, and SBUA's can be uninstalled.

Saves are shared (`/userdata/saves/ps5/kyty`). In EmulationStation this add-on's PlayStation 5 system is used: if SBUA's
installer or updater replaces it, it is put back when the converter opens or Batocera starts. If you uninstall this
add-on, SBUA's gets its system back.

`menu-entry/` holds ready entries for the add-on menus of
[BUA](https://github.com/batocera-unofficial-addons/batocera-unofficial-addons) and
[SBUA](https://github.com/KevoBato/sbua). The SBUA entry has been offered to that project as a pull request; nothing
has been sent to BUA.

## Remove

    curl -L https://github.com/rmach89/ps5bato/raw/refs/heads/main/install.sh | bash -s -- --uninstall

Games and saves are kept.

## Licence

The add-on's own code is GPL-2.0-or-later. The installer downloads AnyPS5 and its `unwrap_self.py` (GPL-2.0-only) and
the emulators from their own projects; they run as separate programs. The emulators' icons belong to their projects.
The combined picture templates are by rmach89. Brotli is under the MIT licence (`libbrotli-LICENSE.txt`). PlayStation
and PS5 are trademarks of Sony Interactive Entertainment, which has nothing to do with this project.
