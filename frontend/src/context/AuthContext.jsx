import { createContext, useContext, useEffect, useState } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { getToken, setToken, request } from '../services/api.js';
import { Loading } from '../components/ui/Primitives.jsx';

const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    function expired() { setToken(''); setUser(null); }
    window.addEventListener('auth-expired', expired);
    if (getToken()) request('/auth/me').then(value => { if (live) setUser(value); }).catch(err => {
      if (live) { if (err.status === 401 || err.status === 403) expired(); else setError(err.message); }
    }).finally(() => { if (live) setLoading(false); });
    else setLoading(false);
    return () => { live = false; window.removeEventListener('auth-expired', expired); };
  }, []);
  async function login(body) {
    const result = await request('/auth/login', { method: 'POST', body });
    setToken(result.token); setUser(result.user); setError('');
    return result.user;
  }
  async function logout() {
    const revoke = request('/auth/logout', { method: 'POST' });
    setToken(''); setUser(null);
    await revoke;
  }
  const manager = user?.role === 'ADMIN';
  return <AuthContext.Provider value={{ user, manager, loading, error, login, logout }}>{children}</AuthContext.Provider>;
}
export const useAuth = () => useContext(AuthContext);
export function RequireAuth({ managerOnly = false }) {
  const { user, manager, loading, error } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (error && !user) return <div className="not-found"><h1>Chưa kết nối được</h1><p role="alert">{error}</p><button className="button" onClick={() => window.location.reload()}>Thử lại</button></div>;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname + location.search }} replace />;
  if (managerOnly && !manager) return <Navigate to="/dashboard" replace />;
  return <Outlet />;
}
