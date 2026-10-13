import { useEffect, useState } from 'react';
import { request } from '../../services/api.js';
import { Alert, Button } from '../ui/Primitives.jsx';

const groups = [['required_skills', 'Kỹ năng bắt buộc'], ['preferred_skills', 'Kỹ năng bổ trợ'], ['experience_requirements', 'Kinh nghiệm'], ['education_requirements', 'Học vấn']];

export default function TargetProfilePanel({ jobId, onApproved }) {
  const [profiles, setProfiles] = useState([]);
  const [selected, setSelected] = useState(null);
  const [criteria, setCriteria] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const path = `/jobs/${jobId}/target-profiles`;
  function choose(profile) { setSelected(profile); setCriteria(profile?.data.criteria || null); }
  useEffect(() => {
    let active = true;
    setProfiles([]); choose(null); setError('');
    if (jobId) request(path).then(items => { if (active) { setProfiles(items); choose(items[0]); } }).catch(e => { if (active) setError(e.message); });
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
  return <section className="target-profile-panel workflow-panel">
    <div className="section-heading"><div><span className="eyebrow">TIÊU CHÍ TUYỂN DỤNG</span><h3>Hồ sơ mục tiêu & CV mẫu</h3></div></div>
    <p className="muted">Tổng hợp tiêu chí JD và tiền lệ HM đã xác nhận. Bản nháp không ảnh hưởng điểm. Duyệt sẽ áp dụng tiêu chí cho các lần chấm sau; hồ sơ cũ cần chấm lại.</p>
    <Alert>{error}</Alert>
    <Button type="button" disabled={busy || !jobId} onClick={() => act(() => request(path, { method: 'POST' }))}>Tạo bản nháp từ JD hiện tại</Button>
    {profiles.length > 0 && <label className="field">Phiên bản<select value={selected?.id || ''} disabled={busy} onChange={e => choose(profiles.find(p => p.id === e.target.value))}>
      {profiles.map(p => <option key={p.id} value={p.id}>v{p.version} · {p.status}{p.stale ? ' · JD/tiêu chí đã thay đổi' : ''}</option>)}
    </select></label>}
    {!selected && <p className="target-empty">Chưa có hồ sơ mục tiêu. Tạo bản nháp từ JD để xem tiêu chí và CV mẫu trước khi áp dụng.</p>}
    {selected && <>
      <p className="target-provenance">Nguồn: JD hiện tại · tiêu chí phiên bản {selected.data.provenance.criteria_revision} · {selected.data.provenance.reviews} đánh giá HM.</p>
      <ul>{selected.data.provenance.confirmed_feedback.map((reason, index) => <li key={index}>
        {reason.subject} ({reason.count} hồ sơ có bằng chứng xác nhận)
        {reason.resolved_skills.length > 0 && ` — liên quan: ${reason.resolved_skills.join(', ')}`}. Cần người duyệt quyết định bổ sung tiêu chí.
      </li>)}</ul>
      <div className="criteria-fields">{groups.map(([key, label]) => <label className="field" key={key}>{label}<textarea rows={3} disabled={!editable || busy} value={(criteria?.[key] || []).join('\n')} onChange={e => setCriteria({ ...criteria, [key]: e.target.value.split('\n') })} /></label>)}</div>
      <p className="muted">Mỗi dòng một tiêu chí. Sửa đổi tạo phiên bản mới; các tiêu chí bổ sung cần được đối chiếu JD trước khi duyệt.</p>
      <Button type="button" disabled={!editable || busy || !dirty} onClick={() => act(() => request(path, { method: 'POST', body: { ...criteria, ...Object.fromEntries(groups.map(([key]) => [key, criteria[key].map(s => s.trim()).filter(Boolean)])) } }))}>Lưu thành bản nháp mới</Button>
      <Button type="button" disabled={!editable || busy || dirty} onClick={() => act(async () => {
        const result = await request(`${path}/${selected.id}/approve`, { method: 'POST' });
        await onApproved?.(); return result;
      })}>Duyệt & áp dụng tiêu chí</Button>
      <h4>CV mẫu minh họa của phiên bản đã lưu</h4><pre className="target-sample-cv">{selected.data.sample_cv}</pre>
    </>}
  </section>;
}
