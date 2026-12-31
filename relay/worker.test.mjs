// SPDX-License-Identifier: GPL-2.0-or-later
// Run with: node --test relay/worker.test.mjs   GitHub is replaced by a stand-in, so nothing is sent.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";

const source = readFileSync(new URL("./worker.js", import.meta.url));
const worker = (await import("data:text/javascript;base64," + source.toString("base64"))).default;

const APPS = [
  ["X-PS5-Batocera", "rmach89/ps5bato", "the AnyPS5 converter", ""],
  ["X-Switch2-Batocera", "rmach89/Switch-2-for-Batocera", "Switch 2 Manager", "switch2:"],
  ["X-Xenia-Manager", "rmach89/xenia-manager-es", "Xenia Manager", "xenia:"],
  ["X-Transfer-Pak", "rmach89/TPak2Game", "TPak2Game", "tpak:"],
  ["X-Amazon-Luna", "rmach89/luna-batocera-hippos", "Amazon Luna for Batocera", "luna:"],
  ["X-GeForce-NOW", "rmach89/gfn-bato-hipp", "GeForce NOW for Batocera", "gfn:"],
  ["X-Xbox-Cloud-Gaming", "rmach89/xcloud-batocera-hippos", "Xbox Cloud Gaming for Batocera", "xcloud:"],
  ["X-8BitBato", "rmach89/8BitBato", "8BitBato", "8bitbato:"],
  ["X-Omakasera", "rmach89/Omakasera", "Omakasera", "omakasera:"],
];

function setup(extra = {}) {
  const kept = new Map(), sent = [];
  globalThis.fetch = async (address, options) => {
    sent.push({address, ...JSON.parse(options.body)});
    return new Response(JSON.stringify({number: 7, html_url: "https://github.com/x/issues/7"}), {status: 201});
  };
  const env = {GITHUB_TOKEN: "t", REPOSITORY: "rmach89/ps5bato",
               LIMITS: {get: async k => kept.get(k) ?? null, put: async (k, v) => void kept.set(k, v)}, ...extra};
  const ask = (path, options) => worker.fetch(new Request("https://relay" + path, options), env, {});
  const report = header => ask("/", {method: "POST", headers: header ? {[header]: "log-1"} : {},
    body: JSON.stringify({summary: "s", what: "w", system: "c", logs: [{name: "a.log", text: "line"}]})});
  return {ask, report, sent, kept};
}

for (const [header, repository, from, key] of APPS) {
  test(`${header} goes to ${repository}`, async () => {
    const {report, sent, kept} = setup();
    assert.deepEqual(await (await report(header)).json(), {number: 7, url: "https://github.com/x/issues/7"});
    assert.equal(sent[0].address, `https://api.github.com/repos/${repository}/issues`);
    assert.match(sent[0].body, new RegExp(`_Sent from ${from}\\._$`));
    assert.deepEqual([...kept.keys()], [key + "ip:unknown"]);
  });
}

test("Omakasera can ask whether reports are taken", async () => {
  assert.deepEqual(await (await setup().ask("/omakasera/ready")).json(), {ready: true});
  assert.deepEqual(await (await setup({GITHUB_TOKEN: ""}).ask("/omakasera/ready")).json(), {ready: false});
});

test("Omakasera has its own limit of 5 a day, and its repository can be moved", async () => {
  const {report, sent} = setup({OMAKASERA_REPOSITORY: "a/b"});
  for (let i = 0; i < 5; i++) assert.equal((await report("X-Omakasera")).status, 200);
  assert.equal((await report("X-Omakasera")).status, 429);
  assert.equal((await report("X-8BitBato")).status, 200);
  assert.equal(sent[0].address, "https://api.github.com/repos/a/b/issues");
});

test("anything else is turned away", async () => {
  const {report, sent} = setup();
  assert.equal((await report()).status, 403);
  assert.equal(sent.length, 0);
});
