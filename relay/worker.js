// SPDX-License-Identifier: GPL-2.0-or-later
// PS5 on Batocera log relay: turns a log sent from the AnyPS5 converter into an issue on the repository.
// The GitHub key stays here, as a Worker secret, and never in the app.
//
// It also hands out the artwork in the private artwork repository, so the converter can use it without a login:
//   GET /artwork/list         every file in it, as JSON (with an ETag, so an unchanged list costs nothing)
//   GET /artwork/file/<path>  one picture
//
// Settings (Workers > this worker > Settings > Variables and Secrets):
//   GITHUB_TOKEN        secret: a fine-grained token with Issues "Read and write" on the repository, and
//                       Contents "Read-only" on the artwork repository
//   REPOSITORY          text: owner/name, for example rmach89/ps5bato
//   ARTWORK_REPOSITORY  text, optional: the artwork repository, rmach89/ps5bato-artwork when not set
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
const TYPES = {png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp"};

function github(env, path, accept = "application/vnd.github+json") {
  return fetch(`https://api.github.com/repos/${env.ARTWORK_REPOSITORY || "rmach89/ps5bato-artwork"}/${path}`, {
    headers: {"Authorization": `Bearer ${env.GITHUB_TOKEN}`, "Accept": accept,
              "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ps5bato-log-relay"},
  });
}

async function artwork(request, env, url, context) {
  // only the AnyPS5 converter asks for artwork; a browser or another program is turned away
  if (request.headers.get("X-PS5-Batocera") !== "artwork-1") {
    return answer({error: "This address only gives artwork to the AnyPS5 converter."}, 403);
  }
  if (!env.GITHUB_TOKEN) {
    return answer({error: "The relay is not set up yet."}, 503);
  }
  const cache = caches.default;
  const kept = await cache.match(request.url);
  if (url.pathname === "/artwork/list") {
    let list = kept;
    if (!list) {
      const reply = await github(env, "git/trees/main?recursive=1");
      if (reply.status === 404 || reply.status === 409) {
        list = answer({files: [], version: "empty"});  // no artwork yet
      } else if (!reply.ok) {
        return answer({error: `GitHub did not give the artwork list (error ${reply.status}).`}, 502);
      } else {
        const tree = await reply.json();
        const files = (tree.tree || []).filter(item => item.type === "blob" && PICTURE.test(item.path))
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
  const path = decodeURIComponent(url.pathname.slice("/artwork/file/".length));
  if (!PICTURE.test(path)) {
    return answer({error: "Not a picture in the artwork repository."}, 404);
  }
  if (kept) {
    return kept;
  }
  const reply = await github(env, "contents/" + path.split("/").map(encodeURIComponent).join("/"),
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
    if (request.method === "GET" && (url.pathname === "/artwork/list" || url.pathname.startsWith("/artwork/file/"))) {
      return artwork(request, env, url, context);
    }
    if (request.method !== "POST") {
      return new Response("PS5 on Batocera log relay. The AnyPS5 converter sends logs here.\n");
    }
    if (request.headers.get("X-PS5-Batocera") !== "log-1") {
      return answer({error: "This address only takes logs from the AnyPS5 converter."}, 403);
    }
    if (!env.GITHUB_TOKEN || !env.REPOSITORY) {
      return answer({error: "The relay is not set up yet."}, 503);
    }
    if (Number(request.headers.get("Content-Length") || 0) > 200000) {
      return answer({error: "The log is too large."}, 413);
    }
    if (env.LIMITS) {
      const key = "ip:" + (request.headers.get("CF-Connecting-IP") || "unknown");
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
    body += "_Sent from the AnyPS5 converter._";
    const reply = await fetch(`https://api.github.com/repos/${env.REPOSITORY}/issues`, {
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
