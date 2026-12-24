import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";

const root = new URL("./datapack/", import.meta.url);
const read = p => readFileSync(new URL(p, root), "utf8");
const fdir = "data/tlc_pionniers/function/";
const tags = "data/minecraft/tags/function/";
const functions = new Map(readdirSync(new URL(fdir, root)).map(name => [name, read(fdir + name)]));

function validate(meta, hooks, commands) {
  assert.equal(JSON.parse(meta).pack.pack_format, 48);
  for (const k of ["load", "tick"]) {
    assert.deepEqual(JSON.parse(hooks[k]), {values: ["tlc_pionniers:" + k]});
    assert.ok(commands.has(k + ".mcfunction"));
  }
  assert.deepEqual([...commands.keys()].sort(), ["journal", "load", "tick", "vote", "withdraw"].map(k => k + ".mcfunction"));
  const writes = /^scoreboard (?:objectives add tlcp_(?:refuge|fouille|journal|voted|world) (?:dummy|trigger)|players (?:set|add|remove) (?:#(?:refuge|found|votes) tlcp_world|@s tlcp_voted|@a tlcp_(?:refuge|fouille|journal)) [012]|players enable @a tlcp_(?:refuge|fouille|journal))$/;
  for (const [file, contents] of commands) {
    for (const line of contents.trimEnd().split("\n")) {
      const match = /^(.*?) run (.*)$/.exec(line);
      const body = match?.[2] ?? line;
      assert.ok(!match || /^execute (?:if entity @a\[scores=\{tlcp_refuge=1\.\.\}\]|as @a\[scores=\{tlcp_(?:fouille=[12]|journal=1\.\.)\}\](?: (?:if|unless) score (?:#(?:refuge|found) tlcp_world|@s tlcp_voted) matches [01])*|if score #(?:votes|refuge|found) tlcp_world matches (?:2\.\.|[01]))$/.test(match[1]), "unexpected execute context: " + line);
      if (body.startsWith("function ")) {
        const target = /^function tlc_pionniers:([a-z]+)$/.exec(body);
        assert.ok(target && commands.has(target[1] + ".mcfunction"), "missing function: " + body);
        assert.equal(file, "tick.mcfunction");
      } else if (body.startsWith("tellraw @s ")) {
        assert.equal(file, "journal.mcfunction");
        const message = JSON.parse(body.slice("tellraw @s ".length));
        assert.deepEqual(Object.keys(message), ["text"]);
        assert.equal(typeof message.text, "string");
      } else assert.match(body, writes, "non-allowed command: " + body);
    }
  }
}

const meta = read("pack.mcmeta");
const hooks = Object.fromEntries(["load", "tick"].map(k => [k, read(tags + k + ".json")]));
validate(meta, hooks, functions);
const remap = (name, transform) => new Map(functions).set(name, transform(functions.get(name)));
assert.throws(() => validate(meta, hooks, remap("tick.mcfunction", s => s.replace("tlc_pionniers:vote", "tlc_pionniers:missing"))), /missing function/);
assert.throws(() => validate(meta, hooks, remap("vote.mcfunction", s => s + "\nop @s\n")), /non-allowed command/);
assert.throws(() => validate(meta, hooks, remap("journal.mcfunction", s => s.replace("tellraw @s", "tellraw @a"))), /non-allowed command/);
console.log("Datapack : format 48, chemins, permissions et trois cas négatifs vérifiés.");
