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

test('uses a relevant full line when the exact quote differs', () => {
  const jd = 'Có kinh nghiệm triển khai mô hình RAG.';
  const cv = 'Giới thiệu\nTriển khai hệ thống RAG cho khách hàng.';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Triển khai RAG', quote: 'Khác với bản CV', locator: '2' });
  assert.equal(ranges.jd.length, 1);
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Có kinh nghiệm triển khai mô hình RAG.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'Triển khai hệ thống RAG cho khách hàng.');
});

test('education evidence favors the requirement sentence over a repeated heading', () => {
  const jd = '3.1. Trình độ học vấn & Kinh nghiệm\nHọc vấn: Tốt nghiệp Đại học trở lên chuyên ngành Khoa học Máy tính, Toán - Tin.\nKinh nghiệm: Từ 1 - 3 năm.';
  const cv = 'DỰ ÁN TIÊU BIỂU\nHỌC VẤN VÀ THÔNG TIN BỔ SUNG\nCử nhân Toán tin | Đại học Khoa học Tự nhiên TP Hồ Chí Minh | 2018 - 2022. Đồ án về hệ gợi ý dựa trên tương tác ngầm.\nTiếng Anh B2.';
  const quote = 'Cử nhân Toán tin | Đại học Khoa học Tự nhiên TP Hồ Chí Minh | 2018 - 2022. Đồ án về hệ gợi ý dựa trên tương tác ngầm.';
  const ranges = getEvidenceHighlights(jd, cv, { label: 'Học vấn', quote });
  assert.equal(jd.slice(ranges.jd[0].start, ranges.jd[0].end), 'Học vấn: Tốt nghiệp Đại học trở lên chuyên ngành Khoa học Máy tính, Toán - Tin.');
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), quote);
});

test('a quote spanning hard newlines selects its most relevant source line', () => {
  const cv = 'Kỹ năng\nĐã triển khai hệ thống RAG\nvới Python cho dự án nội bộ.';
  const ranges = getEvidenceHighlights('Yêu cầu RAG.', cv, { label: 'RAG', quote: 'Đã triển khai hệ thống RAG với Python cho dự án nội bộ.' });
  assert.equal(ranges.cv.length, 1);
  assert.equal(cv.slice(ranges.cv[0].start, ranges.cv[0].end), 'với Python cho dự án nội bộ.');
});

test('missing evidence leaves the documents readable without fabricated matches', () => {
  const ranges = getEvidenceHighlights('JD yêu cầu SQL.', 'CV có Python.', { label: 'RAG', quote: null, locator: null });
  assert.deepEqual(ranges, { jd: [], cv: [] });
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
