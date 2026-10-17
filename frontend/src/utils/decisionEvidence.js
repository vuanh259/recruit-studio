export const scoreAnchors = [
  '1 — Chưa giải thích được cách làm hoặc câu trả lời lệch yêu cầu; ghi rõ phần đã hỏi.',
  '2 — Có một phần cách làm nhưng còn thiếu bước quan trọng; ghi bước cần hỏi tiếp.',
  '3 — Mô tả được cách làm và ví dụ phù hợp câu hỏi; chỉ rõ hành động của ứng viên.',
  '4 — Giải thích được lựa chọn, cách kiểm tra và kết quả của ví dụ cụ thể.',
  '5 — Bảo vệ được quyết định, giới hạn/đánh đổi và tác động của ví dụ; không chỉ liệt kê thuật ngữ.',
];

export const evidenceWarningLabels = {
  INTERVIEW_NOT_SCORED: 'Chưa chấm; không được hiểu là 0 điểm.',
  MISSING_INTERVIEW_ANSWER: 'Chưa lưu câu trả lời làm căn cứ.',
  MISSING_SCORE_REASON: 'Chưa giải thích vì sao căn cứ hỗ trợ mức điểm này.',
  HIGH_SCORE_NEEDS_OBSERVATION: 'Điểm 4–5 cần quan sát hoặc ví dụ cụ thể.',
  LEGACY_DECISION_WITHOUT_STRUCTURED_EVIDENCE: 'Quyết định cũ chưa có căn cứ có cấu trúc.',
  MANAGER_OBSERVATION_NOT_SOURCE_VERIFIED: 'Đây là nhận định của HM, chưa đối chiếu trích dẫn nguồn.',
  OPEN_VERIFICATION_ITEMS: 'Còn nội dung người đánh giá yêu cầu xác minh.',
  INTERVIEW_SOURCE_NOT_LOADED: 'Chưa tải được câu phỏng vấn đã chọn để đối chiếu.',
  STALE_SCREENING: 'Điểm CV đang cũ; cần đối chiếu JD/CV hiện tại.',
};

export function interviewWarnings(score, evidence = {}) {
  if (score == null || score === '') return ['INTERVIEW_NOT_SCORED'];
  const warnings = [];
  if (!evidence.answer_excerpt?.trim()) warnings.push('MISSING_INTERVIEW_ANSWER');
  if (!evidence.score_reason?.trim()) warnings.push('MISSING_SCORE_REASON');
  if (Number(score) >= 4 && !evidence.observation?.trim()) warnings.push('HIGH_SCORE_NEEDS_OBSERVATION');
  return warnings;
}

export const emptyInterviewEvidence = () => ({ answer_excerpt: '', observation: '', score_reason: '', follow_up: '' });
export const emptyManagerRationale = () => ({ criterion: '', evidence_source: 'HM_ASSESSMENT', evidence: '', interview_id: '', assessment: '', next_step: '', uncertainty: '' });

export function buildManagerRationale(form) {
  const value = Object.fromEntries(Object.entries(form).map(([key, entry]) => [key, String(entry ?? '').trim()]));
  if (['criterion', 'evidence', 'assessment', 'next_step'].some(key => !value[key])) throw new Error('Ghi tiêu chí, căn cứ, nhận định và bước tiếp theo trước khi quyết định.');
  if (!['CV', 'INTERVIEW', 'HM_ASSESSMENT'].includes(value.evidence_source)) throw new Error('Chọn nguồn căn cứ hợp lệ.');
  if (value.evidence_source === 'INTERVIEW' && !value.interview_id) throw new Error('Chọn câu phỏng vấn đã chấm làm nguồn.');
  if (value.evidence_source !== 'INTERVIEW') delete value.interview_id;
  return value;
}

export function interviewQuote(question) {
  return question.evaluation_evidence?.answer_excerpt || question.evaluation_evidence?.observation || question.notes || '';
}

export function managerRationaleWarnings(rationale, questions = []) {
  const warnings = [];
  if (rationale.evidence_source === 'HM_ASSESSMENT') warnings.push('MANAGER_OBSERVATION_NOT_SOURCE_VERIFIED');
  if (rationale.evidence_source === 'INTERVIEW') {
    const question = questions.find(item => item.id === rationale.interview_id);
    warnings.push(...(question ? interviewWarnings(question.score, question.evaluation_evidence || {}) : ['INTERVIEW_SOURCE_NOT_LOADED']));
  }
  if (rationale.uncertainty?.trim()) warnings.push('OPEN_VERIFICATION_ITEMS');
  return warnings;
}
