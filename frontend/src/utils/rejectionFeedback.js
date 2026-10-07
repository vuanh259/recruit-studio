export function createRejectionFeedback() {
  return { category: 'SKILL_GAP', subject: '', evidence: '', source: '', confirmed: false };
}

export function buildRejectionReasons(feedback, hasSavedReasons = false) {
  const subject = feedback.subject.trim();
  const evidence = feedback.evidence.trim();
  const hasInput = subject || evidence || feedback.source || feedback.confirmed;
  if (!hasInput && !hasSavedReasons) return [];
  if (!subject || !evidence || !['CV', 'INTERVIEW', 'HM_ASSESSMENT'].includes(feedback.source) || !feedback.confirmed) {
    throw new Error('Vui lòng hoàn tất tiêu chí, bằng chứng, nguồn và xác nhận trước khi lưu. Nhận xét đang nhập hoặc đã lưu sẽ không tự động bị bỏ qua.');
  }
  return [{ category: feedback.category, subject, evidence, evidence_source: feedback.source, confirmed: true }];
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
