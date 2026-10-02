export function buildScoreBreakdown(info) {
  const items = (info?.criteria || []).map(criterion => ({
    criterion,
    score: Number(criterion.score),
    weight: Number(criterion.weight),
    contribution: Number(criterion.score) * Number(criterion.weight),
    evidence: (criterion.evidence?.length ? criterion.evidence : criterion.quote ? [{ quote: criterion.quote, locator: criterion.locator }] : []).filter(item => item.quote),
  })).filter(item => Number.isFinite(item.score) && Number.isFinite(item.weight) && item.weight >= 0);
  const sumWeights = items.reduce((sum, item) => sum + item.weight, 0);
  const sum = items.reduce((total, item) => total + item.contribution, 0);
  const base = Number(info?.fit_score);
  const adjusted = Number(info?.adjusted_score);
  const valid = items.length > 0 && Number.isFinite(base) && Math.abs(sumWeights - 1) <= 0.02;
  return { items, sum, base, adjusted, valid, reconciles: valid && Math.abs(sum - base) <= 1, adjustment: Number.isFinite(adjusted) && Number.isFinite(base) ? adjusted - base : 0 };
}
