import test from 'node:test';
import assert from 'node:assert/strict';
import { getSenderKey, getSenderOptions } from './workspaceFilters.js';

test('senders sharing a display name remain separate accounts', () => {
  const rows = [
    { forwarded_by_user_id: 'hr-1', sender_name: 'Lan', sender_email: 'one@example.com' },
    { forwarded_by_user_id: 'hr-2', sender_name: 'Lan', sender_email: 'two@example.com' },
  ];
  assert.notEqual(getSenderKey(rows[0]), getSenderKey(rows[1]));
  assert.equal(getSenderOptions(rows, rows, 'hr-1').length, 3);
});

test('a selected sender stays visible when switching to a campaign with no matching rows', () => {
  const rows = [{ forwarded_by_user_id: 'hr-1', sender_name: 'Lan' }];
  const options = getSenderOptions([], rows, 'hr-1');
  assert.equal(options[1].value, 'hr-1');
  assert.match(options[1].label, /Lan/);
  assert.match(options[1].label, /không có hồ sơ/);
});

test('loading or removing the last matching candidate does not replace the selected sender', () => {
  const options = getSenderOptions([], [], 'hr-1');
  assert.equal(options[1].value, 'hr-1');
  assert.deepEqual(getSenderOptions([], [], 'all'), [{ value: 'all', label: 'Tất cả người gửi' }]);
});
