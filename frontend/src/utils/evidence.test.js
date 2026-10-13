import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findPhraseRanges, getEvidenceHighlights } from './evidence.js';

test('accent and whitespace normalization maps highlights back to the original text', () => {
  const source = 'Kinh nghiệm\ntriển khai hệ thống RAG';
  const [range] = findPhraseRanges(source, 'trien khai he thong RAG');
  assert.equal(source.slice(range.start, range.end), 'triển khai hệ thống RAG');
});

test('selecting a criterion highlights one complete JD and CV line', () => {
  const jd = 'Yêu cầu Python, SQL và RAG.';
  const cv = 'Kỹ năng: Python, SQL.\nĐã xây dựng hệ thống RAG với Python.';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Python', quote: 'xây dựng hệ thống RAG với Python', locator: '2' });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Yêu cầu Python, SQL và RAG.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'Đã xây dựng hệ thống RAG với Python.');
  assert.equal(ranges.jd.length, 1);
  assert.equal(ranges.cv.length, 1);
});

test('never highlights a CV line when the cited quote is absent', () => {
  const jd = 'Có kinh nghiệm triển khai mô hình RAG.';
  const cv = 'Giới thiệu\nTriển khai hệ thống RAG cho khách hàng.';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Triển khai RAG', quote: 'Khác với bản CV', locator: '2' });
  assert.equal(ranges.jd.length, 1);
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Có kinh nghiệm triển khai mô hình RAG.');
  assert.deepEqual(ranges.cv, []);
});

test('education evidence favors the requirement sentence over a repeated heading', () => {
  const jd = '3.1. Trình độ học vấn & Kinh nghiệm\nHọc vấn: Tốt nghiệp Đại học trở lên chuyên ngành Khoa học Máy tính, Toán - Tin.\nKinh nghiệm: Từ 1 - 3 năm.';
  const cv = 'DỰ ÁN TIÊU BIỂU\nHỌC VẤN VÀ THÔNG TIN BỔ SUNG\nCử nhân Toán tin | Đại học Khoa học Tự nhiên TP Hồ Chí Minh | 2018 - 2022. Đồ án về hệ gợi ý dựa trên tương tác ngầm.\nTiếng Anh B2.';
  const quote = 'Cử nhân Toán tin | Đại học Khoa học Tự nhiên TP Hồ Chí Minh | 2018 - 2022. Đồ án về hệ gợi ý dựa trên tương tác ngầm.';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Học vấn', quote });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Học vấn: Tốt nghiệp Đại học trở lên chuyên ngành Khoa học Máy tính, Toán - Tin.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), quote);
});

test('a quote spanning hard newlines highlights every source line it covers', () => {
  const cv = 'Kỹ năng\nĐã triển khai hệ thống RAG\nvới Python cho dự án nội bộ.';
  const ranges = getEvidenceHighlights('Yêu cầu RAG.', cv, { label: 'RAG', quote: 'Đã triển khai hệ thống RAG với Python cho dự án nội bộ.' });
  assert.deepEqual(ranges.cv.map(range => cv.slice(range.start, range.end)), [
    'Đã triển khai hệ thống RAG',
    'với Python cho dự án nội bộ.',
  ]);
});

test('missing evidence leaves the documents readable without fabricated matches', () => {
  const ranges = getEvidenceHighlights('JD yêu cầu SQL.', 'CV có Python.', { label: 'RAG', quote: null, locator: null });
  assert.deepEqual(ranges, { jd: [], cv: [] });
});
test('a generic JD heading alone is not marked as a requirement', () => {
  const ranges = getEvidenceHighlights('Kinh nghiệm liên quan\nMô tả công việc chung.', 'CV có Python.', { label: 'Kinh nghiệm liên quan', quote: null });
  assert.deepEqual(ranges.jd, []);
});

test('required skills highlight the concrete JD requirement as well as the CV evidence', () => {
  const jd = 'Mô tả công việc: phát triển sản phẩm AI.\nYêu cầu chuyên môn: thành thạo Python, PyTorch và FastAPI.\nQuyền lợi: làm việc linh hoạt.';
  const cv = 'Lập trình: Python, PyTorch, FastAPI';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Kỹ năng bắt buộc', quote: cv });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Yêu cầu chuyên môn: thành thạo Python, PyTorch và FastAPI.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), cv);
});

test('linked requirements beat an unrelated generic framework cue', () => {
  const jd = [
    'Strong programming skills in Java 11 or later.',
    'Hands-on experience with Spring Boot and Spring Framework.',
    'Experience working with PostgreSQL or another relational database.',
    'Good understanding of SQL, indexes, transactions, and database design.',
  ].join('\n');
  const cv = 'Ngôn ngữ | Python, SQL, JavaScript cơ bản';
  const ranges = getEvidenceHighlights(jd, cv, {
    label: 'Kỹ năng bắt buộc',
    quote: cv,
    requirements: ['SQL'],
  });

  assert.equal(
    jd.slice(ranges.jd[0].start, ranges.jd[0].end),
    'Good understanding of SQL, indexes, transactions, and database design.',
  );
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), cv);
});

test('experience highlights the JD years and role requirement', () => {
  const jd = 'Vị trí: Mid-level AI Engineer chuyên sâu về GenAI\nYêu cầu kinh nghiệm: tối thiểu 3 năm triển khai hệ thống RAG.\nPhúc lợi hấp dẫn.';
  const cv = 'AI Engineer | CyberSoft Solutions\n01/2022 - Hiện tại';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Kinh nghiệm liên quan', quote: 'AI Engineer | CyberSoft Solutions' });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Yêu cầu kinh nghiệm: tối thiểu 3 năm triển khai hệ thống RAG.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'AI Engineer | CyberSoft Solutions');
});

test('experience never highlights an education line that shares words with the CV company', () => {
  const jd = 'Trình độ học vấn: Đại học\nChuyên ngành: Khoa học máy tính, Công nghệ thông tin, Toán - Tin\nSố năm kinh nghiệm tối thiểu: 2\nMô tả công việc: Xây dựng pipeline RAG.';
  const cv = 'Công ty Cổ phần Công nghệ Thông minh AIC\nỨng dụng LLM & RAG Pipeline.';
  const quote = 'Công ty Cổ phần Công nghệ Thông minh AIC';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Kinh nghiệm liên quan', quote });
  assert.equal(ranges.jd.length, 1);
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Số năm kinh nghiệm tối thiểu: 2');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'Công ty Cổ phần Công nghệ Thông minh AIC');
});

test('a CV quote wrapped across a hard line break highlights every line it covers', () => {
  const cv = 'Ngoại ngữ: Tiếng Anh kỹ thuật (Đọc hiểu tốt,\ntương đương IELTS 6.0)\nKỹ năng khác.';
  const quote = 'Ngoại ngữ: Tiếng Anh kỹ thuật (Đọc hiểu tốt, tương đương IELTS 6.0)';
  const ranges = getEvidenceHighlights('Tiếng Anh đọc hiểu tài liệu kỹ thuật, ưu tiên IELTS 6.0', cv, { label: 'Chứng chỉ & ngoại ngữ', quote });
  assert.deepEqual(ranges.cv.map(range => cv.slice(range.start, range.end)), [
    'Ngoại ngữ: Tiếng Anh kỹ thuật (Đọc hiểu tốt,',
    'tương đương IELTS 6.0)',
  ]);
});

test('an education quote highlights the whole degree block in the CV and the JD', () => {
  const cv = 'TRÌNH ĐỘ HỌC VẤN\nCử nhân Khoa học Máy tính\nĐại học Khoa học Tự nhiên - ĐHQGHN\nTốt nghiệp loại Giỏi (GPA: 3.5/4.0)\nCHỨNG CHỈ CHUYÊN MÔN\nAWS Certified Machine Learning';
  const jd = 'Trình độ học vấn: Đại học\nChuyên ngành: Khoa học máy tính, Công nghệ thông tin, Toán - Tin\nSố năm kinh nghiệm tối thiểu: 2';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Học vấn', quote: 'Cử nhân Khoa học Máy tính' });
  assert.deepEqual(ranges.cv.map(range => cv.slice(range.start, range.end)), [
    'Cử nhân Khoa học Máy tính',
    'Đại học Khoa học Tự nhiên - ĐHQGHN',
    'Tốt nghiệp loại Giỏi (GPA: 3.5/4.0)',
  ]);
  assert.deepEqual(ranges.jd.map(range => jd.slice(range.start, range.end)), [
    'Trình độ học vấn: Đại học',
    'Chuyên ngành: Khoa học máy tính, Công nghệ thông tin, Toán - Tin',
  ]);
});

test('one generic shared word does not select an unrelated line', () => {
  const ranges = getEvidenceHighlights(
    'Kinh nghiệm vận hành dịch vụ khách hàng.',
    'Đã vận hành máy chủ trong hai năm.',
    { label: 'Kinh nghiệm giải quyết vấn đề', quote: null },
  );
  assert.deepEqual(ranges.cv, []);
});

test('does not mark a skill inside a different word', () => {
  assert.deepEqual(findPhraseRanges('NoSQL không phải SQL.', 'SQL').map(range => 'NoSQL không phải SQL.'.slice(range.start, range.end)), ['SQL']);
});

test('selecting a missing skill locates its JD requirement without highlighting CV', () => {
  const jd = 'Python là lợi thế.\nYêu cầu bắt buộc SQL.';
  const ranges = getEvidenceHighlights(jd, 'Kỹ năng Python, SQL', { label: 'Kỹ năng bắt buộc', requirement: 'SQL', missing: true, precise: true });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'SQL');
  assert.deepEqual(ranges.cv, []);
});

test('precise evidence preserves the entire multiline source quote', () => {
  const cv = 'Giới thiệu\nXây dựng API\nbằng Python cho khách hàng.\nHọc vấn';
  const ranges = getEvidenceHighlights('Yêu cầu Python.', cv, { label: 'Kỹ năng bắt buộc', requirement: 'Python', quote: 'Xây dựng API bằng Python cho khách hàng.', precise: true });
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'Xây dựng API\nbằng Python cho khách hàng.');
});

test('skill navigation prefers a requirement over an earlier incidental mention', () => {
  const jd = 'Dự án Python hiện tại.\nYêu cầu bắt buộc: Python và SQL.';
  const ranges = getEvidenceHighlights(jd, 'Dùng Python để xây API.', { label: 'Kỹ năng bắt buộc', requirement: 'Python', quote: 'Python', precise: true });
  assert.ok(ranges.jd[0].start > jd.indexOf('\n'));
  assert.equal(ranges.cv[0].start, 5);
});

test('a line locator disambiguates repeated CV evidence', () => {
  const cv = 'Python\nKinh nghiệm\nPython';
  const ranges = getEvidenceHighlights('Yêu cầu Python.', cv, { label: 'Python', quote: 'Python', precise: true, locator: '3' });
  assert.equal(ranges.cv[0].start, cv.lastIndexOf('Python'));
});

test('a combined credentials criterion highlights the requirement line, not the heading above it', () => {
  const jd = 'Ngoại ngữ:\nTiếng Anh đọc hiểu tài liệu kỹ thuật, ưu tiên IELTS 6.0\n\nChứng chỉ:\nAWS Certified Machine Learning - Specialty';
  const language = getEvidenceHighlights(jd, '', { label: 'Chứng chỉ & ngoại ngữ', quote: 'Ngoại ngữ: Tiếng Anh kỹ thuật (Đọc hiểu tốt, tương đương IELTS 6.0)' });
  assert.equal(jd.slice(language.jd[0].start, language.jd[0].end), 'Tiếng Anh đọc hiểu tài liệu kỹ thuật, ưu tiên IELTS 6.0');

  const certificate = getEvidenceHighlights(jd, '', { label: 'Chứng chỉ & ngoại ngữ', quote: 'Chứng chỉ quốc tế: AWS Certified Machine Learning - Specialty' });
  assert.equal(jd.slice(certificate.jd[0].start, certificate.jd[0].end), 'AWS Certified Machine Learning - Specialty');
});

test('experience evidence in the JD highlights the requirement line, not a job description sentence', () => {
  const jd = 'Số năm kinh nghiệm tối thiểu: 2\nVai trò / lĩnh vực kinh nghiệm:\nAI Engineer, Machine Learning Engineer, NLP Engineer\nMô tả công việc:\nThiết kế và phát triển các ứng dụng kinh nghiệm xây dựng hệ thống LLM cho chatbot nội bộ';
  const ranges = getEvidenceHighlights(jd, '', { label: 'Kinh nghiệm liên quan', quote: 'Kỹ sư AI/ML với 3 năm kinh nghiệm thực chiến trong thiết kế hệ thống' });
  const picked = jd.slice(ranges.jd[0].start, ranges.jd[0].end);
  assert.ok(/số năm|vai trò|lĩnh vực/i.test(picked), picked);
});
