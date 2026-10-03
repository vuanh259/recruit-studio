import test from 'node:test';
import assert from 'node:assert/strict';
import { candidateStatus, candidateStatusLabels } from './candidateStatus.js';

test('legacy candidate statuses remain visible in the three-state workflow', () => {
  assert.equal(candidateStatus('REVIEW'), 'PENDING');
  assert.equal(candidateStatus('HIRED'), 'SHORTLIST');
  assert.equal(candidateStatus('WITHDRAWN'), 'REJECT');
  assert.deepEqual(Object.keys(candidateStatusLabels), ['PENDING', 'SHORTLIST', 'REJECT']);
});
