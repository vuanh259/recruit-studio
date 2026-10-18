import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { GuideProvider, isVisible, useGuide, useGuideScreen } from '../src/guide/GuideContext.jsx';
import Term from '../src/guide/Term.jsx';
import WelcomeModal from '../src/guide/WelcomeModal.jsx';
import { TOURS } from '../src/guide/guideContent.js';

vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => ({ user: { id: 'guide-user', role: 'RECRUITER', full_name: 'Test User' } }) }));
let guide;
/** Expose provider actions while rendering all real tour anchors. */
function Probe({ modalScreen = false }) {
  guide = useGuide(); useGuideScreen(modalScreen ? 'detail' : null);
  return <><output data-testid="guide-state">{guide.pageKey}:{String(guide.active)}</output>
    {TOURS.overview.steps.map(step => <div key={step.target} data-guide={step.target.match(/"(.+)"/)[1]}>Anchor {step.title}</div>)}</>;
}

beforeEach(() => {
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockReturnValue({ x: 20, y: 20, top: 20, left: 20, right: 220, bottom: 80, width: 200, height: 60 });
});

it('welcome completes, opens the guide and persists onboarding per user', async () => {
  render(<MemoryRouter initialEntries={['/dashboard']}><GuideProvider><Probe /></GuideProvider></MemoryRouter>);
  fireEvent.click(screen.getByRole('button', { name: 'Mở hướng dẫn' }));
  expect(await screen.findByRole('complementary', { name: 'Hướng dẫn' })).toBeInTheDocument();
  await waitFor(() => expect(guide.active).toBe(0));
  expect(JSON.parse(localStorage.getItem('hb_guide_v1:guide-user')).welcomeDone).toBe(true);
  expect(document.querySelector('.guide-ring')).toBeInTheDocument();
});

it('tour supports next/previous, keyboard, glossary search and page navigation', async () => {
  localStorage.setItem('hb_guide_v1:guide-user', JSON.stringify({ welcomeDone: true }));
  render(<MemoryRouter initialEntries={['/dashboard']}><GuideProvider><Probe /></GuideProvider></MemoryRouter>);
  act(() => guide.openPanel()); act(() => guide.start());
  expect(guide.active).toBe(0);
  fireEvent.keyDown(window, { key: 'ArrowRight' }); expect(guide.active).toBe(1);
  fireEvent.keyDown(window, { key: 'ArrowLeft' }); expect(guide.active).toBe(0);
  act(() => guide.highlight(2)); expect(guide.active).toBe(2);
  fireEvent.change(screen.getByLabelText('Tìm thuật ngữ'), { target: { value: 'absent-term' } });
  expect(screen.getByText('Không tìm thấy thuật ngữ.')).toBeInTheDocument();
  fireEvent.keyDown(window, { key: 'Escape' }); expect(guide.active).toBeNull();
  fireEvent.keyDown(window, { key: '?' }); expect(screen.queryByRole('complementary')).toBeNull();
  act(() => guide.goNextPage());
  expect(guide.pageKey).not.toBe('overview');
});

it('modal screen owns the tour and reset opens onboarding again', async () => {
  localStorage.setItem('hb_guide_v1:guide-user', '{invalid');
  const view = render(<MemoryRouter><GuideProvider><Probe modalScreen /></GuideProvider></MemoryRouter>);
  expect(guide.pageKey).toBe('detail');
  fireEvent.click(screen.getByText('Để sau'));
  act(() => guide.openWelcome()); expect(screen.getByRole('dialog')).toBeInTheDocument();
  fireEvent.click(screen.getByText('Để sau')); act(() => guide.resetGuide());
  expect(screen.getByRole('dialog')).toBeInTheDocument();
  view.unmount(); expect(isVisible('[data-missing]')).toBe(false);
});

it('glossary popover closes on Escape and outside click and unknown terms render nothing', () => {
  const view = render(<Term k="weights" />);
  fireEvent.click(screen.getByRole('button')); expect(screen.getByRole('tooltip')).toHaveTextContent('100%');
  fireEvent.keyDown(document, { key: 'Escape' }); expect(screen.queryByRole('tooltip')).toBeNull();
  fireEvent.click(screen.getByRole('button')); fireEvent.pointerDown(document.body);
  expect(screen.queryByRole('tooltip')).toBeNull();
  view.rerender(<Term k="unknown" />); expect(view.container).toBeEmptyDOMElement();
});

it('HM welcome uses the review flow and close defers onboarding', () => {
  const finish = vi.fn(); render(<WelcomeModal role="HIRING_MANAGER" name="Test Manager" onFinish={finish} />);
  expect(screen.getByText('Mở hồ sơ chuyển tiếp')).toBeInTheDocument();
  fireEvent.click(screen.getByLabelText('Đóng cửa sổ')); expect(finish).toHaveBeenCalledWith(false);
});
