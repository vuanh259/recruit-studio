"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { modelFromTranscript } = require("./log_chat_prompt");

test("uses the latest turn model after a mid-session model switch beyond 1 MiB", async () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "ai-log-model-"));
  const transcript = path.join(directory, "session.jsonl");
  try {
    fs.writeFileSync(transcript, [
      JSON.stringify({ type: "session_meta", payload: { model: "gpt-5.6-sol" } }),
      JSON.stringify({ type: "turn_context", payload: { model: "gpt-5.6-sol" } }),
      JSON.stringify({ type: "irrelevant", payload: "x".repeat(1024 * 1024) }),
      JSON.stringify({ type: "turn_context", payload: { model: "gpt-6.1-sol" } }),
      "{incomplete",
    ].join("\n"));
    assert.equal(await modelFromTranscript(transcript), "gpt-6.1-sol");
    fs.writeFileSync(transcript, JSON.stringify({
      type: "session_meta", payload: { base_instructions: { provenance: { model: "gpt-5.6-sol" } } },
    }));
    assert.equal(await modelFromTranscript(transcript), "gpt-5.6-sol");
  } finally {
    fs.unlinkSync(transcript);
    fs.rmdirSync(directory);
  }
});
