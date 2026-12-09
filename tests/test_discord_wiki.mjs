import assert from "node:assert/strict";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import plugin from "../integrations/openclaw/index.js";

test("Discord command dispatches authorized requests as literal CLI arguments", async (t) => {
  const dir = await mkdtemp(path.join(tmpdir(), "discord-wiki-tests-"));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const cli = path.join(dir, "fake-cli");
  await writeFile(cli, '#!/usr/bin/env node\nconsole.log(JSON.stringify(process.argv.slice(2)));\nif (process.argv.includes("--save")) console.error("Q&A: local");\n', { mode: 0o700 });
  const config = path.join(dir, "wiki.json");
  let command;
  plugin.register({
    pluginConfig: { executable: cli, wikis: { sample: config } },
    registerCommand(value) { command = value; },
    logger: console,
  });
  const ctx = {
    channel: "discord", senderId: "123", isAuthorizedSender: true,
    config: { commands: { ownerAllowFrom: ["discord:123"] } },
  };
  const question = '--save "literal" $(echo test)\n次の行';
  const run = (args, changes) => command.handler({ ...ctx, args, ...changes });
  assert.equal(command.name, "wiki");
  assert.deepEqual(JSON.parse((await run("ask sample " + question)).text), ["-c", config, "ask", "--", question]);
  const saved = (await run("save sample " + question)).text.split("\n\n");
  assert.match(saved[0], /保存済み/);
  assert.deepEqual(JSON.parse(saved[1]), ["-c", config, "ask", "--save", "--", question]);
  assert.match((await run("ask sample Q", { isAuthorizedSender: false })).text, /権限/);
  assert.match((await run("ask sample Q", { channel: "other" })).text, /権限/);
  assert.match((await run("save sample Q", { senderId: "456" })).text, /所有者/);
  assert.match((await run("save sample Q", { config: { commands: { ownerAllowFrom: ["*"] } } })).text, /所有者/);
  assert.match((await run("ask ../../private Q")).text, /利用できるWiki/);
  assert.match((await run("ask constructor Q")).text, /利用できるWiki/);
  assert.match((await run("ask sample " + "a".repeat(4001))).text, /4000/);
});
