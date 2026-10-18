import { act, fireEvent, render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { expect, it, vi } from 'vitest';
import UsageTracker from '../src/components/workspace/UsageTracker.jsx';
import { setUsageEnabled } from '../src/services/usage.js';

it('tracker records activity only after consent and never includes document text or route queries', async () => {
  vi.useFakeTimers(); fetch.mockResolvedValue({ ok: true });
  sessionStorage.setItem('recruit-studio-session', 'test-token');
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
  const view = render(<MemoryRouter initialEntries={['/candidates?private=do-not-send']}><UsageTracker /></MemoryRouter>);
  await act(async () => vi.advanceTimersByTimeAsync(31000)); expect(fetch).not.toHaveBeenCalled();
  act(() => setUsageEnabled(true));
  fireEvent.pointerMove(window); await act(async () => vi.advanceTimersByTimeAsync(31000));
  const events = fetch.mock.calls.map(([, options]) => JSON.parse(options.body));
  expect(events.some(event => event.event_name === 'active_time' && event.active_seconds === 30)).toBe(true);
  expect(JSON.stringify(events)).not.toContain('do-not-send');
  expect(events.every(event => !('cv_text' in event))).toBe(true);
  fireEvent(document, new Event('visibilitychange'));
  view.unmount();
});

it('hidden and inactive tabs do not accumulate active time; opt-out stops sending', async () => {
  vi.useFakeTimers(); fetch.mockResolvedValue({ ok: true });
  sessionStorage.setItem('recruit-studio-session', 'test-token'); setUsageEnabled(true);
  let visibility = 'hidden';
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => visibility });
  render(<MemoryRouter><UsageTracker /></MemoryRouter>);
  await act(async () => vi.advanceTimersByTimeAsync(90000));
  expect(fetch.mock.calls.every(([, options]) => JSON.parse(options.body).event_name !== 'active_time')).toBe(true);
  visibility = 'visible'; fireEvent.keyDown(window, { key: 'a' });
  await act(async () => vi.advanceTimersByTimeAsync(10000)); act(() => setUsageEnabled(false));
  const calls = fetch.mock.calls.length;
  await act(async () => vi.advanceTimersByTimeAsync(60000)); expect(fetch).toHaveBeenCalledTimes(calls);
});
