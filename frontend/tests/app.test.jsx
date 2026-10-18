import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Outlet } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { makeCandidate, makeWorkspace } from './fixtures.js';
import { api, request } from '../src/services/api.js';
import App from '../src/app/App.jsx';

const state = vi.hoisted(() => ({ workspace: null, auth: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => state.auth, RequireAuth: () => <Outlet /> }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, request: vi.fn(), api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});

beforeEach(() => {
  state.workspace = makeWorkspace();
  state.auth = { user: { id: 'app-user', role: 'ADMIN', full_name: 'Test Admin' }, manager: true, loading: false, logout: vi.fn() };
  localStorage.setItem('hb_guide_v1:app-user', JSON.stringify({ welcomeDone: true }));
  request.mockImplementation(async path => path.startsWith('/analytics') ? { totals: { users: 0, sessions: 0, active_seconds: 0 }, event_counts: [] } : []);
  api.results.mockResolvedValue([]); api.library.mockResolvedValue({ items: [] });
});

it.each([
  ['/dashboard', 'Tìm đúng người.'], ['/jds', 'Một JD rõ ràng.'], ['/candidates', 'Hồ sơ, trong một không gian.'],
  ['/approved', 'Những ứng viên tiếp theo.'], ['/results', 'Kết quả qua mọi đợt tuyển.'], ['/pool', 'Kho ứng viên'],
  ['/workflow', 'Từ yêu cầu đến quyết định.'], ['/guide', 'Từng bước tuyển dụng.'],
  ['/usage', 'Mức độ sử dụng sản phẩm'], ['/admin/users', 'Đội ngũ tuyển dụng'], ['/missing', 'Trang này chưa có.'],
])('route %s loads the correct real page through the workspace shell', async (path, heading) => {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
  expect(await screen.findByRole('heading', { name: new RegExp(heading.replaceAll('.', '\\.')) }, { timeout: 5000 })).toBeInTheDocument();
  if (path !== '/missing') expect(screen.getByRole('navigation', { name: 'Điều hướng chính' })).toBeInTheDocument();
});

it('workspace controls open/close mobile navigation, refresh data and show settings', async () => {
  render(<MemoryRouter initialEntries={['/dashboard']}><App /></MemoryRouter>);
  await screen.findByRole('navigation', { name: 'Điều hướng chính' });
  fireEvent.click(screen.getByLabelText('Mở điều hướng'));
  expect(document.querySelector('.sidebar')).toHaveClass('is-open');
  fireEvent.click(screen.getAllByLabelText('Đóng điều hướng')[0]);
  expect(document.querySelector('.sidebar')).not.toHaveClass('is-open');
  fireEvent.click(screen.getByLabelText('Làm mới dữ liệu')); expect(state.workspace.refresh).toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: /Test Admin Admin/ }));
  expect(state.workspace.setSettingsOpen).toHaveBeenCalledWith(true);
});

it('HM navigation hides recruiter-only tools, keeps sender filters and exposes notices', async () => {
  state.auth.user.role = 'HIRING_MANAGER'; state.auth.manager = false;
  state.workspace.senderOptions = [{ value: 'all', label: 'All' }, { value: 'hr1', label: 'HR One' }];
  state.workspace.settingsOpen = true; state.workspace.notice = 'Saved'; state.workspace.error = 'Reconnect';
  render(<MemoryRouter initialEntries={['/candidates?sender=hr1']}><App /></MemoryRouter>);
  await screen.findByRole('heading', { name: 'Hồ sơ được chuyển tiếp' });
  expect(within(screen.getByRole('navigation', { name: 'Điều hướng chính' })).queryByText('Quản lý JD')).toBeNull();
  expect(state.workspace.setSenderFilter).toHaveBeenCalledWith('hr1');
  expect(screen.getByText('Saved')).toBeInTheDocument();
  expect(screen.getByText('Reconnect')).toBeInTheDocument();
  expect(screen.getByRole('dialog')).toHaveTextContent('Tài khoản của bạn');
});

it('shell shows disconnected/loading state without claiming successful synchronization', async () => {
  state.auth.user.role = 'RECRUITER'; state.auth.manager = false;
  state.workspace.connected = false; state.workspace.loading = true; state.workspace.jobs = [];
  state.workspace.job = null; state.workspace.candidates = [];
  render(<MemoryRouter initialEntries={['/workflow']}><App /></MemoryRouter>);
  await screen.findByRole('heading', { name: 'Từ yêu cầu đến quyết định.' });
  expect(screen.getAllByText('Mất kết nối')).toHaveLength(2);
  expect(screen.getByText('Chưa tải được JD')).toBeInTheDocument();
});
