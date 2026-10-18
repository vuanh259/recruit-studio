import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { request } from '../src/services/api.js';
import LandingPage from '../src/pages/LandingPage.jsx';
import AuthPage from '../src/pages/AuthPage.jsx';
import TeamPage from '../src/pages/TeamPage.jsx';
import UsagePage from '../src/pages/UsagePage.jsx';
import GuidePage from '../src/pages/GuidePage.jsx';
import NotFoundPage from '../src/pages/NotFoundPage.jsx';

const state = vi.hoisted(() => ({ auth: null }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => state.auth }));
vi.mock('../src/services/api.js', async original => ({ ...await original(), request: vi.fn() }));
beforeEach(() => { state.auth = { user: null, loading: false, login: vi.fn() }; });

/** Display the real router destination for redirect assertions. */
function Destination() { const location = useLocation(); return <output>{location.pathname + location.search}</output>; }

/** Mount a page with navigation observable without a backend. */
function page(element, path = '/login') {
  return render(<MemoryRouter initialEntries={[path]}>{element}<Destination /></MemoryRouter>);
}

it('landing exposes real entry links, mobile navigation and the recruitment flow', () => {
  page(<LandingPage />, '/');
  expect(document.title).toMatch(/HireBrief/);
  expect(screen.getAllByRole('link', { name: /Đăng ký/ })[0]).toHaveAttribute('href', '/register');
  const menu = screen.getByRole('button', { name: 'Menu' });
  fireEvent.click(menu); expect(menu).toHaveAttribute('aria-expanded', 'true');
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Điều hướng trang chủ' })).getByRole('link', { name: 'Cách hoạt động' }));
  expect(menu).toHaveAttribute('aria-expanded', 'false');
  expect(screen.getByLabelText('Cấu trúc giao diện HireBrief')).toBeInTheDocument();
});

it('landing observer reveals sections and signed-in entry uses the account name', () => {
  const disconnect = vi.fn();
  vi.stubGlobal('IntersectionObserver', class {
    constructor(callback) { this.callback = callback; }
    observe(target) { this.callback([{ target, isIntersecting: true }]); }
    unobserve() {} disconnect = disconnect;
  });
  state.auth.user = { full_name: 'Test Recruiter' };
  const view = page(<LandingPage />, '/');
  expect(screen.getByRole('link', { name: /Test Recruiter/ })).toHaveAttribute('href', '/dashboard');
  view.unmount(); expect(disconnect).toHaveBeenCalled();
});

it('login sends credentials and navigates only after success', async () => {
  state.auth.login.mockResolvedValue({ role: 'RECRUITER' });
  page(<AuthPage />);
  fireEvent.change(screen.getByLabelText('Email công việc'), { target: { value: 'hr@example.test' } });
  fireEvent.change(screen.getByLabelText('Mật khẩu'), { target: { value: 'test-password' } });
  fireEvent.click(screen.getByRole('button', { name: 'Đăng nhập' }));
  await waitFor(() => expect(state.auth.login).toHaveBeenCalledWith({ email: 'hr@example.test', password: 'test-password' }));
  expect(await screen.findByText('/dashboard')).toBeInTheDocument();
});

it('failed login remains on the page with the server message', async () => {
  state.auth.login.mockRejectedValue(new Error('Invalid credentials'));
  page(<AuthPage />);
  fireEvent.submit(screen.getByLabelText('Mật khẩu').closest('form'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials');
  expect(screen.getByText('/login')).toBeInTheDocument();
});

it('registration validates confirmation then sends the chosen role', async () => {
  request.mockResolvedValue({ message: 'Waiting for approval' });
  page(<AuthPage register />, '/register');
  fireEvent.change(screen.getByLabelText('Họ và tên'), { target: { value: 'Test Recruiter' } });
  fireEvent.change(screen.getByLabelText('Email công việc'), { target: { value: 'hr@example.test' } });
  fireEvent.change(screen.getByLabelText('Mật khẩu', { exact: false, selector: 'input[name=password]' }), { target: { value: 'test-password' } });
  fireEvent.submit(screen.getByLabelText('Họ và tên').closest('form'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Mật khẩu xác nhận chưa khớp');
  fireEvent.change(screen.getByLabelText('Xác nhận mật khẩu'), { target: { value: 'test-password' } });
  fireEvent.change(screen.getByLabelText('Vai trò công việc'), { target: { value: 'RECRUITER' } });
  fireEvent.submit(screen.getByLabelText('Họ và tên').closest('form'));
  expect(await screen.findByText('Waiting for approval')).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith('/auth/register', expect.objectContaining({ body: expect.objectContaining({ role: 'RECRUITER' }) }));
});

it('signed-in admin redirects and pending session shows loading', () => {
  state.auth.loading = true;
  const view = page(<AuthPage />);
  expect(screen.getByText('Đang tải dữ liệu…')).toBeInTheDocument();
  state.auth.loading = false; state.auth.user = { role: 'ADMIN' };
  view.rerender(<MemoryRouter><AuthPage /><Destination /></MemoryRouter>);
  expect(screen.getByText('/admin/users')).toBeInTheDocument();
});

it('team approval preserves the self-account guard and updates the selected user', async () => {
  state.auth.user = { id: 'self', role: 'ADMIN' };
  const members = [{ id: 'self', email: 'self@example.test', full_name: 'Admin', role: 'ADMIN', account_status: 'ACTIVE' },
    { id: 'new', email: 'new@example.test', full_name: 'New HR', role: 'RECRUITER', account_status: 'PENDING' }];
  request.mockImplementation(async (_path, options) => options ? { message: 'Updated member' } : members);
  page(<TeamPage />, '/admin/users');
  expect(await screen.findByLabelText('Vai trò của self@example.test')).toBeDisabled();
  fireEvent.change(screen.getByLabelText('Vai trò của new@example.test'), { target: { value: 'HIRING_MANAGER' } });
  fireEvent.click(screen.getByRole('button', { name: 'Duyệt' }));
  expect(await screen.findByText('Updated member')).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith('/admin/users/new', expect.objectContaining({ body: { role: 'HIRING_MANAGER', account_status: 'ACTIVE' } }));
  fireEvent.change(screen.getByPlaceholderText('Tên hoặc email'), { target: { value: 'absent' } });
  expect(screen.getByText('Không có thành viên phù hợp.')).toBeInTheDocument();
});

it('team create captures all fields, reloads members and reports creation failures', async () => {
  state.auth.user = { id: 'self' };
  request.mockImplementation(async (_path, options) => options ? { message: 'Created member' } : []);
  page(<TeamPage />);
  fireEvent.click(screen.getByText(/Tạo tài khoản mới/));
  const dialog = within(screen.getByRole('dialog'));
  for (const [label, value] of [['Họ và tên', 'Test Manager'], ['Email công việc', 'hm@example.test'], ['Mật khẩu ban đầu', 'test-password']]) {
    fireEvent.change(dialog.getByLabelText(label), { target: { value } });
  }
  fireEvent.change(dialog.getByLabelText('Vai trò tài khoản'), { target: { value: 'RECRUITER' } });
  fireEvent.click(dialog.getByText('Xác nhận tạo tài khoản'));
  expect(await screen.findByText('Created member')).toBeInTheDocument();
  request.mockRejectedValue(new Error('Cannot create'));
  fireEvent.click(screen.getByText(/Tạo tài khoản mới/));
  fireEvent.submit(screen.getByRole('dialog').querySelector('form'));
  expect(await screen.findByText('Cannot create')).toBeInTheDocument();
});

it('usage requires opt-in, changes reporting period and sends only consented feedback', async () => {
  request.mockResolvedValue({ totals: { users: 2, sessions: 3, active_seconds: 120 }, event_counts: [{ event_name: 'job_saved', count: 2 }] });
  fetch.mockResolvedValue({ ok: true }); sessionStorage.setItem('recruit-studio-session', 'synthetic-token');
  page(<UsagePage />, '/usage');
  expect(await screen.findByText(/2 người dùng/)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Có', exact: true })).toBeDisabled();
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.change(screen.getByLabelText('Khoảng thời gian'), { target: { value: '7' } });
  await waitFor(() => expect(request).toHaveBeenCalledWith('/analytics/usage/summary?days=7'));
  fireEvent.click(screen.getByRole('button', { name: 'Có', exact: true }));
  expect(await screen.findByText('Đã ghi nhận phản hồi trong phiên này.')).toBeInTheDocument();
  vi.spyOn(window, 'confirm').mockReturnValue(true);
  fireEvent.click(screen.getByText('Xóa dữ liệu sử dụng của tôi'));
  await waitFor(() => expect(request).toHaveBeenCalledWith('/analytics/usage/events', { method: 'DELETE' }));
});

it('usage failure is visible and full guide switches HR/HM instructions', async () => {
  request.mockRejectedValue(new Error('Summary unavailable'));
  const view = page(<UsagePage />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Summary unavailable');
  view.unmount(); page(<GuidePage />);
  expect(screen.getByText('Tạo và chọn JD')).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Hiring Manager' }));
  expect(screen.getByText('Mở hồ sơ chuyển tiếp')).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Recruiter / HR' }));
  expect(screen.getByText('Tạo và chọn JD')).toBeInTheDocument();
});

it('not-found page offers navigation back to the application', () => {
  page(<NotFoundPage />, '/missing');
  expect(screen.getAllByRole('link').length).toBeGreaterThan(0);
});
