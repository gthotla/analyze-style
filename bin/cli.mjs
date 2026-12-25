#!/usr/bin/env node
// Copies the skill into the folders where agents look for skills. Installs nothing else and sends nothing.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const name = "analyze-style";
const source = join(root, "skills", name);
const version = JSON.parse(readFileSync(join(root, "package.json"), "utf8")).version;
const args = process.argv.slice(2);
const help = `analyze-style ${version}
Study the style of a YouTube channel, a video or thumbnails and write a style guide any agent can follow.

  npx analyze-style               install for you, in every project
  npx analyze-style --project     install only in the folder you are in
  npx analyze-style uninstall     remove it (add --project for this folder)
  npx analyze-style --help | --version

It is copied to .claude/skills (Claude Code) and .agents/skills (other agents).
Run it again with @latest to update: npx analyze-style@latest`;

const known = ["install", "uninstall", "--project", "-p", "--help", "-h", "--version", "-v"];
const wrong = args.find((a) => !known.includes(a));
if (wrong) { console.error(`Unknown: ${wrong}\n\n${help}`); process.exit(1); }
if (args.includes("--help") || args.includes("-h")) { console.log(help); process.exit(0); }
if (args.includes("--version") || args.includes("-v")) { console.log(version); process.exit(0); }

const project = args.includes("--project") || args.includes("-p");
const base = project ? process.cwd() : homedir();
const targets = [".claude", ".agents"].map((d) => join(base, d, "skills", name));
const isOurs = (d) => existsSync(join(d, "SKILL.md")) && /^name:\s*analyze-style\s*$/m.test(readFileSync(join(d, "SKILL.md"), "utf8"));
const works = (cmd, a) => spawnSync(cmd, a, { stdio: "ignore", timeout: 30000 }).status === 0;

try {
  if (args.includes("uninstall")) {
    let n = 0;
    for (const d of targets) if (isOurs(d)) { rmSync(d, { recursive: true, force: true }); console.log("removed", d); n++; }
    if (!n) console.log("Nothing to remove in", base);
    process.exit(0);
  }
  // look at both places first, so that nothing is half done
  for (const d of targets) if (existsSync(d) && readdirSync(d).length && !isOurs(d)) { console.error(`${d} exists and is something else. Move it away first.`); process.exit(1); }
  for (const d of targets) { const old = isOurs(d); mkdirSync(d, { recursive: true }); cpSync(source, d, { recursive: true, dereference: true }); console.log(old ? "updated  " : "installed", d); }
} catch (e) { console.error("Could not finish:", e.message); process.exit(1); }

const python = ["python3", "python", "py"].find((c) => works(c, ["-c", "import sys; sys.exit(sys.version_info < (3, 10))"]));
const todo = [];
if (!python) todo.push("Python 3.10 or newer: https://www.python.org/downloads/");
if (!python || !works(python, ["-c", "import PIL, numpy, cv2"])) todo.push(`the Python packages: ${python ?? "python"} -m pip install -r "${join(targets[0], "scripts", "requirements.txt")}"`);
if (!works("ffmpeg", ["-version"])) todo.push("ffmpeg, only for videos: https://ffmpeg.org/download.html");
console.log(todo.length ? `\nStill needed:\n  - ${todo.join("\n  - ")}` : "\nPython, its packages and ffmpeg are here.");
console.log(`\nStart your agent again and write, for example:\n  Analyze this channel: LINK`);
