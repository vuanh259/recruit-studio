import { Fragment, useState } from 'react';
import { ArrowUpRight, Check, ChevronDown, Info, Sparkles, X } from 'lucide-react';
import { buildScoreBreakdown } from '../../utils/scoring.js';
import { levelRubric } from '../../data/levelRubric.js';
import { experienceExplanationLines, isExperienceCriterion } from '../../utils/evidence.js';

export function ExperienceExplanation({ text }) {
  return <span>{experienceExplanationLines(text).map((line, index) => <Fragment key={index}>
    {index > 0 && <br />}{line.label}{line.bold ? <strong>{line.value}</strong> : line.value}
  </Fragment>)}</span>;
}

function display(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? Number(number.toFixed(digits)).toLocaleString('vi-VN') : '—';
}

// Same rule as the backend tier(): above 85 is high, 70 to 85 is mid, below 70 is low.
// Per-criterion colours follow the recommendation table: 85+ dark green, 70-84 light green, 55-69 yellow, below 55 red.
const tierOf = score => score >= 85 ? 'high' : score >= 70 ? 'interview' : score >= 55 ? 'mid' : 'low';
const tierLabels = { high: 'Phù hợp cao', interview: 'Nên phỏng vấn', mid: 'Tiềm năng', low: 'Chưa phù hợp' };
const recommendationLabels = {
  STRONG_MATCH: 'Rất phù hợp, nên ưu tiên phỏng vấn',
  INTERVIEW: 'Nên mời phỏng vấn',
  REVIEW: 'Cần recruiter xem xét thêm',
  NOT_RECOMMENDED: 'Chưa phù hợp với yêu cầu',
};

function locatorLabel(evidence) {
  if (evidence.page) return `Trang ${evidence.page}`;
  if (evidence.section) return `Mục ${evidence.section}`;
  if (evidence.locator) return `Vị trí ${evidence.locator}`;
  return 'Trích từ CV';
}

function CriterionRow({ item, onSelectEvidence }) {
  const [open, setOpen] = useState(false);
  const { criterion } = item;
  const tier = tierOf(item.score);
  const matchedSkills = item.skills?.filter(skill => skill.matched).length || 0;
  const hasDetails = item.evidence.length > 0 || item.skills?.length > 0;
  const reason = criterion.ai_reason || criterion.explanation || 'Hệ thống chưa cung cấp giải thích cho tiêu chí này.';
  return <article className={`xp-row tier-${tier}`}>
    <div className="xp-row-main">
      <div className="xp-row-title">
        <strong>{criterion.label}</strong>
        {criterion.is_hm_rejection_risk && (
          <span className="tag tag-red" style={{ fontSize: '11px', marginLeft: '6px' }} title="Hiring Manager đã từng từ chối ứng viên vì thiếu tiêu chí này">
            🚩 {criterion.hm_risk_labels?.join('; ') || 'Tiền lệ HM từ chối'}
          </span>
        )}
        <span className="xp-weight">Trọng số {display(item.weight * 100, 0)}%</span>
      </div>
      <div className="xp-row-score" aria-label={`${display(item.score, 0)} trên 100 điểm`}>
        <b>{display(item.score, 0)}</b><small>/100</small>
      </div>
      <div className="xp-row-meter"><span style={{ width: `${Math.min(100, Math.max(0, item.score))}%` }} /></div>
      <div className={`xp-row-contrib tier-${tierOf(item.score)}`}>+{display(item.contribution, 1)}<small> điểm</small></div>
    </div>
    <p className="xp-reason">{criterion.ai_reason && <Sparkles size={13} aria-label="AI giải thích" />}<span>{isExperienceCriterion(criterion) ? <ExperienceExplanation text={reason} /> : reason}</span></p>
    {criterion.ai_reason && criterion.explanation && <p className="xp-rule">Đối chiếu tự động: {isExperienceCriterion(criterion) ? <ExperienceExplanation text={criterion.explanation} /> : criterion.explanation}</p>}
    {hasDetails && <button type="button" className="xp-toggle" aria-expanded={open} onClick={() => setOpen(value => !value)}>
      <ChevronDown size={14} />{open ? 'Ẩn bằng chứng' : `Xem bằng chứng${item.skills?.length ? ` · ${matchedSkills}/${item.skills.length} kỹ năng khớp` : ''}${item.evidence.length ? ` · ${item.evidence.length} trích dẫn` : ''}`}
    </button>}
    {open && <div className="xp-details">
      {item.skills?.length > 0 && <div className="xp-chips">{item.skills.map((skill, index) => <span key={`${skill.requirement}-${index}`} className={`skill-chip ${skill.matched ? 'is-matched' : 'is-missing'}`} title={skill.match_reason || (skill.matched ? `Khớp với: ${skill.candidate_skill || skill.requirement}` : 'Chưa xác minh được kỹ năng trong dữ liệu CV')}>
        {skill.matched ? <Check size={11} /> : <X size={11} />}<strong>{skill.requirement}</strong>
        {!skill.matched && <small>Cần xác minh</small>}
        {skill.matched && skill.candidate_skill && skill.candidate_skill.toLowerCase() !== skill.requirement.toLowerCase() && <small>({skill.candidate_skill})</small>}
      </span>)}</div>}
      {item.evidence.map((evidence, index) => <button type="button" className="xp-quote" key={`${evidence.quote}-${index}`} onClick={() => onSelectEvidence(criterion, index)}>
        <span>“{evidence.quote}”</span><small>{evidence.skillLabel ? `${evidence.skillLabel} · ` : ''}{locatorLabel(evidence)} · Xem trong CV</small><ArrowUpRight size={14} />
      </button>)}
    </div>}
  </article>;
}

export default function ScoreExplanation({ info, onSelectEvidence }) {
  const breakdown = buildScoreBreakdown(info);
  const levelLabel = levelRubric[info?.seniority_level]?.label || info?.seniority_level?.toUpperCase();
  const legacyBehaviorScoring = info?.scoring_version?.includes('level-rubric');
  const score = Number(info?.adjusted_score ?? info?.fit_score);
  // Use the backend's tier so the label always agrees with the candidate list.
  const tier = { 'tier-high': 'high', 'tier-interview': 'interview', 'tier-potential': 'mid', 'tier-low': 'low' }[info?.match_tier] || tierOf(score);
  const narrative = info?.overall_narrative || info?.explanation;
  const scored = breakdown.items.filter(item => item.criterion.state !== 'unknown')
    .sort((a, b) => b.contribution - a.contribution);
  const verifyLater = breakdown.items.filter(item => item.criterion.state === 'unknown');
  const lost = Math.max(0, 100 - breakdown.sum);

  return <section className="xp">
    <header className={`xp-summary tier-${tier}`}>
      <div className="xp-score">
        <b>{display(score, 0)}</b><small>/100</small>
        <span className="xp-tier">{tierLabels[tier]}</span>
      </div>
      <div className="xp-verdict">
        <span className="eyebrow">VÌ SAO HỒ SƠ ĐƯỢC ĐIỂM NÀY{levelLabel ? ` · ${levelLabel.toUpperCase()}` : ''}</span>
        {info?.recommendation && <h3>{recommendationLabels[info.recommendation] || info.recommendation}</h3>}
        {narrative ? <p>{narrative}</p> : <p className="muted">Chưa có nhận định tổng quan cho lần sàng lọc này.</p>}
        {info?.overall_narrative && <span className="xp-ai-note"><Sparkles size={12} />AI viết từ bằng chứng trong CV và JD, không thay đổi điểm</span>}
      </div>
    </header>

    {info?.score_status === 'preliminary' && <div className="score-adjustment"><Info size={16} /><span>Điểm sơ bộ: {display(info.fit_score, 1)}–{display(info.score_maximum, 1)}/100. Một số điều kiện cần xác minh; đây không phải khoảng tin cậy thống kê.</span></div>}
    {info?.narrative_warnings?.map(message => <div className="score-adjustment" key={message}><Info size={16} /><span>{message}</span></div>)}
    {legacyBehaviorScoring && <div className="score-adjustment"><Info size={16} /><span>Lần sàng lọc này dùng cách tính cũ, có thể đã cộng điểm hành vi từ CV. Hãy sàng lọc lại để áp dụng cách tính hiện tại.</span></div>}
    {breakdown.adjustment !== 0 && <div className="score-adjustment"><Info size={16} /><span>Điểm hệ thống ban đầu <b>{display(breakdown.base, 0)}</b>. Recruiter đã bác bỏ bằng chứng nên điểm thay đổi <b>{display(breakdown.adjustment, 0)}</b> {info?.review_policy === 'weighted-contribution' ? '(loại phần điểm đóng góp của tiêu chí bị bác bỏ).' : '(chính sách cũ: mỗi tiêu chí bị bác bỏ trừ 6 điểm).'}</span></div>}

    {info?.hm_learned_guidelines?.guidelines?.top_rejection_reasons?.length > 0 && (
      <div className="note-panel" style={{ background: '#f8fafc', borderLeft: '4px solid var(--accent, #936c18)', margin: '1rem 0', borderRadius: '4px' }}>
        <h4 style={{ margin: '0 0 0.4rem', fontSize: '0.95rem', fontWeight: 700, color: 'var(--ink)' }}>
          💡 Tiền lệ đánh giá từ Hiring Manager ({info.job_title}):
        </h4>
        <p style={{ margin: '0 0 0.4rem', fontSize: '0.85rem', color: 'var(--muted)' }}>
          HM từng loại {info.hm_learned_guidelines.guidelines.rejected_count} hồ sơ ở vị trí này. Các lý do thường gặp:
        </p>
        <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.85rem', color: 'var(--ink)', lineHeight: 1.5 }}>
          {info.hm_learned_guidelines.guidelines.top_rejection_reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      </div>
    )}

    {(info?.strengths?.length > 0 || info?.gaps?.length > 0) && <div className="xp-columns">
      <div className="xp-list is-good"><b><Check size={14} />Điểm mạnh</b>{info?.strengths?.length ? <ul>{info.strengths.map(item => <li key={item}>{item}</li>)}</ul> : <p>Chưa có dữ liệu.</p>}</div>
      <div className="xp-list is-warn"><b><Info size={14} />Cần xác minh khi phỏng vấn</b>{info?.gaps?.length ? <ul>{info.gaps.map(item => <li key={item}>{item}</li>)}</ul> : <p>Chưa ghi nhận khoảng trống.</p>}</div>
    </div>}

    {breakdown.valid ? <section className="xp-breakdown">
      <div className="xp-breakdown-head">
        <h4>Điểm được cộng từ đâu</h4>
        <span><b>{display(breakdown.sum, 1)}</b> / 100 điểm</span>
      </div>
      <div className="xp-stack" role="img" aria-label="Đóng góp của từng tiêu chí vào điểm phù hợp">
        {scored.map(item => <span key={item.criterion.key} className={`tier-${tierOf(item.score)}`} style={{ width: `${item.contribution}%` }} title={`${item.criterion.label}: +${display(item.contribution, 1)} điểm`} />)}
        {lost > 0.5 && <span className="xp-stack-lost" style={{ width: `${lost}%` }} title={`Chưa đạt: ${display(lost, 1)} điểm`} />}
      </div>
      <div className="xp-rows">{scored.map(item => <CriterionRow key={item.criterion.key} item={item} onSelectEvidence={onSelectEvidence} />)}</div>
      <p className="xp-footnote">Mỗi tiêu chí được chấm trên thang 100 rồi nhân với trọng số của JD; cộng các phần đóng góp ra điểm phù hợp.{breakdown.reconciles ? '' : ` Điểm AI ghi nhận ${display(breakdown.base, 1)}; chênh lệch nhỏ do làm tròn.`}</p>
    </section> : <div className="score-missing"><Info size={17} /><p>Chưa đủ dữ liệu trọng số và điểm tiêu chí để tái dựng phép tính của hồ sơ này.</p></div>}

    {verifyLater.length > 0 && <section className="xp-later">
      <h4>Không tính vào điểm · xác minh khi phỏng vấn</h4>
      <ul>{verifyLater.map(item => <li key={item.criterion.key}><strong>{item.criterion.label}</strong><span>{isExperienceCriterion(item.criterion) ? <ExperienceExplanation text={item.criterion.ai_reason || item.criterion.explanation} /> : item.criterion.ai_reason || item.criterion.explanation}</span></li>)}</ul>
    </section>}
  </section>;
}
