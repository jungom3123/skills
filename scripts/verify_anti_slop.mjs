import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import plugin from "../tools/oxlint/anti-slop/index.ts";

const root = fileURLToPath(new URL("../", import.meta.url));

mkdirSync(join(root, "tmp"), { recursive: true });

const temporary = mkdtempSync(join(root, "tmp", "anti-slop-"));

const config = JSON.parse(readFileSync(join(root, ".oxlintrc.json"), "utf8"));

const fixtureConfig = join(temporary, "oxlint.json");

writeFileSync(fixtureConfig, JSON.stringify({
  ...config,
  ignorePatterns: [],
  jsPlugins: [{ name: "anti-slop", specifier: join(root, "tools/oxlint/anti-slop/index.ts") }],
}));

function lintFile(name, source, fix = false) {
  const file = join(temporary, name);

  if (source !== null) writeFileSync(file, source);

  const flags = fix ? ["--fix"] : [];

  const result = spawnSync(process.execPath, [
    join(root, "node_modules", "oxlint", "bin", "oxlint"),
    "--config", fixtureConfig,
    "--no-ignore", "--format", "json", ...flags, file,
  ], { cwd: root, encoding: "utf8", timeout: 30_000 });

  assert.ifError(result.error);
  assert.notEqual(result.status, null, result.stderr);

  return { status: result.status, output: result.stdout + result.stderr, file };
}

test("all generic rules and the native companion are enabled as errors", () => {
  assert.equal(Object.keys(plugin.rules).length, 18);

  for (const name of Object.keys(plugin.rules)) {
    assert.equal(config.rules[`anti-slop/${name}`], "error", name);
  }

  assert.equal(config.rules["oxc/no-accumulating-spread"], "error");
});

test("valid domain input passes the real CLI", () => {
  const result = lintFile("valid.ts", "export function double(value: number): number {\n  return value * 2;\n}\n");

  assert.equal(result.status, 0, result.output);
});

test("unparsed unknown input is rejected", () => {
  const result = lintFile("unknown.ts", "export function echo(value: unknown) {\n  return value;\n}\n");

  assert.equal(result.status, 1, result.output);
  assert.match(result.output, /no-unknown-parameters/);
});

test("copied accumulators are rejected", () => {
  const result = lintFile("copy.ts", "export const merged = [{ one: 1 }].reduce((acc, item) => Object.assign({}, acc, item), {});\n");

  assert.equal(result.status, 1, result.output);
  assert.match(result.output, /no-reduce-accumulator-copy/);
});

test("unsafe intersection dictionaries remain rejected", () => {
  const result = lintFile("dictionary.ts", "export type Entries = Record<string, object & {}>;\n");

  assert.equal(result.status, 1, result.output);
  assert.match(result.output, /no-unsafe-dictionary-type/);
});

test("spacing autofix preserves JSDoc and a second pass is stable", () => {
  const original = "const offset = 1;\n/** Add the fixed offset. */\nexport function add(value: number): number {\n  const total = value + offset;\n  return total;\n}\n";
  const rejected = lintFile("spacing.ts", original);

  assert.equal(rejected.status, 1, rejected.output);
  assert.match(rejected.output, /require-readable-spacing/);

  const first = lintFile("spacing.ts", null, true);
  const once = readFileSync(first.file, "utf8");

  assert.equal(first.status, 0, first.output);
  assert.match(once, /\/\*\* Add the fixed offset\. \*\/\r?\nexport function/);

  const second = lintFile("spacing.ts", null, true);

  assert.equal(second.status, 0, second.output);
  assert.equal(readFileSync(second.file, "utf8"), once);
  assert.equal(lintFile("spacing.ts", null).status, 0);
});
