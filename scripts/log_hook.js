#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

function git(args) {
  try {
    return execFileSync("git", args, { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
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

function restorePending(pending, logFile) {
  if (!fs.existsSync(pending)) return;
  if (fs.existsSync(logFile)) {
    const merged = Buffer.concat([fs.readFileSync(pending), fs.readFileSync(logFile)]);
    fs.writeFileSync(logFile, merged);
    fs.unlinkSync(pending);
  } else {
    fs.renameSync(pending, logFile);
  }
}

async function main() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  const raw = Buffer.concat(chunks).toString("utf8").trim();
  if (!raw) return;

  const data = JSON.parse(raw);
  const origin = git(["remote", "get-url", "origin"]);
  if (!origin) return;
  const repo = origin.replace(/\/$/, "").split("/").pop().replace(/\.git$/, "");
  const event = data.hook_event_name || data.event || "";
  const prompt = String(data.prompt || "").slice(0, 1000);
  if (!prompt && !["Stop", "stop", "SessionEnd", "sessionEnd"].includes(event)) return;

  const toolArg = process.argv.find((arg) => arg.startsWith("--tool="));
  const entry = {
    ts: new Date().toISOString(),
    tool: toolArg ? toolArg.split("=", 2)[1].toLowerCase() : "codex",
    event,
    session_id: data.session_id || "",
    model: data.model || "",
    repo,
    branch: git(["rev-parse", "--abbrev-ref", "HEAD"]),
    commit: git(["rev-parse", "--short", "HEAD"]),
    student: git(["config", "user.email"]),
    prompt,
    turn_id: data.turn_id || "",
    transcript_path: data.transcript_path || "",
  };

  const logDir = process.env.AI_LOG_DIR || ".ai-log";
  const logFile = path.join(logDir, "session.jsonl");
  fs.mkdirSync(logDir, { recursive: true });
  fs.appendFileSync(logFile, JSON.stringify(entry) + "\n", "utf8");

  if (!process.argv.includes("--submit")) return;
  loadDotEnv();
  if (!process.env.AI_LOG_SERVER) return;

  const pending = path.join(logDir, `session.pending.${Date.now()}.${process.pid}.jsonl`);
  fs.renameSync(logFile, pending);
  try {
    const entries = fs.readFileSync(pending, "utf8").split(/\r?\n/)
      .filter(Boolean).map((line) => JSON.parse(line));
    const headers = { "Content-Type": "application/json; charset=utf-8" };
    if (process.env.AI_LOG_API_KEY) headers.Authorization = `Bearer ${process.env.AI_LOG_API_KEY}`;
    const response = await fetch(process.env.AI_LOG_SERVER, {
      method: "POST", headers, body: JSON.stringify({ entries }), signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const archiveDir = path.join(logDir, "archive");
    fs.mkdirSync(archiveDir, { recursive: true });
    const localDay = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
    fs.appendFileSync(path.join(archiveDir, `${localDay}.jsonl`), fs.readFileSync(pending));
    fs.unlinkSync(pending);
  } catch (error) {
    restorePending(pending, logFile);
    if (process.env.AI_LOG_DEBUG === "1") process.stderr.write(`[ai-log] ${error.message}\n`);
  }
}

main().catch((error) => {
  if (process.env.AI_LOG_DEBUG === "1") process.stderr.write(`[ai-log] ${error.message}\n`);
}).finally(() => process.stdout.write("{}\n"));
