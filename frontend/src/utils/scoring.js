// Experience and education quotes must not be labelled with an unrelated skill.
export const SKILL_CRITERIA = new Set(['required_skills', 'preferred_projects', 'certifications']);

export function getMatchedSkillsForQuote(quote, skills = []) {
  if (!quote || !skills?.length) return [];
  const cleanQuote = quote.trim().toLowerCase();

  return skills.filter(skill => {
    if (!skill.matched) return false;
    // 1. Evidence text match
    const hasEvidence = skill.evidence?.some(ev => {
      const text = (ev.text || ev.quote || '').trim().toLowerCase();
      return text && (cleanQuote === text || cleanQuote.includes(text) || text.includes(cleanQuote));
    });
    if (hasEvidence) return true;

    // 2. Candidate skill name match
    const cand = (skill.candidate_skill || '').toLowerCase().trim();
    if (cand && cand.length >= 2 && cleanQuote.includes(cand)) {
      return true;
    }

    // 3. Requirement name match
    const req = (skill.requirement || '').toLowerCase().replace(/[\(\)]/g, '').trim();
    if (req && req.length >= 3 && cleanQuote.includes(req)) {
      return true;
    }

    return false;
  });
}

export function getSkillsForCriterion(criterion, allSkills = []) {
  if (!allSkills?.length || !criterion) return [];
  const key = criterion.key || '';
  const label = (criterion.label || '').toLowerCase();
  const category = (criterion.category || '').toLowerCase();

  const isRequiredSkills = key === 'required_skills' || label.includes('bắt buộc') || (category === 'skills' && !label.includes('ưu tiên'));
  const isPreferredSkills = key === 'preferred_projects' || label.includes('ưu tiên') || category === 'preferred';

  if (isRequiredSkills) {
    return allSkills.filter(s => s.required !== false);
  }
  if (isPreferredSkills) {
    return allSkills.filter(s => s.required === false);
  }
  return [];
}

export function buildScoreBreakdown(info) {
  const allSkills = info?.skill_assessments || [];
  const items = (info?.criteria || []).map(criterion => {
    const rawEvidence = (criterion.evidence?.length ? criterion.evidence : criterion.quote ? [{ quote: criterion.quote, locator: criterion.locator }] : []).filter(item => item.quote);
    const criterionSkills = getSkillsForCriterion(criterion, allSkills);
    const evidence = rawEvidence.map(ev => {
      const matched = SKILL_CRITERIA.has(criterion.key) ? getMatchedSkillsForQuote(ev.quote, allSkills) : [];
      const skillNames = matched.map(s => s.requirement);
      const uniqueSkillNames = [...new Set(skillNames)];
      return {
        ...ev,
        matchedSkills: matched,
        skillLabel: uniqueSkillNames.join(' · '),
      };
    });
    return {
      criterion,
      score: Number(criterion.score),
      weight: Number(criterion.weight),
      contribution: Number(criterion.score) * Number(criterion.weight),
      evidence,
      skills: criterionSkills,
    };
  }).filter(item => Number.isFinite(item.score) && Number.isFinite(item.weight) && item.weight >= 0);
  const sumWeights = items.reduce((sum, item) => sum + item.weight, 0);
  const sum = items.reduce((total, item) => total + item.contribution, 0);
  const base = Number(info?.fit_score);
  const adjusted = Number(info?.adjusted_score);
  const valid = items.length > 0 && Number.isFinite(base) && Math.abs(sumWeights - 1) <= 0.02;
  return { items, sum, base, adjusted, valid, reconciles: valid && Math.abs(sum - base) <= 1, adjustment: Number.isFinite(adjusted) && Number.isFinite(base) ? adjusted - base : 0 };
}
