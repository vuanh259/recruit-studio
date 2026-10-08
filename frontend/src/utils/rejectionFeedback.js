export function createRejectionFeedback() {
  return { category: 'SKILL_GAP', subject: '', evidence: '', source: 'HM_ASSESSMENT', confirmed: true };
}

export function buildRejectionReasons(feedback, hasSavedReasons = false) {
  const subject = (feedback.subject || '').trim();
  const rawEvidence = (feedback.evidence || '').trim();
  const source = ['CV', 'INTERVIEW', 'HM_ASSESSMENT'].includes(feedback.source)
    ? feedback.source
    : 'HM_ASSESSMENT';

  if (!subject) {
    if (hasSavedReasons) return [];
    return [];
  }

  // Evidence is optional: if empty, generate a descriptive summary
  const evidence = rawEvidence || `Hiring Manager xác nhận tiêu chí chưa đạt: ${subject}`;
  return [{
    category: feedback.category || 'SKILL_GAP',
    subject,
    evidence,
    evidence_source: source,
    confirmed: true,
  }];
}

export function updateRejectionFeedback(previous, changes) {
  const subjectChanged = 'subject' in changes && changes.subject !== previous.subject;
  const reset = subjectChanged ? { evidence: '', source: 'HM_ASSESSMENT' } : {};
  const next = { ...previous, ...reset, ...changes, confirmed: true };
  return next;
}
