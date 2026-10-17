import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';

const hrSteps = [
  ['Tạo và chọn JD', 'Trong Quản lý JD, bấm Tạo JD mới, nhập mô tả và yêu cầu tuyển dụng. Chọn đúng đợt tuyển trước khi xử lý CV.'],
  ['Thiết lập tiêu chí', 'Bấm Bắt đầu sàng lọc, chọn JD rồi kiểm tra kỹ năng bắt buộc, kinh nghiệm, học vấn và trọng số. Hồ sơ mục tiêu cho phép tạo bản nháp từ JD, sửa mỗi dòng một tiêu chí và duyệt để áp dụng cho lần chấm sau.'],
  ['Thêm CV và sàng lọc', 'Tải CV hoặc chọn nguồn hồ sơ trong quy trình. Kiểm tra thông tin ứng viên rồi chạy sàng lọc, chờ xử lý hoàn tất để xem kết quả.'],
  ['Đối chiếu bằng chứng', 'Mở ứng viên và chọn Bằng chứng. Bấm tiêu chí, kỹ năng hoặc đoạn trích để cuộn đến và bôi đen nội dung tương ứng trên JD và CV. Kỹ năng thiếu vẫn chỉ đến yêu cầu trên JD; CV không được bôi đen khi chưa có bằng chứng.'],
  ['Kiểm định và quyết định', 'Xác nhận nghĩa là recruiter đồng ý với bằng chứng; Bác bỏ ghi nhận bằng chứng chưa phù hợp. Duyệt hồ sơ, Loại hồ sơ hoặc Chờ xem xét lưu trạng thái tuyển dụng. Chuyển tiếp HM gửi hồ sơ cho người quản lý được chọn.'],
];
const hmSteps = [
  ['Mở hồ sơ chuyển tiếp', 'Vào Hồ sơ chuyển tiếp, chọn đợt tuyển và người gửi để xem hồ sơ HR đã gửi cho bạn.'],
  ['Đọc và đối chiếu', 'Mở ứng viên, bấm từng kỹ năng hoặc bằng chứng để xem vị trí tương ứng trong JD và CV. Tab CV gốc hiển thị tài liệu; phần Giải thích điểm giúp hiểu đánh giá AI.'],
  ['Ghi nhận đánh giá', 'Mở Nhận xét & Lý do đánh giá của Hiring Manager để vừa xem tài liệu vừa nhập nhận xét. Khi từ chối, chọn loại lý do, nội dung và nguồn bằng chứng rồi xác nhận theo yêu cầu trên màn hình.'],
  ['Lưu quyết định', 'HM chấp thuận lưu quyết định đồng ý; HM Từ chối lưu lý do từ chối để HR xem lại. Hồ sơ đã duyệt giúp tìm các ứng viên đã được chấp thuận.'],
];
export default function GuidePage() {
  const { user } = useAuth();
  const [role, setRole] = useState(user?.role === 'HIRING_MANAGER' ? 'hm' : 'hr');
  return <><div className="page-heading"><div><span className="eyebrow">HƯỚNG DẪN SỬ DỤNG</span><h1>Từng bước tuyển dụng.</h1><p>Ví dụ: tuyển Backend Developer với Python và SQL, kiểm tra CV rồi lưu quyết định.</p></div></div>
    <div className="segmented"><button className={role === 'hr' ? 'active' : ''} onClick={() => setRole('hr')}>Recruiter / HR</button><button className={role === 'hm' ? 'active' : ''} onClick={() => setRole('hm')}>Hiring Manager</button></div>
    <ol className="usage-steps">{(role === 'hr' ? hrSteps : hmSteps).map(([title, text], index) => <li key={title}><span className="usage-step-number">{String(index + 1).padStart(2, '0')}</span><div><h2>{title}</h2><p>{text}</p></div></li>)}</ol>
    <section className="workflow-panel guide-example"><span className="eyebrow">VÍ DỤ ĐỐI CHIẾU</span><h2>JD yêu cầu Python và SQL</h2><p>CV ghi “Xây dựng API bằng Python”. Bấm Python để xem yêu cầu JD và câu bằng chứng CV. Bấm SQL để xem JD yêu cầu SQL; phía CV báo chưa xác định đoạn nếu thiếu bằng chứng.</p><h3>Các nút thường dùng</h3><dl><dt>Chấm lại</dt><dd>Cập nhật đánh giá theo JD và tiêu chí hiện tại.</dd><dt>Làm mới dữ liệu</dt><dd>Tải lại trạng thái mới nhất từ hệ thống.</dd><dt>Lưu thành bản nháp mới</dt><dd>Lưu phiên bản hồ sơ mục tiêu để tiếp tục xem xét.</dd><dt>Duyệt & áp dụng tiêu chí</dt><dd>Áp dụng bản đã lưu cho các lần chấm sau; hồ sơ cũ cần chấm lại.</dd></dl><Link className="text-link" to={user?.role === 'HIRING_MANAGER' ? '/candidates' : '/workflow'}>Mở quy trình của bạn →</Link></section>
  </>;
}
