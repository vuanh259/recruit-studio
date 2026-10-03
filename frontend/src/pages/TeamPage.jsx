import { useEffect, useState } from 'react';
import { ShieldCheck, Users, Clock, UserCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { request } from '../services/api.js';
import { Alert, Loading } from '../components/ui/Primitives.jsx';

const statusNames = { PENDING: 'Chờ duyệt', ACTIVE: 'Đang hoạt động', DISABLED: 'Đã khóa' };
function Member({ member, self, busy, onSave }) {
  const [role, setRole] = useState(member.role === 'ADMIN' ? 'HR_MANAGER' : member.role);
  const [status, setStatus] = useState(member.account_status);
  return <tr><td><strong>{member.full_name}</strong>{self && <span className="badge">Bạn</span>}<small>{member.email}</small></td><td><select aria-label={`Vai trò của ${member.email}`} value={role} disabled={self || busy} onChange={e => setRole(e.target.value)}><option value="RECRUITER">Recruiter</option><option value="HR_MANAGER">HR Manager</option><option value="HIRING_MANAGER">Hiring Manager</option></select></td><td><select aria-label={`Trạng thái của ${member.email}`} value={status} disabled={self || busy} onChange={e => setStatus(e.target.value)}>{Object.entries(statusNames).map(([value, text]) => <option value={value} key={value}>{text}</option>)}</select></td><td>{member.account_status === 'PENDING' && <button className="button primary" disabled={self || busy} onClick={() => onSave(member.id, role, 'ACTIVE')}>Duyệt</button>}<button className="button" disabled={self || busy || (role === member.role && status === member.account_status)} onClick={() => onSave(member.id, role, status)}>Lưu</button></td></tr>;
}
export default function TeamPage() {
  const { user } = useAuth();
  const [members, setMembers] = useState([]); const [loading, setLoading] = useState(true); const [busy, setBusy] = useState(false);
  const [error, setError] = useState(''); const [notice, setNotice] = useState(''); const [query, setQuery] = useState(''); const [filter, setFilter] = useState('ALL');
  async function load() { setMembers(await request('/admin/users')); }
  useEffect(() => { let live = true; request('/admin/users').then(rows => { if (live) setMembers(rows); }).catch(err => { if (live) setError(err.message); }).finally(() => { if (live) setLoading(false); }); return () => { live = false; }; }, []);
  async function save(id, role, account_status) {
    setBusy(true); setError(''); setNotice('');
    try { const result = await request(`/admin/users/${id}`, { method: 'PATCH', body: { role, account_status } }); await load(); setNotice(result.message); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  const visible = members.filter(m => (filter === 'ALL' || m.account_status === filter) && `${m.full_name} ${m.email}`.toLowerCase().includes(query.toLowerCase()));
  return <section className="team-page"><span className="eyebrow">HR MANAGER</span><h1>Đội ngũ tuyển dụng</h1><p className="muted">Duyệt thành viên mới, phân quyền và quản lý quyền truy cập workspace.</p><div className="team-stats">{[[Users, 'Thành viên', members.length], [Clock, 'Chờ duyệt', members.filter(m => m.account_status === 'PENDING').length], [UserCheck, 'Hoạt động', members.filter(m => m.account_status === 'ACTIVE').length]].map(([Icon, label, count]) => <div key={label}><Icon size={21} /><strong>{count}</strong><span>{label}</span></div>)}</div><div className="note-panel"><ShieldCheck size={21} /><h3>HR Manager = quyền Recruiter + quản lý đội ngũ</h3><p>Recruiter sử dụng đầy đủ nghiệp vụ tuyển dụng. Chỉ Manager được duyệt, khóa và phân quyền tài khoản. Thay đổi quyền sẽ kết thúc các phiên đăng nhập của thành viên.</p></div><Alert>{error}</Alert>{notice && <p role="status" className="note-panel">{notice}</p>}<div className="team-filters"><label className="field">Tìm thành viên<input value={query} onChange={e => setQuery(e.target.value)} placeholder="Tên hoặc email" /></label><label className="field">Trạng thái<select value={filter} onChange={e => setFilter(e.target.value)}><option value="ALL">Tất cả</option>{Object.entries(statusNames).map(([value, text]) => <option key={value} value={value}>{text}</option>)}</select></label><button className="button" disabled={busy} onClick={() => { setError(''); load().catch(err => setError(err.message)); }}>Làm mới</button></div>{loading ? <Loading /> : <div className="team-table"><table><thead><tr><th>Thành viên</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{visible.map(m => <Member key={`${m.id}-${m.role}-${m.account_status}`} member={m} self={m.id === user.id} busy={busy} onSave={save} />)}</tbody></table>{!visible.length && <p className="empty-state">Không có thành viên phù hợp.</p>}</div>}</section>;
}
