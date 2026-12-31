import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { mkdir, mkdtemp, readFile, realpath, rm, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"
import test from "node:test"
import { fileURLToPath } from "node:url"
import plugin from "./index.mjs"

const cli = (...args) => JSON.parse(execFileSync(fileURLToPath(new URL("../../stelline", import.meta.url)), args))

async function fixture(t, extra = []) {
  const root = await realpath(await mkdtemp(join(tmpdir(), "working memory ")))
  t.after(() => rm(root, { recursive: true, force: true }))
  const proof = join(root, "proof.md")
  await writeFile(proof, "Evidence")
  cli("init", root, "--memory", "manual")
  cli("handoff", root, "--expect", cli("handoff", root).revision, "--goal", "Internal draft",
    "--progress", "Proof checked", "--next", "Ask owner", "--file", "proof.md",
    "--retain", "Constraint [stop]: No publication.",
    "--retain", "Decision [one]: Proof permission spent.", "--retain", "Protect [one]: always",
    "--retain", "Decision [layout]: Landscape layout.", "--retain", "Recall [layout]: print",
    "--retain", "Decision [current]: Corrected count.", "--retain", "Recall [current]: display",
    "--focus", "display", ...extra)
  const hooks = {}
  const session = { projectID: "p", directory: root }
  await plugin.setup({
    location: { project: { id: "p", directory: root } },
    session: { get: async () => ({ data: session }), hook: async (name, fn) => { hooks[name] = fn } },
  })
  async function run(kind, initial = {}) {
    const event = { sessionID: "test", messages: [], system: [], ...initial }
    await hooks[kind](event)
    return event
  }
  return { root, session, proof, run }
}

test("manual project, nested location, no writes; reminder survives a missing supplement", async t => {
  const { root, session, run } = await fixture(t)
  const home = join(root, "STELLINE-HANDOFF.md")
  const before = await readFile(home)
  session.directory = join(root, "notes")
  await mkdir(session.directory)
  const event = await run("compaction")
  const text = event.messages[0].content[0].text
  assert.ok(Buffer.byteLength(text) <= 2000)
  assert.match(text, /No publication/)
  assert.match(text, /Corrected count/)
  assert.doesNotMatch(text, /Landscape layout/)
  assert.doesNotMatch(JSON.stringify(event.system), /Internal draft/)
  assert.match(event.system[0].text, /absent/)
  const resumed = await run("context")
  assert.match(resumed.system[0].text, /on resume/)
  assert.deepEqual(resumed.messages, [])
  assert.deepEqual(await readFile(home), before)
  await mkdir(join(session.directory, ".git"))
  assert.deepEqual((await run("context")).system, [])
  assert.deepEqual((await run("compaction")).messages, [])
})

test("stale and oversized previews visibly hold, carry guards only and preserve prior results", async t => {
  const warn = t.mock.method(console, "warn", () => {})
  const { proof, run } = await fixture(t)
  await writeFile(proof, "Changed evidence")
  const stale = await run("compaction")
  assert.match(stale.system[0].text, /on hold/)
  const guards = stale.messages[0].content[0].text
  assert.match(guards, /No publication/)
  assert.match(guards, /permission spent/)
  assert.doesNotMatch(guards, /Proof checked|Corrected count/)
  assert.deepEqual((await run("compaction", { result: { summary: "prior" } })).system, [])
  const extra = Array.from({ length: 4 }, (_, i) => ["--retain", `Decision [d${i}]: ${"x".repeat(600)}`]).flat()
  const large = await fixture(t, extra)
  const held = await large.run("compaction")
  assert.match(held.system[0].text, /overflow/)
  assert.doesNotMatch(JSON.stringify(held.messages), /xxx/)
  const broken = await fixture(t)
  await writeFile(join(broken.root, "STELLINE-HANDOFF.md"), "damaged")
  const invalid = await broken.run("compaction")
  assert.deepEqual(invalid.messages, [])
  assert.match(invalid.system[0].text, /unavailable/)
  assert.equal(warn.mock.callCount(), 3)
  for (const { arguments: args } of warn.mock.calls) {
    assert.doesNotMatch(args.join(" "), /proof.md|publication|working memory|Internal draft|damaged/)
  }
})

test("oversize restrictions have a local recovery route bound to the source", async t => {
  t.mock.method(console, "warn", () => {})
  const extra = Array.from({ length: 9 }, (_, i) =>
    ["--retain", `Constraint [c${i}]: Never release exhibit ${i}. ${"雪".repeat(100)}`]).flat()
  const { root, run, proof } = await fixture(t, extra)
  const event = await run("compaction")
  assert.deepEqual(event.messages, [])
  const text = event.system[0].text
  assert.match(text, /compact preview ROOT --working --page/)
  assert.doesNotMatch(text, /exhibit|雪|proof.md|Internal draft/)
  assert.ok(Buffer.byteLength(text) <= 2000)
  let cursor = text.match(/--page ([0-9a-f]{64}:0)/)[1]
  const first = cursor
  const rows = []
  while (cursor) {
    const page = cli("compact", "preview", root, "--working", "--page", cursor, "--budget", "900")
    assert.equal(page.start, rows.length)
    rows.push(...page.rows)
    cursor = page.next
  }
  assert.equal(rows.filter(r => r.startsWith("- Constraint")).length, 10)
  assert.equal(rows.join("\n") + "\n", cli("compact", "preview", root, "--working", "--budget", "12000").summary)
  await writeFile(proof, "Changed")
  assert.throws(() => cli("compact", "preview", root, "--working", "--page", first), { status: 2 })
  const stale = await run("compaction")
  assert.match(stale.system[0].text, /stale evidence/)
  assert.doesNotMatch(stale.system[0].text, /--page/)
  assert.match(stale.system[0].text, /Reopen 11 safeguards locally with compact guards ROOT --cursor/)
  assert.match((await run("context")).system[0].text, /compact guards ROOT/)
})
