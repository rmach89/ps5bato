// SPDX-License-Identifier: GPL-2.0-or-later
// PS5 on Batocera log relay: turns a log sent from the AnyPS5 converter into an issue on the repository.
// The GitHub key stays here, as a Worker secret, and never in the app.
//
// Settings (Workers > this worker > Settings > Variables and Secrets):
//   GITHUB_TOKEN  secret: a fine-grained token with Issues "Read and write" on the repository only
//   REPOSITORY    text: owner/name, for example rmach89/ps5bato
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

export default {
  async fetch(request, env) {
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
