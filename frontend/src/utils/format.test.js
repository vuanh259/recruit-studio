import { test } from 'node:test';
import assert from 'node:assert/strict';
import { candidateEmailLabel, confirmedCriteriaPayload, splitCriteria, splitCriteriaLines, validateFile, weightsPayload, matches } from './format.js';

test('technical candidate addresses are hidden but real email remains visible', () => {
  assert.equal(candidateEmailLabel('cv-123@candidate.local'), 'Chưa có email');
  assert.equal(candidateEmailLabel('applicant@example.com'), 'applicant@example.com');
});

test('criteria normalization preserves order while removing duplicates', () => {
  assert.deepEqual(splitCriteria('Python, SQL\nPython, RAG'), ['Python', 'SQL', 'RAG']);
  assert.equal(matches('Nguyễn Minh Anh', 'nguyen minh'), true);
});
test('experience criteria keep commas inside one requirement', () => {
  assert.deepEqual(splitCriteriaLines('2 năm Backend, hệ thống thanh toán\n1 năm API'), ['2 năm Backend, hệ thống thanh toán', '1 năm API']);
});
test('weights must be valid and total exactly 100 percent', () => {
  assert.deepEqual(weightsPayload([40, 25, 10, 10, 15]), { required_skills: .40, relevant_experience: .25, education: .10, preferred_projects: .10, certifications: .15 });
  assert.throws(() => weightsPayload([40, 30, 15, 14]), /100%/);
  assert.throws(() => weightsPayload([40, 25, 10, 10, 14]), /100%/);
});

test('confirmed criteria preserve typed qualifiers and comma-containing labels without mutation', () => {
  const snapshot = { required_skills: [{ name: 'Python', minimum_years: 5, proficiency: 'expert' }] };
  const labels = { required_skills: 'Python · Tối thiểu 5 năm · expert', education_requirements: 'Bachelor · CS, IT' };
  const payload = confirmedCriteriaPayload(labels, snapshot);
  assert.deepEqual(payload.education_requirements, ['Bachelor · CS, IT']);
  assert.deepEqual(payload.structured_jd, snapshot);
  assert.equal(snapshot.required_skills[0].minimum_years, 5);
  assert.equal(typeof labels.required_skills, 'string');
});
test('resume file validation accepts PDF and DOCX within 10 MiB', () => {
  assert.doesNotThrow(() => validateFile({ name: 'cv.pdf', size: 12345 }));
  assert.throws(() => validateFile({ name: 'cv.png', size: 12345 }), /PDF hoặc DOCX/);
  assert.throws(() => validateFile({ name: 'cv.docx', size: 11 * 1024 * 1024 }), /10 MB/);
});
