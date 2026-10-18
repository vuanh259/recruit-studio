import { candidateEmailLabel } from '../../utils/format.js';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Check, ExternalLink, FileText, RotateCcw, RefreshCw, X, Send, CheckCircle2, XCircle, Clock, StopCircle, MessagesSquare, AlertTriangle, BookOpen, PanelRightClose } from 'lucide-react';
import { api } from '../../services/api.js';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';
import { getEvidenceHighlights, isExperienceCriterion } from '../../utils/evidence.js';
import { buildRejectionReasons, createRejectionFeedback, updateRejectionFeedback } from '../../utils/rejectionFeedback.js';
import Modal from '../ui/Modal.jsx';
import { candidateStatus } from '../../utils/candidateStatus.js';
import { Alert, Avatar, Badge, Button, Loading, Score } from '../ui/Primitives.jsx';
import DocumentPane from './DocumentPane.jsx';
import TargetProfilePanel from '../workflow/TargetProfilePanel.jsx';
import { useGuideScreen } from '../../guide/GuideContext.jsx';
import DocumentViewer from './DocumentViewer.jsx';
import ScoreExplanation, { ExperienceExplanation } from './ScoreExplanation.jsx';
import ManagerEvidenceBrief from './ManagerEvidenceBrief.jsx';
import { buildManagerRationale, emptyManagerRationale, evidenceWarningLabels, managerRationaleWarnings } from '../../utils/decisionEvidence.js';
import InterviewEvidence from './InterviewEvidence.jsx';
import ManagerRationaleForm from './ManagerRationaleForm.jsx';
import { levelRubric } from '../../data/levelRubric.js';
import { useAuth } from '../../context/AuthContext.jsx';

import { SKILL_CRITERIA, getMatchedSkillsForQuote, getSkillsForCriterion } from '../../utils/scoring.js';

function EvidenceCard({
  criterion,
  selected,
  onSelect,
  onReview,
  busy,
  readOnly = false,
  allSkills = [],
  selectedEvidenceIndex = 0,
  onSelectEvidenceIndex,
  onSelectSkill,
  selectedSkill,
}) {
  const review = criterion.recruiter_review;
  const rawEvidence = (criterion.evidence?.length ? criterion.evidence : criterion.quote ? [{ quote: criterion.quote, locator: criterion.locator }] : []).filter(item => item.quote);
  const hasEvidence = rawEvidence.length > 0;
  const tone = review === 'accepted' ? 'green' : review === 'rejected' ? 'red' : criterion.state === 'match' && hasEvidence ? 'green' : 'amber';
  const stateLabel = review === 'accepted' ? 'Đã xác nhận' : review === 'rejected' ? 'Đã bác bỏ'
    : criterion.state === 'match' ? hasEvidence ? 'Khớp yêu cầu' : 'Khớp, thiếu trích dẫn'
      : criterion.state === 'warn' ? 'Khớp một phần'
        : criterion.state === 'unknown' ? 'Cần phỏng vấn'
          : hasEvidence ? 'Có trích dẫn, chưa khớp' : 'Chưa đủ bằng chứng';

  const visualState = review === 'rejected' ? 'rejected' : review === 'accepted' || criterion.state === 'match' && hasEvidence ? 'matched' : 'review';

  const criterionSkills = getSkillsForCriterion(criterion, allSkills);
  const displayEvidence = selected ? rawEvidence : rawEvidence.slice(0, 1);

  return <article className={`compare-criterion is-${visualState} ${selected ? 'is-selected' : ''}`} tabIndex={0} role="group" onClick={onSelect} onKeyDown={event => { if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); onSelect(); } }}>
    <button className="compare-criterion-select" aria-pressed={selected} aria-label={`Đối chiếu ${criterion.label} trên JD và CV`}>
      <span className={`criterion-icon is-${visualState}`}>{visualState === 'matched' ? <Check size={15} /> : visualState === 'rejected' ? <X size={15} /> : <FileText size={15} />}</span>
      <strong>{criterion.label}</strong>
      {criterion.is_hm_rejection_risk && review !== 'accepted' && (
        <span className="tag tag-red" title="Tiêu chí này từng bị Hiring Manager từ chối ở vị trí này. HR hãy kiểm tra kỹ." style={{ marginLeft: 'auto', marginRight: '6px' }}>
          🚩 {criterion.hm_risk_labels?.join('; ') || 'Tiền lệ HM từ chối'}
        </span>
      )}
      <Badge tone={tone}>{stateLabel}</Badge>
    </button>
    {criterion.is_hm_rejection_risk && review !== 'accepted' && (
      <div style={{ background: '#fff1ee', border: '1px solid #fed7d2', borderRadius: '6px', padding: '0.45rem 0.75rem', margin: '0.45rem 0', fontSize: '0.825rem', color: '#bd4c45', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
        <AlertTriangle size={14} style={{ flexShrink: 0 }} />
        <span><strong>Cảnh báo tiền lệ HM:</strong> {criterion.hm_risk_labels?.join('; ') || 'Tiêu chí này từng bị HM từ chối'}. HR kiểm tra kỹ trước khi duyệt hoặc chuyển tiếp.</span>
      </div>
    )}
    {criterionSkills?.length > 0 && (
      <div className="compare-skills-box">
        <div className="compare-skills-header">
          <span>Yêu cầu kỹ năng ({criterionSkills.filter(s => s.matched).length}/{criterionSkills.length} khớp):</span>
        </div>
        <div className="compare-skills-chips" data-guide="detail-skills">
          {criterionSkills.map((skill, sIdx) => (
            <button
              type="button"
              aria-pressed={selected && selectedSkill?.requirement === skill.requirement}
              onClick={event => { event.stopPropagation(); onSelectSkill(skill); }}
              aria-label={`Đối chiếu yêu cầu ${skill.requirement} trên JD và CV`}
              key={`${skill.requirement}-${sIdx}`}
              className={`skill-chip ${skill.matched ? 'is-matched' : 'is-missing'}`}
              title={skill.matched ? `Khớp với: ${skill.candidate_skill || skill.requirement}` : 'Chưa tìm thấy trong CV'}
            >
              {skill.matched ? <Check size={11} /> : <X size={11} />}
              <strong>{skill.requirement}</strong>
              {skill.matched && skill.candidate_skill && skill.candidate_skill.toLowerCase() !== skill.requirement.toLowerCase() && (
                <small>({skill.candidate_skill})</small>
              )}
            </button>
          ))}
        </div>
      </div>
    )}
    {hasEvidence ? (
      <div className="compare-quotes-container">
        {displayEvidence.map((ev, idx) => {
          const matched = ev.requirement || ev.candidate_skill
            ? [ev.requirement || ev.candidate_skill]
            : SKILL_CRITERIA.has(criterion.key) ? getMatchedSkillsForQuote(ev.quote, allSkills).map(s => s.requirement) : [];
          // Older saved evidence may still hold the text "null" from the LLM; never show it as a skill.
          const uniqueSkillNames = [...new Set(matched.filter(name => name && name.trim().toLowerCase() !== 'null'))];
          const skillLabel = uniqueSkillNames.length ? uniqueSkillNames.join(' · ') : null;
          const isQuoteActive = selected && selectedEvidenceIndex === idx;

          return (
            <button
              key={`${ev.quote}-${idx}`}
              type="button"
              className={`compare-quote ${isQuoteActive ? 'is-active-quote' : ''}`}
              onClick={(e) => {
                e.stopPropagation();
                if (onSelectEvidenceIndex) {
                  onSelectEvidenceIndex(idx);
                } else {
                  onSelect();
                }
              }}
              aria-label={`Tìm đoạn trích của ${criterion.label} trong CV`}
            >
              {skillLabel && (
                <div className="compare-quote-skill-tag">
                  <Check size={11} />
                  <span>Kỹ năng: <strong>{skillLabel}</strong></span>
                </div>
              )}
              <span>“{ev.quote}”</span>
              <small>Dòng / vị trí: {ev.locator || 'Chưa có'}</small>
            </button>
          );
        })}
        {!selected && rawEvidence.length > 1 && (
          <small className="compare-more-quotes">+{rawEvidence.length - 1} đoạn trích khác (bấm để xem toàn bộ)</small>
        )}
      </div>
    ) : (
      <p className="compare-no-quote">Chưa có trích dẫn được lưu cho tiêu chí này.</p>
    )}
    {criterion.explanation && <p className="compare-criterion-explanation">{isExperienceCriterion(criterion) ? <ExperienceExplanation text={criterion.explanation} /> : criterion.explanation}</p>}
    {!readOnly && <div className="compare-review">
      <span>Kiểm định của recruiter</span>
      <Button variant="outline" className={review === 'accepted' ? 'review-on review-accepted' : ''} aria-pressed={review === 'accepted'} busy={busy} onClick={() => onReview(criterion, 'accepted')}><Check size={14} />{review === 'accepted' ? 'Đã xác nhận' : 'Xác nhận'}</Button>
      <Button variant="text" className={review === 'rejected' ? 'review-on review-rejected' : ''} aria-pressed={review === 'rejected'} busy={busy} onClick={() => onReview(criterion, 'rejected')}><X size={14} />{review === 'rejected' ? 'Đã bác bỏ' : 'Bác bỏ'}</Button>
    </div>}
  </article>;
}

export default function CandidateDetail({ candidate, onClose, onForward, readOnly = false, initialTab = 'compare' }) {
  const workspace = useWorkspace();
  const { user } = useAuth();
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const { run, busy, error, setError } = useAsync();
  const [info, setInfo] = useState(null);
  const injectionBlocked = info?.security_status === 'INJECTION' || candidate.security_status === 'INJECTION';
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState(initialTab);
  const [selectedKey, setSelectedKey] = useState(null);
  const [selectedEvidenceIndex, setSelectedEvidenceIndex] = useState(0);
  const [selectedSkill, setSelectedSkill] = useState(null);
  useGuideScreen(isHiringManager ? 'hm_detail' : 'detail');
  const [scrollRequest, setScrollRequest] = useState(0);
  const [reason, setReason] = useState(isHiringManager ? (candidate.manager_notes || '') : (candidate.decision_reason || ''));
  const status = candidateStatus(candidate.recruiter_status);
  const [decisionError, setDecisionError] = useState('');
  const [rationale, setRationale] = useState(emptyManagerRationale);
  const [feedback, setFeedback] = useState(createRejectionFeedback);
  const { category: rejectionCategory, subject: rejectionSubject, evidence: rejectionEvidence, source: evidenceSource } = feedback;
  const updateFeedback = changes => setFeedback(previous => updateRejectionFeedback(previous, changes));
  const setRejectionCategory = category => updateFeedback({ category });
  const setRejectionSubject = subject => updateFeedback({ subject });
  const setRejectionEvidence = evidence => updateFeedback({ evidence });
  const setEvidenceSource = source => updateFeedback({ source });
  const setEvidenceConfirmed = confirmed => updateFeedback({ confirmed });
  const [feedbackReadError, setFeedbackReadError] = useState('');
  const reasonRef = useRef(null);
  const [original, setOriginal] = useState(null);
  const [originalError, setOriginalError] = useState('');
  const [showHmPanel, setShowHmPanel] = useState(false);
  const [hmPanelWidth, setHmPanelWidth] = useState(() => {
    try {
      const saved = localStorage.getItem('rs_hm_panel_width');
      const width = Number(saved);
      return saved && Number.isFinite(width) ? Math.min(800, Math.max(320, width)) : 460;
    } catch {
      return 460;
    }
  });
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef(null);

  const widthRef = useRef(hmPanelWidth);
  const savePanelWidth = width => {
    widthRef.current = width;
    setHmPanelWidth(width);
    try { localStorage.setItem('rs_hm_panel_width', String(width)); } catch {}
  };
  const handleMouseDown = e => {
    if (e.button !== 0) return;
    e.preventDefault();
    setIsDragging(true);
  };

  useEffect(() => {
    if (!isDragging || !showHmPanel) return;
    let frame = null;
    let clientX = null;
    let finished = false;
    const applyWidth = () => {
      frame = null;
      if (!containerRef.current || clientX === null) return;
      const rect = containerRef.current.getBoundingClientRect();
      const maxWidth = Math.max(320, Math.round(rect.width * 0.7));
      widthRef.current = Math.min(maxWidth, Math.max(320, Math.round(rect.right - clientX)));
      containerRef.current.style.setProperty('--hm-panel-width', `${widthRef.current}px`);
    };
    const handleMouseMove = e => {
      clientX = e.clientX;
      if (frame === null) frame = requestAnimationFrame(applyWidth);
    };
    const finish = e => {
      if (finished) return;
      finished = true;
      if (e.type === 'mouseup') clientX = e.clientX;
      if (frame !== null) cancelAnimationFrame(frame);
      applyWidth();
      savePanelWidth(widthRef.current);
      setIsDragging(false);
    };
    const oldCursor = document.body.style.cursor;
    const oldUserSelect = document.body.style.userSelect;
    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', finish);
    window.addEventListener('blur', finish);
    return () => {
      if (frame !== null) cancelAnimationFrame(frame);
      document.body.style.cursor = oldCursor;
      document.body.style.userSelect = oldUserSelect;
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', finish);
      window.removeEventListener('blur', finish);
    };
  }, [isDragging, showHmPanel]);
  // Bumped after a single-profile re-score so the detail below reloads in place.
  const [detailVersion, setDetailVersion] = useState(0);
  const canRescreen = !readOnly && !isHiringManager;
  const rescreening = workspace.rescreeningIds?.includes(String(candidate.application_id));

  async function rescreenThis() {
    setError('');
    try {
      await workspace.rescreenCandidate(candidate);
      setDetailVersion(value => value + 1);
    } catch (err) {
      setError(`Chưa chấm lại được: ${err.message}`);
    }
  }

  useEffect(() => {
    if (isHiringManager || readOnly || !candidate.manager_feedback_notification_id || candidate.manager_feedback_read_at) return undefined;
    let active = true;
    workspace.readManagerFeedback(candidate).catch(err => {
      if (active) setFeedbackReadError(err.message);
    });
    return () => { active = false; };
  }, [candidate.application_id, candidate.manager_feedback_notification_id, isHiringManager, readOnly]);

  useEffect(() => {
    if (tab !== 'original' || !candidate.drive_file_id || injectionBlocked) return undefined;
    let active = true;
    let url;
    setOriginal(null);
    setOriginalError('');
    api.resumeBlob(candidate.drive_file_id).then(blob => {
      if (!active) return;
      url = URL.createObjectURL(blob);
      setOriginal({ url, mime: blob.type, blob });
    }).catch(err => { if (active) setOriginalError(err.message); });
    return () => { active = false; if (url) URL.revokeObjectURL(url); };
  }, [tab, candidate.drive_file_id, injectionBlocked]);

  const [interviews, setInterviews] = useState(null);
  const [loadingInterviews, setLoadingInterviews] = useState(false);
  const [interviewError, setInterviewError] = useState('');
  const needsInterviewEvidence = isHiringManager || tab === 'interview' || Boolean(info?.manager_rationale?.assessment);

  useEffect(() => {
    if (!needsInterviewEvidence || interviews !== null) return undefined;
    let active = true;
    setLoadingInterviews(true);
    setInterviewError('');
    api.interviews(candidate.application_id)
      .then(data => { if (active) setInterviews(data); })
      .catch(err => { if (active) setInterviewError(err.message); })
      .finally(() => { if (active) setLoadingInterviews(false); });
    return () => { active = false; };
  }, [needsInterviewEvidence, candidate.application_id, interviews]);

  const answeredInterviews = interviews?.filter(r => r.score != null) || [];
  const averageInterviewScore = answeredInterviews.length
    ? (answeredInterviews.reduce((sum, r) => sum + r.score, 0) / answeredInterviews.length).toFixed(1)
    : (candidate.interview_score != null ? Number(candidate.interview_score).toFixed(1) : null);

  useEffect(() => {
    let active = true;
    if (!detailVersion && !candidate.screening_result_id && candidate.fit_score == null) {
      setInfo(null);
      setLoading(false);
      return () => { active = false; };
    }
    setLoading(true);
    workspace.detail(candidate).then(result => {
      if (active) {
        setInfo(result);
        if (isHiringManager) {
          if (result.manager_notes) setReason(result.manager_notes);
          const confirmed = result.manager_rejection_reasons?.[0];
          if (confirmed) {
            updateFeedback({ originalSubject: confirmed.subject });
            setRejectionCategory(confirmed.category);
            setRejectionSubject(confirmed.subject);
            setRejectionEvidence(confirmed.evidence);
            setEvidenceSource(confirmed.evidence_source === 'LEGACY' ? '' : (confirmed.evidence_source || ''));
            setEvidenceConfirmed(false);
          }
        } else if (result.decision_reason) {
          setReason(result.decision_reason);
        }
        setSelectedKey(previous => previous && result.criteria?.some(item => item.key === previous)
          ? previous : result.criteria?.[0]?.key || null);
        setError('');
      }
    }).catch(err => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [candidate.application_id, detailVersion]);

  const criteria = info?.criteria || [];
  const selected = criteria.find(item => item.key === selectedKey) || null;
  const selectedEvidence = selected?.evidence?.[selectedEvidenceIndex];
  const highlightedSelection = useMemo(() => {
    if (!selected) return null;
    if (selectedSkill) {
      const evidence = selectedSkill.evidence?.find(item => item.quote || item.text);
      return {
        ...selected, requirement: selectedSkill.requirement, requirements: [selectedSkill.requirement],
        precise: true, locator: evidence?.locator, missing: !selectedSkill.matched,
        quote: selectedSkill.matched ? evidence?.quote || evidence?.text || selectedSkill.candidate_skill || selectedSkill.requirement : '',
      };
    }
    const quote = selectedEvidence?.quote || selected.quote;
    const linkedRequirements = selectedEvidence?.requirement
      ? [selectedEvidence.requirement]
      : getMatchedSkillsForQuote(quote, info?.skill_assessments || []).map(skill => skill.requirement);
    return {
      ...selected,
      precise: true,
      requirement: selectedEvidence?.requirement,
      quote,
      locator: selectedEvidence?.locator || selected.locator,
      requirements: [...new Set(linkedRequirements.filter(Boolean))],
    };
  }, [selected, selectedEvidence, selectedSkill, info?.skill_assessments]);
  const jdText = info?.jd_body || (readOnly ? '' : workspace.job?.body || '');
  const cvText = info?.cv_text || '';
  const highlights = useMemo(() => getEvidenceHighlights(jdText, cvText, highlightedSelection), [jdText, cvText, highlightedSelection]);

  function showEvidence(criterion, evidenceIndex = 0) {
    setSelectedSkill(null);
    setSelectedKey(criterion.key);
    setSelectedEvidenceIndex(evidenceIndex);
    setScrollRequest(value => value + 1);
    setTab('compare');
  }

  function reviewCriterion(criterion, value) {
    showEvidence(criterion);
    run(async () => {
      await workspace.review(candidate, criterion, value,
        value === 'accepted' ? 'Recruiter xác nhận bằng chứng.' : 'Recruiter bác bỏ bằng chứng.');
      setInfo(await workspace.detail(candidate));
    });
  }

  function closeDetail() {
    onClose();
  }

  function changeRejectionSubject(subject) {
    if (subject !== rejectionSubject) {
      setRejectionEvidence('');
      setEvidenceSource('');
    }
    setRejectionSubject(subject);
    setEvidenceConfirmed(false);
  }

  async function persistDecision(nextStatus) {
    let finalReason = reason.trim();

    setDecisionError('');
    let rejectionReasons = [];
    let decisionRationale = null;
    try {
      if (isHiringManager) {
        decisionRationale = buildManagerRationale(rationale);
        const warnings = managerRationaleWarnings(decisionRationale, interviews || []);
        if (info?.screening_stale) warnings.push('STALE_SCREENING');
        if (warnings.length && !window.confirm(`Căn cứ còn cần xác minh:\n${warnings.map(code => evidenceWarningLabels[code] || code).join('\n')}\nBạn vẫn muốn lưu quyết định của mình? Hệ thống không tự xác nhận nhận định này đúng.`)) return;
        if (!finalReason) finalReason = decisionRationale.assessment;
      }
      if (isHiringManager && nextStatus === 'REJECT') {
        rejectionReasons = buildRejectionReasons(feedback, (info?.manager_rejection_reasons || candidate.manager_rejection_reasons || []));
      }
    } catch (err) {
      setDecisionError(err.message);
      setShowHmPanel(true);
      return;
    }
    try {
      const saved = await run(async () => {
        try {
          return await workspace.decision(candidate, nextStatus, finalReason, rejectionReasons, decisionRationale);
        } catch (err) {
          setDecisionError(err.message || 'Ch?a l?u ???c quy?t ??nh. Vui l?ng th? l?i.');
          throw err;
        }
      });
      if (saved) closeDetail();
    } catch (err) {
      setDecisionError(err.message || 'Chưa lưu được quyết định. Vui lòng thử lại.');
    }
  }

  const modalFooter = readOnly ? null : isHiringManager ? (
    <div className="candidate-decision-footer hm-decision-footer">
      <div className="hm-footer-left">
        <Button
          type="button"
          variant={showHmPanel ? "secondary" : "primary"}
          onClick={() => setShowHmPanel(!showHmPanel)}
          className="hm-footer-toggle-btn"
          data-guide="detail-hm-notes"
        >
          {showHmPanel ? <PanelRightClose size={16} /> : <MessagesSquare size={16} />}
          <span>{showHmPanel ? 'Thu gọn bảng đánh giá' : '✍️ Nhận xét & Lý do đánh giá của Hiring Manager'}</span>
          {reason.trim() && <Badge tone="neutral" style={{ marginLeft: '4px' }}>Đã có ghi chú</Badge>}
        </Button>
        {!showHmPanel && (
          <span className="hm-footer-hint">
            💡 Bấm để mở bảng đánh giá song song (tùy chọn) — vừa đọc CV/JD vừa điền nhận xét
          </span>
        )}
      </div>

      <div className="candidate-decision-actions" data-guide="detail-decision">
        <Button
          type="button"
          variant="primary"
          busy={busy}
          onClick={() => persistDecision('SHORTLIST')}
          title="HM chấp thuận ứng viên này"
        >
          <Check size={16} /> HM chấp thuận
        </Button>
        <Button
          type="button"
          variant="outline"
          busy={busy}
          onClick={() => persistDecision('REJECT')}
          title="HM từ chối hồ sơ này"
        >
          <X size={16} /> HM Từ chối (REJECTED)
        </Button>
      </div>
      {decisionError && <p className="text-error" role="alert" style={{ width: '100%', marginTop: '6px' }}>{decisionError}</p>}
    </div>
  ) : (
    <div className="candidate-decision-footer recruiter-decision-footer">
      <label className="field">
        Ghi chú quyết định (tùy chọn)
        <input
          ref={reasonRef}
          value={reason}
          onChange={event => { setReason(event.target.value); setDecisionError(''); }}
          placeholder="Có thể để trống khi duyệt hoặc loại CV"
          maxLength={1000}
        />
      </label>
      <div className="candidate-decision-actions" data-guide="detail-decision">
        {onForward && !isHiringManager && (
          <Button type="button" variant="outline" onClick={() => onForward(candidate)} title="Chuyển tiếp cho Hiring Manager">
            <Send size={15} />{candidate.forwarded_to_manager ? 'Gửi lại cho HM' : 'Chuyển tiếp HM'}
          </Button>
        )}
        <Button type="button" variant="text" busy={busy} disabled={status === 'PENDING'} onClick={() => persistDecision('PENDING')}>
          <RotateCcw size={16} />Chờ xem xét
        </Button>
        <Button type="button" variant="primary" busy={busy} disabled={status === 'SHORTLIST'} onClick={() => persistDecision('SHORTLIST')}>
          <Check size={16} />Duyệt hồ sơ
        </Button>
        <Button type="button" variant="outline" busy={busy} disabled={status === 'REJECT'} onClick={() => persistDecision('REJECT')}>
          <X size={16} />Loại hồ sơ
        </Button>
      </div>
      {decisionError && <p className="text-error" role="alert">{decisionError}</p>}
    </div>
  );

  return <Modal title="Hồ sơ & bằng chứng" onClose={closeDetail} wide comparison footer={modalFooter}>
    <div ref={containerRef} style={{ '--hm-panel-width': `${hmPanelWidth}px` }} className={`candidate-split-container ${showHmPanel && isHiringManager ? 'is-split-active' : ''}`}>
      <div className="candidate-left-viewport">
        <div className="candidate-detail-head" data-guide="detail-score">
          <div className="candidate-cell"><Avatar name={candidate.candidate_name} size="large" /><div><h2 style={candidate.candidate_name?.endsWith(' (INJECTION)') ? { color: 'var(--red)' } : undefined}>{candidate.candidate_name}</h2><p>{candidateEmailLabel(candidate.candidate_email)}</p></div></div>
          <div><span className="eyebrow">ĐIỂM PHÙ HỢP</span><Score value={info?.adjusted_score ?? candidate.adjusted_score ?? candidate.fit_score} tier={info?.match_tier ?? candidate.match_tier} /></div>
        </div>
        {info?.security_status === 'INJECTION' && <p className="text-error" role="alert">{info.explanation || 'INJECTION: CV có dấu hiệu nội dung độc hại/ẩn. Điểm 0; không gửi tới LLM.'} Mã cảnh báo: {info.security?.reasons?.join(', ')}</p>}
        <div className="detail-meta">
          {(info?.security_status === 'INJECTION' || candidate.security_status === 'INJECTION') && <Badge tone="red">INJECTION</Badge>}
          <span>{candidate.job_title}</span>
          {info?.seniority_level && <Badge tone="neutral">Cấp bậc {levelRubric[info.seniority_level]?.label || info.seniority_level}</Badge>}
          {isHiringManager ? (
            (candidate.manager_decision === 'ACCEPTED' || info?.manager_decision === 'ACCEPTED') ? (
              <Badge tone="green">Đã duyệt</Badge>
            ) : (candidate.manager_decision === 'REJECTED' || info?.manager_decision === 'REJECTED') ? (
              <Badge tone="red">Đã loại</Badge>
            ) : (
              <Badge tone="amber">Chờ duyệt</Badge>
            )
          ) : (
            <Badge status={status} />
          )}
          <span>CV phiên bản {candidate.cv_version || 1}</span>
          {(candidate.forwarded_to_manager || info?.forwarded_to_manager) && (
            <Badge tone="blue">
              {isHiringManager
                ? `Người gửi: ${candidate.sender_name || info?.sender_name || 'Recruiter'}`
                : 'Đã chuyển tiếp HM'}
            </Badge>
          )}
          {!isHiringManager && (candidate.manager_decision === 'ACCEPTED' || info?.manager_decision === 'ACCEPTED') && <Badge tone="green">HM: Chấp thuận</Badge>}
          {!isHiringManager && (candidate.manager_decision === 'REJECTED' || info?.manager_decision === 'REJECTED') && <Badge tone="red">HM: Từ chối</Badge>}
          {info?.hm_rejection_risk?.has_rejection_risk && candidate.manager_decision !== 'ACCEPTED' && info?.manager_decision !== 'ACCEPTED' ? (
            <Badge tone="red">🚩 Cảnh báo tiền lệ HM</Badge>
          ) : null}
          {canRescreen && <Button type="button" variant="text" className="detail-rescreen" busy={rescreening} disabled={rescreening} onClick={rescreenThis} title="Chạy lại AI cho riêng hồ sơ này với JD, tiêu chí và trọng số hiện tại"><RefreshCw size={15} />{rescreening ? 'Đang chấm…' : info ? 'Chấm lại hồ sơ này' : 'Chấm hồ sơ này'}</Button>}
          {isHiringManager && (
            <Button
              type="button"
              variant={showHmPanel ? "outline" : "primary"}
              className="meta-hm-toggle-btn"
              onClick={() => setShowHmPanel(!showHmPanel)}
              title={showHmPanel ? "Thu gọn bảng đánh giá HM" : "Mở bảng đánh giá của Hiring Manager"}
            >
              {showHmPanel ? <PanelRightClose size={14} /> : <MessagesSquare size={14} />}
              <span>{showHmPanel ? 'Thu gọn đánh giá' : '✍️ Đánh giá của HM'}</span>
            </Button>
          )}
        </div>
    {(candidate.manager_decision === 'ACCEPTED' || info?.manager_decision === 'ACCEPTED') && (
      <div className="note-panel" style={{ borderLeft: '4px solid var(--green, #258742)', background: 'var(--green-bg, #ddf5df)', padding: '0.85rem 1.15rem', margin: '0.85rem 0' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', color: 'var(--green, #258742)', fontWeight: 700, fontSize: '0.95rem' }}>
              <CheckCircle2 size={18} />
              <span>Phản hồi của Hiring Manager: Chấp thuận</span>
            </div>
            <p style={{ margin: '0.35rem 0 0', fontSize: '0.875rem', color: 'var(--ink)' }}>
              <strong>Nhận xét từ {candidate.manager_reviewer_name || candidate.recipient_name || info?.recipient_name || 'Hiring Manager'}:</strong> {candidate.manager_notes || info?.manager_notes || 'Ứng viên phù hợp chuyên môn, đồng ý tiếp nhận.'}
            </p>
          </div>
        </div>
      </div>
    )}
    {(candidate.manager_decision === 'REJECTED' || info?.manager_decision === 'REJECTED') && (
      <div className="note-panel" style={{ borderLeft: '4px solid var(--red, #bd4c45)', background: 'var(--red-bg, #fff0ec)', padding: '0.85rem 1.15rem', margin: '0.85rem 0' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', color: 'var(--red, #bd4c45)', fontWeight: 700, fontSize: '0.95rem' }}>
          <XCircle size={18} />
          <span>Phản hồi của Hiring Manager: Từ chối</span>
        </div>
        <p style={{ margin: '0.35rem 0 0', fontSize: '0.875rem', color: 'var(--ink)' }}>
          <strong>Lý do từ {candidate.manager_reviewer_name || candidate.recipient_name || info?.recipient_name || 'Hiring Manager'}:</strong> {candidate.manager_notes || info?.manager_notes || 'Chưa đạt yêu cầu chuyên môn.'}
        </p>
        {(info?.manager_rejection_reasons || candidate.manager_rejection_reasons || []).map((item, index) => (
          <p key={`${item.subject}-${index}`} style={{ margin: '0.35rem 0 0', fontSize: '0.875rem' }}>
            <strong>{item.subject}:</strong> {item.evidence}
          </p>
        ))}
      </div>
    )}
    {candidate.forwarded_to_manager && (!candidate.manager_decision || candidate.manager_decision === 'PENDING') && (!info?.manager_decision || info.manager_decision === 'PENDING') && (
      <div className="note-panel" style={{ borderLeft: '4px solid var(--amber, #936c18)', background: 'var(--amber-bg, #fff5da)', padding: '0.75rem 1rem', margin: '0.85rem 0' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', color: 'var(--amber, #936c18)', fontWeight: 600, fontSize: '0.9rem' }}>
          <Clock size={16} />
          <span>
            {isHiringManager
              ? `Hồ sơ được chuyển tiếp bởi ${candidate.sender_name || info?.sender_name || 'Recruiter'}${candidate.sender_email || info?.sender_email ? ` (${candidate.sender_email || info?.sender_email})` : ''} · Đang chờ bạn đánh giá`
              : `Hồ sơ đã chuyển tiếp cho ${candidate.recipient_name || info?.recipient_name || 'Hiring Manager'} · Đang chờ phản hồi`}
          </span>
        </div>
        {(candidate.forwarding_notes || info?.forwarding_notes) && (
          <p style={{ margin: '0.25rem 0 0', fontSize: '0.85rem', color: 'var(--muted)' }}>
            Ghi chú từ {isHiringManager ? (candidate.sender_name || info?.sender_name || 'người gửi') : 'HR'}: {candidate.forwarding_notes || info?.forwarding_notes}
          </p>
        )}
      </div>
    )}
    {info?.hm_rejection_risk?.has_rejection_risk && candidate.manager_decision !== 'ACCEPTED' && info?.manager_decision !== 'ACCEPTED' && (
      <div className="note-panel" style={{ borderLeft: '4px solid var(--red, #bd4c45)', background: '#fff4f2', padding: '0.85rem 1.15rem', margin: '0.85rem 0' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.65rem' }}>
          <AlertTriangle size={20} style={{ color: 'var(--red, #bd4c45)', flexShrink: 0, marginTop: '2px' }} />
          <div style={{ width: '100%' }}>
            <div style={{ color: 'var(--red, #bd4c45)', fontWeight: 700, fontSize: '0.95rem' }}>
              🚩 Tiêu chí cần xác minh theo tiền lệ Hiring Manager từ chối
            </div>
            <p style={{ margin: '0.35rem 0 0', fontSize: '0.875rem', color: 'var(--ink)', lineHeight: 1.5 }}>
              {info.hm_rejection_risk.hr_warning_message}
            </p>
            {info.hm_rejection_risk.matched_risk_factors?.length > 0 && (
              <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', alignItems: 'center', marginTop: '0.45rem' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--muted)' }}>Tiêu chí/kỹ năng HM từng từ chối:</span>
                {info.hm_rejection_risk.matched_risk_factors.map(factor => (
                  <span key={factor} style={{ background: '#fde2dd', color: '#bd4c45', padding: '1px 7px', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 700 }}>
                    {factor}
                  </span>
                ))}
              </div>
            )}
            <p style={{ margin: '0.45rem 0 0', fontSize: '0.825rem', color: 'var(--ink)', fontStyle: 'italic', background: '#ffeae5', padding: '0.4rem 0.65rem', borderRadius: '4px' }}>
              💡 <strong>Lưu ý cho HR:</strong> {info.hm_rejection_risk.advice_summary || 'Hệ thống chỉ gắn cờ cảnh báo để HR chú ý hơn, không tự động loại ứng viên. Vui lòng kiểm tra kỹ tiêu chí này trước khi duyệt hoặc chuyển tiếp cho HM.'}
            </p>
          </div>
        </div>
      </div>
    )}
    {!info?.hm_rejection_risk?.has_rejection_risk && (info?.hm_learned_guidelines?.guidelines?.rejected_count > 0) && (
      <div className="note-panel" style={{ borderLeft: '4px solid var(--muted)', padding: '0.65rem 1rem', margin: '0.65rem 0' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.875rem', color: 'var(--muted)' }}>
          <BookOpen size={17} style={{ flexShrink: 0 }} />
          <span>{info?.hm_rejection_risk?.hr_warning_message || 'Chưa đủ dữ liệu để đối chiếu tiền lệ HM.'}</span>
        </div>
      </div>
    )}
    <div className="tabs" data-guide="detail-tabs">
      <button className={tab === 'target' ? 'active' : ''} onClick={() => setTab('target')}>Hồ sơ mục tiêu</button>
      <button className={tab === 'compare' ? 'active' : ''} onClick={() => { setScrollRequest(0); setTab('compare'); }}>Đối chiếu JD · CV · Bằng chứng</button>
      <button className={tab === 'explain' ? 'active' : ''} onClick={() => setTab('explain')}>Vì sao AI chấm điểm?</button>
      <button className={tab === 'interview' ? 'active' : ''} onClick={() => setTab('interview')}>
        Phỏng vấn & Đánh giá HR{averageInterviewScore ? ` (${averageInterviewScore}/5)` : ''}
      </button>
      {candidate.drive_file_id && <button className={tab === 'original' ? 'active' : ''} onClick={() => setTab('original')}>CV gốc</button>}
    </div>
    <Alert>{error || feedbackReadError}</Alert>
    {(isHiringManager || info?.manager_rationale?.assessment) && <ManagerEvidenceBrief info={info} interviews={interviews} loading={loadingInterviews} error={interviewError} />}
    {tab === 'target' ? <TargetProfilePanel jobId={candidate.job_id || workspace.job?.id} /> : tab === 'interview' ? (
      <div className="interview-tab-content" style={{ padding: '0.5rem 0' }}>
        <Alert>{interviewError}</Alert>
        {loadingInterviews ? <Loading /> : !interviews || !interviews.length ? (
          <p className="compare-document-empty">Đợt tuyển này HR chưa tạo câu hỏi phỏng vấn cho ứng viên.</p>
        ) : (
          <>
            <div className="interview-summary" style={{ marginBottom: '1.25rem' }}>
              <div>
                <span className="eyebrow">ĐIỂM TRUNG BÌNH PHỎNG VẤN</span>
                <strong>
                  {answeredInterviews.length
                    ? (answeredInterviews.reduce((s, r) => s + r.score, 0) / answeredInterviews.length).toFixed(1)
                    : '—'}
                  <small> / 5</small>
                </strong>
              </div>
              <div>
                <span className="eyebrow">TIẾN ĐỘ CHẤM ĐIỂM CỦA HR</span>
                <strong>
                  {answeredInterviews.length}
                  <small> / {interviews.length} câu đã chấm</small>
                </strong>
              </div>
              <Badge tone={answeredInterviews.length > 0 ? 'green' : 'amber'}>
                {answeredInterviews.length > 0 ? 'Đã có đánh giá từ HR' : 'Đang chờ phỏng vấn'}
              </Badge>
            </div>

            <div className="interview-list" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {interviews.map((question, idx) => (
                <article key={question.id || idx} className="interview-question" style={{ border: '1px solid var(--border)', borderRadius: '8px', padding: '1.1rem', background: '#fff' }}>
                  <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                      <Badge>Câu {idx + 1} · Độ sâu {question.level}/3</Badge>
                      {question.score != null ? (
                        <Badge tone="green" style={{ fontWeight: 700 }}>Điểm HR: {question.score} / 5</Badge>
                      ) : (
                        <Badge tone="amber">HR chưa chấm</Badge>
                      )}
                    </div>
                    <span className="muted" style={{ fontSize: '0.85rem' }}>{question.criterion}</span>
                  </header>

                  <h3 style={{ fontSize: '1rem', fontWeight: 600, margin: '0.4rem 0 0.6rem', color: 'var(--ink)' }}>
                    {question.question}
                  </h3>

                  {question.reason && (
                    <p style={{ fontSize: '0.85rem', color: 'var(--muted)', margin: '0 0 0.85rem' }}>
                      <strong>Mục tiêu:</strong> {question.reason}
                    </p>
                  )}

                  <div style={{ background: '#f8fafc', borderLeft: '4px solid var(--accent, #936c18)', borderRadius: '4px', padding: '0.75rem 1rem', marginTop: '0.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                      <span style={{ fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--muted)' }}>
                        Đánh giá & Bằng chứng từ HR
                      </span>
                      {question.score != null && (
                        <span style={{ fontWeight: 700, color: 'var(--green, #258742)', fontSize: '0.95rem' }}>
                          ★ {question.score} / 5
                        </span>
                      )}
                    </div>
                    <InterviewEvidence evidence={question.evaluation_evidence || {}} score={question.score} readOnly />
                    <p style={{ margin: 0, fontSize: '0.9rem', color: question.notes ? 'var(--ink)' : 'var(--muted)', fontStyle: question.notes ? 'normal' : 'italic' }}>
                      {question.notes || 'Chưa có ghi chú hoặc nhận xét từ HR.'}
                    </p>
                  </div>
                </article>
              ))}
            </div>
          </>
        )}
      </div>
    ) : tab === 'original' ? <div className="original-cv-tab">{injectionBlocked ? <Alert>INJECTION: Tạm khóa xem trước file gốc để tránh nội dung chủ động. Có thể đối chiếu văn bản ở tab Bằng chứng và yêu cầu ứng viên tải lại CV sạch.</Alert> : <><Alert>{originalError}</Alert>{!original && !originalError ? <Loading /> : original ? <DocumentViewer url={original.url} mime={original.mime} blob={original.blob} filename={candidate.file_name || 'CV.docx'} title={`CV gốc của ${candidate.candidate_name}`} /> : null}</>}</div> : loading ? <Loading /> : !info ? <p className="compare-document-empty">Đợt tuyển này chưa có kết quả sàng lọc. Bạn vẫn có thể xem CV gốc ở tab bên cạnh.</p> : tab === 'explain' ? <ScoreExplanation info={info} onSelectEvidence={showEvidence} /> : <>
      {info?.screening_stale && <div className="stale-notice" role="status"><span>Điểm này đã cũ: JD, tiêu chí, trọng số, nội dung CV hoặc cách tính điểm đã thay đổi sau lần chấm.</span>{canRescreen && <Button type="button" variant="dark" busy={rescreening} disabled={rescreening} onClick={rescreenThis}><RefreshCw size={15} />Chấm lại ngay</Button>}</div>}
      <p className="compare-instruction">Bấm tiêu chí, từng kỹ năng hoặc đoạn trích để cuộn và bôi đen phần tương ứng trên JD và CV. Kỹ năng thiếu bằng chứng vẫn chỉ đến yêu cầu trên JD.</p>
      {selectedSkill && <p className="compare-instruction" role="status"><strong>{selectedSkill.requirement}</strong>: {selectedSkill.matched ? highlights.cv.length ? 'Đang đối chiếu bằng chứng CV với yêu cầu JD.' : 'Chưa tìm thấy trích dẫn trong nội dung CV hiện tại.' : 'Chưa có bằng chứng đáp ứng trong CV; xem yêu cầu được đánh dấu trên JD.'}</p>}
      <div className="comparison-grid" data-guide="detail-documents">
        <section className="compare-evidence" data-guide="detail-criteria" aria-label="Danh sách đánh giá bằng chứng">
          <div className="compare-evidence-heading"><span className="eyebrow">ĐÁNH GIÁ BẰNG CHỨNG</span><strong>{criteria.length} tiêu chí</strong></div>
          <div className="compare-evidence-scroll">
            {criteria.length ? criteria.map(criterion => (
              <EvidenceCard
                key={criterion.key}
                criterion={criterion}
                selected={selected?.key === criterion.key}
                selectedEvidenceIndex={selected?.key === criterion.key ? selectedEvidenceIndex : 0}
                allSkills={info?.skill_assessments || []}
                onSelect={() => showEvidence(criterion, 0)}
                onSelectEvidenceIndex={idx => showEvidence(criterion, idx)}
                onSelectSkill={skill => { showEvidence(criterion); setSelectedSkill(skill); }}
                selectedSkill={selectedSkill}
                onReview={reviewCriterion}
                busy={busy}
                readOnly={readOnly || isHiringManager}
              />
            ))
              : <p className="compare-document-empty">Hồ sơ chưa có đánh giá. Chạy sàng lọc để đối chiếu bằng chứng.</p>}
          </div>
        </section>
        <DocumentPane title="Yêu cầu công việc · JD" eyebrow="JOB DESCRIPTION" text={jdText} ranges={highlights.jd} selected={highlightedSelection} scrollRequest={scrollRequest} empty="Chưa có nội dung JD cho hồ sơ này." />
        <DocumentPane title="Hồ sơ ứng viên · CV" eyebrow="CURRICULUM VITAE" text={cvText} ranges={highlights.cv} selected={highlightedSelection} scrollRequest={scrollRequest} empty="Chưa có nội dung CV được trích xuất. Hãy xử lý CV trong quy trình sàng lọc." />
      </div>
      {info?.gaps?.length > 0 && <div className="note-panel"><h3>Cần xác minh thêm</h3><ul>{info.gaps.map(gap => <li key={gap}>{gap}</li>)}</ul></div>}
    </>}
      </div>

      {showHmPanel && isHiringManager && (
        <>
          <div
            className={`split-divider-handle ${isDragging ? 'is-dragging' : ''}`}
            onMouseDown={handleMouseDown}
            onDoubleClick={() => savePanelWidth(460)}
            title="Kéo sang trái / phải để điều chỉnh kích thước. Nhấp đúp để đặt lại mặc định (460px)."
            role="separator"
            aria-orientation="vertical"
          >
            <div className="divider-line" />
            <div className="divider-thumb">
              <span>⋮</span>
            </div>
          </div>

          <aside className="candidate-right-panel">
            <div className="side-panel-header">
              <div className="side-panel-title">
                <MessagesSquare size={17} />
                <h3>Nhận xét & Đánh giá của Hiring Manager</h3>
              </div>
              <div className="side-panel-tools">
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => savePanelWidth(460)}
                  title="Đặt lại độ rộng mặc định (460px)"
                  aria-label="Đặt lại kích thước"
                >
                  <RotateCcw size={14} />
                </button>
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => setShowHmPanel(false)}
                  title="Thu gọn bảng đánh giá"
                  aria-label="Đóng bảng đánh giá"
                >
                  <X size={18} />
                </button>
              </div>
            </div>

            <div className="side-panel-body">
              <ManagerRationaleForm value={rationale} onChange={setRationale} interviews={interviews || []} criteria={criteria} />
              <div className="side-panel-tip">
                💡 <span>Vừa xem CV & JD bên trái vừa điền nhận xét, trích dẫn bằng chứng (tùy chọn) và quyết định tại đây.</span>
              </div>

              <label className="field">
                <span className="field-label-text">
                  Ghi chú bổ sung cho HR (không thay thế căn cứ bên dưới)
                  <small>{reason.length}/1000 ký tự</small>
                </span>
                <textarea
                  ref={reasonRef}
                  value={reason}
                  onChange={event => { setReason(event.target.value); setDecisionError(''); }}
                  placeholder="Ghi nhận xét và lý do đánh giá chuyên môn cho HR (tùy chọn)…"
                  maxLength={1000}
                  rows={4}
                />
              </label>

              <fieldset className="field hm-rejection-fieldset">
                <legend>Tiêu chí HM từ chối (tùy chọn; bấm Từ chối để xác nhận)</legend>

                {((info?.gaps && info.gaps.length > 0) || criteria.some(c => c.state === 'missing' || c.state === 'warn')) && (
                  <div className="hm-gap-suggestions">
                    <div className="hm-gap-title">
                      💡 Gợi ý tiêu chí cần xác minh từ hồ sơ ứng viên:
                    </div>
                    <div className="hm-gap-chips">
                      {(info?.gaps || []).slice(0, 5).map(gap => {
                        const cleaned = gap.replace(/^(Thiếu hoặc chưa đủ bằng chứng:|Khoảng trống:|Thiếu:)\s*/i, '').replace(/:\s*cần xác minh trong phỏng vấn.*$/i, '').trim();
                        if (!cleaned) return null;
                        return (
                          <button
                            key={gap}
                            type="button"
                            onClick={() => changeRejectionSubject(cleaned)}
                            className="hm-gap-chip"
                            title="Bấm để chọn tiêu chí này"
                          >
                            + {cleaned}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                <div className="hm-form-row">
                  <label className="field">
                    Nhóm lý do
                    <select value={rejectionCategory} onChange={e => { setRejectionCategory(e.target.value); setEvidenceConfirmed(false); }}>
                      <option value="SKILL_GAP">Kỹ năng theo JD</option>
                      <option value="EXPERIENCE_GAP">Kinh nghiệm theo JD</option>
                      <option value="OTHER">Lý do khác (chỉ nhắc HR xem xét)</option>
                    </select>
                  </label>
                  <label className="field">
                    Tiêu chí cần xác minh
                    <input
                      list="hm-rejection-criteria"
                      value={rejectionSubject}
                      onChange={e => changeRejectionSubject(e.target.value)}
                      maxLength={200}
                      placeholder="Chọn tiêu chí JD hoặc nhập lý do"
                    />
                  </label>
                </div>
                <datalist id="hm-rejection-criteria">
                  {[...new Set([...(info?.criteria || []).map(c => c.label), ...(info?.skill_assessments || []).map(skill => skill.requirement)])].map(label => (
                    <option key={label} value={label} />
                  ))}
                </datalist>

                <div className="hm-evidence-box">
                  <div className="hm-evidence-header">
                    <span className="field-label-text" style={{ margin: 0 }}>Bằng chứng / kết quả xác minh (tùy chọn):</span>
                    <div className="hm-evidence-tools">
                      {selected && (selectedEvidence?.quote || selected.quote) && (
                        <button
                          type="button"
                          className="button button-text hm-tool-btn"
                          onClick={() => {
                            // A selected skill chip narrows the subject and quote to that skill.
                            const quote = highlightedSelection?.quote ?? selectedEvidence?.quote ?? selected.quote;
                            setRejectionSubject(selectedSkill?.requirement || selected.label || rejectionSubject);
                            setRejectionEvidence(quote || '');
                            setEvidenceSource('CV');
                            setEvidenceConfirmed(false);
                          }}
                          title="Sao chép trích dẫn từ tiêu chí đang chọn trong CV"
                        >
                          📋 Lấy trích dẫn tiêu chí
                        </button>
                      )}
                      <button
                        type="button"
                        className="button button-text hm-tool-btn"
                        onMouseDown={e => e.preventDefault()}
                        onClick={() => {
                          const sel = window.getSelection()?.toString().trim();
                          if (sel) {
                            setRejectionEvidence(sel.slice(0, 1000));
                            const inCv = cvText && cvText.includes(sel);
                            setEvidenceSource(inCv ? 'CV' : 'HM_ASSESSMENT');
                            setEvidenceConfirmed(true);
                          }
                        }}
                        title="Lấy đoạn đang bôi đen từ CV, JD hoặc các thẻ đánh giá bằng chứng"
                      >
                        ✂ Lấy đoạn đang bôi đen
                      </button>
                    </div>
                  </div>

                  <textarea
                    value={rejectionEvidence}
                    onChange={e => { setRejectionEvidence(e.target.value); setEvidenceConfirmed(false); }}
                    maxLength={1000}
                    rows={3}
                    placeholder="Có thể để trống. Bấm Từ chối để ghi nhận tiêu chí theo đánh giá của HM."
                  />

                  <label className="field" style={{ marginTop: '0.45rem' }}>
                    Nguồn bằng chứng (Tùy chọn)
                    <select value={evidenceSource || 'HM_ASSESSMENT'} onChange={e => { setEvidenceSource(e.target.value); setEvidenceConfirmed(true); }}>
                      <option value="HM_ASSESSMENT">Đánh giá độc lập của HM / từ JD</option>
                      <option value="CV">Trích dẫn nguyên văn CV</option>
                      <option value="INTERVIEW">Kết quả phỏng vấn</option>
                    </select>
                  </label>
                  {evidenceSource === 'CV' && (
                    <p className="muted hm-cv-source-note">
                      Nếu chọn trích dẫn CV, hệ thống sẽ đối chiếu với văn bản CV. Nếu lấy từ JD hoặc ghi nhận xét, hãy chọn Đánh giá độc lập của HM.
                    </p>
                  )}
                </div>
              </fieldset>

              {decisionError && (
                <div className="alert hm-error-alert" role="alert">
                  <AlertTriangle size={16} />
                  <span>{decisionError}</span>
                </div>
              )}
            </div>
          </aside>
        </>
      )}
    </div>
  </Modal>;
}
