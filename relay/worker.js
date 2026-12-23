// SPDX-License-Identifier: GPL-2.0-or-later
// PS5 on Batocera log relay: turns a log sent from the AnyPS5 converter into an issue on the repository.
// The GitHub key stays here, as a Worker secret, and never in the app.
//
// It also hands out the artwork in the private artwork repository, so the converter can use it without a login:
//   GET /artwork/list         every file in it, as JSON (with an ETag, so an unchanged list costs nothing)
//   GET /artwork/file/<path>  one picture
// and, the same way, the artwork of Switch 2 for Batocera (github.com/rmach89/Switch-2-for-Batocera):
//   GET /switch2/artwork/list, GET /switch2/artwork/file/<path>   (pictures and MP4 videos)
// and takes Switch 2 for Batocera's logs too (POST / with X-Switch2-Batocera: log-1), as issues on its repository.
//
// Settings (Workers > this worker > Settings > Variables and Secrets):
//   GITHUB_TOKEN        secret: a fine-grained token with Issues "Read and write" on the repository, and
//                       Contents "Read-only" on the artwork repository
//   REPOSITORY          text: owner/name, for example rmach89/ps5bato
//   ARTWORK_REPOSITORY  text, optional: the artwork repository, rmach89/ps5bato-artwork when not set
//   SWITCH2_ARTWORK_REPOSITORY  text, optional: Switch 2 artwork, rmach89/switch2artwork when not set
//                       (give GITHUB_TOKEN Contents "Read-only" on it too)
//   SWITCH2_REPOSITORY  text, optional: where Switch 2 logs go, rmach89/Switch-2-for-Batocera when not set
//                       (give GITHUB_TOKEN Issues "Read and write" on it too)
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
        list = answer({files: [], version: "empty"});  // no artwork yet
      } else if (!reply.ok) {
        return answer({error: `GitHub did not give the artwork list (error ${reply.status}).`}, 502);
      } else {
        const tree = await reply.json();
        const files = (tree.tree || []).filter(item => item.type === "blob" && art.pattern.test(item.path))
          .map(item => item.path);
        list = answer({files, version: tree.sha || ""});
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
  context.waitUntil(cache.put(request.url, picture.clone()));
  return picture;
}

export default {
  async fetch(request, env, context) {
    const url = new URL(request.url);
    const art = request.method === "GET" ? collection(url.pathname) : undefined;
    if (art) {
      return artwork(request, env, url, context, art);
    }
    if (request.method !== "POST") {
      return new Response("PS5 on Batocera log relay. The AnyPS5 converter sends logs here.\n");
    }
    // which app sent the log decides where it goes
    const app = request.headers.get("X-Switch2-Batocera") === "log-1"
      ? {repository: env.SWITCH2_REPOSITORY || "rmach89/Switch-2-for-Batocera", from: "Switch 2 Manager", key: "switch2:"}
      : request.headers.get("X-PS5-Batocera") === "log-1"
        ? {repository: env.REPOSITORY, from: "the AnyPS5 converter", key: ""}
        : null;
    if (!app) {
      return answer({error: "This address only takes logs from the AnyPS5 converter and Switch 2 Manager."}, 403);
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
