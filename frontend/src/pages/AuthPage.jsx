import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { ShieldCheck, ArrowRight, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { request } from '../services/api.js';
import { Brand, Alert, Loading } from '../components/ui/Primitives.jsx';

export default function AuthPage({ register = false }) {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate(); const location = useLocation();
  const [error, setError] = useState(''); const [success, setSuccess] = useState(''); const [busy, setBusy] = useState(false);
  if (loading) return <Loading />;
  if (user) {
    const from = location.state?.from;
    return <Navigate to={from?.startsWith('/') && !from.startsWith('//') ? from : ['ADMIN', 'HR_MANAGER'].includes(user.role) ? '/admin/users' : '/dashboard'} replace />;
  }
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    const form = new FormData(event.currentTarget);
    const body = { email: form.get('email'), password: form.get('password') };
    try {
      if (register) {
        if (body.password !== form.get('confirm')) throw new Error('Mật khẩu xác nhận chưa khớp.');
        const result = await request('/auth/register', { method: 'POST', body: { ...body, full_name: form.get('full_name'), role: form.get('role') || 'HIRING_MANAGER' } });
        setSuccess(result.message);
      } else {
        const account = await login(body);
        const from = location.state?.from;
        navigate(from?.startsWith('/') && !from.startsWith('//') ? from : ['ADMIN', 'HR_MANAGER'].includes(account.role) ? '/admin/users' : '/dashboard', { replace: true });
      }
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <main className="auth-page"><section className="auth-story"><Brand /><div><span className="eyebrow">RECRUIT STUDIO / YOUR TEAM</span><h1>Đúng người.<br />Cùng một đội.</h1><p>Một không gian chung để tuyển dụng, đánh giá và xây dựng đội ngũ của bạn.</p><div className="auth-benefit"><ShieldCheck /><span>Quyền truy cập theo vai trò</span></div><div className="auth-benefit"><Users /><span>Hợp tác chặt chẽ giữa HR & Hiring Manager</span></div></div><small>AI gợi ý. Bạn quyết định.</small></section><section className="auth-form-panel"><div className="auth-card"><Link to="/" className="muted">← Trang chủ</Link><h2>{register ? 'Đăng ký tài khoản' : 'Chào mừng trở lại'}</h2><p>{register ? 'Tạo tài khoản Hiring Manager hoặc Recruiter để tham gia quy trình.' : 'Đăng nhập để tiếp tục công việc tuyển dụng.'}</p><Alert>{error}</Alert>{success ? <div className="note-panel" role="status"><ShieldCheck /><h3>Thành công</h3><p>{success}</p><Link className="button primary" to="/login">Đến đăng nhập</Link></div> : <form onSubmit={submit}>{register && <><label className="field">Họ và tên<input name="full_name" autoComplete="name" minLength={2} maxLength={100} required /></label><label className="field">Vai trò công việc<select name="role" defaultValue="HIRING_MANAGER"><option value="HIRING_MANAGER">Hiring Manager (Đánh giá chuyên môn ứng viên)</option><option value="RECRUITER">Recruiter (Tuyển dụng & sàng lọc CV)</option></select></label></>}<label className="field">Email công việc<input name="email" type="email" autoComplete="email" maxLength={254} placeholder="ban@congty.vn" required /></label><label className="field">Mật khẩu<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'} minLength={6} maxLength={128} required />{register && <small>Từ 6 đến 128 ký tự.</small>}</label>{register && <label className="field">Xác nhận mật khẩu<input name="confirm" type="password" autoComplete="new-password" minLength={6} maxLength={128} required /></label>}<button type="submit" className="button primary" disabled={busy}>{busy ? 'Đang xử lý…' : register ? 'Tạo tài khoản ngay' : 'Đăng nhập'}<ArrowRight size={17} /></button></form>}<p className="auth-switch">{register ? 'Đã có tài khoản?' : 'Chưa có tài khoản?'} <Link to={register ? '/login' : '/register'}>{register ? 'Đăng nhập' : 'Đăng ký'}</Link></p></div></section></main>;
}
