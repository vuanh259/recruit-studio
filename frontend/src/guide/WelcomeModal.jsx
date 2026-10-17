import Modal from '../components/ui/Modal.jsx';

const roleLine = {
  RECRUITER: 'Bạn quản lý các đợt tuyển do mình phụ trách.',
  ADMIN: 'Bạn thấy mọi đợt tuyển và quản lý đội ngũ.',
  HIRING_MANAGER: 'Bạn xem và quyết định các hồ sơ Recruiter chuyển cho mình.',
};
const hrFlow = ['Tạo JD', 'Xác nhận tiêu chí', 'Thêm CV', 'Xem bằng chứng & quyết định'];
const hmFlow = ['Mở hồ sơ chuyển tiếp', 'Xem bằng chứng', 'Duyệt hoặc từ chối có lý do'];

export default function WelcomeModal({ role, name, onFinish }) {
  const firstName = (name || '').trim().split(/\s+/).pop();
  const flow = role === 'HIRING_MANAGER' ? hmFlow : hrFlow;
  const footer = <div className="guide-welcome-foot">
    <button type="button" className="button text" onClick={() => onFinish(false)}>Để sau</button>
    <button type="button" className="button primary" onClick={() => onFinish(true)}>Mở hướng dẫn</button>
  </div>;
  return <Modal title={`Chào ${firstName || 'bạn'}, đây là HireBrief`} onClose={() => onFinish(false)} footer={footer} className="guide-welcome">
    <p className="guide-welcome-lead">{roleLine[role] || roleLine.RECRUITER} AI chấm CV theo tiêu chí và chỉ ra câu trích dẫn làm bằng chứng. Bạn kiểm tra và quyết định.</p>
    <ol className="guide-flow">{flow.map((label, index) => <li key={label}><span>{index + 1}</span>{label}</li>)}</ol>
    <p className="guide-welcome-note">“Mở hướng dẫn” sẽ chỉ từng phần ngay trên giao diện và dẫn bạn qua cả quy trình, bạn vẫn thao tác bình thường trong lúc xem. Mở lại bất cứ lúc nào bằng nút <strong>Hướng dẫn</strong> hoặc phím <kbd>?</kbd>.</p>
  </Modal>;
}
