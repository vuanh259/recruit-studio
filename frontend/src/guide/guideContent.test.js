import test from 'node:test';
import assert from 'node:assert/strict';
import { PAGE_ROUTES, PAGE_TITLES, TOURS, nextPageFor, pageKeyFor, tourKeyFor } from './guideContent.js';

test('page keys follow the workflow step and role', () => {
  assert.equal(pageKeyFor('/workflow', '?step=3&jd=x', 'RECRUITER'), 'wf3');
  assert.equal(pageKeyFor('/workflow', '', 'RECRUITER'), 'wf1');
  assert.equal(pageKeyFor('/workflow', '?step=9', 'RECRUITER'), 'wf4');
  assert.equal(pageKeyFor('/candidates', '', 'HIRING_MANAGER'), 'hm_candidates');
  assert.equal(pageKeyFor('/admin/users', '', 'ADMIN'), 'team');
});

test('dashboard steps depend on role and pages without steps return null', () => {
  assert.equal(tourKeyFor('dashboard', 'ADMIN'), 'overview_admin');
  assert.equal(tourKeyFor('dashboard', 'HIRING_MANAGER'), 'overview_hm');
  assert.equal(tourKeyFor('guide', 'RECRUITER'), null);
});

test('the recruiter journey walks the workflow in order and then ends', () => {
  const visited = [];
  for (let page = 'dashboard'; page; page = nextPageFor(page, 'RECRUITER')) visited.push(page);
  assert.deepEqual(visited, ['dashboard', 'wf1', 'wf2', 'wf3', 'wf4', 'candidates', 'results', 'pool']);
  assert.equal(nextPageFor('pool', 'ADMIN'), 'team');
  assert.equal(nextPageFor('jds', 'RECRUITER'), 'wf1');
  assert.equal(nextPageFor('hm_candidates', 'HIRING_MANAGER'), null);
});

test('every journey page has a route, a title and steps', () => {
  for (const role of ['RECRUITER', 'ADMIN', 'HIRING_MANAGER']) {
    for (let page = 'dashboard'; page; page = nextPageFor(page, role)) {
      assert.ok(PAGE_ROUTES[page], page);
      assert.ok(PAGE_TITLES[page], page);
      assert.ok(TOURS[tourKeyFor(page, role)]?.steps.length, page);
    }
  }
});

test('steps anchor to data-guide attributes only', () => {
  for (const [key, tour] of Object.entries(TOURS)) {
    for (const item of tour.steps) assert.match(item.target, /^\[data-guide="[^"]+"\]$/, `${key}: ${item.title}`);
  }
});
