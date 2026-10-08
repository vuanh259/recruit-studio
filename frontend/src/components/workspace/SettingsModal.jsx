import { useState } from 'react';
import Modal from '../ui/Modal.jsx';
import { Button, Badge, Alert } from '../ui/Primitives.jsx';
import { useAuth } from '../../context/AuthContext.jsx';

const roleNames = { ADMIN: 'Admin', RECRUITER: 'Recruiter', HIRING_MANAGER: 'Hiring Manager' };

export default function SettingsModal({ onClose }) {
  const { user, logout } = useAuth(); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  async function signOut() { setBusy(true); try { await logout(); } catch (err) { setError(err.message); } finally { setBusy(false); } }
  return <Modal title="Tài khoản của bạn" onClose={onClose}><Badge tone="green">{roleNames[user?.role] || user?.role}</Badge><h3>{user?.full_name}</h3><p className="form-intro">{user?.email}</p><p className="hint">Phiên đăng nhập có hiệu lực tối đa 12 giờ. Đăng xuất sẽ thu hồi phiên này trên máy chủ.</p><Alert>{error}</Alert><div className="form-actions"><Button onClick={signOut} disabled={busy}>{busy ? 'Đang đăng xuất…' : 'Đăng xuất'}</Button></div></Modal>;
}
