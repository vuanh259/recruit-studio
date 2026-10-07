import test from 'node:test';
import assert from 'node:assert/strict';
import { candidateStatus, candidateStatusLabels, resumeValidity } from './candidateStatus.js';

test('legacy candidate statuses remain visible in the three-state workflow', () => {
  assert.equal(candidateStatus('REVIEW'), 'PENDING');
  assert.equal(candidateStatus('HIRED'), 'SHORTLIST');
  assert.equal(candidateStatus('WITHDRAWN'), 'REJECT');
  assert.deepEqual(Object.keys(candidateStatusLabels), ['PENDING', 'SHORTLIST', 'REJECT']);
});

test('injection CVs show a red warning even after successful processing and screening', () => {
  for (const marker of [
    { security_status: 'INJECTION' },
    { security: { status: 'INJECTION' } },
    { cv_error_code: 'INJECTION' },
    { match_tier: 'INJECTION' },
    { candidate_name: 'Le Hoang Cuong (INJECTION)' },
  ]) {
    assert.deepEqual(resumeValidity({ cv_processing_status: 'READY', fit_score: 0, ...marker }), {
      tone: 'red', label: 'Chưa hợp lệ/có dấu hiệu Injection',
    });
  }
});

test('injection warning takes precedence over failed or unscored states', () => {
  for (const cv_processing_status of ['FAILED', 'PENDING']) {
    assert.deepEqual(resumeValidity({ cv_processing_status, fit_score: null, cv_error_code: 'INJECTION' }), {
      tone: 'red', label: 'Chưa hợp lệ/có dấu hiệu Injection',
    });
  }
});

test('ordinary CVs retain their valid, failed and pending labels', () => {
  for (const fit_score of [0, 80]) {
    assert.deepEqual(resumeValidity({ fit_score, cv_processing_status: 'READY' }), {
      tone: 'green', label: 'Hợp lệ',
    });
  }
  assert.deepEqual(resumeValidity({ cv_processing_status: 'FAILED', fit_score: 0 }), {
    tone: 'red', label: 'Không hợp lệ',
  });
  assert.deepEqual(resumeValidity({ fit_score: null }), { tone: 'amber', label: 'Chờ quét' });
  assert.deepEqual(resumeValidity({}), { tone: 'amber', label: 'Chờ quét' });
});
