import test from 'node:test';
import assert from 'node:assert/strict';
import { getCampaignLabel, isSameOriginalJd, groupJobsByOriginalJd } from './jobGrouping.js';

test('role labels never inherit global numbers from a different role', () => {
  const jobs = [{ id: 'a', title: 'Backend', campaign_number: 7 }, { id: 'b', title: 'Software', campaign_number: 8 },
    { id: 'c', title: 'Backend', campaign_number: 12 }];
  assert.equal(getCampaignLabel(jobs[1], jobs), 'Software');
  assert.equal(getCampaignLabel(jobs[0], jobs), 'Backend 1');
  assert.equal(getCampaignLabel(jobs[2], jobs), 'Backend 2');
});

test('unusual role titles do not collide with JavaScript object properties', () => {
  for (const title of ['constructor', '__proto__', 'toString']) {
    const groups = groupJobsByOriginalJd([{ id: 'a', title, body: 'Python' }, { id: 'b', title, body: 'Java' }]);
    assert.equal(groups.length, 2);
    assert.deepEqual(groups.map(g => g.label), [`${title} 1`, `${title} 2`]);
  }
});

test('reordered role data produces identical labels and unknown job never gets number zero', () => {
  const jobs = [{ id: 'b', title: 'Engineer', created_at: 'bad date' }, { id: 'a', title: 'Engineer' }];
  assert.equal(getCampaignLabel(jobs[0], jobs), getCampaignLabel(jobs[0], [...jobs].reverse()));
  assert.equal(getCampaignLabel({ id: 'unknown', title: 'Engineer' }, jobs), 'Engineer');
});

test('HR labels use permanent numbers and distinguish records without a migrated number', () => {
  assert.equal(getCampaignLabel({ id: 'abcdefgh-1', title: 'Junior Software', campaign_number: 2 }), 'Junior Software 2');
  assert.equal(getCampaignLabel({ id: 'abcdefgh-1', title: 'Junior Software' }), 'Junior Software');
});

test('jobs with same title and identical JD content are detected as same original JD', () => {
  const job1 = {
    id: 'job-1',
    title: 'Junior Software',
    body: 'Tuyển lập trình viên Junior\nYêu cầu: Python, SQL\nKinh nghiệm 1 năm',
  };
  const job2 = {
    id: 'job-2',
    title: 'junior software',
    body: 'Tuyển lập trình viên Junior\r\nYêu cầu: Python, SQL\nKinh nghiệm 1 năm  ',
  };
  assert.equal(isSameOriginalJd(job1, job2), true);
});

test('jobs with same title but different JD content are separated into different campaigns', () => {
  const job1 = {
    id: 'job-1',
    title: 'Junior Software',
    body: 'Tuyển lập trình viên Python\nYêu cầu: Django, Postgres',
  };
  const job2 = {
    id: 'job-2',
    title: 'Junior Software',
    body: 'Tuyển lập trình viên Frontend\nYêu cầu: React, TypeScript, Redux',
  };
  assert.equal(isSameOriginalJd(job1, job2), false);
});

test('groupJobsByOriginalJd groups matching JDs and keeps conflicting titles separated with distinctive labels', () => {
  const jobs = [
    { id: '1', title: 'Junior Software', body: 'Yêu cầu: Python 3+, SQL', recruiter_name: 'HR Lan', campaign_number: 1 },
    { id: '2', title: 'Junior Software', body: 'Yêu cầu: Python 3+, SQL', recruiter_name: 'HR Minh', campaign_number: 1 },
    { id: '3', title: 'Junior Software', body: 'Yêu cầu: React, Node.js', recruiter_name: 'HR Hùng', campaign_number: 2 },
    { id: '4', title: 'AI Engineer', body: 'Yêu cầu: PyTorch, ML', recruiter_name: 'HR Lan', campaign_number: 1 },
  ];

  const groups = groupJobsByOriginalJd(jobs);
  assert.equal(groups.length, 3);

  // Group 1: Junior Software from HR Lan and HR Minh (matching original JD)
  const g1 = groups.find(g => g.jobIds.includes('1'));
  assert.deepEqual(g1.jobIds, ['1', '2']);
  assert.equal(g1.title, 'Junior Software');
  assert.equal(g1.label, 'Junior Software 1');

  // Group 2: Junior Software from HR Hùng (different original JD)
  const g2 = groups.find(g => g.jobIds.includes('3'));
  assert.deepEqual(g2.jobIds, ['3']);
  assert.equal(g2.title, 'Junior Software');
  assert.equal(g2.label, 'Junior Software 2');

  // Group 3: AI Engineer (only 1 campaign for this role, so label is just title, no numbering)
  const g3 = groups.find(g => g.jobIds.includes('4'));
  assert.deepEqual(g3.jobIds, ['4']);
  assert.equal(g3.title, 'AI Engineer');
  assert.equal(g3.label, 'AI Engineer');
});

test('conflicting JDs from the same HR have numbered labels stable across response order', () => {
  const orderA = [
    { id: 'a', title: 'Junior Software', body: 'Python', recruiter_name: 'HR Lan', created_at: '2026-10-01', campaign_number: 1 },
    { id: 'b', title: 'Junior Software', body: 'React', recruiter_name: 'HR Lan', created_at: '2026-10-02', campaign_number: 2 },
  ];
  const orderB = [
    { id: 'b', title: 'Junior Software', body: 'React', recruiter_name: 'HR Lan', created_at: '2026-10-02', campaign_number: 2 },
    { id: 'a', title: 'Junior Software', body: 'Python', recruiter_name: 'HR Lan', created_at: '2026-10-01', campaign_number: 1 },
  ];

  const groupsA = groupJobsByOriginalJd(orderA);
  const groupsB = groupJobsByOriginalJd(orderB);

  assert.equal(groupsA[0].id, groupsB[0].id);
  assert.equal(groupsA[0].label, groupsB[0].label);
  assert.equal(groupsA[1].id, groupsB[1].id);
  assert.equal(groupsA[1].label, groupsB[1].label);
});

test('matching titles without JD content cannot prove a shared original JD', () => {
  const job1 = { id: 'job-1', title: 'Junior Software', body: '' };
  const job2 = { id: 'job-2', title: 'Junior Software', body: '' };
  assert.equal(isSameOriginalJd(job1, job2), false);
});
