import test from 'node:test';
import assert from 'node:assert/strict';
import { buildRejectionReasons, createRejectionFeedback, updateRejectionFeedback } from './rejectionFeedback.js';

const verified = { category: 'SKILL_GAP', subject: 'Kubernetes', evidence: 'Kubernetes interview result', source: 'INTERVIEW', confirmed: true };

test('optional empty feedback is allowed and returns empty list', () => {
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback()), []);
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback(), true), []);
});

test('feedback with subject but empty evidence generates fallback evidence and is confirmed', () => {
  const result = buildRejectionReasons({ subject: 'Docker', category: 'SKILL_GAP', evidence: '', source: 'HM_ASSESSMENT', confirmed: false });
  assert.equal(result.length, 1);
  assert.equal(result[0].subject, 'Docker');
  assert.equal(result[0].evidence_source, 'HM_ASSESSMENT');
  assert.equal(result[0].confirmed, true);
  assert.ok(result[0].evidence.includes('Docker'));
});

test('complete feedback sends trimmed evidence and its explicit source', () => {
  assert.deepEqual(buildRejectionReasons({ ...verified, subject: ' Kubernetes ', evidence: ' Interview result ' }), [{
    category: 'SKILL_GAP', subject: 'Kubernetes', evidence: 'Interview result', evidence_source: 'INTERVIEW', confirmed: true,
  }]);
});

test('changing criterion resets evidence to empty', () => {
  const next = updateRejectionFeedback(verified, { subject: 'PostgreSQL' });
  assert.equal(next.subject, 'PostgreSQL');
  assert.equal(next.evidence, '');
  assert.equal(verified.evidence, 'Kubernetes interview result');
});

test('selecting a suggested gap sets subject and resets evidence', () => {
  const next = updateRejectionFeedback(createRejectionFeedback(), { subject: 'Docker' });
  assert.equal(next.subject, 'Docker');
  assert.equal(next.evidence, '');
});

test('new quote updates evidence', () => {
  const next = updateRejectionFeedback(verified, { subject: 'Docker', evidence: 'Deployed Docker', source: 'CV' });
  assert.equal(next.subject, 'Docker');
  assert.equal(next.evidence, 'Deployed Docker');
  assert.equal(next.source, 'CV');
});
