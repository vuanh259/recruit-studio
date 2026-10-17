import { useState } from 'react';
import Modal from '../ui/Modal.jsx';
import { Button, Badge, Alert } from '../ui/Primitives.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useGuide } from '../../guide/GuideContext.jsx';

const roleNames = { ADMIN: 'Admin', RECRUITER: 'Recruiter', HIRING_MANAGER: 'Hiring Manager' };

export default function SettingsModal({ onClose }) {
  const { user, logout } = useAuth(); const guide = useGuide(); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  async function signOut() { setBusy(true); try { await logout(); } catch (err) { setError(err.message); } finally { setBusy(false); } }
  return <Modal title="Tài khoản của bạn" onClose={onClose}><Badge tone="green">{roleNames[user?.role] || user?.role}</Badge><h3>{user?.full_name}</h3><p className="form-intro">{user?.email}</p><p className="hint">Phiên đăng nhập có hiệu lực tối đa 12 giờ. Đăng xuất sẽ thu hồi phiên này trên máy chủ.</p><section className="guide-settings"><h3>Hướng dẫn sử dụng</h3><div className="guide-settings-actions"><Button onClick={() => { onClose(); guide.openPanel(); }}>Mở bảng hướng dẫn</Button><Button variant="text" onClick={() => { onClose(); guide.resetGuide(); }}>Bắt đầu lại từ đầu</Button></div></section><Alert>{error}</Alert><div className="form-actions"><Button onClick={signOut} disabled={busy}>{busy ? 'Đang đăng xuất…' : 'Đăng xuất'}</Button></div></Modal>;
}
