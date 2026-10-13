import { useEffect, useState } from 'react';
import { ShieldCheck, Users, Clock, UserCheck, Plus } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { request } from '../services/api.js';
import { Alert, Loading } from '../components/ui/Primitives.jsx';
import Modal from '../components/ui/Modal.jsx';

const statusNames = { PENDING: 'Chờ duyệt', ACTIVE: 'Đang hoạt động', DISABLED: 'Đã khóa' };
function Member({ member, self, busy, onSave }) {
  const [role, setRole] = useState(member.role);
  const [status, setStatus] = useState(member.account_status);
  return <tr><td><strong>{member.full_name}</strong>{self && <span className="badge">Bạn</span>}<small>{member.email}</small></td><td><select aria-label={`Vai trò của ${member.email}`} value={role} disabled={self || busy} onChange={e => setRole(e.target.value)}><option value="ADMIN">Admin</option><option value="RECRUITER">Recruiter</option><option value="HIRING_MANAGER">Hiring Manager</option></select></td><td><select aria-label={`Trạng thái của ${member.email}`} value={status} disabled={self || busy} onChange={e => setStatus(e.target.value)}>{Object.entries(statusNames).map(([value, text]) => <option value={value} key={value}>{text}</option>)}</select></td><td>{member.account_status === 'PENDING' && <button className="button primary" disabled={self || busy} onClick={() => onSave(member.id, role, 'ACTIVE')}>Duyệt</button>}<button className="button" disabled={self || busy || (role === member.role && status === member.account_status)} onClick={() => onSave(member.id, role, status)}>Lưu</button></td></tr>;
}
export default function TeamPage() {
  const { user } = useAuth();
  const [members, setMembers] = useState([]); const [loading, setLoading] = useState(true); const [busy, setBusy] = useState(false);
  const [error, setError] = useState(''); const [notice, setNotice] = useState(''); const [query, setQuery] = useState(''); const [filter, setFilter] = useState('ALL');
  const [creating, setCreating] = useState(false);
  const [createForm, setCreateForm] = useState({ full_name: '', email: '', password: '', role: 'HIRING_MANAGER', account_status: 'ACTIVE' });
  const [createError, setCreateError] = useState('');
  const [createBusy, setCreateBusy] = useState(false);

  async function load() { setMembers(await request('/admin/users')); }
  useEffect(() => { let live = true; request('/admin/users').then(rows => { if (live) setMembers(rows); }).catch(err => { if (live) setError(err.message); }).finally(() => { if (live) setLoading(false); }); return () => { live = false; }; }, []);
  async function save(id, role, account_status) {
    setBusy(true); setError(''); setNotice('');
    try { const result = await request(`/admin/users/${id}`, { method: 'PATCH', body: { role, account_status } }); await load(); setNotice(result.message); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function handleCreateUser(e) {
    e.preventDefault();
    setCreateBusy(true); setCreateError('');
    try {
      const res = await request('/admin/users', { method: 'POST', body: createForm });
      setCreating(false);
      setCreateForm({ full_name: '', email: '', password: '', role: 'HIRING_MANAGER', account_status: 'ACTIVE' });
      await load();
      setNotice(res.message);
    } catch (err) { setCreateError(err.message); } finally { setCreateBusy(false); }
  }
  const visible = members.filter(m => (filter === 'ALL' || m.account_status === filter) && `${m.full_name} ${m.email}`.toLowerCase().includes(query.toLowerCase()));
  return <section className="team-page"><span className="eyebrow">ADMIN</span><h1>Đội ngũ tuyển dụng</h1><p className="muted">Duyệt thành viên mới, phân quyền và quản lý quyền truy cập workspace.</p><div className="team-stats" data-guide="team-stats">{[[Users, 'Thành viên', members.length], [Clock, 'Chờ duyệt', members.filter(m => m.account_status === 'PENDING').length], [UserCheck, 'Hoạt động', members.filter(m => m.account_status === 'ACTIVE').length]].map(([Icon, label, count]) => <div key={label}><Icon size={21} /><strong>{count}</strong><span>{label}</span></div>)}</div><div className="note-panel"><ShieldCheck size={21} /><h3>Admin = toàn quyền hệ thống + quản lý đội ngũ</h3><p>Recruiter sử dụng đầy đủ nghiệp vụ tuyển dụng. Chỉ Admin được duyệt, khóa và phân quyền tài khoản. Thay đổi quyền sẽ kết thúc các phiên đăng nhập của thành viên.</p></div><Alert>{error}</Alert>{notice && <p role="status" className="note-panel">{notice}</p>}<div className="team-filters" data-guide="team-filters"><label className="field">Tìm thành viên<input value={query} onChange={e => setQuery(e.target.value)} placeholder="Tên hoặc email" /></label><label className="field">Trạng thái<select value={filter} onChange={e => setFilter(e.target.value)}><option value="ALL">Tất cả</option>{Object.entries(statusNames).map(([value, text]) => <option key={value} value={value}>{text}</option>)}</select></label><button className="button primary" onClick={() => { setCreateError(''); setCreating(true); }}><Plus size={16} /> Tạo tài khoản mới</button><button className="button" disabled={busy} onClick={() => { setError(''); load().catch(err => setError(err.message)); }}>Làm mới</button></div>{loading ? <Loading /> : <div className="team-table" data-guide="team-table"><table><thead><tr><th>Thành viên</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{visible.map(m => <Member key={`${m.id}-${m.role}-${m.account_status}`} member={m} self={m.id === user.id} busy={busy} onSave={save} />)}</tbody></table>{!visible.length && <p className="empty-state">Không có thành viên phù hợp.</p>}</div>}{creating && <Modal title="Tạo tài khoản thành viên mới" onClose={() => setCreating(false)}><form onSubmit={handleCreateUser} style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}><p className="muted" style={{ fontSize: '0.875rem', margin: 0 }}>Tạo tài khoản trực tiếp cho Admin, Hiring Manager hoặc Recruiter trong tổ chức mà không cần qua bước duyệt.</p><Alert>{createError}</Alert><label className="field">Họ và tên<input required minLength={2} value={createForm.full_name} onChange={e => setCreateForm(f => ({ ...f, full_name: e.target.value }))} placeholder="Nguyễn Văn A" /></label><label className="field">Email công việc<input required type="email" value={createForm.email} onChange={e => setCreateForm(f => ({ ...f, email: e.target.value }))} placeholder="hiringmanager@congty.vn" /></label><label className="field">Mật khẩu ban đầu<input required type="password" minLength={6} value={createForm.password} onChange={e => setCreateForm(f => ({ ...f, password: e.target.value }))} placeholder="Ít nhất 6 ký tự" /></label><label className="field">Vai trò tài khoản<select value={createForm.role} onChange={e => setCreateForm(f => ({ ...f, role: e.target.value }))}><option value="HIRING_MANAGER">Hiring Manager (Đánh giá chuyên môn ứng viên)</option><option value="RECRUITER">Recruiter (Tuyển dụng & sàng lọc CV)</option><option value="ADMIN">Admin (Quản trị hệ thống & đội ngũ)</option></select></label><label className="field">Trạng thái<select value={createForm.account_status} onChange={e => setCreateForm(f => ({ ...f, account_status: e.target.value }))}><option value="ACTIVE">Đang hoạt động (ACTIVE - Đăng nhập được ngay)</option><option value="PENDING">Chờ duyệt (PENDING)</option></select></label><div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}><button type="button" className="button" onClick={() => setCreating(false)}>Hủy</button><button type="submit" className="button primary" disabled={createBusy}>{createBusy ? 'Đang tạo…' : 'Xác nhận tạo tài khoản'}</button></div></form></Modal>}</section>;
}
