import test from 'node:test';
import assert from 'node:assert/strict';
import { buildManagerRationale, emptyManagerRationale, interviewQuote, interviewWarnings, managerRationaleWarnings, scoreAnchors } from './decisionEvidence.js';

test('missing evidence is not a zero score or an automatic verdict', () => {
  assert.deepEqual(interviewWarnings(null), ['INTERVIEW_NOT_SCORED']);
  assert.ok(interviewWarnings(5).includes('HIGH_SCORE_NEEDS_OBSERVATION'));
  assert.deepEqual(interviewWarnings(1, { answer_excerpt: 'Chưa trả lời được', score_reason: 'Thiếu cách làm' }), []);
  assert.equal(scoreAnchors.length, 5);
});
test('manager cannot submit a generic default verdict instead of rationale', () => {
  assert.throws(() => buildManagerRationale(emptyManagerRationale()), /Ghi tiêu chí/);
  const form = { ...emptyManagerRationale(), criterion: 'API', evidence: 'Observed test', assessment: 'Need verification', next_step: 'Ask example' };
  assert.ok(!('interview_id' in buildManagerRationale(form)));
  assert.throws(() => buildManagerRationale({ ...form, evidence_source: 'INTERVIEW' }), /Chọn câu/);
  assert.equal(buildManagerRationale({ ...form, evidence_source: 'INTERVIEW', interview_id: 'saved-question' }).interview_id, 'saved-question');
});
test('copy helper uses saved observations, never generates evidence from a score', () => {
  assert.equal(interviewQuote({ score: 5 }), '');
  assert.equal(interviewQuote({ score: 5, notes: 'Actual note', evaluation_evidence: { answer_excerpt: 'Actual answer' } }), 'Actual answer');
});

test('HM sees missing-source and legacy interview warnings before saving a decision', () => {
  const value = { evidence_source: 'INTERVIEW', interview_id: 'q', uncertainty: 'Check project' };
  assert.ok(managerRationaleWarnings(value).includes('INTERVIEW_SOURCE_NOT_LOADED'));
  assert.ok(managerRationaleWarnings(value, [{ id: 'q', score: 5 }]).includes('MISSING_INTERVIEW_ANSWER'));
  assert.ok(managerRationaleWarnings(value).includes('OPEN_VERIFICATION_ITEMS'));
});
