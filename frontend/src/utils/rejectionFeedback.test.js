import test from 'node:test';
import assert from 'node:assert/strict';
import { buildRejectionReasons, createRejectionFeedback, updateRejectionFeedback } from './rejectionFeedback.js';

const verified = { category: 'SKILL_GAP', subject: 'Kubernetes', evidence: 'Kubernetes interview result', source: 'INTERVIEW', confirmed: true };

test('optional empty feedback is allowed and returns empty list', () => {
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback()), []);
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback(), true), []);
});

test('feedback with subject allows empty evidence and submission confirms HM assessment', () => {
  const result = buildRejectionReasons({ subject: 'Docker', category: 'SKILL_GAP', evidence: '', source: 'HM_ASSESSMENT', confirmed: false });
  assert.equal(result.length, 1);
  assert.equal(result[0].subject, 'Docker');
  assert.equal(result[0].evidence_source, 'HM_ASSESSMENT');
  assert.equal(result[0].confirmed, true);
  assert.equal(result[0].evidence, '');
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

test('empty optional CV evidence uses HM assessment without invented quote', () => {
  const [reason] = buildRejectionReasons({ subject: 'Java', evidence: '', source: 'CV' });
  assert.equal(reason.evidence, '');
  assert.equal(reason.evidence_source, 'HM_ASSESSMENT');
});

test('updating one reason preserves other saved reasons', () => {
  const saved = [{ subject: 'Java', category: 'SKILL_GAP', evidence: '', evidence_source: 'HM_ASSESSMENT', confirmed: true },
    { subject: 'Docker', category: 'SKILL_GAP', evidence: '', evidence_source: 'HM_ASSESSMENT', confirmed: true }];
  assert.deepEqual(buildRejectionReasons(createRejectionFeedback(), saved), saved);
  const result = buildRejectionReasons({ subject: 'Spring Boot', originalSubject: 'Java', evidence: '' }, saved);
  assert.deepEqual(result.map(item => item.subject), ['Spring Boot', 'Docker']);
});

test('editing the same reason with case and whitespace changes does not duplicate it or mutate saved data', () => {
  const saved = [{ subject: 'Java', evidence: '', category: 'SKILL_GAP', evidence_source: 'HM_ASSESSMENT', confirmed: true }];
  const snapshot = JSON.stringify(saved);
  const result = buildRejectionReasons({ subject: ' java ', evidence: '', category: 'SKILL_GAP' }, saved);
  assert.equal(result.length, 1);
  assert.equal(JSON.stringify(saved), snapshot);
});

test('evidence without subject fails instead of silently dropping entered text', () => {
  assert.throws(() => buildRejectionReasons({ subject: '  ', evidence: 'Interview observation' }), /tiêu chí/);
});
