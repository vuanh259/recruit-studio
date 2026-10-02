import { test } from 'node:test';
import assert from 'node:assert/strict';
import { splitCriteria, splitCriteriaLines, validateFile, weightsPayload, matches } from './format.js';

test('criteria normalization preserves order while removing duplicates', () => {
  assert.deepEqual(splitCriteria('Python, SQL\nPython, RAG'), ['Python', 'SQL', 'RAG']);
  assert.equal(matches('Nguyễn Minh Anh', 'nguyen minh'), true);
});
test('experience criteria keep commas inside one requirement', () => {
  assert.deepEqual(splitCriteriaLines('2 năm Backend, hệ thống thanh toán\n1 năm API'), ['2 năm Backend, hệ thống thanh toán', '1 năm API']);
});
test('weights must be valid and total exactly 100 percent', () => {
  assert.deepEqual(weightsPayload([40, 30, 15, 15]), { required_skills: .4, relevant_experience: .3, education: .15, preferred_projects: .15 });
  assert.throws(() => weightsPayload([40, 30, 15, 10]), /100%/);
});
test('resume file validation accepts PDF and DOCX within 10 MiB', () => {
  assert.doesNotThrow(() => validateFile({ name: 'cv.pdf', size: 12345 }));
  assert.throws(() => validateFile({ name: 'cv.png', size: 12345 }), /PDF hoặc DOCX/);
  assert.throws(() => validateFile({ name: 'cv.docx', size: 11 * 1024 * 1024 }), /10 MB/);
});
