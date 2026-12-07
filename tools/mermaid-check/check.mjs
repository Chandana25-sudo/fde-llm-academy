// Validate every ```mermaid block in every .md file under the repo root.
//   cd tools/mermaid-check && npm install && npm run check      (or: make mermaid)
// Exit code 1 if any block fails to parse. GitHub renders a failed block as a red error box.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { JSDOM } from "jsdom";

const dom = new JSDOM("<!doctype html><html><body></body></html>");
globalThis.window = dom.window;
globalThis.document = dom.window.document;

const { default: mermaid } = await import("mermaid");
mermaid.initialize({ startOnLoad: false });

const here = path.dirname(fileURLToPath(import.meta.url));
const root = process.argv[2] ? path.resolve(process.argv[2]) : path.resolve(here, "..", "..");
const skip = new Set(["node_modules", ".venv", ".git", ".pytest_cache", ".ruff_cache"]);

function* walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (skip.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) yield* walk(full);
    else if (entry.name.endsWith(".md")) yield full;
  }
}

let blocks = 0;
const failures = [];
for (const file of walk(root)) {
  const text = fs.readFileSync(file, "utf8");
  const re = /^```mermaid[^\n]*\n([\s\S]*?)^```/gm;
  let m;
  while ((m = re.exec(text))) {
    blocks += 1;
    const line = text.slice(0, m.index).split("\n").length;
    try {
      await mermaid.parse(m[1]);
    } catch (err) {
      const msg = String(err?.message ?? err).split("\n").slice(0, 4).join(" | ");
      failures.push(`${path.relative(root, file)}:${line}: ${msg}`);
    }
  }
}
for (const f of failures) console.log(`  FAIL  ${f}`);
console.log(`checked ${blocks} mermaid block(s): ${failures.length} problem(s)`);
process.exit(failures.length ? 1 : 0);
