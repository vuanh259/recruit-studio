import { useEffect, useMemo, useRef, useState } from 'react';
import { Check, ExternalLink, FileText, RotateCcw, X } from 'lucide-react';
import { api } from '../../services/api.js';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';
import { getEvidenceHighlights } from '../../utils/evidence.js';
import Modal from '../ui/Modal.jsx';
import { candidateStatus } from '../../utils/candidateStatus.js';
import { Alert, Avatar, Badge, Button, Loading, Score } from '../ui/Primitives.jsx';
import DocumentPane from './DocumentPane.jsx';
import ScoreExplanation from './ScoreExplanation.jsx';
import { levelRubric } from '../../data/levelRubric.js';

function EvidenceCard({ criterion, selected, onSelect, onReview, busy, readOnly = false }) {
  const review = criterion.recruiter_review;
  const tone = review === 'accepted' ? 'green' : review === 'rejected' ? 'red' : criterion.state === 'match' ? 'green' : 'amber';
  const stateLabel = review === 'accepted' ? 'Đã xác nhận' : review === 'rejected' ? 'Đã bác bỏ' : criterion.state === 'match' ? 'Có bằng chứng' : 'Cần xác minh';

  return <article className={`compare-criterion ${selected ? 'is-selected' : ''}`} tabIndex={0} role="group" onClick={onSelect} onKeyDown={event => { if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); onSelect(); } }}>
    <button className="compare-criterion-select" aria-pressed={selected} aria-label={`Đối chiếu ${criterion.label} trên JD và CV`}>
      <span className={`criterion-icon ${criterion.state}`}>{criterion.state === 'match' ? <Check size={15} /> : <FileText size={15} />}</span>
      <strong>{criterion.label}</strong>
      <Badge tone={tone}>{stateLabel}</Badge>
    </button>
    {criterion.quote ? <button className="compare-quote" aria-label={`Tìm đoạn trích của ${criterion.label} trong CV`}>
      <span>“{criterion.quote}”</span><small>Dòng / vị trí: {criterion.locator || 'Chưa có'}</small>
    </button> : <p className="compare-no-quote">Chưa tìm thấy trích dẫn trong CV.</p>}
    {!readOnly && <div className="compare-review">
      <span>Kiểm định của recruiter</span>
      <Button variant="outline" busy={busy} onClick={() => onReview(criterion, 'accepted')}><Check size={14} />Xác nhận</Button>
      <Button variant="text" busy={busy} onClick={() => onReview(criterion, 'rejected')}><X size={14} />Bác bỏ</Button>
    </div>}
  </article>;
}

export default function CandidateDetail({ candidate, onClose, readOnly = false, initialTab = 'compare' }) {
  const workspace = useWorkspace();
  const { run, busy, error, setError } = useAsync();
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState(initialTab);
  const [selectedKey, setSelectedKey] = useState(null);
  const [selectedEvidenceIndex, setSelectedEvidenceIndex] = useState(0);
  const [scrollRequest, setScrollRequest] = useState(0);
  const [reason, setReason] = useState('');
  const status = candidateStatus(candidate.recruiter_status);
  const [decisionError, setDecisionError] = useState('');
  const reasonRef = useRef(null);
  const [original, setOriginal] = useState(null);
  const [originalError, setOriginalError] = useState('');

  useEffect(() => {
    if (tab !== 'original' || !candidate.drive_file_id) return undefined;
    let active = true;
    let url;
    setOriginal(null);
    setOriginalError('');
    api.resumeBlob(candidate.drive_file_id).then(blob => {
      if (!active) return;
      url = URL.createObjectURL(blob);
      setOriginal({ url, mime: blob.type });
    }).catch(err => { if (active) setOriginalError(err.message); });
    return () => { active = false; if (url) URL.revokeObjectURL(url); };
  }, [tab, candidate.drive_file_id]);

  useEffect(() => {
    let active = true;
    if (!candidate.screening_result_id && candidate.fit_score == null) {
      setInfo(null);
      setLoading(false);
      return () => { active = false; };
    }
    setLoading(true);
    workspace.detail(candidate).then(result => {
      if (active) {
        setInfo(result);
        setSelectedKey(previous => previous && result.criteria?.some(item => item.key === previous)
          ? previous : result.criteria?.[0]?.key || null);
        setError('');
      }
    }).catch(err => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [candidate.application_id]);

  const criteria = info?.criteria || [];
  const selected = criteria.find(item => item.key === selectedKey) || null;
  const selectedEvidence = selected?.evidence?.[selectedEvidenceIndex];
  const highlightedSelection = selected ? { ...selected, quote: selectedEvidence?.quote || selected.quote, locator: selectedEvidence?.locator || selected.locator } : null;
  const jdText = info?.jd_body || (readOnly ? '' : workspace.job?.body || '');
  const cvText = info?.cv_text || '';
  const highlights = useMemo(() => getEvidenceHighlights(jdText, cvText, highlightedSelection), [jdText, cvText, highlightedSelection]);

  function showEvidence(criterion, evidenceIndex = 0) {
    setSelectedKey(criterion.key);
    setSelectedEvidenceIndex(evidenceIndex);
    setScrollRequest(value => value + 1);
    setTab('compare');
  }

  function reviewCriterion(criterion, value) {
    showEvidence(criterion);
    run(async () => {
      const saved = await workspace.review(candidate, criterion, value,
        value === 'accepted' ? 'Recruiter xác nhận bằng chứng.' : 'Recruiter bác bỏ bằng chứng.');
      setInfo(current => current && ({
        ...current,
        adjusted_score: saved.adjusted_score,
        criteria: current.criteria.map(item => item.key === criterion.key ? { ...item, recruiter_review: saved.review } : item),
      }));
    });
  }

  function closeDetail() {
    onClose();
  }

  async function persistDecision(nextStatus) {
    if (!reason.trim()) {
      setDecisionError('Nhập lý do trước khi lưu quyết định.');
      reasonRef.current?.focus();
      return;
    }
    setDecisionError('');
    const saved = await run(() => workspace.decision(candidate, nextStatus, reason.trim()));
    if (saved) closeDetail();
  }

  return <Modal title="Hồ sơ & bằng chứng" onClose={closeDetail} wide comparison footer={readOnly ? null : <div className="candidate-decision-footer">
    <label className="field">Lý do quyết định<input ref={reasonRef} value={reason} onChange={event => { setReason(event.target.value); setDecisionError(''); }} placeholder="Ghi lý do dựa trên CV và tiêu chí tuyển dụng" maxLength={1000} /></label>
    <div className="candidate-decision-actions"><Button type="button" variant="text" busy={busy} disabled={status === 'PENDING'} onClick={() => persistDecision('PENDING')}><RotateCcw size={16} />Chờ xem xét</Button><Button type="button" variant="primary" busy={busy} disabled={status === 'SHORTLIST'} onClick={() => persistDecision('SHORTLIST')}><Check size={16} />Duyệt hồ sơ</Button><Button type="button" variant="outline" busy={busy} disabled={status === 'REJECT'} onClick={() => persistDecision('REJECT')}><X size={16} />Loại hồ sơ</Button></div>
    {decisionError && <p className="text-error" role="alert">{decisionError}</p>}
  </div>}>
    <div className="candidate-detail-head">
      <div className="candidate-cell"><Avatar name={candidate.candidate_name} size="large" /><div><h2>{candidate.candidate_name}</h2><p>{candidate.candidate_email}</p></div></div>
      <div><span className="eyebrow">ĐIỂM PHÙ HỢP</span><Score value={info?.adjusted_score ?? candidate.adjusted_score ?? candidate.fit_score} /></div>
    </div>
    <div className="detail-meta"><span>{candidate.job_title}</span>{info?.seniority_level && <Badge tone="neutral">Cấp bậc {levelRubric[info.seniority_level]?.label || info.seniority_level}</Badge>}<Badge status={status} /><span>CV phiên bản {candidate.cv_version || 1}</span></div>
    <div className="tabs"><button className={tab === 'compare' ? 'active' : ''} onClick={() => { setScrollRequest(0); setTab('compare'); }}>Đối chiếu JD · CV · Bằng chứng</button><button className={tab === 'explain' ? 'active' : ''} onClick={() => setTab('explain')}>Vì sao AI chấm điểm?</button>{candidate.drive_file_id && <button className={tab === 'original' ? 'active' : ''} onClick={() => setTab('original')}>CV gốc</button>}</div>
    <Alert>{error}</Alert>
    {tab === 'original' ? <div className="original-cv"><Alert>{originalError}</Alert>{!original && !originalError ? <Loading /> : original?.mime === 'application/pdf' ? <iframe title={`CV gốc của ${candidate.candidate_name}`} src={original.url} /> : original ? <p>CV gốc là tệp Word. <a href={original.url} download={candidate.file_name || 'CV.docx'}>Tải tệp để xem <ExternalLink size={14} /></a></p> : null}</div> : loading ? <Loading /> : !info ? <p className="compare-document-empty">Đợt tuyển này chưa có kết quả sàng lọc. Bạn vẫn có thể xem CV gốc ở tab bên cạnh.</p> : tab === 'explain' ? <ScoreExplanation info={info} onSelectEvidence={showEvidence} /> : <>
      {info?.screening_stale && <Alert>JD, trọng số, nội dung CV hoặc cách tính điểm đã thay đổi. Dùng “Chấm lại toàn bộ” ở bước đánh giá để cập nhật điểm.</Alert>}
      <p className="compare-instruction">Chọn một tiêu chí hoặc đoạn trích để xem phần tương ứng trong JD và CV. Nội dung gốc luôn được giữ nguyên.</p>
      <div className="comparison-grid">
        <section className="compare-evidence" aria-label="Danh sách đánh giá bằng chứng">
          <div className="compare-evidence-heading"><span className="eyebrow">ĐÁNH GIÁ BẰNG CHỨNG</span><strong>{criteria.length} tiêu chí</strong></div>
          <div className="compare-evidence-scroll">
            {criteria.length ? criteria.map(criterion => <EvidenceCard key={criterion.key} criterion={criterion} selected={selected?.key === criterion.key} onSelect={() => showEvidence(criterion)} onReview={reviewCriterion} busy={busy} readOnly={readOnly} />)
              : <p className="compare-document-empty">Hồ sơ chưa có đánh giá. Chạy sàng lọc để đối chiếu bằng chứng.</p>}
          </div>
        </section>
        <DocumentPane title="Yêu cầu công việc · JD" eyebrow="JOB DESCRIPTION" text={jdText} ranges={highlights.jd} selected={highlightedSelection} scrollRequest={scrollRequest} empty="Chưa có nội dung JD cho hồ sơ này." />
        <DocumentPane title="Hồ sơ ứng viên · CV" eyebrow="CURRICULUM VITAE" text={cvText} ranges={highlights.cv} selected={highlightedSelection} scrollRequest={scrollRequest} empty="Chưa có nội dung CV được trích xuất. Hãy xử lý CV trong quy trình sàng lọc." />
      </div>
      {info?.gaps?.length > 0 && <div className="note-panel"><h3>Cần xác minh thêm</h3><ul>{info.gaps.map(gap => <li key={gap}>{gap}</li>)}</ul></div>}
    </>}
  </Modal>;
}
