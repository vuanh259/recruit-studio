import { useEffect, useState } from 'react';
import { request } from '../../services/api.js';
import { Alert, Badge, Button, Loading } from '../ui/Primitives.jsx';
import { Check, FileText, GraduationCap, Layers, Plus, Save, ShieldCheck, Sparkles, BriefcaseBusiness } from 'lucide-react';
import Select from '../ui/Select.jsx';
import './target-profile.css';

const groups = [['required_skills', 'Kỹ năng bắt buộc'], ['preferred_skills', 'Kỹ năng bổ trợ'], ['experience_requirements', 'Kinh nghiệm'], ['education_requirements', 'Học vấn']];
const icons = [ShieldCheck, Sparkles, BriefcaseBusiness, GraduationCap];
const statusLabels = { DRAFT: 'Bản nháp', APPROVED: 'Đã áp dụng', SUPERSEDED: 'Phiên bản cũ' };

function SampleCV({ profile }) {
  return <aside className="tp-sample">
    <header className="tp-section-heading"><div><span className="eyebrow">HỒ SƠ THAM CHIẾU</span><h4><FileText size={18} />CV mẫu minh họa</h4></div><Badge>v{profile.version}</Badge></header>
    <div className="tp-document"><span className="tp-document-label">CV MẪU GIẢ LẬP</span><h3>Hồ sơ năng lực mục tiêu</h3><p className="tp-document-intro">Ví dụ đáp ứng tiêu chí của phiên bản đã lưu. Khi đánh giá ứng viên, hãy đối chiếu bằng chứng trong CV thực tế.</p>
      {groups.map(([key, label]) => {
        const items = profile.data.criteria?.[key] || [];
        return items.length ? <section className="tp-document-section" key={key}><h4>{label}</h4><ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul></section> : null;
      })}
      <footer><strong>Bằng chứng dự án cần có</strong><p>Vai trò, công việc đã làm, kết quả và cách kiểm chứng.</p></footer>
    </div>
    <p className="tp-caption">CV mẫu không phải hồ sơ ứng viên thật và không được dùng để chấm điểm.</p>
  </aside>;
}

export default function TargetProfilePanel({ jobId, onApproved }) {
  const [profiles, setProfiles] = useState([]);
  const [selected, setSelected] = useState(null);
  const [criteria, setCriteria] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const path = `/jobs/${jobId}/target-profiles`;
  function choose(profile) { setSelected(profile); setCriteria(profile?.data.criteria || null); }
  useEffect(() => {
    let active = true;
    setProfiles([]); choose(null); setError('');
    setLoading(Boolean(jobId));
    if (jobId) request(path).then(items => { if (active) { setProfiles(items); choose(items[0]); } }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [path, jobId]);
  async function act(action) {
    setBusy(true); setError('');
    try {
      const result = await action();
      const items = await request(path); setProfiles(items);
      choose(items.find(p => p.id === (result.profile?.id || result.id)) || items[0]);
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  const editable = selected?.status === 'DRAFT' && !selected.stale;
  const dirty = criteria && JSON.stringify(criteria) !== JSON.stringify(selected?.data.criteria);
  const provenance = selected?.data.provenance;
  const feedback = provenance?.confirmed_feedback || [];
  const count = groups.reduce((total, [key]) => total + (criteria?.[key] || []).filter(item => item.trim()).length, 0);
  return <section className="target-profile-panel tp-panel">
    <header className="tp-header"><div><span className="eyebrow">TIÊU CHÍ TUYỂN DỤNG</span><h3>Hồ sơ mục tiêu</h3><p>Xác định năng lực cần có cho vị trí, từ yêu cầu JD và phản hồi đã xác nhận của Hiring Manager.</p></div>
      <Button type="button" variant="outline" disabled={busy || loading || !jobId} onClick={() => act(() => request(path, { method: 'POST' }))}><Plus size={16} />Tạo bản nháp từ JD</Button>
    </header>
    <Alert>{error}</Alert>
    {loading ? <Loading /> : !selected && <div className="tp-empty"><Layers size={30} /><h4>{jobId ? 'Xây dựng hồ sơ mục tiêu đầu tiên' : 'Chọn một đợt tuyển để bắt đầu'}</h4><p>Tạo bản nháp từ JD để xem và điều chỉnh tiêu chí trước khi áp dụng.</p></div>}
    {selected && <>
      <div className="tp-version-bar"><div className="tp-version-select"><span>Phiên bản hồ sơ</span><Select value={selected.id} disabled={busy} ariaLabel="Chọn phiên bản hồ sơ mục tiêu" onChange={id => choose(profiles.find(p => String(p.id) === String(id)))} options={profiles.map(p => ({ value: p.id, label: `v${p.version} · ${statusLabels[p.status] || p.status}` }))} /></div><div className="tp-version-status"><Badge tone={selected.stale ? 'amber' : selected.status === 'APPROVED' ? 'green' : 'neutral'}>{selected.stale ? 'JD đã thay đổi' : statusLabels[selected.status] || selected.status}</Badge><span>{count} tiêu chí · {provenance?.reviews || 0} đánh giá HM</span></div></div>
      {selected.stale && <p className="tp-notice">JD hoặc tiêu chí đã thay đổi. Tạo bản nháp mới từ JD hiện tại để tiếp tục chỉnh sửa và duyệt.</p>}
      <div className="tp-layout"><div className="tp-editor">
        <header className="tp-section-heading"><div><span className="eyebrow">NĂNG LỰC CẦN CÓ</span><h4>Tiêu chí của vị trí</h4></div><span>JD · tiêu chí v{provenance?.criteria_revision || 1}</span></header>
        <p className="tp-caption">Mỗi dòng một tiêu chí. Bản nháp chưa ảnh hưởng đến điểm ứng viên.</p>
        <div className="tp-criteria-grid">{groups.map(([key, label], index) => {
          const Icon = icons[index];
          const items = (criteria?.[key] || []).filter(item => item.trim());
          return <div className="tp-criterion" key={key}><label className="tp-field"><span className="tp-field-heading"><span><Icon size={16} />{label}</span><small>{items.length} tiêu chí</small></span>{editable ? <textarea rows={4} disabled={busy} value={(criteria?.[key] || []).join('\n')} placeholder="Thêm tiêu chí, mỗi dòng một nội dung…" onChange={e => setCriteria({ ...criteria, [key]: e.target.value.split('\n') })} /> : <ul className="tp-readonly-list">{items.length ? items.map((item, i) => <li key={i}><Check size={13} />{item}</li>) : <li>Chưa có tiêu chí</li>}</ul>}</label></div>;
        })}</div>
        {feedback.length > 0 && <section className="tp-feedback"><header><ShieldCheck size={17} /><h4>Gợi ý từ phản hồi Hiring Manager</h4></header><p>Đối chiếu với JD trước khi bổ sung vào tiêu chí.</p>{feedback.map((reason, index) => <div className="tp-feedback-row" key={index}><strong>{reason.subject}</strong><span>{reason.count} hồ sơ đã xác nhận</span>{reason.resolved_skills?.length > 0 && <small>Liên quan: {reason.resolved_skills.join(', ')}</small>}</div>)}</section>}
        <footer className="tp-actions"><div><strong>{dirty ? 'Có thay đổi chưa lưu' : editable ? 'Bản nháp sẵn sàng để xem xét' : 'Đang xem phiên bản đã lưu'}</strong><p>{dirty ? 'Lưu thành phiên bản mới trước khi duyệt. CV mẫu bên cạnh thuộc phiên bản đã lưu.' : 'Duyệt để áp dụng cho lần chấm sau. Hồ sơ cũ cần chấm lại.'}</p></div><div>
      <Button type="button" variant="outline" disabled={!editable || busy || !dirty} onClick={() => act(() => request(path, { method: 'POST', body: { ...criteria, ...Object.fromEntries(groups.map(([key]) => [key, (criteria[key] || []).map(s => s.trim()).filter(Boolean)])) } }))}><Save size={15} />Lưu bản nháp mới</Button>
      <Button type="button" variant="primary" disabled={!editable || busy || dirty} onClick={() => act(async () => {
        const result = await request(`${path}/${selected.id}/approve`, { method: 'POST' });
        await onApproved?.(); return result;
      })}><Check size={16} />Duyệt & áp dụng</Button></div></footer>
      </div><SampleCV profile={selected} /></div>
    </>}
  </section>;
}
