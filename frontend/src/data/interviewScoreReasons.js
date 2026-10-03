export const interviewScoreReasons = [
  {
    value: 'low',
    label: '1–2 / 5 · Chưa đạt',
    note: 'Câu trả lời chưa đúng trọng tâm, thiếu ví dụ cụ thể hoặc chưa có bằng chứng để kiểm chứng năng lực.',
  },
  {
    value: 'meets',
    label: '3–4 / 5 · Đạt yêu cầu',
    note: 'Câu trả lời đáp ứng yêu cầu và có ví dụ phù hợp, nhưng phần phân tích, đo lường hoặc đánh đổi chưa đầy đủ.',
  },
  {
    value: 'excellent',
    label: '5 / 5 · Xuất sắc',
    note: 'Câu trả lời rõ ràng, có bằng chứng cụ thể và giải thích được quyết định, đánh đổi cùng tác động đo được.',
  },
  { value: 'custom', label: 'Lý do khác', note: null },
];

export function interviewReasonChoice(notes = '') {
  return interviewScoreReasons.find(option => option.note === notes)?.value || 'custom';
}

export function interviewReasonNote(value) {
  return interviewScoreReasons.find(option => option.value === value)?.note ?? null;
}
