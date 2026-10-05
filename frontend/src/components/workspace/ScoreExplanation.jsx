import { ArrowUpRight, Check, Info, X } from 'lucide-react';
import { buildScoreBreakdown } from '../../utils/scoring.js';
import { levelRubric } from '../../data/levelRubric.js';

function display(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? Number(number.toFixed(digits)).toLocaleString('vi-VN') : '—';
}

export default function ScoreExplanation({ info, onSelectEvidence }) {
  const breakdown = buildScoreBreakdown(info);
  const coverage = Number(info?.required_skills_coverage);
  const behaviorCoverage = Number(info?.behavioral_coverage);
  const levelLabel = levelRubric[info?.seniority_level]?.label || info?.seniority_level?.toUpperCase();
  const legacyBehaviorScoring = info?.scoring_version?.includes('level-rubric');
  const skills = info?.skill_assessments || [];
  return <section className="score-explanation">
    <div className="score-explanation-intro">
      <div><span className="eyebrow">GIẢI THÍCH ĐIỂM {levelLabel ? `· ${levelLabel.toUpperCase()}` : ''}</span><h3>Vì sao hồ sơ đạt {display(info?.fit_score, 2)} điểm?</h3>
        <p>{legacyBehaviorScoring ? 'Lần sàng lọc này dùng cách tính cũ, có thể đã cộng điểm hành vi từ CV. Hãy sàng lọc lại để áp dụng điểm CV chỉ dựa trên yêu cầu chuyên môn.' : 'Điểm đóng góp = điểm tiêu chí chuyên môn (thang 100) × trọng số hiệu lực. Năng lực theo cấp bậc cần xác minh khi phỏng vấn, không cộng hoặc trừ Fit Score từ CV.'}</p></div>
      <div className="score-equation">Σ (điểm tiêu chí × trọng số)</div>
    </div>
    {breakdown.adjustment !== 0 && <div className="score-adjustment"><Info size={16}/><span>Điểm AI ban đầu <b>{display(breakdown.base, 0)}</b> · recruiter điều chỉnh <b>{display(breakdown.adjustment, 0)}</b> · điểm hiện tại <b>{display(breakdown.adjusted, 0)}</b>. Mỗi bằng chứng bị bác bỏ trừ 6 điểm.</span></div>}
    {breakdown.valid ? <div className="score-criteria-list">{breakdown.items.map(item => <article className="score-criterion" key={item.criterion.key}>
      <div className="score-criterion-heading"><strong>{item.criterion.label}{item.criterion.state === 'unknown' && <em className="score-unknown-label">{item.criterion.category === 'OTHER' && !legacyBehaviorScoring ? 'Xác minh khi phỏng vấn' : 'Chưa đủ bằng chứng'}</em>}</strong><span>{item.criterion.state === 'unknown' ? 'Chưa cộng / trừ điểm' : `${display(item.score, 2)} × ${display(item.weight * 100, 6)}% = ${display(item.contribution, 6)} điểm`}</span></div>
      {item.criterion.state !== 'unknown' && <div className="score-meter"><span style={{ width: `${Math.min(100, Math.max(0, item.score))}%`}}/></div>}
      <p>{item.criterion.explanation || 'Hệ thống chưa cung cấp giải thích riêng cho tiêu chí này.'}</p>
      {item.skills?.length > 0 && (
        <div className="score-criterion-skills-list">
          <div className="score-skills-header">
            <span>Yêu cầu kỹ năng ({item.skills.filter(s => s.matched).length}/{item.skills.length} khớp):</span>
          </div>
          <div className="score-skills-chips">
            {item.skills.map((skill, sIdx) => (
              <span key={`${skill.requirement}-${sIdx}`} className={`skill-chip ${skill.matched ? 'is-matched' : 'is-missing'}`} title={skill.matched ? `Khớp với: ${skill.candidate_skill || skill.requirement}` : 'Chưa tìm thấy trong CV'}>
                {skill.matched ? <Check size={11} /> : <X size={11} />}
                <strong>{skill.requirement}</strong>
                {skill.matched && skill.candidate_skill && skill.candidate_skill.toLowerCase() !== skill.requirement.toLowerCase() && (
                  <small>({skill.candidate_skill})</small>
                )}
              </span>
            ))}
          </div>
        </div>
      )}
      {item.evidence.map((evidence, index) => <button className="score-evidence" key={`${evidence.quote}-${index}`} onClick={() => onSelectEvidence(item.criterion, index)}>
        {evidence.skillLabel && (
          <div className="score-evidence-skill-tag">
            <Check size={12} />
            <span>Kỹ năng: <strong>{evidence.skillLabel}</strong></span>
          </div>
        )}
        <span>“{evidence.quote}”</span><small>{evidence.page ? `Trang ${evidence.page}` : evidence.section ? `Mục ${evidence.section}` : evidence.locator ? `Vị trí ${evidence.locator}` : 'Trích từ CV'}</small><ArrowUpRight size={14}/>
      </button>)}
    </article>)}</div> : <div className="score-missing"><Info size={17}/><p>Chưa đủ dữ liệu trọng số và điểm tiêu chí để tái dựng chính xác phép tính của hồ sơ này.</p></div>}
    {breakdown.valid && <div className="score-total"><span>Tổng đóng góp các tiêu chí</span><b>{display(breakdown.sum, 2)} / 100</b><small>{breakdown.reconciles ? 'Khớp với điểm AI sau khi làm tròn.' : `Điểm AI ghi nhận: ${display(breakdown.base, 2)}. Sai khác do dữ liệu làm tròn hoặc cách tính của bộ sàng lọc.`}</small></div>}
    {(info?.required_skills_coverage != null || info?.behavioral_coverage != null) && <div className="score-summary"><b>{info?.required_skills_coverage != null && `Bao phủ kỹ năng bắt buộc: ${display(coverage, 0)}%`}{info?.required_skills_coverage != null && info?.behavioral_coverage != null && ' · '}{info?.behavioral_coverage != null && `${legacyBehaviorScoring ? 'Bằng chứng năng lực hành vi' : 'Tiêu chí hành vi có dấu hiệu trong CV'}: ${display(behaviorCoverage, 0)}%`}</b><small>{legacyBehaviorScoring ? 'Lần sàng lọc cũ có thể dùng bằng chứng hành vi để tính điểm.' : 'Dấu hiệu hành vi giúp chọn câu hỏi phỏng vấn; không xác nhận level hay thay đổi điểm CV.'}</small></div>}
    {skills.length > 0 && <section className="score-skill-check"><h4>Đối chiếu từng kỹ năng với CV</h4><div>{skills.map((skill, index) => <div key={`${skill.requirement}-${index}`}><strong>{skill.requirement} <small>({skill.required ? 'bắt buộc' : 'ưu tiên'})</small></strong><span>{skill.matched ? `Khớp ${skill.candidate_skill || ''}${skill.evidence?.length ? ' · có trích dẫn CV' : ' · chưa có trích dẫn CV'}` : 'Chưa tìm thấy trong CV'}</span>{skill.matched && skill.evidence?.[0]?.text && <p>“{skill.evidence[0].text}”</p>}</div>)}</div></section>}
    {(info?.overall_narrative || info?.explanation) && <div className="score-overall"><span className="eyebrow">NHẬN ĐỊNH TỔNG QUAN</span><p>{info.overall_narrative || info.explanation}</p></div>}
    <div className="score-summary-columns"><div><b>Điểm mạnh</b>{info?.strengths?.length ? <ul>{info.strengths.map(item => <li key={item}>{item}</li>)}</ul> : <p>Chưa có dữ liệu.</p>}</div><div><b>Cần xác minh</b>{info?.gaps?.length ? <ul>{info.gaps.map(item => <li key={item}>{item}</li>)}</ul> : <p>Chưa ghi nhận khoảng trống.</p>}</div></div>
    {info?.recommendation && <p className="score-recommendation"><b>Gợi ý của AI:</b> {info.recommendation}</p>}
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
  </section>;
}
