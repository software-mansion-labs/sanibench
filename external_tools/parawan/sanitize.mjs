/*
 * Parawan's engine, the package `anonimizator` at its pinned version, with its defaults and the
 * types its tier turns on.
 *
 *   node sanitize.mjs [--classes TYPE,TYPE] (INPUT OUTPUT | --info)
 */

import { closeSync, openSync, readFileSync, writeSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const PINNED = "0.32.0";
const PACKAGE = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..", ".venvs/parawan/source/packages/core");

/* Stops the program with a message. */
function fail(message) {
  console.error(message);
  process.exit(1);
}

/* The engine's `redactPII` from the built package, which must be the pinned version. */
async function load(dir) {
  let installed;
  try {
    installed = JSON.parse(readFileSync(join(dir, "package.json"), "utf8")).version;
  } catch {
    fail(`anonimizator is not built in ${dir}: see external_tools/README.md`);
  }
  if (installed !== PINNED) fail(`anonimizator ${installed} in ${dir}, expected ${PINNED}`);
  return (await import(pathToFileURL(join(dir, "dist", "index.js")).href)).redactPII;
}

/* The versions and options the run is made with, as the other tools print them. */
function info(types) {
  const given = types === undefined ? {} : { classes: [...types].sort() };
  return { anonimizator: PINNED, node: process.version, options: "defaults", ...given };
}

/* One record's answer, its redacted text, or the error that stopped it. */
function answer(redact, line) {
  let id = null;
  try {
    const row = JSON.parse(line);
    id = row.id;
    const text = redact(row.text);
    return { id, text };
  } catch (error) {
    return { id, status: "error", error: `${error.name}: ${error.message}` };
  }
}

const { values, positionals } = parseArgs({
  options: {
    classes: { type: "string" },
    info: { type: "boolean" },
  },
  allowPositionals: true,
});
const types = values.classes?.split(",").filter(Boolean);
const redactPII = await load(PACKAGE);

if (values.info) {
  console.log(JSON.stringify(info(types)));
} else {
  const [input, output] = positionals;
  if (!input || !output) fail("input and output are required");
  const redact = (text) => {
    const { redacted, found } = redactPII(text, types && { types });
    const stray = found.filter(({ type }) => types && !types.includes(type));
    if (stray.length) throw new Error(`reported types not asked for: ${stray.map(({ type }) => type)}`);
    return redacted;
  };
  const target = openSync(output, "w");
  for (const line of readFileSync(input, "utf8").split("\n")) {
    if (line.trim()) writeSync(target, `${JSON.stringify(answer(redact, line))}\n`);
  }
  closeSync(target);
}
