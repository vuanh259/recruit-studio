import test from 'node:test';
import assert from 'node:assert/strict';
import { interviewReasonChoice, interviewReasonNote, interviewScoreReasons } from './interviewScoreReasons.js';

test('interview score reasons expose three score bands and one custom option', () => {
  assert.equal(interviewScoreReasons.length, 4);
  assert.deepEqual(interviewScoreReasons.map(option => option.value), ['low', 'meets', 'excellent', 'custom']);
});

test('saved presets round-trip while free text remains custom', () => {
  for (const option of interviewScoreReasons.filter(item => item.note)) {
    assert.equal(interviewReasonChoice(option.note), option.value);
    assert.equal(interviewReasonNote(option.value), option.note);
  }
  assert.equal(interviewReasonChoice('Ghi chú riêng'), 'custom');
  assert.equal(interviewReasonNote('custom'), null);
});
