#!/usr/bin/env node
"use strict";

// Fallback prompt logger for Codex chat surfaces without lifecycle hooks.
// Native hooks remain primary; recent matching native entries are suppressed.

const fs = require("fs");
const path = require("path");
const readline = require("readline");
const { execFileSync } = require("child_process");

const NATIVE_DEDUP_MS = 30_000;

function git(args) {
  try {
    return execFileSync("git", args, {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return "";
  }
}

function loadDotEnv() {
  if (!fs.existsSync(".env")) return;
  for (const rawLine of fs.readFileSync(".env", "utf8").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const index = line.indexOf("=");
    const key = line.slice(0, index).trim();
    let value = line.slice(index + 1).trim();
    if ((value.startsWith('"') && value.endsWith('"')) ||
        (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    if (!process.env[key]) process.env[key] = value;
  }
}

function findFileByName(root, fragment) {
  if (!root || !fragment || !fs.existsSync(root)) return "";
  const pending = [root];
  while (pending.length) {
    const directory = pending.pop();
    let entries;
    try {
      entries = fs.readdirSync(directory, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries) {
      const fullPath = path.join(directory, entry.name);
      if (entry.isDirectory()) pending.push(fullPath);
      else if (entry.isFile() && entry.name.includes(fragment) && entry.name.endsWith(".jsonl")) {
        return fullPath;
      }
    }
  }
  return "";
}

async function modelFromTranscript(transcriptPath) {
  let initialModel = "";
  let currentModel = "";
  const lines = readline.createInterface({
    input: fs.createReadStream(transcriptPath, { encoding: "utf8" }),
    crlfDelay: Infinity,
  });
  for await (const line of lines) {
    let record;
    try { record = JSON.parse(line); } catch { continue; }
    const payload = record.payload || {};
    if (record.type === "session_meta") {
      initialModel = String(payload.model || payload.model_name ||
        payload.base_instructions?.provenance?.model || "");
    } else if (record.type === "turn_context" && (payload.model || payload.model_name)) {
      currentModel = String(payload.model || payload.model_name);
    }
  }
  return currentModel || initialModel;
}

async function modelFromCodexSession() {
  const sessionId = process.env.CODEX_THREAD_ID || process.env.CODEX_SESSION_ID || "";
  if (!sessionId) return { model: "", sessionId, transcriptPath: "" };

  const codexRoot = process.env.CODEX_HOME ||
    (process.env.USERPROFILE ? path.join(process.env.USERPROFILE, ".codex") : "");
  if (!codexRoot) return { model: "", sessionId, transcriptPath: "" };
  const transcriptPath = findFileByName(path.join(codexRoot, "sessions"), sessionId);
  if (!transcriptPath) return { model: "", sessionId, transcriptPath: "" };

  try {
    return { model: await modelFromTranscript(transcriptPath), sessionId, transcriptPath };
  } catch {
    // Logging must remain best-effort when Codex session metadata is unavailable.
  }
  return { model: "", sessionId, transcriptPath };
}

function resolveModel() {
  const modelArg = process.argv.find((arg) => arg.startsWith("--model="));
  if (modelArg) return modelArg.slice("--model=".length).trim();
  return (process.env.AI_LOG_MODEL || process.env.CODEX_MODEL || "").trim();
}

function candidateLogFiles(logDir) {
  const files = [];
  const live = path.join(logDir, "session.jsonl");
  if (fs.existsSync(live)) files.push(live);
  if (fs.existsSync(logDir)) {
    for (const name of fs.readdirSync(logDir)) {
      if (name.startsWith("session.pending.") && name.endsWith(".jsonl")) {
        files.push(path.join(logDir, name));
      }
    }
  }
  const archiveDir = path.join(logDir, "archive");
  if (fs.existsSync(archiveDir)) {
    for (const name of fs.readdirSync(archiveDir)) {
      if (name.endsWith(".jsonl")) files.push(path.join(archiveDir, name));
    }
  }
  return files;
}

function nativeHookAlreadyLogged(logDir, prompt) {
  const now = Date.now();
  for (const file of candidateLogFiles(logDir)) {
    let lines;
    try {
      lines = fs.readFileSync(file, "utf8").split(/\r?\n/).filter(Boolean).slice(-50);
    } catch {
      continue;
    }
    for (let index = lines.length - 1; index >= 0; index -= 1) {
      let entry;
      try { entry = JSON.parse(lines[index]); } catch { continue; }
      if (entry.source === "chat-fallback") continue;
      if (entry.event !== "UserPromptSubmit" || entry.prompt !== prompt.slice(0, 1000)) continue;
      const timestamp = Date.parse(entry.ts || "");
      if (Number.isFinite(timestamp) && Math.abs(now - timestamp) <= NATIVE_DEDUP_MS) return true;
    }
  }
  return false;
}

function restorePending(pending, logFile) {
  if (!fs.existsSync(pending)) return;
  if (fs.existsSync(logFile)) {
    fs.writeFileSync(logFile, Buffer.concat([
      fs.readFileSync(pending),
      fs.readFileSync(logFile),
    ]));
    fs.unlinkSync(pending);
  } else {
    fs.renameSync(pending, logFile);
  }
}

async function submit(logDir, logFile) {
  loadDotEnv();
  if (!process.env.AI_LOG_SERVER || !fs.existsSync(logFile)) return;
  const pending = path.join(logDir, `session.pending.${Date.now()}.${process.pid}.jsonl`);
  fs.renameSync(logFile, pending);
  try {
    const entries = fs.readFileSync(pending, "utf8").split(/\r?\n/)
      .filter(Boolean).map((line) => JSON.parse(line));
    const headers = { "Content-Type": "application/json; charset=utf-8" };
    if (process.env.AI_LOG_API_KEY) headers.Authorization = `Bearer ${process.env.AI_LOG_API_KEY}`;
    const response = await fetch(process.env.AI_LOG_SERVER, {
      method: "POST",
      headers,
      body: JSON.stringify({ entries }),
      signal: AbortSignal.timeout(10_000),
    });
    const responseBody = await response.text();
    fs.writeFileSync(path.join(logDir, "last-submit.json"), JSON.stringify({
      ts: new Date().toISOString(),
      http_status: response.status,
      submitted_entries: entries.length,
      response: responseBody.slice(0, 4000),
    }, null, 2));
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    if (process.env.AI_LOG_DEBUG === "1") {
      process.stderr.write(`[ai-log] Submitted ${entries.length} entries; HTTP ${response.status}; ${responseBody.slice(0, 1000)}\n`);
    }

    const archiveDir = path.join(logDir, "archive");
    fs.mkdirSync(archiveDir, { recursive: true });
    const localDate = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
    fs.appendFileSync(path.join(archiveDir, `${localDate}.jsonl`), fs.readFileSync(pending));
    fs.unlinkSync(pending);
  } catch (error) {
    restorePending(pending, logFile);
    if (process.env.AI_LOG_DEBUG === "1") process.stderr.write(`[ai-log] ${error.message}\n`);
  }
}

async function main() {
  const encodedArg = process.argv.find((arg) => arg.startsWith("--prompt-base64="));
  if (!encodedArg) return;
  const encoded = encodedArg.slice("--prompt-base64=".length);
  const prompt = Buffer.from(encoded, "base64").toString("utf8");
  if (!prompt) return;

  const origin = git(["remote", "get-url", "origin"]);
  if (!origin) return;
  const logDir = process.env.AI_LOG_DIR || ".ai-log";
  fs.mkdirSync(logDir, { recursive: true });
  if (nativeHookAlreadyLogged(logDir, prompt)) return;

  const repo = origin.replace(/\/$/, "").split("/").pop().replace(/\.git$/, "");
  const session = await modelFromCodexSession();
  const model = resolveModel() || session.model;
  const entry = {
    ts: new Date().toISOString(),
    tool: "codex",
    event: "UserPromptSubmit",
    source: "chat-fallback",
    session_id: session.sessionId,
    model,
    repo,
    branch: git(["rev-parse", "--abbrev-ref", "HEAD"]),
    commit: git(["rev-parse", "--short", "HEAD"]),
    student: git(["config", "user.email"]),
    prompt: prompt.slice(0, 1000),
    turn_id: "",
    transcript_path: session.transcriptPath,
  };
  const logFile = path.join(logDir, "session.jsonl");
  fs.appendFileSync(logFile, `${JSON.stringify(entry)}\n`, "utf8");
  if (!process.argv.includes("--no-submit")) await submit(logDir, logFile);
}

module.exports = { modelFromTranscript };
if (require.main === module) {
  main().catch((error) => {
    if (process.env.AI_LOG_DEBUG === "1") process.stderr.write(`[ai-log] ${error.message}\n`);
  });
}
