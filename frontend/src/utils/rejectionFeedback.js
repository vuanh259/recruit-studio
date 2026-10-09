export function createRejectionFeedback() {
  return { category: 'SKILL_GAP', subject: '', evidence: '', source: 'HM_ASSESSMENT', confirmed: true };
}

export function buildRejectionReasons(feedback, savedReasons = []) {
  const subject = (feedback.subject || '').trim();
  const rawEvidence = (feedback.evidence || '').trim();
  const source = rawEvidence && ['CV', 'INTERVIEW', 'HM_ASSESSMENT'].includes(feedback.source)
    ? feedback.source
    : 'HM_ASSESSMENT';

  if (!subject) {
    if (rawEvidence) throw new Error('Hãy chọn tiêu chí cho phần bằng chứng đã nhập.');
    return Array.isArray(savedReasons) ? savedReasons : [];
  }

  // Submitting the rejection confirms the HM assessment; never invent a CV quote.
  const evidence = rawEvidence;
  const reason = {
    category: feedback.category || 'SKILL_GAP',
    subject,
    evidence,
    evidence_source: source,
    confirmed: true,
  };
  const normalized = value => (value || '').normalize('NFC').trim().toLocaleLowerCase('vi-VN');
  return [reason, ...(Array.isArray(savedReasons) ? savedReasons.filter(item => normalized(item.subject) !== normalized(subject)
    && (!feedback.originalSubject || normalized(item.subject) !== normalized(feedback.originalSubject))) : [])];
}

export function updateRejectionFeedback(previous, changes) {
  const subjectChanged = 'subject' in changes && changes.subject !== previous.subject;
  const reset = subjectChanged ? { evidence: '', source: 'HM_ASSESSMENT' } : {};
  const next = { ...previous, ...reset, ...changes, confirmed: true };
  return next;
}
