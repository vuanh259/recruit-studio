import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { AuthProvider, RequireAuth, useAuth } from '../src/context/AuthContext.jsx';
import { request, setToken } from '../src/services/api.js';

vi.mock('../src/services/api.js', async original => ({ ...await original(), request: vi.fn() }));
let auth;
/** Expose the real auth context together with route guards. */
function Probe() { auth = useAuth(); return <span>{auth.user?.full_name || 'Guest'}</span>; }

/** Render protected and fallback destinations to verify redirects. */
function mount(managerOnly = false) {
  return render(<MemoryRouter initialEntries={['/private']}><AuthProvider><Probe /><Routes>
    <Route element={<RequireAuth managerOnly={managerOnly} />}><Route path="/private" element={<h1>Protected</h1>} /></Route>
    <Route path="/login" element={<h1>Login</h1>} /><Route path="/dashboard" element={<h1>Dashboard</h1>} />
  </Routes></AuthProvider></MemoryRouter>);
}

it('guest is redirected and login updates both token and current user', async () => {
  mount(); expect(await screen.findByRole('heading')).toHaveTextContent('Login');
  request.mockResolvedValue({ token: 'test-token', user: { full_name: 'Test HR', role: 'RECRUITER' } });
  await act(async () => auth.login({ email: 'hr@example.test', password: 'test-password' }));
  expect(screen.getByText('Test HR')).toBeInTheDocument(); expect(sessionStorage.getItem('recruit-studio-session')).toBe('test-token');
  await act(async () => auth.logout()); expect(screen.getByText('Guest')).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith('/auth/logout', { method: 'POST' });
});

it('current session is restored and auth-expired clears local account state', async () => {
  setToken('saved-token'); request.mockResolvedValue({ full_name: 'Admin', role: 'ADMIN' });
  mount(true); expect(await screen.findByText('Protected')).toBeInTheDocument();
  expect(auth.manager).toBe(true);
  act(() => window.dispatchEvent(new Event('auth-expired')));
  expect(await screen.findByRole('heading')).toHaveTextContent('Login');
  expect(sessionStorage.getItem('recruit-studio-session')).toBeNull();
});

it('non-admin cannot open admin-only routes', async () => {
  setToken('saved-token'); request.mockResolvedValue({ full_name: 'HR', role: 'RECRUITER' });
  mount(true); expect(await screen.findByText('Dashboard')).toBeInTheDocument();
  expect(screen.queryByText('Protected')).toBeNull();
});

it.each([401, 403, 503])('session restore failure %s never exposes protected content', async status => {
  setToken('saved-token'); request.mockRejectedValue(Object.assign(new Error('Session unavailable'), { status }));
  mount();
  if (status === 503) expect(await screen.findByRole('alert')).toHaveTextContent('Session unavailable');
  else expect(await screen.findByRole('heading')).toHaveTextContent('Login');
  expect(screen.queryByText('Protected')).toBeNull();
});
