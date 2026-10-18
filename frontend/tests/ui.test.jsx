import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import Select from '../src/components/ui/Select.jsx';
import Modal from '../src/components/ui/Modal.jsx';
import TaskProgress from '../src/components/ui/TaskProgress.jsx';
import ErrorBoundary from '../src/components/ui/ErrorBoundary.jsx';
import * as UI from '../src/components/ui/Primitives.jsx';
import DocumentPane from '../src/components/workspace/DocumentPane.jsx';
import { useAsync } from '../src/hooks/useAsync.js';

describe('job picker regression', () => {
  const options = [{ value: 'a', label: 'AI' }, { value: 'b', label: 'Backend' }, { value: 'c', label: 'Closed', disabled: true }];

  it('keeps the portal open while scrolling inside and chooses the current campaign', async () => {
    const change = vi.fn();
    const user = userEvent.setup();
    render(<Select value="a" options={options} onChange={change} ariaLabel="Campaign" />);
    await user.click(screen.getByRole('button', { name: 'Campaign' }));
    fireEvent.scroll(screen.getByRole('listbox'));
    expect(screen.getByRole('listbox')).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Closed' })).toBeDisabled();
    fireEvent.mouseEnter(screen.getByRole('option', { name: 'Backend' }));
    await user.click(screen.getByRole('option', { name: 'Backend' }));
    expect(change).toHaveBeenCalledWith('b');
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
  });

  it('supports arrows, Home/End, Enter, Escape and outside events', () => {
    const change = vi.fn();
    render(<Select value="a" options={options.slice(0, 2)} onChange={change} ariaLabel="Campaign" />);
    const trigger = screen.getByRole('button');
    fireEvent.keyDown(trigger, { key: 'ArrowDown' });
    fireEvent.keyDown(trigger, { key: 'End' });
    fireEvent.keyDown(trigger, { key: 'Home' });
    fireEvent.keyDown(trigger, { key: 'ArrowUp' });
    fireEvent.keyDown(trigger, { key: 'Enter' });
    expect(change).toHaveBeenCalledWith('b');
    for (const close of [() => fireEvent.keyDown(document, { key: 'Escape' }),
      () => fireEvent.pointerDown(document.body), () => fireEvent.scroll(window), () => fireEvent.resize(window)]) {
      fireEvent.click(trigger); close(); expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
    }
  });

  it('does not open an empty or disabled picker and places it above when necessary', () => {
    const { rerender } = render(<Select value="" options={[]} onChange={vi.fn()} ariaLabel="Campaign" />);
    fireEvent.click(screen.getByRole('button')); expect(screen.queryByRole('listbox')).toBeNull();
    rerender(<Select value="a" disabled options={options} onChange={vi.fn()} ariaLabel="Campaign" />);
    expect(screen.getByRole('button')).toBeDisabled();
    rerender(<Select value="a" options={options} onChange={vi.fn()} ariaLabel="Campaign" />);
    vi.spyOn(screen.getByRole('button'), 'getBoundingClientRect').mockReturnValue({ top: 700, bottom: 730, left: 10, width: 200 });
    fireEvent.keyDown(screen.getByRole('button'), { key: ' ' });
    expect(Number.parseFloat(screen.getByRole('listbox').style.top)).toBeLessThan(700);
  });
});

it('modal handles maximize, cancel, backdrop and explicit close independently', () => {
  const close = vi.fn();
  render(<Modal title="Evidence" onClose={close} comparison footer={<span>Footer</span>}>Details</Modal>);
  const dialog = screen.getByRole('dialog');
  fireEvent.click(screen.getByLabelText('Phóng to toàn màn hình'));
  expect(dialog).toHaveClass('is-maximized');
  fireEvent.click(screen.getByLabelText('Thu nhỏ cửa sổ')); expect(dialog).not.toHaveClass('is-maximized');
  fireEvent(dialog, new Event('cancel', { cancelable: true }));
  fireEvent.click(dialog, { clientX: 30, clientY: 30 });
  fireEvent.click(screen.getByLabelText('Đóng cửa sổ'));
  expect(close).toHaveBeenCalledTimes(3);
});

it('primitives preserve score thresholds, null scores, alerts and searchable input', () => {
  const change = vi.fn();
  render(<MemoryRouter><UI.Brand light /><UI.LinkButton to="/workflow">Start</UI.LinkButton>
    <UI.Button busy>Saving</UI.Button><UI.Arrow /><UI.Score value={92} /><UI.Score value={75} />
    <UI.Score value={50} /><UI.Score value={null} /><UI.Score value={90} tier="tier-interview" />
    <UI.Badge status="OPEN" /><UI.Badge tone="red">INJECTION</UI.Badge><UI.Avatar name="Test User" />
    <UI.SearchInput value="AI" onChange={change} /><UI.Alert>Failure</UI.Alert><UI.Alert />
    <UI.EmptyState title="Nothing" action={<button>Add</button>}>Try again</UI.EmptyState>
    <UI.PageHeading eyebrow="HR" title="Hiring" description="Review"><button>Create</button></UI.PageHeading>
    <UI.Metrics items={[{ label: 'Candidates', value: null }]} /><UI.Loading /></MemoryRouter>);
  expect(screen.getByText('92').closest('.score')).toHaveClass('score-high');
  expect(screen.getByText('75').closest('.score')).toHaveClass('score-mid');
  expect(screen.getByText('Chưa chấm')).toBeInTheDocument();
  expect(screen.getByText('Saving')).toBeDisabled();
  expect(screen.getByRole('alert')).toHaveTextContent('Failure');
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'SQL' } });
  fireEvent.click(screen.getByLabelText('Xóa tìm kiếm'));
  expect(change.mock.calls).toEqual([['SQL'], ['']]);
});

it('clamps progress and hides a zero-size batch', () => {
  const { rerender, container } = render(<TaskProgress total={0} />);
  expect(container).toBeEmptyDOMElement();
  rerender(<TaskProgress label="Scoring" completed={5} total={3} current="Candidate" failed={1} active />);
  expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100');
  expect(screen.getByText(/1 lỗi/)).toBeInTheDocument();
});

it('highlights evidence on the original text and scrolls only when requested', () => {
  const props = { title: 'CV', eyebrow: 'Original', ranges: [{ start: 0, end: 6 }], selected: true };
  const { rerender, container } = render(<DocumentPane {...props} text={'Python APIs\n\nSQL'} scrollRequest={1} />);
  expect(container.querySelector('mark')).toHaveTextContent('Python');
  expect(Element.prototype.scrollTo).toHaveBeenCalled();
  rerender(<DocumentPane {...props} text="" ranges={[]} empty="Missing text" />);
  expect(screen.getByText('Missing text')).toBeInTheDocument();
});

it('async hook clears busy on success and reports errors without throwing into the view', async () => {
  let current;
  function Probe() { current = useAsync(); return <span>{String(current.busy)}:{current.error}</span>; }
  render(<Probe />);
  await act(async () => expect(await current.run(() => Promise.resolve(42))).toBe(42));
  await act(async () => current.run(() => Promise.reject(new Error('Offline'))));
  expect(screen.getByText('false:Offline')).toBeInTheDocument();
  await act(async () => current.run(() => Promise.reject({})));
  expect(screen.getByText(/Không thể hoàn tất/)).toBeInTheDocument();
});

it('error boundary replaces a broken subtree without losing the recovery message', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {});
  function Broken() { throw new Error('Render failure'); }
  render(<ErrorBoundary><Broken /></ErrorBoundary>);
  expect(screen.getByRole('heading')).toHaveTextContent('Không thể hiển thị giao diện.');
  expect(screen.getByRole('button')).toHaveTextContent('Tải lại trang');
});
