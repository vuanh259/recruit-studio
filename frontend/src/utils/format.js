export const initials = (name = '') => name.trim().split(/\s+/).slice(-2).map(word => word[0]).join('').toUpperCase() || 'CV';
export const candidateEmailLabel = email => !email || /@candidate\.local$/i.test(email) ? 'Chưa có email' : email;
export const dateLabel = value => value ? new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeZone: 'Asia/Ho_Chi_Minh' }).format(new Date(value)) : '—';
export const scoreLabel = value => value == null ? '—' : Math.round(Number(value));
export const normalizeText = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').toLowerCase();
export const matches = (value, query) => normalizeText(value).includes(normalizeText(query));
export const splitCriteria = value => [...new Set(value.split(/\n|,/).map(item => item.trim()).filter(Boolean))];
export const splitCriteriaLines = value => [...new Set(value.split(/\n/).map(item => item.trim()).filter(Boolean))];
export function confirmedCriteriaPayload(criteria, structuredJd) {
  // Commas may belong to a degree, certificate or domain; the server expands simple skill AND lists.
  return { ...Object.fromEntries(Object.entries(criteria).map(([key, value]) => [key, splitCriteriaLines(value || '')])), structured_jd: structuredJd };
}
export function validateFile(file) {
  if (!/\.(pdf|docx)$/i.test(file.name)) throw new Error('Chỉ hỗ trợ tệp PDF hoặc DOCX.');
  if (file.size > 10 * 1024 * 1024) throw new Error('Dung lượng tối đa là 10 MB mỗi tệp.');
  if (!file.size) throw new Error('Tệp đang trống. Vui lòng chọn lại.');
}
export function weightsPayload(values) {
  if (values.length !== 5 || values.some(v => !Number.isFinite(v) || v < 0 || v > 100) || Math.abs(values.reduce((a, b) => a + b, 0) - 100) > 0.001) throw new Error('Tổng trọng số phải bằng 100%.');
  const keys = ['required_skills', 'relevant_experience', 'education', 'preferred_projects', 'certifications'];
  return Object.fromEntries(keys.map((key, i) => [key, values[i] / 100]));
}
