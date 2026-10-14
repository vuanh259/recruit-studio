import test from 'node:test';
import assert from 'node:assert/strict';
import { completionEvent } from './usage.js';
test('Only allowlisted successful workflows can be mapped', () => {
  assert.equal(completionEvent('/applications/123/forward', 'POST'), 'application_forwarded');
  assert.equal(completionEvent('/applications/123/pipeline', 'POST'), 'screening_completed');
  assert.equal(completionEvent('/jobs/123', 'DELETE'), null);
  assert.equal(completionEvent('/auth/login', 'POST'), null);
  assert.equal(completionEvent('/applications/123/forward', 'GET'), null);
});
