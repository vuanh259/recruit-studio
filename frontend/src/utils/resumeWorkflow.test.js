import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { webcrypto } from 'node:crypto';

// Execute the component's actual coordinator with controlled API responses.
const source = readFileSync(new URL('../components/workflow/ResumeIntake.jsx', import.meta.url), 'utf8');
const body = source.slice(source.indexOf('  async function runPipeline(event) {'), source.indexOf('  function stopUpload()'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

test('preflight quality warnings stay with the accepted CV without blocking upload', async () => {
  const addBody = source.slice(source.indexOf('  async function addFiles(files) {'), source.indexOf('  async function removeExisting(row) {'));
  let entries = [], error = '';
  const warning = 'PDF_IMAGE_TEXT: Chữ trong ảnh có thể chưa được đọc.';
  const env = {
    checking: false, busy: false, entries, job: { id: 'job' }, crypto: webcrypto,
    PREFLIGHT_CONCURRENCY: 2, validateFile: () => {},
    setError: value => { error = value; }, setChecking: () => {}, setProgress: () => {},
    setEntries: update => { entries = update(entries); },
    api: { checkResumes: async () => ({ items: [] }), preflightResume: async () => ({ valid: true, warnings: [warning] }) },
    files: [{ name: 'cv.pdf', arrayBuffer: async () => new Uint8Array([1, 2, 3]).buffer }],
  };
  await new AsyncFunction(...Object.keys(env), `${addBody}\nawait addFiles(files);`)(...Object.values(env));
  assert.equal(entries.length, 1);
  assert.equal(entries[0].status, 'ready');
  assert.deepEqual(entries[0].warnings, [warning]);
  assert.equal(error, '');
  assert.match(source, /entry\.warnings\?\.map/);
});

async function run({ duplicate = false, failScreen = false, failRefresh = false, failUpload = false, stopped = false } = {}) {
  let entries = [{ id: 'one', label: 'CV one', source: 'file', file: {} },
    ...(duplicate ? [{ id: 'two', label: 'CV two', source: 'file', file: {} }] : [])];
  let busy = false, phase = '', error = '', progress = null;
  let screens = 0;
  const saved = [];
  const pipelineInFlight = { current: false }, stopRequested = { current: false }, uploadAbort = { current: null };
  const env = {
    entries, busy, checking: false, confirmed: true, job: { id: 'job', status: 'OPEN' }, candidates: [], unscreenedExisting: [], screeningOptions: {},
    pipelineInFlight, stopRequested, uploadAbort,
    setBusy: value => { busy = value; }, setPhase: value => { phase = value; }, setError: value => { error = value; },
    setProgress: value => { progress = typeof value === 'function' ? value(progress) : value; },
    setEntries: fn => { entries = fn(entries); },
    update: (id, patch) => { entries = entries.map(row => row.id === id ? { ...row, ...patch } : row); },
    uploadResume: async () => {
      if (failUpload) throw new Error('upload unavailable');
      if (stopped) stopRequested.current = true;
      return { application_id: 'same-application' };
    },
    api: {}, screen: async () => { screens++; if (failScreen) throw new Error('database unavailable'); },
    screeningKey: () => 'retry-key', clearScreeningKey: () => {},
    writeDrafts: async (_, rows) => { saved.push(...rows.map(row => ({ ...row }))); },
    refresh: () => { if (failRefresh) throw new Error('refresh failed'); }, notify: () => {}, onComplete: () => {},
  };
  await new AsyncFunction(...Object.keys(env), `${body}\nawait runPipeline({preventDefault(){}});`)(...Object.values(env));
  return { entries, busy, phase, error, screens, saved, pipelineInFlight, uploadAbort };
}

test('duplicate attachments are screened once and all rows complete', async () => {
  const result = await run({ duplicate: true });
  assert.equal(result.screens, 1);
  assert.equal(result.entries.length, 0);
  assert.deepEqual(result.saved.map(row => row.status), ['done', 'done']);
});
test('503 leaves all duplicate attachments retryable', async () => {
  const result = await run({ duplicate: true, failScreen: true });
  assert.equal(result.screens, 1);
  assert.deepEqual(result.entries.map(row => row.status), ['error', 'error']);
  assert.ok(result.entries.every(row => row.upload.application_id === 'same-application'));
  assert.equal(result.busy, false);
});
test('unexpected refresh exception releases UI and request locks', async () => {
  const result = await run({ failRefresh: true });
  assert.equal(result.error, 'refresh failed');
  assert.equal(result.busy, false);
  assert.equal(result.phase, 'idle');
  assert.equal(result.pipelineInFlight.current, false);
  assert.equal(result.uploadAbort.current, null);
});
test('upload failure never invokes screening', async () => {
  const result = await run({ failUpload: true });
  assert.equal(result.screens, 0);
  assert.equal(result.entries[0].status, 'error');
  assert.equal(result.busy, false);
});
test('stop after upload still screens the attached CV', async () => {
  const result = await run({ stopped: true });
  assert.equal(result.screens, 1);
  assert.equal(result.entries.length, 0);
});
