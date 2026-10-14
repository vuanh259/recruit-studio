import { useEffect, useState } from 'react';
import { request } from '../services/api.js';
import { setUsageEnabled, trackUsage, usageEnabled } from '../services/usage.js';

const labels = { page_view: 'Lượt xem trang', active_time: 'Khoảng thời gian hoạt động',
  job_saved: 'Lưu JD', criteria_confirmed: 'Xác nhận tiêu chí', resume_uploaded: 'Tải CV thành công',
  screening_completed: 'Xử lý CV thành công', evidence_opened: 'Mở đánh giá và bằng chứng',
  evidence_reviewed: 'Xác nhận / bác bỏ bằng chứng', interview_generated: 'Tạo câu hỏi',
  interview_scored: 'Lưu đánh giá phỏng vấn', application_forwarded: 'Chuyển hồ sơ cho HM',
  manager_decided: 'HM ra quyết định', feedback_read: 'HR xem phản hồi', question_copy: 'Copy câu hỏi',
  usefulness_yes: 'Hữu ích', usefulness_partial: 'Hữu ích một phần', usefulness_no: 'Chưa hữu ích' };
export default function UsagePage() {
  const [enabled, setEnabled] = useState(usageEnabled);
  const [report, setReport] = useState(null);
  const [error, setError] = useState('');
  const [days, setDays] = useState(30);
  const [sent, setSent] = useState(false);
  function refresh() { setError(''); request(`/analytics/usage/summary?days=${days}`).then(setReport).catch(e => setError(e.message)); }
  useEffect(() => { let active = true; request(`/analytics/usage/summary?days=${days}`).then(r => { if (active) setReport(r); }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, [days]);
  const counts = report?.event_counts || [];
  const max = Math.max(1, ...counts.map(r => r.count));
  return <section><h1>Mức độ sử dụng sản phẩm</h1>
    <p>Admin xem số liệu tổng hợp; các tài khoản khác chỉ xem hoạt động của mình. Số liệu chỉ bao gồm người dùng đồng ý ghi nhận.</p>
    <label><input type="checkbox" checked={enabled} onChange={e => { setEnabled(e.target.checked); setUsageEnabled(e.target.checked); }} /> Đồng ý ghi tên thao tác và thời gian hoạt động để cải thiện sản phẩm</label>
    <p>Không thu nội dung CV, email, câu trả lời phỏng vấn hay clipboard. Tắt lựa chọn sẽ dừng ghi nhận mới. Không theo dõi ngoài app.</p>
    <select aria-label="Khoảng thời gian" value={days} onChange={e => setDays(Number(e.target.value))}><option value={7}>7 ngày</option><option value={30}>30 ngày</option><option value={90}>90 ngày</option></select>
    <button className="button" onClick={refresh}>Làm mới</button>
    <button className="button" onClick={async () => {
      if (!window.confirm('Xóa lịch sử analytics của riêng tài khoản bạn? Không xóa hồ sơ tuyển dụng.')) return;
      try { setUsageEnabled(false); setEnabled(false); await request('/analytics/usage/events', { method: 'DELETE' }); refresh(); }
      catch (e) { setError(e.message); }
    }}>Xóa dữ liệu sử dụng của tôi</button>
    {error && <p role="alert">{error} (Cần chạy migration 019 nếu mới triển khai.)</p>}
    {report && <><h2>{report.totals.users} người dùng · {report.totals.sessions} phiên · {Math.round(report.totals.active_seconds / 60)} phút hoạt động</h2>
      <p>Thời gian chỉ tính khi tab hiển thị và có hoạt động trong 60 giây gần nhất. Đây không phải thời gian tiết kiệm được.</p>
      <h2>Các thao tác đã ghi nhận</h2>{counts.length === 0 && <p>Chưa có sự kiện trong khoảng thời gian này.</p>}
      {counts.filter(r => r.event_name !== 'active_time').map(row => <div key={row.event_name} style={{ margin: '18px 0' }}><strong>{labels[row.event_name] || row.event_name}: {row.count}</strong><div style={{ background: '#edf3f7', height: 12, marginTop: 8 }}><div style={{ width: `${100 * row.count / max}%`, height: '100%', background: '#147f88' }} /></div></div>)}
      <p>Số lượt thao tác không phải số ứng viên duy nhất hoặc tỷ lệ hoàn thành phễu. Một hồ sơ có thể được xử lý nhiều lần. Cần kết hợp benchmark và phản hồi để đánh giá giá trị.</p></>}
    <h2>App có giúp bạn đánh giá hồ sơ dễ hơn không?</h2>
    {!enabled && <p>Bật ghi nhận phía trên để gửi phản hồi ẩn nội dung.</p>}
    {['yes', 'partial', 'no'].map((value, i) => <button className="button" key={value} disabled={!enabled || sent} onClick={async () => { const accepted = await trackUsage(`usefulness_${value}`); if (accepted) setSent(true); else setError('Chưa gửi được phản hồi. Hãy thử lại.'); }}>{['Có', 'Một phần', 'Không'][i]}</button>)}
    {sent && <p>Đã ghi nhận phản hồi trong phiên này.</p>}
  </section>;
}
