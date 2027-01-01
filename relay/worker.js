// SPDX-License-Identifier: GPL-2.0-or-later
// PS5 on Batocera log relay: turns a log sent from the AnyPS5 converter into an issue on the repository.
// The GitHub key stays here, as a Worker secret, and never in the app.
//
// It also hands out the artwork in the private artwork repository, so the converter can use it without a login:
//   GET /artwork/list         every file in it, as JSON (with an ETag, so an unchanged list costs nothing)
//   GET /artwork/file/<path>  one picture
// and, the same way, the artwork of Switch 2 for Batocera (github.com/rmach89/Switch-2-for-Batocera):
//   GET /switch2/artwork/list, GET /switch2/artwork/file/<path>   (pictures and MP4 videos)
// and takes Switch 2 for Batocera's logs too (POST / with X-Switch2-Batocera: log-1), as issues on its repository,
//   GET /switch2/ready says whether it takes them,
// and Switch for Batocera's (POST / with X-Switch-Batocera: log-1), as issues on github.com/rmach89/switch_bua;
//   GET /switch/ready says whether it takes them,
// and Xenia Manager's (POST / with X-Xenia-Manager: log-1), as issues on github.com/rmach89/xenia-manager-es;
//   GET /xenia-manager/ready says whether it takes them,
// and TPak2Game's (POST / with X-Transfer-Pak: log-1), as issues on its repository,
// and Amazon Luna for Batocera's (POST / with X-Amazon-Luna: log-1), as issues on
// github.com/rmach89/luna-batocera-hippos;
//   GET /amazon-luna/ready says whether it takes them,
// and GeForce NOW for Batocera's (POST / with X-GeForce-NOW: log-1), as issues on
// github.com/rmach89/gfn-bato-hipp;
//   GET /geforce-now/ready says whether it takes them,
// and Xbox Cloud Gaming for Batocera's (POST / with X-Xbox-Cloud-Gaming: log-1), as issues on
// github.com/rmach89/xcloud-batocera-hippos;
//   GET /xbox-cloud-gaming/ready says whether it takes them,
// and 8BitBato's (POST / with X-8BitBato: log-1), as issues on github.com/rmach89/8BitBato;
//   GET /8bitbato/ready says whether it takes them,
// and Omakasera's (POST / with X-Omakasera: log-1), as issues on github.com/rmach89/Omakasera;
//   GET /omakasera/ready says whether it takes them,
// and hands out Omakasera's splash videos, from the private repository rmach89/batosplash (with X-Omakasera: artwork-1):
//   GET /omakasera/splash/list, GET /omakasera/splash/file/<name>
// and asks ScreenScraper for Switch 2 for Batocera with the add-on's developer login, which stays here:
//   GET /switch2/screenscraper/<page>?<ScreenScraper's own query, without devid, devpassword or softname>
// and the same for the AnyPS5 converter at /ps5/screenscraper/<page> (with X-PS5-Batocera: screenscraper-1),
// which sends a person's own ScreenScraper login, if any, in an Authorization: Basic header
// and for Transfer Pak for Batocera, which gets its cartridge pictures there, at
//   GET /transferpak/screenscraper/<page>   (with X-Transfer-Pak: screenscraper-1)
// with the pictures that ScreenScraper lacks from the private repository rmach89/tpak2game-artwork, at
//   GET /transferpak/artwork/list, GET /transferpak/artwork/file/<path>   (with X-Transfer-Pak: artwork-1)
// and asks TheGamesDB for the AnyPS5 converter with the add-on's API key, which stays here:
//   GET /ps5/thegamesdb/<path>?<TheGamesDB's own query, without apikey>   (with X-PS5-Batocera: thegamesdb-1)
// and IGDB and RAWG the same way, with the add-on's keys:
//   POST /ps5/igdb/games   <IGDB's own query>                             (with X-PS5-Batocera: igdb-1)
//   GET /ps5/rawg/<path>?<RAWG's own query, without key>                  (with X-PS5-Batocera: rawg-1)
// and the same three for Switch 2 for Batocera at /switch2/thegamesdb/, /switch2/igdb/ and /switch2/rawg/ (with
// X-Switch2-Batocera), which may also ask for each site's console list (Platforms, platforms)
// Picture addresses in its answers are rewritten to come back through here, because ScreenScraper puts the
// developer login in each of them.
//
// Settings (Workers > this worker > Settings > Variables and Secrets):
//   GITHUB_TOKEN        secret: a fine-grained token with Issues "Read and write" on the repository, and
//                       Contents "Read-only" on the artwork repository
//   REPOSITORY          text, optional: where the AnyPS5 converter's logs go, rmach89/ps5bato when not set
//   ARTWORK_REPOSITORY  text, optional: the artwork repository, rmach89/ps5bato-artwork when not set
//   SWITCH2_ARTWORK_REPOSITORY  text, optional: Switch 2 artwork, rmach89/switch2artwork when not set
//                       (give GITHUB_TOKEN Contents "Read-only" on it too)
//   TPAK_ARTWORK_REPOSITORY  text, optional: TPak2Game's artwork, rmach89/tpak2game-artwork when not set
//                       (give GITHUB_TOKEN Contents "Read-only" on it too)
//   SWITCH2_REPOSITORY  text, optional: where Switch 2 logs go, rmach89/Switch-2-for-Batocera when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   SWITCH_REPOSITORY   text, optional: where Switch for Batocera's logs go, rmach89/switch_bua when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   XENIA_REPOSITORY    text, optional: where Xenia Manager's logs go, rmach89/xenia-manager-es when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   TPAK_REPOSITORY     text, optional: where TPak2Game's reports go, rmach89/TPak2Game when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   LUNA_REPOSITORY     text, optional: where Amazon Luna's logs go, rmach89/luna-batocera-hippos when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   GFN_REPOSITORY      text, optional: where GeForce NOW's logs go, rmach89/gfn-bato-hipp when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   XCLOUD_REPOSITORY   text, optional: where Xbox Cloud Gaming's logs go, rmach89/xcloud-batocera-hippos when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   EIGHTBITBATO_REPOSITORY  text, optional: where 8BitBato's reports go, rmach89/8BitBato when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   OMAKASERA_REPOSITORY  text, optional: where Omakasera's reports go, rmach89/Omakasera when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
//   SPLASH_REPOSITORY   text, optional: Omakasera's splash videos, rmach89/batosplash when not set
//                       (give GITHUB_TOKEN Contents "Read-only" on it too)
//   SS_DEVID            secret, optional: ScreenScraper developer ID (without it, /switch2/screenscraper/ is off)
//   SS_DEVPASSWORD      secret: ScreenScraper developer password
//   SS_SOFTNAME         text, optional: the software name sent to ScreenScraper, switch2bato when not set
//   SS_PS5_SOFTNAME     text, optional: the same for the AnyPS5 converter, ps5bato when not set
//   SS_TPAK_SOFTNAME    text, optional: the same for Transfer Pak for Batocera, transferpak when not set
//   SS_LIMIT            optional rate limiting binding: limits each computer's ScreenScraper requests
//   TGDB_KEY            secret, optional: TheGamesDB API key (without it, /ps5/thegamesdb/ is off)
//   IGDB_ID             secret, optional: Twitch client ID for IGDB (without it, /ps5/igdb/ is off)
//   IGDB_SECRET         secret: Twitch client secret for IGDB
//   RAWG_KEY            secret, optional: RAWG API key (without it, /ps5/rawg/ is off)
//   LIMITS        optional KV namespace binding: limits each computer to 5 logs a day

const MAX_BODY = 60000; // GitHub allows 65536 characters in an issue
const PER_DAY = 5;

function answer(data, status = 200) {
  return new Response(JSON.stringify(data), {status, headers: {"Content-Type": "application/json"}});
}

// no @mentions or links that ping people, and no way out of the code block
function plain(text, limit) {
  return String(text ?? "").replace(/@/g, "@\u200b").slice(0, limit);
}

function block(text) {
  return "~~~~text\n" + String(text ?? "").replace(/^~{3,}/gm, "~~") + "\n~~~~";
}

const PICTURE = /^[A-Za-z0-9_-]+\/[A-Za-z0-9_.-]+\.(png|jpe?g|webp)$/i;
const TYPES = {png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", mp4: "video/mp4"};

// each artwork collection: where it is served, who may ask, which repository, and which files
const COLLECTIONS = {
  ps5: {prefix: "/artwork/", header: "X-PS5-Batocera", who: "the AnyPS5 converter", pattern: PICTURE,
        repository: env => env.ARTWORK_REPOSITORY || "rmach89/ps5bato-artwork"},
  // Switch 2 folders are named after the game's title (with spaces) or its title ID
  switch2: {prefix: "/switch2/artwork/", header: "X-Switch2-Batocera", who: "Switch 2 for Batocera",
            pattern: /^[A-Za-z0-9 _.,'&!()+-]+\/[A-Za-z0-9_.-]+\.(png|jpe?g|webp|mp4)$/i,
            repository: env => env.SWITCH2_ARTWORK_REPOSITORY || "rmach89/switch2artwork"},
  // TPak2Game's cartridge pictures: a folder per console, then one per game, named after its title
  transferpak: {prefix: "/transferpak/artwork/", header: "X-Transfer-Pak", who: "TPak2Game",
                pattern: /^(n64|gb|gbc)\/(?!\.)[A-Za-z0-9 _.,'&!()+-]+\/[A-Za-z0-9_-]+\.(png|jpe?g)$/i,
                repository: env => env.TPAK_ARTWORK_REPOSITORY || "rmach89/tpak2game-artwork"},
  // Omakasera's splash videos, all in the top folder. They're up to 76 MB, so each goes straight through instead of into
  // the cache, and the list says how big each one is and its SHA, for the app to check
  splash: {prefix: "/omakasera/splash/", header: "X-Omakasera", who: "Omakasera", pattern: /^[^\/\\.][^\/\\]*\.mp4$/i, videos: true,
           repository: env => env.SPLASH_REPOSITORY || "rmach89/batosplash"},
};

function collection(pathname) {
  return Object.values(COLLECTIONS).find(c => pathname === c.prefix + "list" || pathname.startsWith(c.prefix + "file/"));
}

function github(env, repository, path, accept = "application/vnd.github+json") {
  return fetch(`https://api.github.com/repos/${repository}/${path}`, {
    headers: {"Authorization": `Bearer ${env.GITHUB_TOKEN}`, "Accept": accept,
              "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ps5bato-log-relay"},
  });
}

async function artwork(request, env, url, context, art) {
  // only the add-on asks for artwork; a browser or another program is turned away
  if (request.headers.get(art.header) !== "artwork-1") {
    return answer({error: `This address only gives artwork to ${art.who}.`}, 403);
  }
  const repository = art.repository(env);
  if (!env.GITHUB_TOKEN) {
    return answer({error: "The relay is not set up yet."}, 503);
  }
  const cache = caches.default;
  const kept = await cache.match(request.url);
  if (url.pathname === art.prefix + "list") {
    let list = kept;
    if (!list) {
      const reply = await github(env, repository, "git/trees/main?recursive=1");
      if (reply.status === 404 || reply.status === 409) {
        list = answer({files: [], version: "empty", ...(art.videos ? {items: []} : {})});  // no artwork yet
      } else if (!reply.ok) {
        return answer({error: `GitHub did not give the artwork list (error ${reply.status}).`}, 502);
      } else {
        const tree = await reply.json();
        const found = (tree.tree || []).filter(item => item.type === "blob" && art.pattern.test(item.path));
        const files = found.map(item => item.path);
        list = answer({files, version: tree.sha || "",
                       ...(art.videos ? {items: found.map(({path, size, sha}) => ({path, size, sha}))} : {})});
      }
      list = new Response(list.body, list);
      list.headers.set("Cache-Control", "public, max-age=600");
      context.waitUntil(cache.put(request.url, list.clone()));
    }
    const data = await list.clone().json();
    const tag = `"${data.version}"`;
    if (request.headers.get("If-None-Match") === tag) {
      return new Response(null, {status: 304, headers: {"ETag": tag}});
    }
    const reply = new Response(list.body, list);
    reply.headers.set("ETag", tag);
    return reply;
  }
  const path = decodeURIComponent(url.pathname.slice((art.prefix + "file/").length));
  if (!art.pattern.test(path)) {
    return answer({error: "Not a picture in the artwork repository."}, 404);
  }
  if (kept) {
    return kept;
  }
  const reply = await github(env, repository, "contents/" + path.split("/").map(encodeURIComponent).join("/"),
                             "application/vnd.github.raw");
  if (!reply.ok) {
    return answer({error: "That picture is not there."}, reply.status === 404 ? 404 : 502);
  }
  const picture = new Response(reply.body, {headers: {
    "Content-Type": TYPES[path.split(".").pop().toLowerCase()], "Cache-Control": "public, max-age=86400"}});
  if (art.videos) {
    return picture;
  }
  context.waitUntil(cache.put(request.url, picture.clone()));
  return picture;
}

// ScreenScraper pages the add-on may ask for, and those that are pictures, videos or manuals
const SS_PAGES = new Set(["systemesListe.php", "jeuRecherche.php", "jeuInfos.php", "mediaJeu.php",
                          "mediaVideoJeu.php", "mediaManuelJeu.php"]);
const SS_MEDIA = new Set(["mediaJeu.php", "mediaVideoJeu.php", "mediaManuelJeu.php"]);
// each app that may ask ScreenScraper through here: its address, the header it sends, its software name
const SS_APPS = [
  {prefix: "/switch2/screenscraper/", header: "X-Switch2-Batocera", who: "Switch 2 for Batocera",
   softname: env => env.SS_SOFTNAME || "switch2bato"},
  {prefix: "/ps5/screenscraper/", header: "X-PS5-Batocera", who: "the AnyPS5 converter",
   softname: env => env.SS_PS5_SOFTNAME || "ps5bato"},
  {prefix: "/transferpak/screenscraper/", header: "X-Transfer-Pak", who: "Transfer Pak for Batocera",
   softname: env => env.SS_TPAK_SOFTNAME || "transferpak"},
];

function ssApp(pathname) {
  return SS_APPS.find(app => pathname.startsWith(app.prefix));
}
const SS_LOGIN = ["devid", "devpassword", "softname"];
const SS_USER = ["ssid", "sspassword"];

function personalLogin(request) {
  const [kind, value] = (request.headers.get("Authorization") || "").split(" ");
  if (kind !== "Basic" || !value) return null;
  try {
    const text = new TextDecoder().decode(Uint8Array.from(atob(value), c => c.charCodeAt(0)));
    const colon = text.indexOf(":");
    return colon > 0 && colon < text.length - 1 ? {user: text.slice(0, colon), password: text.slice(colon + 1)} : null;
  } catch (error) {
    return null;
  }
}

async function screenscraper(request, env, url, context, app) {
  const SS_PREFIX = app.prefix;
  if (request.headers.get(app.header) !== "screenscraper-1") {
    return answer({error: `This address only answers ${app.who}.`}, 403);
  }
  if (!env.SS_DEVID || !env.SS_DEVPASSWORD) {
    return answer({error: "ScreenScraper is not set up on this relay."}, 503);
  }
  const page = url.pathname.slice(SS_PREFIX.length);
  if (!SS_PAGES.has(page)) {
    return answer({error: "Not a ScreenScraper page the add-on uses."}, 404);
  }
  if (env.SS_LIMIT) {
    const {success} = await env.SS_LIMIT.limit({key: request.headers.get("CF-Connecting-IP") || "unknown"});
    if (!success) {
      return answer({error: "Too many requests, try again later."}, 429);
    }
  }
  // what was asked, without any login: the add-on's is added below, the person's own is passed on
  const asked = new URLSearchParams(url.search);
  SS_LOGIN.forEach(name => asked.delete(name));
  // the person's own login comes in the Authorization header, which stays out of addresses and so out of any log;
  // older versions of the add-on put it in the address
  const own = personalLogin(request);
  if (own) {
    asked.set("ssid", own.user);
    asked.set("sspassword", own.password);
  }
  const personal = SS_USER.some(name => asked.get(name));
  const shared = new URLSearchParams(asked);
  SS_USER.forEach(name => shared.delete(name));
  // pictures are the same for everyone; searches are shared only when no personal login came with them
  const media = SS_MEDIA.has(page);
  const cacheKey = new Request(`${url.origin}${SS_PREFIX}${page}?${shared}`);
  const cache = caches.default;
  if (media || !personal) {
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  }
  const upstream = new URLSearchParams(asked);
  upstream.set("devid", env.SS_DEVID);
  upstream.set("devpassword", env.SS_DEVPASSWORD);
  upstream.set("softname", app.softname(env));
  const reply = await fetch(`https://api.screenscraper.fr/api2/${page}?${upstream}`, {
    headers: {"User-Agent": `${app.softname(env)}-relay`},
  });
  if (!reply.ok) {
    // ScreenScraper's own codes (430 and 431: today's limit) reach the add-on as they are
    return new Response(await reply.text(), {status: reply.status, headers: {"Content-Type": "text/plain"}});
  }
  let result;
  if (media) {
    result = new Response(reply.body, {headers: {
      "Content-Type": reply.headers.get("Content-Type") || "application/octet-stream",
      "Cache-Control": "public, max-age=2592000",
    }});
  } else {
    let text = await reply.text();
    // picture addresses come back through here, without the developer login
    text = text.replace(/https?:(?:\\?\/){2}[a-z0-9.-]*screenscraper\.fr(?:\\?\/)api2(?:\\?\/)(media(?:Video|Manuel)?Jeu\.php)\?([^"\s]*)/gi,
      (whole, mediaPage, query) => {
        const values = new URLSearchParams(query.replace(/\\\//g, "/").replace(/&amp;/g, "&"));
        [...SS_LOGIN, ...SS_USER].forEach(name => values.delete(name));
        return `${url.origin}${SS_PREFIX}${mediaPage}?${values}`.replace(/\//g, "\\/");
      });
    // and the login never leaves here in any other form
    for (const secret of [env.SS_DEVID, env.SS_DEVPASSWORD]) {
      text = text.split(secret).join("[hidden]");
    }
    result = new Response(text, {headers: {"Content-Type": "application/json", "Cache-Control": "public, max-age=604800"}});
  }
  if (media || !personal) {
    context.waitUntil(cache.put(cacheKey, result.clone()));
  }
  return result;
}

// the apps that may use the relay's TheGamesDB, IGDB and RAWG keys, and the pages each may ask for: Switch 2 for
// Batocera also asks each site for its list of consoles, to find the Switch 2 on it
const SITE_APPS = [
  {app: "ps5", header: "X-PS5-Batocera", who: "the AnyPS5 converter",
   thegamesdb: new Set(["Games/ByGameName", "Games/Images"]), igdb: new Set(["games"]),
   rawg: /^games(\/\d+(\/screenshots)?)?$/},
  {app: "switch2", header: "X-Switch2-Batocera", who: "Switch 2 for Batocera",
   thegamesdb: new Set(["Games/ByGameName", "Games/Images", "Platforms"]), igdb: new Set(["games", "platforms"]),
   rawg: /^(games(\/\d+(\/screenshots)?)?|platforms)$/},
];

function siteApp(pathname, site) {
  return SITE_APPS.find(app => pathname.startsWith(`/${app.app}/${site}/`));
}

async function thegamesdb(request, env, url, context, app) {
  const TGDB_PREFIX = `/${app.app}/thegamesdb/`;
  if (request.headers.get(app.header) !== "thegamesdb-1") {
    return answer({error: `This address only answers ${app.who}.`}, 403);
  }
  if (!env.TGDB_KEY) {
    return answer({error: "TheGamesDB is not set up on this relay."}, 503);
  }
  const path = url.pathname.slice(TGDB_PREFIX.length);
  if (!app.thegamesdb.has(path)) {
    return answer({error: "Not a TheGamesDB page the add-on uses."}, 404);
  }
  const asked = new URLSearchParams(url.search);
  asked.delete("apikey");
  asked.sort();
  // the same search from everyone is asked once a week, which saves the key's monthly allowance
  const cacheKey = new Request(`${url.origin}${TGDB_PREFIX}${path}?${asked}`);
  const cached = await caches.default.match(cacheKey);
  if (cached) return cached;
  const upstream = new URLSearchParams(asked);
  upstream.set("apikey", env.TGDB_KEY);
  const reply = await fetch(`https://api.thegamesdb.net/v1/${path}?${upstream}`, {
    headers: {"User-Agent": "batocera-addons-relay"},
  });
  let text = (await reply.text()).split(env.TGDB_KEY).join("[hidden]");
  if (!reply.ok) {
    return new Response(text, {status: reply.status, headers: {"Content-Type": "text/plain"}});
  }
  // how much of the key's allowance is left is not the app's business
  try {
    const data = JSON.parse(text);
    delete data.remaining_monthly_allowance;
    delete data.extra_allowance;
    delete data.allowance_refresh_timer;
    text = JSON.stringify(data);
  } catch (error) {
    return answer({error: "TheGamesDB gave an answer that could not be read."}, 502);
  }
  const result = new Response(text, {headers: {"Content-Type": "application/json", "Cache-Control": "public, max-age=604800"}});
  context.waitUntil(caches.default.put(cacheKey, result.clone()));
  return result;
}

// IGDB needs a Twitch token, which lasts about two months: it is kept in the cache and fetched again when it runs out
async function igdbToken(env, url, fresh) {
  const key = new Request(`${url.origin}/ps5/igdb/.token`);
  if (!fresh) {
    const cached = await caches.default.match(key);
    if (cached) return cached.text();
  }
  const reply = await fetch("https://id.twitch.tv/oauth2/token?" + new URLSearchParams({
    client_id: env.IGDB_ID, client_secret: env.IGDB_SECRET, grant_type: "client_credentials"}), {method: "POST"});
  const data = await reply.json().catch(() => ({}));
  if (!data.access_token) return "";
  const lasts = Math.max(60, (data.expires_in || 3600) - 86400);
  await caches.default.put(key, new Response(data.access_token, {headers: {"Cache-Control": `max-age=${lasts}`}}));
  return data.access_token;
}

async function igdb(request, env, url, context, app) {
  if (request.headers.get(app.header) !== "igdb-1") {
    return answer({error: `This address only answers ${app.who}.`}, 403);
  }
  if (!env.IGDB_ID || !env.IGDB_SECRET) {
    return answer({error: "IGDB is not set up on this relay."}, 503);
  }
  const endpoint = url.pathname.slice(`/${app.app}/igdb/`.length);
  if (!app.igdb.has(endpoint)) {
    return answer({error: "Not an IGDB page the add-on uses."}, 404);
  }
  const body = await request.text();
  if (body.length > 4000) {
    return answer({error: "The query is too long."}, 413);
  }
  // the same search from everyone is asked once a week
  const digest = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(body)))]
    .map(b => b.toString(16).padStart(2, "0")).join("");
  const cacheKey = new Request(`${url.origin}/${app.app}/igdb/${endpoint}?q=${digest}`);
  const cached = await caches.default.match(cacheKey);
  if (cached) return cached;
  let reply;
  for (const fresh of [false, true]) {
    const token = await igdbToken(env, url, fresh);
    if (!token) return answer({error: "IGDB refused the relay's login."}, 502);
    reply = await fetch(`https://api.igdb.com/v4/${endpoint}`, {method: "POST", body, headers: {
      "Client-ID": env.IGDB_ID, "Authorization": `Bearer ${token}`, "Accept": "application/json",
      "Content-Type": "text/plain"}});
    if (reply.status !== 401) break;
  }
  const text = (await reply.text()).split(env.IGDB_ID).join("[hidden]");
  if (!reply.ok) {
    return new Response(text, {status: reply.status, headers: {"Content-Type": "text/plain"}});
  }
  const result = new Response(text, {headers: {"Content-Type": "application/json", "Cache-Control": "public, max-age=604800"}});
  context.waitUntil(caches.default.put(cacheKey, result.clone()));
  return result;
}

async function rawg(request, env, url, context, app) {
  const RAWG_PREFIX = `/${app.app}/rawg/`;
  if (request.headers.get(app.header) !== "rawg-1") {
    return answer({error: `This address only answers ${app.who}.`}, 403);
  }
  if (!env.RAWG_KEY) {
    return answer({error: "RAWG is not set up on this relay."}, 503);
  }
  const path = url.pathname.slice(RAWG_PREFIX.length);
  if (!app.rawg.test(path)) {
    return answer({error: "Not a RAWG page the add-on uses."}, 404);
  }
  const asked = new URLSearchParams(url.search);
  asked.delete("key");
  asked.sort();
  const cacheKey = new Request(`${url.origin}${RAWG_PREFIX}${path}?${asked}`);
  const cached = await caches.default.match(cacheKey);
  if (cached) return cached;
  const upstream = new URLSearchParams(asked);
  upstream.set("key", env.RAWG_KEY);
  const reply = await fetch(`https://api.rawg.io/api/${path}?${upstream}`, {headers: {"User-Agent": "batocera-addons-relay"}});
  // its "next page" addresses carry the key
  const text = (await reply.text()).split(env.RAWG_KEY).join("[hidden]");
  if (!reply.ok) {
    return new Response(text, {status: reply.status, headers: {"Content-Type": "text/plain"}});
  }
  const result = new Response(text, {headers: {"Content-Type": "application/json", "Cache-Control": "public, max-age=604800"}});
  context.waitUntil(caches.default.put(cacheKey, result.clone()));
  return result;
}

export default {
  async fetch(request, env, context) {
    const url = new URL(request.url);
    const ss = request.method === "GET" ? ssApp(url.pathname) : undefined;
    if (ss) {
      return screenscraper(request, env, url, context, ss);
    }
    const tgdb = request.method === "GET" ? siteApp(url.pathname, "thegamesdb") : undefined;
    if (tgdb) {
      return thegamesdb(request, env, url, context, tgdb);
    }
    const rawgApp = request.method === "GET" ? siteApp(url.pathname, "rawg") : undefined;
    if (rawgApp) {
      return rawg(request, env, url, context, rawgApp);
    }
    const igdbApp = request.method === "POST" ? siteApp(url.pathname, "igdb") : undefined;
    if (igdbApp) {
      return igdb(request, env, url, context, igdbApp);
    }
    const art = request.method === "GET" ? collection(url.pathname) : undefined;
    if (art) {
      return artwork(request, env, url, context, art);
    }
    if (request.method === "GET" && url.pathname === "/switch2/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/switch/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/xenia-manager/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/amazon-luna/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/geforce-now/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/xbox-cloud-gaming/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/8bitbato/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method === "GET" && url.pathname === "/omakasera/ready") {
      return answer({ready: Boolean(env.GITHUB_TOKEN)});
    }
    if (request.method !== "POST") {
      return new Response("PS5 on Batocera log relay. The AnyPS5 converter sends logs here.\n");
    }
    // which app sent the log decides where it goes
    const app = request.headers.get("X-Switch-Batocera") === "log-1"
      ? {repository: env.SWITCH_REPOSITORY || "rmach89/switch_bua", from: "Switch Manager", key: "switch:"}
      : request.headers.get("X-Switch2-Batocera") === "log-1"
      ? {repository: env.SWITCH2_REPOSITORY || "rmach89/Switch-2-for-Batocera", from: "Switch 2 Manager", key: "switch2:"}
      : request.headers.get("X-PS5-Batocera") === "log-1"
        ? {repository: env.REPOSITORY || "rmach89/ps5bato", from: "the AnyPS5 converter", key: ""}
        : request.headers.get("X-Xenia-Manager") === "log-1"
          ? {repository: env.XENIA_REPOSITORY || "rmach89/xenia-manager-es", from: "Xenia Manager", key: "xenia:"}
          : request.headers.get("X-Transfer-Pak") === "log-1"
            ? {repository: env.TPAK_REPOSITORY || "rmach89/TPak2Game", from: "TPak2Game", key: "tpak:"}
            : request.headers.get("X-Amazon-Luna") === "log-1"
              ? {repository: env.LUNA_REPOSITORY || "rmach89/luna-batocera-hippos", from: "Amazon Luna for Batocera", key: "luna:"}
              : request.headers.get("X-GeForce-NOW") === "log-1"
                ? {repository: env.GFN_REPOSITORY || "rmach89/gfn-bato-hipp", from: "GeForce NOW for Batocera", key: "gfn:"}
                : request.headers.get("X-Xbox-Cloud-Gaming") === "log-1"
                  ? {repository: env.XCLOUD_REPOSITORY || "rmach89/xcloud-batocera-hippos", from: "Xbox Cloud Gaming for Batocera", key: "xcloud:"}
                  : request.headers.get("X-8BitBato") === "log-1"
                    ? {repository: env.EIGHTBITBATO_REPOSITORY || "rmach89/8BitBato", from: "8BitBato", key: "8bitbato:"}
                    : request.headers.get("X-Omakasera") === "log-1"
                      ? {repository: env.OMAKASERA_REPOSITORY || "rmach89/Omakasera", from: "Omakasera", key: "omakasera:"}
                      : null;
    if (!app) {
      return answer({error: "This address only takes logs from the AnyPS5 converter, Switch Manager, Switch 2 Manager, Xenia Manager, TPak2Game, Amazon Luna, GeForce NOW, Xbox Cloud Gaming, 8BitBato and Omakasera."}, 403);
    }
    if (!env.GITHUB_TOKEN || !app.repository) {
      return answer({error: "The relay is not set up yet."}, 503);
    }
    if (Number(request.headers.get("Content-Length") || 0) > 200000) {
      return answer({error: "The log is too large."}, 413);
    }
    if (env.LIMITS) {
      const key = app.key + "ip:" + (request.headers.get("CF-Connecting-IP") || "unknown");
      const sent = parseInt(await env.LIMITS.get(key) || "0", 10);
      if (sent >= PER_DAY) {
        return answer({error: `Only ${PER_DAY} logs a day can be sent from one computer. Try again tomorrow.`}, 429);
      }
      await env.LIMITS.put(key, String(sent + 1), {expirationTtl: 86400});
    }
    let data;
    try {
      data = await request.json();
    } catch {
      return answer({error: "The log could not be read."}, 400);
    }
    const what = plain(data.what, 2000).trim() || "(nothing written)";
    const summary = plain(data.summary, 80).replace(/\s+/g, " ").trim() || "a problem";
    let body = `**What happened**\n\n${what.split("\n").map(line => "> " + line).join("\n")}\n\n` +
      `**This computer**\n\n${block(plain(data.system, 4000))}\n\n`;
    for (const log of Array.isArray(data.logs) ? data.logs.slice(0, 6) : []) {
      const part = `<details><summary>${plain(log.name, 60).replace(/[<>]/g, "")}</summary>\n\n` +
        `${block(log.text)}\n\n</details>\n\n`;
      if (body.length + part.length > MAX_BODY) {
        break;
      }
      body += part;
    }
    body += `_Sent from ${app.from}._`;
    const reply = await fetch(`https://api.github.com/repos/${app.repository}/issues`, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ps5bato-log-relay",
      },
      body: JSON.stringify({title: `[Log] ${summary}`, body}),
    });
    if (!reply.ok) {
      return answer({error: `GitHub did not take the log (error ${reply.status}).`}, 502);
    }
    const issue = await reply.json();
    return answer({number: issue.number, url: issue.html_url});
  },
};
