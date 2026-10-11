import { StepIllustration } from './Illustrations.jsx';

export const workflowSteps = [
  ['Chọn JD', 'Xác định yêu cầu tuyển dụng.'], ['Thiết lập tiêu chí', 'Thống nhất trọng số đánh giá.'], ['Thêm CV', 'Kéo thả tệp hoặc nhập link Google Drive.'], ['Sàng lọc & đánh giá', 'Đối chiếu bằng chứng, duyệt kết quả.'],
];
export default function HowItWorks() { return <section className="landing-section" id="how-it-works"><div className="section-intro"><h2>Một quy trình rõ ràng.<br />Từ JD đến shortlist.</h2><p>Biến yêu cầu tuyển dụng thành tiêu chí đánh giá, đối chiếu với hồ sơ và tạo shortlist dựa trên bằng chứng. Tất cả trong một quy trình thống nhất.</p></div><div className="process-grid">{workflowSteps.map(([title, text], i) => <article key={title}><div className="process-number"><span>0{i + 1}</span><i /></div><h3>{title}</h3><p>{text}</p><StepIllustration index={i} /></article>)}</div></section>; }
