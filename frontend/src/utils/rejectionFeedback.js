export function createRejectionFeedback() {
  return { category: 'SKILL_GAP', subject: '', evidence: '', source: '', confirmed: false };
}

export function updateRejectionFeedback(previous, changes) {
  const subjectChanged = 'subject' in changes && changes.subject !== previous.subject;
  const reset = subjectChanged ? { evidence: '', source: '' } : {};
  const next = { ...previous, ...reset, ...changes };
  if (['subject', 'category', 'evidence', 'source'].some(key => key in changes && changes[key] !== previous[key])) {
    next.confirmed = false;
  }
  return next;
}
