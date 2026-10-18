import test from 'node:test';
import assert from 'node:assert/strict';
import { api, request } from './api.js';

test('structured interview and manager evidence is sent without replacing human fields', async () => {
  const original = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (path, options) => {
    calls.push({ path, body: JSON.parse(options.body) });
    return new Response('{}', { status: 200, headers: { 'content-type': 'application/json' } });
  };
  try {
    const evidence = { answer_excerpt: 'Actual answer', observation: 'Observed example', score_reason: 'Reason', follow_up: '' };
    await api.scoreInterview('question', 4, 'Human note', evidence);
    assert.deepEqual(calls[0].body, { score: 4, notes: 'Human note', evaluation_evidence: evidence });
    const rationale = { criterion: 'API', evidence_source: 'HM_ASSESSMENT', evidence: 'Own observation', assessment: 'Human judgment', next_step: 'Verify example' };
    await api.managerDecision('app', 'ACCEPTED', 'Manager note', [], rationale);
    assert.deepEqual(calls[1].body.rationale, rationale);
    assert.equal(calls[1].body.decision, 'ACCEPTED');
  } finally { globalThis.fetch = original; }
});

test('late auth failure from old account does not expire the new session', async () => {
  let token = 'old-account';
  let events = 0;
  const originals = { fetch: globalThis.fetch, sessionStorage: globalThis.sessionStorage, window: globalThis.window };
  globalThis.sessionStorage = { getItem: () => token };
  globalThis.window = { dispatchEvent: () => { events++; } };
  globalThis.fetch = async () => {
    token = 'new-account';
    return new Response(JSON.stringify({ detail: 'expired' }), { status: 401, headers: { 'content-type': 'application/json' } });
  };
  try {
    await assert.rejects(request('/jobs'), /expired/);
    assert.equal(events, 0);
    globalThis.fetch = async () => new Response(JSON.stringify({ detail: 'expired' }), { status: 401, headers: { 'content-type': 'application/json' } });
    await assert.rejects(request('/jobs'), /expired/);
    assert.equal(events, 1);
  } finally {
    Object.assign(globalThis, originals);
  }
});

test('provider quota keeps its code and retry delay without retrying pipeline', async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return new Response(JSON.stringify({ detail: { code: 'AI_PROVIDER_RATE_LIMIT', message: 'AI quota exceeded' } }),
      { status: 429, headers: { 'content-type': 'application/json', 'retry-after': '60' } });
  };
  try {
    await assert.rejects(api.pipeline('application', 'same-key'), error =>
      error.status === 429 && error.code === 'AI_PROVIDER_RATE_LIMIT' && error.retryAfterMs === 60000);
    assert.equal(calls, 1);
  } finally { globalThis.fetch = original; }
});

test('CV preflight waits for Retry-After and retains the file on retry', async () => {
  const originals = { fetch: globalThis.fetch, setTimeout: globalThis.setTimeout };
  const delays = [];
  let calls = 0;
  globalThis.setTimeout = (callback, delay) => { delays.push(delay); queueMicrotask(callback); };
  globalThis.fetch = async (_url, options) => {
    assert.equal(await options.body.get('file').text(), 'sample CV');
    calls++;
    return calls === 1
      ? new Response(JSON.stringify({ detail: 'Processing capacity reached' }), { status: 429, headers: { 'content-type': 'application/json', 'retry-after': '5' } })
      : new Response(JSON.stringify({ valid: true }), { headers: { 'content-type': 'application/json' } });
  };
  try {
    assert.deepEqual(await api.preflightResume(new Blob(['sample CV'])), { valid: true });
    assert.equal(calls, 2);
    assert.equal(delays.length, 1);
    assert.ok(delays[0] >= 5000 && delays[0] < 5250);
  } finally { Object.assign(globalThis, originals); }
});

test('CV preflight bounds busy retries and never retries invalid documents', async () => {
  const originals = { fetch: globalThis.fetch, setTimeout: globalThis.setTimeout };
  globalThis.setTimeout = callback => { queueMicrotask(callback); };
  let calls = 0;
  let status = 429;
  globalThis.fetch = async () => {
    calls++;
    return new Response(JSON.stringify({ detail: 'rejected' }), { status, headers: { 'content-type': 'application/json' } });
  };
  try {
    await assert.rejects(api.preflightResume(new Blob(['CV'])), error => error.status === 429);
    assert.equal(calls, 4);
    status = 422; calls = 0;
    await assert.rejects(api.preflightResume(new Blob(['CV'])), error => error.status === 422);
    assert.equal(calls, 1);
  } finally { Object.assign(globalThis, originals); }
});


test('late batch auth failure does not expire a newer account session', async () => {
  let token = 'old-account';
  let events = 0;
  const originals = { fetch: globalThis.fetch, sessionStorage: globalThis.sessionStorage, window: globalThis.window };
  globalThis.sessionStorage = { getItem: () => token };
  globalThis.window = { dispatchEvent: () => { events++; } };
  globalThis.fetch = async (_url, options) => {
    assert.equal(options.headers.Authorization, 'Bearer old-account');
    token = 'new-account';
    return new Response(JSON.stringify({ detail: 'expired' }), { status: 401, headers: { 'content-type': 'application/json' } });
  };
  try {
    await assert.rejects(api.batchScreen('job', ['application']), /expired/);
    assert.equal(events, 0);
  } finally { Object.assign(globalThis, originals); }
});
