import test from 'node:test';
import assert from 'node:assert/strict';
import { request } from './api.js';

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
