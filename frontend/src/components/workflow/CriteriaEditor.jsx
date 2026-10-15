import { useEffect, useState } from 'react';
import { Plus, Sparkles, Check, ArrowRight, Trash2 } from 'lucide-react';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';
import { Button, Alert, Loading, Badge } from '../ui/Primitives.jsx';
import Select from '../ui/Select.jsx';
import { confirmedCriteriaPayload, weightsPayload } from '../../utils/format.js';
import { levelRubric } from '../../data/levelRubric.js';
import TargetProfilePanel from './TargetProfilePanel.jsx';
import Term from '../../guide/Term.jsx';

const defaultWeights = [.40, .25, .10, .10, .15];
const fields = [['required_skills', 'Kỹ năng bắt buộc', 'Python, SQL, RAG'], ['preferred_skills', 'Kỹ năng bổ trợ', 'Docker, PostgreSQL'], ['experience_requirements', 'Kinh nghiệm liên quan', 'Xây dựng API'], ['education_requirements', 'Học vấn', 'Cử nhân Khoa học Máy tính'], ['certification_requirements', 'Chứng chỉ', 'AWS Solutions Architect, PMP'], ['language_requirements', 'Ngoại ngữ', 'Tiếng Anh: nâng cao']];
const weightFields = [['required_skills', 'Kỹ năng bắt buộc'], ['relevant_experience', 'Kinh nghiệm liên quan'], ['education', 'Học vấn'], ['preferred_projects', 'Kỹ năng bổ trợ & dự án'], ['certifications', 'Chứng chỉ & ngoại ngữ']];
const weightIndex = { required_skills: 0, preferred_skills: 3, experience_requirements: 1, education_requirements: 2, certification_requirements: 4, language_requirements: 4 };

function weightsFromJob(config = {}) {
  const hasSaved = Object.keys(config).some(key => weightFields.some(([field]) => field === key));
  const saved = weightFields.map(([key], i) => Number(config[key] ?? (hasSaved ? 0 : defaultWeights[i])));
  saved[4] += Number(config.languages ?? 0);
  const total = saved.reduce((sum, value) => sum + value, 0);
  return integerPercent((total > 0 ? saved.map(value => value / total) : defaultWeights).map(value => value * 100));
}

function integerPercent(values) {
  const result = values.map(Math.floor); let remaining = 100 - result.reduce((sum, value) => sum + value, 0);
  const order = values.map((value, index) => ({ index, fraction: value - result[index] })).sort((a, b) => b.fraction - a.fraction);
  for (let i = 0; i < remaining; i++) result[order[i % order.length].index]++;
  return result;
}

export default function CriteriaEditor({ onConfirmed }) {
  const { job, loadCriteria, analyze, confirmCriteria } = useWorkspace();
  const { run, error, busy } = useAsync();
  const [loading, setLoading] = useState(true);
  const [criteria, setCriteria] = useState({});
  const [weights, setWeights] = useState(() => weightsFromJob(job.weights));
  const [profiles, setProfiles] = useState(levelRubric);
  const [level, setLevel] = useState('');
  const [behavior, setBehavior] = useState([]);
  const [jdChanged, setJdChanged] = useState(false);
  const [structuredJd, setStructuredJd] = useState(null);

  function applyAnalysis(result, availableProfiles = profiles) {
    const next = result.criteria || result;
    setStructuredJd(next.structured_jd || null);
    setCriteria(Object.fromEntries(fields.map(([key]) => [key, (next[key] || (key === 'experience_requirements' && next.experience_years ? [next.experience_years] : [])).join('\n')])));
    if (next.seniority_level && availableProfiles[next.seniority_level]) {
      setLevel(next.seniority_level);
      setBehavior(availableProfiles[next.seniority_level].competencies);
    }
  }

  useEffect(() => {
    let active = true;
    loadCriteria().then(async result => {
      if (!active) return;
      const saved = result.criteria || {};
      setStructuredJd(saved.structured_jd || null);
      setJdChanged(Boolean(result.jd_changed));
      const loadedProfiles = result.rubric || levelRubric;
      setWeights(weightsFromJob(job.weights));
      setProfiles(loadedProfiles);
      setCriteria(Object.fromEntries(fields.map(([key]) => [key, (saved[key] || []).join('\n')])));
      const selectedLevel = saved.seniority_level || '';
      setLevel(selectedLevel);
      setBehavior(saved.behavioral_requirements?.length ? saved.behavioral_requirements : loadedProfiles[selectedLevel]?.competencies || []);
      if (!result.confirmed) {
        try {
          const analysis = await analyze();
          if (active) applyAnalysis(analysis, loadedProfiles);
        } catch (err) {
          if (active) run(() => Promise.reject(err));
        }
      }
    }).catch(err => { if (active) run(() => Promise.reject(err)); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [job.id]);

  async function suggest() {
    if (Object.values(criteria).some(Boolean) && !window.confirm('Quét lại sẽ thay thế nội dung hiện có trong form. Tiếp tục?')) return;
    run(async () => {
      applyAnalysis(await analyze());
      setJdChanged(false);
    });
  }
  function chooseLevel(value) { setLevel(value); setBehavior(profiles[value]?.competencies || []); }
  function updateBehavior(key, property, value) { setBehavior(current => current.map(item => item.key === key ? { ...item, [property]: value } : item)); }
  function addBehavior() { setBehavior(current => [...current, { key: `custom_${crypto.randomUUID().slice(0, 8)}`, label: 'Năng lực mới', expectation: '', anchors: [] }]); }
  async function submit(event) {
    event.preventDefault();
    run(async () => {
      const payload = confirmedCriteriaPayload(Object.fromEntries(fields.map(([key]) => [key, criteria[key]])), structuredJd);
      payload.seniority_level = level || null;
      payload.behavioral_requirements = level ? behavior.filter(item => item.expectation.trim() && item.label.trim()).map(({ key, label, expectation, anchors }) => ({ key, label: label.trim(), expectation: expectation.trim(), anchors })) : [];
      if (!Object.values(payload).some(value => Array.isArray(value) && value.length)) throw new Error('Hãy xác nhận ít nhất một tiêu chí từ JD.');
      if (!fields.some(([key]) => payload[key].length && weights[weightIndex[key]] > 0)) throw new Error('Hãy cấp trọng số lớn hơn 0 cho ít nhất một nhóm tiêu chí chuyên môn để có điểm tổng hợp.');
      await confirmCriteria(payload, weightsPayload(weights)); onConfirmed();
    });
  }
  const sum = weights.reduce((a, b) => a + b, 0);
  const profile = profiles[level];
  return <>
      <div className="section-heading"><div><h2>Tiêu chí quét từ JD.</h2><p className="muted">Hệ thống tự lấy kỹ năng, kinh nghiệm liên quan và học vấn từ JD. Bạn chỉnh trọng số trước khi đối chiếu CV.</p></div><Button variant="outline" data-guide="criteria-rescan" busy={busy} onClick={suggest}><Sparkles size={16} />Quét lại JD</Button></div>
    <Alert>{error}</Alert>
    {jdChanged && <div role="status" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, margin: '0 0 12px' }}><span>JD đã được sửa sau khi xác nhận tiêu chí. Quét lại để cập nhật tiêu chí theo nội dung mới.</span><Button variant="outline" busy={busy} onClick={suggest}><Sparkles size={16} />Quét lại JD</Button></div>}
    {loading ? <Loading /> : <form onSubmit={submit}><fieldset disabled={busy}>
      <div className="criteria-layout"><div className="criteria-fields" data-guide="criteria-fields">{fields.map(([key, label, placeholder]) => <label className="field" key={key}>{label}<textarea rows={3} value={criteria[key] || ''} onChange={event => setCriteria(current => ({ ...current, [key]: event.target.value }))} placeholder={placeholder} /><small className="hint">{key === 'experience_requirements' ? 'Mỗi dòng một yêu cầu; giữ vai trò/lĩnh vực cùng số năm trên cùng dòng.' : key === 'language_requirements' ? 'Mỗi dòng một ngôn ngữ; có thể ghi mức sau dấu hai chấm.' : ['required_skills', 'preferred_skills'].includes(key) ? 'Mỗi dòng một nhóm kỹ năng; dấu phẩy là AND, dấu / hoặc chữ hoặc là OR.' : 'Mỗi dòng một tiêu chí; giữ nguyên dấu phẩy bên trong.'}</small></label>)}</div>
        <aside className="weights-panel" data-guide="criteria-weights"><h3>Trọng số điểm CV<Term k="weights" /></h3><p>Các nhóm chuyên môn có tiêu chí trong JD tham gia Fit Score. Nhóm không có tiêu chí được bỏ qua và phần còn lại được chuẩn hóa về 100%.</p>{weightFields.map(([key, label], index) => <label className="weight-control" key={key}><span>{label}<input aria-label={`Trọng số ${label}`} type="number" min="0" max="100" value={weights[index]} onChange={event => setWeights(current => current.map((value, i) => i === index ? Number(event.target.value) : value))} /></span><input type="range" aria-label={`Điều chỉnh ${label}`} min="0" max="100" value={weights[index]} onChange={event => setWeights(current => current.map((value, i) => i === index ? Number(event.target.value) : value))} /></label>)}<div className="weights-total"><strong>Tổng trọng số</strong><Badge tone={sum === 100 ? 'green' : 'amber'}>{sum}% / 100%</Badge></div><div className="quiet-note"><Check size={17} /><span>Năng lực hành vi không cộng hay trừ điểm CV; hỏi và ghi nhận ở bước phỏng vấn.</span></div></aside>
      </div>
      <section className="level-rubric-editor" data-guide="criteria-level"><div className="level-rubric-heading"><div><span className="eyebrow">KHUNG PHỎNG VẤN THEO CẤP BẬC</span><h3>Ứng viên cần thể hiện cách làm việc ở cấp nào?</h3></div><label className="field level-select-field">Cấp bậc<Select ariaLabel="Cấp bậc tuyển dụng" value={level} onChange={chooseLevel} options={[{ value: '', label: 'Chọn cấp bậc' }, ...Object.entries(profiles).map(([key, item]) => ({ value: key, label: item.label }))]} /></label></div><p className="muted">{profile?.description || 'Chọn cấp bậc để nạp khung kỳ vọng có thể quan sát.'} Bạn có thể sửa kỳ vọng cho sát JD. CV chỉ gợi ý điểm cần hỏi; mức năng lực được xác minh khi phỏng vấn.</p>
        <div className="behavior-criteria-list">{behavior.map(item => <article className="behavior-criterion-editor" key={item.key}><div className="behavior-criterion-title"><input aria-label="Tên năng lực" value={item.label} onChange={event => updateBehavior(item.key, 'label', event.target.value)} /><button type="button" className="icon-button" onClick={() => setBehavior(current => current.filter(entry => entry.key !== item.key))} aria-label={`Xóa ${item.label}`}><Trash2 size={15} /></button></div><textarea aria-label={`Kỳ vọng ${item.label}`} rows={2} value={item.expectation} onChange={event => updateBehavior(item.key, 'expectation', event.target.value)} placeholder="Mô tả hành vi có thể quan sát và đánh giá."/><small>Gợi ý dấu hiệu: {item.anchors.join(' · ')}</small></article>)}</div>
        <Button type="button" variant="outline" onClick={addBehavior}><Plus size={15} />Thêm năng lực</Button>
      </section>
      <div className="step-footer"><p className="muted">Tiêu chí được tự quét từ JD; bạn chỉ cần chỉnh trọng số. Khung cấp bậc là tùy chọn cho phỏng vấn.</p><Button type="submit" variant="primary" data-guide="criteria-confirm" disabled={sum !== 100} busy={busy}>Xác nhận & thêm hồ sơ <ArrowRight size={17} /></Button></div>
    </fieldset></form>}
    <div data-guide="target-profile"><TargetProfilePanel jobId={job.id} onApproved={async () => { applyAnalysis(await loadCriteria()); }} /></div>
  </>;
}
