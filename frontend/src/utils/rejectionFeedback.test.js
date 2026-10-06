import test from 'node:test';
import assert from 'node:assert/strict';
import { buildRejectionReasons, createRejectionFeedback, updateRejectionFeedback } from './rejectionFeedback.js';

const verified = { category: 'SKILL_GAP', subject: 'Kubernetes', evidence: 'Kubernetes interview result', source: 'INTERVIEW', confirmed: true };

test('optional empty feedback is allowed but cannot erase saved reasons', () => {
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback()), []);
  assert.throws(() => buildRejectionReasons(createRejectionFeedback(), true));
});

test('partially entered or unconfirmed feedback is never silently discarded', () => {
  for (const changes of [{ subject: 'Docker' }, { evidence: 'Quote' }, { source: 'CV' }, { confirmed: true }]) {
    assert.throws(() => buildRejectionReasons({ ...createRejectionFeedback(), ...changes }));
  }
  assert.throws(() => buildRejectionReasons({ ...verified, confirmed: false }));
  assert.throws(() => buildRejectionReasons({ ...verified, source: 'LEGACY' }));
});

test('complete confirmed feedback sends trimmed evidence and its explicit source', () => {
  assert.deepEqual(buildRejectionReasons({ ...verified, subject: ' Kubernetes ', evidence: ' Interview result ' }), [{
    category: 'SKILL_GAP', subject: 'Kubernetes', evidence: 'Interview result', evidence_source: 'INTERVIEW', confirmed: true,
  }]);
});

test('changing criterion cannot reuse the old criterion evidence', () => {
  const next = updateRejectionFeedback(verified, { subject: 'PostgreSQL' });
  assert.equal(next.subject, 'PostgreSQL');
  assert.equal(next.evidence, '');
  assert.equal(next.source, '');
  assert.equal(next.confirmed, false);
  assert.equal(verified.evidence, 'Kubernetes interview result');
});

test('selecting a suggested gap never creates evidence or confirmation', () => {
  const next = updateRejectionFeedback(createRejectionFeedback(), { subject: 'Docker' });
  assert.equal(next.evidence, '');
  assert.equal(next.confirmed, false);
});

test('editing any confirmed input requires reconfirmation', () => {
  for (const changes of [{ category: 'OTHER' }, { evidence: 'Edited' }, { source: 'CV' }]) {
    assert.equal(updateRejectionFeedback(verified, changes).confirmed, false);
  }
});

test('new quote replaces old evidence and still requires HM confirmation', () => {
  const next = updateRejectionFeedback(verified, { subject: 'Docker', evidence: 'Deployed Docker', source: 'CV' });
  assert.equal(next.evidence, 'Deployed Docker');
  assert.equal(next.confirmed, false);
  assert.equal(updateRejectionFeedback(next, { confirmed: true }).confirmed, true);
});
