# PS5 artwork and details from ScreenScraper, LaunchBox, IGDB and TheGamesDB.
# SPDX-License-Identifier: GPL-2.0-or-later
"""Each site is asked for PlayStation 5 games only. What the first site does not have is filled in from the next."""

from __future__ import annotations

import difflib
import html
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

AGENT = "ps5bato (Batocera PS5 add-on)"
SITES = {"screenscraper": "ScreenScraper", "launchbox": "LaunchBox", "igdb": "IGDB", "thegamesdb": "TheGamesDB"}
# how each site names PlayStation 5
SCREENSCRAPER_PS5, IGDB_PS5, THEGAMESDB_PS5, LAUNCHBOX_PS5 = 284, 167, 4980, "Sony Playstation 5"
SECRETS = {"SS_DEVID", "SS_DEVPASSWORD", "SS_PASSWORD", "IGDB_SECRET", "TGDB_KEY"}
DETAILS = ("desc", "rating", "releasedate", "developer", "publisher", "genre", "players")
PICTURES = ("screenshot", "box", "logo", "fanart")
MAX_PICTURE = 40 * 1024 * 1024
MAX_VIDEO = 200 * 1024 * 1024


class SiteError(Exception):
    """A site that cannot be used now. The text is safe to show: it never holds a login."""


# ------------------------------------------------------------------- settings

class Settings:
    def __init__(self, path, es_settings=None):
        self.path, self.values = Path(path), {}
        if es_settings and Path(es_settings).is_file():
            # logins already saved in EmulationStation's own scraper settings
            names = {"ScreenScraperUser": "SS_USER", "ScreenScraperPass": "SS_PASSWORD",
                     "IGDBClientID": "IGDB_ID", "IGDBSecret": "IGDB_SECRET"}
            try:
                for item in ET.parse(es_settings).getroot().iter("string"):
                    if item.get("name") in names and item.get("value"):
                        self.values[names[item.get("name")]] = item.get("value")
            except ET.ParseError:
                pass
        self.saved = {}
        if self.path.is_file():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                key, separator, value = line.partition("=")
                if separator and not line.startswith("#"):
                    self.saved[key.strip()] = value.strip()
        self.values.update({key: value for key, value in self.saved.items() if value})

    def get(self, key, default=""):
        return self.values.get(key, default)

    def save(self, changes):
        self.saved.update({key: value.strip().replace("\n", "") for key, value in changes.items()})
        self.values.update(self.saved)
        temporary = self.path.with_suffix(".new")
        with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as file:
            file.writelines(f"{key}={value}\n" for key, value in sorted(self.saved.items()))
        os.replace(temporary, self.path)

    def order(self):
        chosen = [name for name in self.get("SITES", ",".join(SITES)).split(",") if name in SITES]
        return [name for name in chosen if self.ready(name)]

    def ready(self, site):
        needed = {"screenscraper": ("SS_DEVID", "SS_DEVPASSWORD"), "igdb": ("IGDB_ID", "IGDB_SECRET"),
                  "thegamesdb": ("TGDB_KEY",), "launchbox": ()}[site]
        return all(self.get(key) for key in needed)


# ------------------------------------------------------------------- matching

def plain(title):
    text = unicodedata.normalize("NFKD", html.unescape(title or "")).lower()
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[™®©]|\(tm\)|\(r\)", "", text).replace("&", " and ")
    text = re.sub(r"[’'`]", "", text)
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def words_to_search(title):
    """The title as a person would type it: without trade marks, brackets or edition names."""
    text = re.sub(r"[™®©]|\[[^\]]*\]|\([^)]*\)", " ", title)
    return " ".join(text.split())


def likeness(wanted, found):
    a, b = plain(wanted), plain(found)
    if not a or not b:
        return 0.0
    if a == b or a.replace(" ", "") == b.replace(" ", ""):
        return 1.0
    number = r"\b(?:\d+|[ivx]{1,4})\b"
    if re.findall(number, a) != re.findall(number, b):
        return 0.0  # a different part of the series
    short = re.sub(r"\b(?:ps5|playstation 5|standard|deluxe|digital|edition|version|the|a)\b", " ", a).split()
    other = re.sub(r"\b(?:ps5|playstation 5|standard|deluxe|digital|edition|version|the|a)\b", " ", b).split()
    if short and short == other:
        return 0.97
    return difflib.SequenceMatcher(None, a, b).ratio()


def best(title, games):
    """games: [(names, result)]. Returns the result whose name matches, or None rather than a guess."""
    rated = [(max((likeness(title, name) for name in names), default=0), index)
              for index, (names, _) in enumerate(games)]
    score, index = max(rated, key=lambda item: (item[0], -item[1]), default=(0, 0))
    return games[index][1] if score >= 0.9 else None


# ------------------------------------------------------------------- network

def fetch(url, data=None, headers=None, limit=20 * 1024 * 1024, timeout=30):
    if not url.startswith("https://"):
        raise SiteError("refused an address that is not secure")
    request = urllib.request.Request(url, data=data, headers={"User-Agent": AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(limit + 1)
    except urllib.error.HTTPError as error:
        raise SiteError({401: "the login was refused", 403: "the login was refused", 404: "not found",
                         423: "the site is closed for maintenance", 429: "too many requests, try again later",
                         430: "today's limit is used up", 431: "today's limit is used up"}
                        .get(error.code, f"the site answered with error {error.code}")) from None
    except (OSError, ValueError):
        raise SiteError("the site could not be reached") from None
    if len(body) > limit:
        raise SiteError("the answer was too large")
    return body


def fetch_json(url, **options):
    try:
        return json.loads(fetch(url, **options))
    except ValueError:
        raise SiteError("the site gave an answer that could not be read") from None


def query(**values):
    return urllib.parse.urlencode({key: value for key, value in values.items() if value not in ("", None)})


def date(text):
    """EmulationStation's form of a date: 20201112T000000."""
    match = re.match(r"(\d{4})(?:-(\d\d))?(?:-(\d\d))?", text or "")
    return f"{match[1]}{match[2] or '01'}{match[3] or '01'}T000000" if match else ""


def share(value, highest):
    try:
        return f"{min(max(float(value) / highest, 0), 1):.2f}"
    except (TypeError, ValueError):
        return ""


# --------------------------------------------------------------------- sites

class ScreenScraper:
    def __init__(self, settings, report, folder):
        self.settings = settings

    def by_region(self, items, key="region", wanted=("wor", "us", "ss", "eu", "uk", "jp")):
        items = [item for item in items or [] if isinstance(item, dict)]
        rank = {name: index for index, name in enumerate(wanted)}
        return sorted(items, key=lambda item: rank.get(item.get(key), len(rank)))

    def find(self, title):
        s = self.settings
        answer = fetch_json("https://api.screenscraper.fr/api2/jeuRecherche.php?" + query(
            devid=s.get("SS_DEVID"), devpassword=s.get("SS_DEVPASSWORD"), softname="ps5bato", output="json",
            ssid=s.get("SS_USER"), sspassword=s.get("SS_PASSWORD"), systemeid=SCREENSCRAPER_PS5,
            recherche=words_to_search(title)))
        time.sleep(1)
        games = [g for g in (answer.get("response") or {}).get("jeux") or [] if isinstance(g, dict) and g.get("noms")]
        return best(title, [([n.get("text", "") for n in g["noms"]], self.read(g)) for g in games])

    def read(self, game):
        def text(value):
            return html.unescape((value or {}).get("text") or "") if isinstance(value, dict) else ""

        def first(items, key="region", wanted=None):
            ranked = self.by_region(items, key, wanted) if wanted else self.by_region(items, key)
            return text(ranked[0]) if ranked else ""

        english = ("en", "us", "wor")
        genres = [first(genre.get("noms"), "langue", english) for genre in game.get("genres") or []]
        found = {"desc": first(game.get("synopsis"), "langue", english), "rating": share(text(game.get("note")), 20),
                 "releasedate": date(first(game.get("dates"))), "developer": text(game.get("developpeur")),
                 "publisher": text(game.get("editeur")), "genre": ", ".join(g for g in genres if g),
                 "players": text(game.get("joueurs"))}
        media = self.by_region(game.get("medias"))
        for name, types in (("screenshot", ("ss",)), ("box", ("box-2D",)), ("logo", ("wheel-hd", "wheel")),
                            ("fanart", ("fanart",)), ("video", ("video-normalized", "video"))):
            found[name] = next((m["url"]
                               for kind in types for m in media if m.get("type") == kind and m.get("url")), "")
        return found


class LaunchBox:
    """LaunchBox has no search service. Its whole database is one download, of which only PS5 is kept."""
    KINDS = {"Box - Front": "box", "Box - Front - Reconstructed": "box", "Fanart - Box - Front": "box",
             "Screenshot - Gameplay": "screenshot", "Screenshot - Game Title": "screenshot",
             "Clear Logo": "logo", "Fanart - Background": "fanart"}

    def __init__(self, settings, report, folder):
        self.report, self.index = report, folder / "launchbox-ps5.json"
        self.games = None

    def load(self):
        fresh = self.index.is_file() and time.time() - self.index.stat().st_mtime < 14 * 86400
        if not fresh:
            try:
                self.build()
            except (SiteError, OSError, zipfile.BadZipFile, ET.ParseError, KeyError) as error:
                if not self.index.is_file():
                    raise error if isinstance(error, SiteError) else SiteError(
                        "its database could not be read") from None
        self.games = json.loads(self.index.read_text(encoding="utf-8"))

    def build(self):
        archive = self.index.with_suffix(".zip")
        self.report.message("Downloading the LaunchBox database (about 110 MB, only every two weeks)")
        try:
            download("https://gamesdb.launchbox-app.com/Metadata.zip", archive, self.report)
            self.report.message("Looking up PS5 games in the LaunchBox database")
            games = {}
            with zipfile.ZipFile(archive) as bundle:
                for item in self.records(bundle, {"Game"}):
                    if item.get("Platform") == LAUNCHBOX_PS5 and item.get("DatabaseID"):
                        games[item["DatabaseID"]] = {
                            "names": [item.get("Name", "")], "desc": item.get("Overview", ""),
                            "rating": share(item.get("CommunityRating"), 5),
                            "releasedate": date(item.get("ReleaseDate") or item.get("ReleaseYear")),
                            "developer": item.get("Developer", ""), "publisher": item.get("Publisher", ""),
                            "genre": item.get("Genres", "").replace(";", ", ").replace(",  ", ", "),
                            "players": item.get("MaxPlayers", ""), "pictures": {}}
                order = list(self.KINDS)
                for item in self.records(bundle, {"GameAlternateName", "GameImage"}):
                    game = games.get(item.get("DatabaseID"))
                    if game is None:
                        continue
                    if item.get("AlternateName"):
                        game["names"].append(item["AlternateName"])
                    kind = self.KINDS.get(item.get("Type"))
                    if kind and item.get("FileName"):
                        region = {"World": 0, "North America": 1, "": 2, "Europe": 3}.get(item.get("Region", ""), 4)
                        rank = [order.index(item["Type"]), region]
                        if kind not in game["pictures"] or rank < game["pictures"][kind][0]:
                            game["pictures"][kind] = [rank, item["FileName"]]
        finally:
            archive.unlink(missing_ok=True)
        if not games:
            raise SiteError("its database holds no PS5 games")
        temporary = self.index.with_suffix(".new")
        temporary.write_text(json.dumps(list(games.values())), encoding="utf-8")
        os.replace(temporary, self.index)

    def records(self, bundle, wanted):
        with bundle.open("Metadata.xml") as file:
            events = ET.iterparse(file, events=("start", "end"))
            root, depth = next(events)[1], 0
            for number, (event, item) in enumerate(events):
                if number % 200_000 == 0:
                    self.report.check()
                depth += 1 if event == "start" else -1
                if event == "end" and depth == 0:
                    if item.tag in wanted:
                        yield {child.tag: (child.text or "").strip() for child in item}
                    root.clear()

    def find(self, title):
        if self.games is None:
            self.load()
        game = best(title, [(g["names"], g) for g in self.games])
        if game is None:
            return None
        found = {name: game.get(name, "") for name in DETAILS}
        for kind, (_, name) in game["pictures"].items():
            found[kind] = "https://images.launchbox-app.com/" + urllib.parse.quote(name)
        return found


class IGDB:
    def __init__(self, settings, report, folder):
        self.settings, self.token = settings, None

    def find(self, title):
        s = self.settings
        if self.token is None:
            answer = fetch_json("https://id.twitch.tv/oauth2/token", data=query(
                client_id=s.get("IGDB_ID"), client_secret=s.get("IGDB_SECRET"), grant_type="client_credentials").encode())
            self.token = answer.get("access_token") or ""
            if not self.token:
                raise SiteError("the login was refused")
        words = words_to_search(title).replace("\\", " ").replace('"', " ")
        fields = ("fields name, alternative_names.name, summary, aggregated_rating, rating, genres.name, "
                  "release_dates.date, release_dates.platform, cover.image_id, screenshots.image_id, artworks.image_id, "
                  "involved_companies.developer, involved_companies.publisher, involved_companies.company.name, "
                  "multiplayer_modes.offlinemax;")
        answer = fetch_json("https://api.igdb.com/v4/games",
                            data=f'{fields} search "{words}"; where platforms = ({IGDB_PS5}); limit 20;'.encode(),
                            headers={"Client-ID": s.get("IGDB_ID"), "Authorization": f"Bearer {self.token}",
                                     "Accept": "application/json", "Content-Type": "text/plain"})
        time.sleep(0.3)
        games = [g for g in answer if isinstance(g, dict) and g.get("name")] if isinstance(answer, list) else []
        return best(title, [([g["name"], *(n.get("name", "") for n in g.get("alternative_names") or [])], self.read(g))
                            for g in games])

    @staticmethod
    def read(game):
        def picture(items, size):
            name = next((i["image_id"] for i in items or [] if isinstance(i, dict) and i.get("image_id")), "")
            return f"https://images.igdb.com/igdb/image/upload/{size}/{name}.jpg" if name else ""

        def companies(role):
            return ", ".join(c["company"]["name"] for c in game.get("involved_companies") or []
                             if c.get(role) and (c.get("company") or {}).get("name"))

        dates = [d["date"] for d in game.get("release_dates") or [] if d.get("platform") == IGDB_PS5 and d.get("date")]
        most = max((m.get("offlinemax") or 0 for m in game.get("multiplayer_modes") or []), default=0)
        return {"desc": game.get("summary", ""), "rating": share(game.get("aggregated_rating") or game.get("rating"), 100),
                "releasedate": time.strftime("%Y%m%dT000000", time.gmtime(min(dates))) if dates else "",
                "developer": companies("developer"), "publisher": companies("publisher"),
                "genre": ", ".join(g["name"] for g in game.get("genres") or [] if g.get("name")),
                "players": f"1-{most}" if most > 1 else "", "box": picture([game.get("cover")], "t_cover_big_2x"),
                "screenshot": picture(game.get("screenshots"), "t_1080p"),
                "fanart": picture(game.get("artworks"), "t_1080p")}


class TheGamesDB:
    def __init__(self, settings, report, folder):
        self.key = settings.get("TGDB_KEY")

    def ask(self, path, **values):
        answer = fetch_json(f"https://api.thegamesdb.net/v1/{path}?" + query(apikey=self.key, **values))
        time.sleep(0.5)
        return answer if isinstance(answer, dict) else {}

    def find(self, title):
        answer = self.ask("Games/ByGameName", name=words_to_search(title), fields="players,overview,rating,alternates",
                          include="boxart", **{"filter[platform]": THEGAMESDB_PS5})
        games = [g for g in (answer.get("data") or {}).get("games") or [] if g.get("game_title")]
        game = best(title, [([g["game_title"], *(g.get("alternates") or [])], g) for g in games])
        if game is None:
            return None
        number = str(game["id"])
        found = {"desc": game.get("overview") or "", "releasedate": date(game.get("release_date")),
                 "players": str(game.get("players") or "")}
        boxart = (answer.get("include") or {}).get("boxart") or {}
        self.pictures(found, boxart.get("base_url"), (boxart.get("data") or {}).get(number))
        more = (self.ask("Games/Images", games_id=number).get("data") or {})
        self.pictures(found, more.get("base_url"), (more.get("images") or {}).get(number))
        return found

    @staticmethod
    def pictures(found, bases, items):
        base = (bases or {}).get("original") or (bases or {}).get("large") or ""
        kinds = {"screenshot": "screenshot", "clearlogo": "logo", "fanart": "fanart"}
        for item in items or [] if base else []:
            kind = "box" if item.get("type") == "boxart" and item.get(
                "side") == "front" else kinds.get(item.get("type"))
            if kind and item.get("filename") and not found.get(kind):
                found[kind] = base + urllib.parse.quote(item["filename"])


CLASSES = {"screenscraper": ScreenScraper, "launchbox": LaunchBox, "igdb": IGDB, "thegamesdb": TheGamesDB}


# ----------------------------------------------------------------- downloads

def download(url, target, report):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, open(target, "wb") as file:
            while chunk := response.read(1024 * 1024):
                report.check()
                file.write(chunk)
    except OSError:
        raise SiteError("its database could not be downloaded") from None


def save_media(url, folder, stem):
    """Saves a picture or video under a name that fits what it really is. Returns the file name, or ''."""
    body = fetch(url, limit=MAX_VIDEO if stem.endswith("-video") else MAX_PICTURE, timeout=90)
    extension = (".png" if body.startswith(b"\x89PNG") else ".jpg" if body.startswith(b"\xff\xd8\xff")
                 else ".webp" if body[:4] == b"RIFF" and body[8:12] == b"WEBP" else ".mp4" if body[4:8] == b"ftyp" else "")
    if not extension or (extension == ".mp4") != stem.endswith("-video"):
        return ""
    folder.mkdir(parents=True, exist_ok=True)
    for old in (".png", ".jpg", ".webp", ".mp4"):
        (folder / f"{stem}{old}").unlink(missing_ok=True)
    (folder / f"{stem}{extension}").write_bytes(body)
    return f"{stem}{extension}"


class Scraper:
    def __init__(self, settings, report, folder):
        self.sites = {name: CLASSES[name](settings, report, folder) for name in settings.order()}
        self.videos = settings.get("VIDEOS", "no") == "yes"
        self.report, self.problems = report, {}

    def look_up(self, title):
        """Everything the sites know: {field: [values in site order]}, and the sites that knew the game."""
        found, sources = {}, []
        for name, site in self.sites.items():
            if name in self.problems:
                continue
            self.report.check()
            self.report.message(f"{title}: asking {SITES[name]}")
            try:
                result = site.find(title)
            except SiteError as error:
                if str(error) != "not found":
                    self.problems[name] = str(error)
                continue
            except (KeyError, TypeError, AttributeError, ValueError):
                self.problems[name] = "the site gave an answer that could not be read"
                continue
            if result:
                sources.append(SITES[name])
                for key, value in result.items():
                    if value:
                        found.setdefault(key, []).append(value)
        return found, sources

    def media(self, found, roms, stem, title):
        """Downloads the pictures. Returns {gamelist field: path}."""
        plan = [("image", "image", found.get("screenshot", []) + found.get("box", [])),
                ("thumbnail", "thumb", found.get("box", [])), ("marquee", "marquee", found.get("logo", [])),
                ("fanart", "fanart", found.get("fanart", []))]
        if self.videos:
            plan.append(("video", "video", found.get("video", [])))
        saved = {}
        for field, ending, addresses in plan:
            folder = "videos" if field == "video" else "images"
            for address in addresses:
                self.report.check()
                self.report.message(f"{title}: downloading {field}")
                try:
                    name = save_media(address, roms / folder, f"{stem}-{ending}")
                except SiteError:
                    continue
                if name:
                    saved[field] = f"./{folder}/{name}"
                    break
        return saved
