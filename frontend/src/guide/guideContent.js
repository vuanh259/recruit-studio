// Onboarding copy and step definitions. Every step anchors to a data-guide
// attribute placed on an element that is rendered even when the page is empty.

export const GUIDE_VERSION = 1;

export const GLOSSARY = [
  ['fit', 'Điểm phù hợp (Fit Score)', 'Tổng có trọng số của các nhóm tiêu chí, thang 0–100. Đo mức CV chứng minh được tiêu chí bạn đã xác nhận, không phải xác suất ứng viên làm tốt.'],
  ['adjusted', 'Điểm sau review', 'Bác bỏ một bằng chứng sẽ làm giảm điểm hiển thị. Điểm AI ban đầu vẫn được giữ để so sánh.'],
  ['stale', 'Điểm cũ', 'JD, tiêu chí, trọng số hoặc CV đã đổi sau lần chấm trước. Chấm lại để điểm khớp dữ liệu hiện tại.'],
  ['weights', 'Trọng số', 'Các nhóm phải cộng đúng 100%. Nhóm không có tiêu chí được bỏ qua và phần còn lại được chuẩn hóa về 100%.'],
  ['confirm', 'Xác nhận tiêu chí', 'AI chỉ đề xuất tiêu chí từ JD. Tiêu chí thành chuẩn chấm khi bạn bấm “Xác nhận & thêm hồ sơ”.'],
  ['target', 'Hồ sơ mục tiêu', 'Bản tổng hợp năng lực cần có từ JD và phản hồi đã xác nhận của HM. Bản nháp không ảnh hưởng điểm; duyệt để áp dụng cho lần chấm sau.'],
  ['evidence', 'Bằng chứng', 'Câu trích nguyên văn từ CV kèm vị trí. Bấm tiêu chí, kỹ năng hoặc đoạn trích để bôi đen phần tương ứng trên JD và CV.'],
  ['missing', 'Chưa đủ bằng chứng', 'AI không tìm thấy nội dung trong CV. Không có nghĩa ứng viên thiếu kỹ năng, hãy hỏi thêm khi phỏng vấn.'],
  ['precedent', 'Tiền lệ HM', 'Tiêu chí Hiring Manager từng dùng để từ chối ứng viên ở vị trí này. Là gợi ý cần kiểm tra, không phải quyết định loại.'],
  ['forward', 'Chuyển tiếp HM', 'Gửi hồ sơ cho Hiring Manager xem và quyết định. Phản hồi của HM hiện lại ở trang Ứng viên.'],
  ['level', 'Cấp bậc & rubric', 'Intern, Junior, Middle hoặc Senior. Quyết định kỳ vọng năng lực hành vi và độ khó câu hỏi phỏng vấn.'],
  ['pool', 'Kho ứng viên', 'Mọi CV đã tải lên được giữ lại. Có thể thêm CV cũ vào đợt tuyển mới mà không cần tải lại.'],
];

const step = (target, title, body, tip) => ({ target: `[data-guide="${target}"]`, title, body, tip });

const overview = [
  step('nav', 'Thanh điều hướng', 'Tuyển dụng chứa các màn dùng hằng ngày: Tổng quan, Quản lý JD, Ứng viên và Hồ sơ đã duyệt. Kết quả và Kho ứng viên nằm bên dưới.'),
  step('hero-actions', 'Hai điểm bắt đầu', 'Tạo JD mới khi mở một đợt tuyển. Bắt đầu sàng lọc đưa bạn vào quy trình 4 bước.'),
  step('metrics', 'Số liệu nhanh', 'Đợt tuyển đang mở, tổng hồ sơ, hồ sơ chờ xem xét và số đã duyệt.'),
  step('featured', 'Ứng viên nổi bật', 'Hồ sơ điểm cao nhất của đợt tuyển đang chọn. Bấm một dòng để mở bằng chứng.'),
  step('workflow-card', 'Quy trình 4 bước', 'Mỗi đợt tuyển đi qua: chọn JD, thiết lập tiêu chí, thêm CV, sàng lọc và đánh giá. Phần tiếp theo của hướng dẫn đi qua từng bước này.'),
  step('help', 'Nút Hướng dẫn', 'Mở hoặc đóng bảng hướng dẫn. Nội dung tự đổi theo trang bạn đang xem.', 'Phím tắt: ? để mở/đóng, ← → để chuyển bước.'),
  step('profile', 'Tài khoản', 'Xem vai trò, đăng xuất hoặc bắt đầu lại phần hướng dẫn.'),
];

export const TOURS = {
  overview: { steps: overview },
  overview_admin: { steps: [...overview.slice(0, 6), step('nav-admin/users', 'Quản trị đội ngũ', 'Chỉ Admin thấy mục này: duyệt thành viên mới, đổi vai trò, khóa tài khoản.'), overview[6]] },
  overview_hm: { steps: [
    step('nav', 'Không gian của Hiring Manager', 'Bạn chỉ thấy hồ sơ Recruiter chuyển cho mình. Hồ sơ chuyển tiếp là việc cần làm, Hồ sơ đã duyệt là những người bạn đã đồng ý.'),
    step('metrics', 'Việc đang chờ', 'Số liệu các đợt tuyển có hồ sơ gửi cho bạn.'),
    step('featured', 'Hồ sơ gửi cho bạn', 'Bấm một dòng để xem bằng chứng AI đối chiếu giữa JD và CV.'),
    step('help', 'Nút Hướng dẫn', 'Mở hoặc đóng bảng hướng dẫn. Phím tắt: ?'),
  ] },
  jds: { steps: [
    step('jd-create', 'Tạo đợt tuyển', 'Mỗi JD là một đợt tuyển. Nhập văn bản hoặc tải tệp PDF/DOCX tối đa 10 MB.'),
    step('jd-filter', 'Tìm và lọc', 'Tìm theo vị trí, phòng ban hoặc Hiring Manager. Lọc theo trạng thái.'),
    step('jd-list', 'Lối tắt trên thẻ JD', 'Mở đợt tuyển vào bước 1, Thêm CV vào bước 3, Xem kết quả vào bước 4. Đổi trạng thái ngay trên thẻ.', 'Đóng JD không xóa lịch sử.'),
  ] },
  wf1: { steps: [
    step('stepper', 'Quy trình 4 bước', 'Chọn JD → Thiết lập tiêu chí → Thêm CV → Sàng lọc & đánh giá. Có thể quay lại bước trước bất cứ lúc nào.'),
    step('wf-create', 'Tạo JD mới', 'Chưa có vị trí phù hợp thì tạo JD tại đây. Lưu xong sẽ tự sang bước 2.'),
    step('jd-picker', 'Chọn đợt tuyển', 'JD được chọn dùng để đối chiếu với mọi CV trong đợt này.'),
    step('wf-next', 'Sang bước 2', 'Khi đã chọn JD, bấm để kiểm tra tiêu chí AI quét từ JD.'),
  ] },
  wf2: { steps: [
    step('criteria-fields', 'AI đề xuất, bạn chốt', 'Tiêu chí được quét từ JD. Mỗi dòng là một yêu cầu, sửa trước khi xác nhận.'),
    step('criteria-rescan', 'Quét lại JD', 'Dùng khi vừa sửa nội dung JD hoặc muốn AI đề xuất lại.'),
    step('criteria-weights', 'Trọng số phải đủ 100%', 'Đặt mức quan trọng của từng nhóm. Nút xác nhận chỉ bật khi tổng đúng 100%.'),
    step('criteria-level', 'Cấp bậc', 'Tùy chọn. Quyết định kỳ vọng hành vi và câu hỏi phỏng vấn.'),
    step('criteria-confirm', 'Xác nhận tiêu chí', 'Tiêu chí thành chuẩn chấm sau khi xác nhận. Đổi tiêu chí sau này sẽ làm điểm hiện có thành điểm cũ.'),
    step('target-profile', 'Hồ sơ mục tiêu', 'Tổng hợp năng lực từ JD và phản hồi của HM. Bản nháp không ảnh hưởng điểm, duyệt để áp dụng cho lần chấm sau.'),
  ] },
  wf3: { steps: [
    step('cv-source', 'Hai nguồn CV', 'Tải tệp từ máy hoặc dán link Google Drive. Tối đa 50 CV mỗi lượt.'),
    step('cv-input', 'Thêm tệp', 'PDF và DOCX đến 10 MB. CV trùng được nhận diện và dùng lại.'),
    step('cv-actions', 'Dùng lại CV cũ và chạy tiếp', '“Chọn từ kho ứng viên” thêm CV đã lưu mà không cần tải lại. Khi đủ CV, chạy sàng lọc tại đây.'),
  ] },
  wf4: { steps: [
    step('screen-actions', 'Chạy sàng lọc', 'Mặc định chỉ chấm CV chưa có điểm hoặc có điểm cũ. “Chấm lại tất cả” gọi lại AI cho mọi CV, có bước xác nhận.'),
    step('screen-summary', 'Tóm tắt', 'Số hồ sơ và số hồ sơ từ 85 điểm.', 'Điểm cao không tự động duyệt ứng viên.'),
    step('screen-table', 'Danh sách hồ sơ', 'Bấm một dòng để mở bằng chứng. Cuối dòng có nút phỏng vấn, chấm lại riêng và gỡ khỏi đợt tuyển.'),
  ] },
  detail: { steps: [
    step('detail-score', 'Điểm phù hợp', 'Điểm sau review của bạn. Nhãn bên dưới cho biết đợt tuyển, cấp bậc và trạng thái.'),
    step('detail-tabs', 'Các góc nhìn', 'Hồ sơ mục tiêu, Đối chiếu bằng chứng, Vì sao AI chấm điểm, Phỏng vấn và CV gốc.'),
    step('detail-criteria', 'Chọn một tiêu chí', 'Mỗi thẻ là một tiêu chí với điểm và trạng thái. Bấm để bôi đen đoạn tương ứng trên JD và CV.'),
    step('detail-skills', 'Bấm từng kỹ năng', 'Kỹ năng có bằng chứng được bôi đen trên CV. Kỹ năng thiếu chỉ đến yêu cầu trên JD.'),
    step('detail-documents', 'Đối chiếu nguồn', 'JD và CV hiển thị song song để bạn tự kiểm tra trích dẫn.'),
    step('detail-decision', 'Quyết định của bạn', 'Chuyển tiếp HM, để Chờ xem xét, Duyệt hoặc Loại. Mọi quyết định đều được lưu kèm lý do.'),
  ] },
  hm_detail: { steps: [
    step('detail-score', 'Điểm phù hợp', 'AI chấm theo tiêu chí Recruiter đã xác nhận.'),
    step('detail-criteria', 'Bằng chứng trước', 'Bấm tiêu chí hoặc kỹ năng để thấy đoạn tương ứng trên JD và CV.'),
    step('detail-hm-notes', 'Nhận xét song song', 'Mở bảng đánh giá để vừa đọc tài liệu vừa ghi nhận xét. Khi từ chối, chọn lý do và nguồn bằng chứng.'),
    step('detail-decision', 'Lưu quyết định', 'Duyệt hoặc từ chối. Recruiter nhận phản hồi và hệ thống ghi nhận làm tiền lệ cho vị trí này.'),
  ] },
  candidates: { steps: [
    step('cand-feedback', 'Phản hồi từ Hiring Manager', 'Quyết định mới của HM hiện ở đây cho tới khi bạn đánh dấu đã đọc.'),
    step('cand-insights', 'Kinh nghiệm từ HM', 'Tổng hợp lý do HM từng từ chối. Đọc trước khi gửi hồ sơ mới.'),
    step('cand-filter', 'Lọc danh sách', 'Tìm theo tên, lọc trạng thái và đổi đợt tuyển.'),
    step('cand-table', 'Nhãn trên hồ sơ', '“Đã gửi HM”, “HM: Đạt/Từ chối” và cảnh báo tiền lệ HM cho biết hồ sơ đang ở đâu.'),
  ] },
  hm_candidates: { steps: [
    step('toolbar-filters', 'Lọc theo đợt tuyển và người gửi', 'Xem hồ sơ theo từng Recruiter đã chuyển cho bạn.'),
    step('cand-table', 'Hồ sơ chờ bạn', 'Bấm một dòng để mở bằng chứng và quyết định.'),
  ] },
  results: { steps: [
    step('res-metrics', 'Toàn cảnh', 'Số liệu trên mọi đợt tuyển hoặc đợt đang chọn.'),
    step('res-filter', 'Lọc kết quả', 'Lọc theo trạng thái và mức điểm.'),
    step('res-export', 'Xuất CSV', 'Tải bảng đang lọc để báo cáo hoặc gửi cho đội.'),
  ] },
  pool: { steps: [
    step('pool-search', 'Mọi CV đã lưu', 'Tìm theo tên, email hoặc vị trí đã ứng tuyển.'),
    step('pool-list', 'Dùng lại cho đợt mới', 'Xem CV hoặc thêm ứng viên vào một JD đang mở mà không cần tải lại.'),
  ] },
  team: { steps: [
    step('team-stats', 'Tình trạng đội ngũ', 'Tổng thành viên, số chờ duyệt và đang hoạt động.'),
    step('team-filters', 'Tìm và tạo tài khoản', 'Lọc thành viên hoặc tạo tài khoản trực tiếp không cần duyệt.'),
    step('team-table', 'Duyệt và phân quyền', 'Duyệt tài khoản mới, đổi vai trò hoặc khóa truy cập rồi bấm Lưu.', 'Bạn không thể tự đổi vai trò hay khóa chính mình.'),
  ] },
};

// The guided journey: finishing a page offers the next one in the hiring flow.
const JOURNEY = {
  RECRUITER: ['dashboard', 'wf1', 'wf2', 'wf3', 'wf4', 'candidates', 'results', 'pool'],
  ADMIN: ['dashboard', 'wf1', 'wf2', 'wf3', 'wf4', 'candidates', 'results', 'pool', 'team'],
  HIRING_MANAGER: ['dashboard', 'hm_candidates'],
};

export const PAGE_ROUTES = {
  dashboard: '/dashboard', jds: '/jds', wf1: '/workflow?step=1', wf2: '/workflow?step=2', wf3: '/workflow?step=3', wf4: '/workflow?step=4',
  candidates: '/candidates', hm_candidates: '/candidates', results: '/results', pool: '/pool', team: '/admin/users',
};

export const PAGE_TITLES = {
  dashboard: 'Tổng quan', jds: 'Quản lý JD', wf1: 'Bước 1 · Chọn JD', wf2: 'Bước 2 · Tiêu chí', wf3: 'Bước 3 · Thêm CV', wf4: 'Bước 4 · Sàng lọc',
  detail: 'Hồ sơ & bằng chứng', hm_detail: 'Hồ sơ & bằng chứng', candidates: 'Ứng viên', approved: 'Hồ sơ đã duyệt', hm_candidates: 'Hồ sơ chuyển tiếp',
  results: 'Kết quả tuyển dụng', pool: 'Kho ứng viên', team: 'Đội ngũ & phân quyền', guide: 'Hướng dẫn sử dụng',
};

export const PAGE_TIPS = {
  approved: ['Hồ sơ đã duyệt nên được xác minh tiếp qua phỏng vấn.', 'Mở hồ sơ, vào tab Phỏng vấn để chấm điểm từng câu.'],
  guide: ['Trang này mô tả đầy đủ từng bước.', 'Ở các trang khác, bảng Hướng dẫn chỉ trực tiếp từng phần trên giao diện.'],
  default: ['Trang này chưa có hướng dẫn từng bước.', 'Mở Tổng quan hoặc Quy trình sàng lọc để xem hướng dẫn chi tiết.'],
};

export function pageKeyFor(pathname, search, role) {
  const page = pathname.replace(/^\//, '');
  if (page === 'workflow') {
    const value = Number(new URLSearchParams(search).get('step')) || 1;
    return `wf${Math.min(4, Math.max(1, value))}`;
  }
  if (page === 'candidates' && role === 'HIRING_MANAGER') return 'hm_candidates';
  if (page === 'admin/users') return 'team';
  return page || 'dashboard';
}

export function tourKeyFor(pageKey, role) {
  if (pageKey === 'dashboard') return role === 'HIRING_MANAGER' ? 'overview_hm' : role === 'ADMIN' ? 'overview_admin' : 'overview';
  return TOURS[pageKey] ? pageKey : null;
}

export function nextPageFor(pageKey, role) {
  if (pageKey === 'jds') return 'wf1';
  const journey = JOURNEY[role] || JOURNEY.RECRUITER;
  const index = journey.indexOf(pageKey);
  return index >= 0 && index < journey.length - 1 ? journey[index + 1] : null;
}
