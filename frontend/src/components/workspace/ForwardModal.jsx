import { useState } from 'react';
import { Send, UserCheck, AlertCircle } from 'lucide-react';
import Modal from '../ui/Modal.jsx';
import { Button, Alert, Avatar } from '../ui/Primitives.jsx';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';

export default function ForwardModal({ candidate, onClose }) {
  const { job, forwardApplication, saveJob } = useWorkspace();
  const { run, busy, error } = useAsync();

  const currentManagerEmail = job?.hiring_manager_email || candidate?.recipient_email || '';
  const currentManagerName = job?.hiring_manager_name || candidate?.recipient_name || job?.hiring_manager || '';
  const [managerInput, setManagerInput] = useState(currentManagerEmail || currentManagerName || '');
  const [notes, setNotes] = useState(candidate?.forwarding_notes || '');

  const hasConfiguredManager = Boolean(job?.hiring_manager_id || candidate?.forwarded_to_user_id || (job?.hiring_manager && job.hiring_manager.includes('@')));

  async function submit(event) {
    event.preventDefault();
    await run(async () => {
      // If job lacks a resolved manager id, update the job with the provided email first
      if (!hasConfiguredManager || (!job?.hiring_manager_id && managerInput.includes('@'))) {
        if (!managerInput.trim()) {
          throw new Error('Vui lòng nhập email hoặc tài khoản của Hiring Manager.');
        }
        if (job) {
          await saveJob({
            ...job,
            hiring_manager: managerInput.trim(),
            hiring_manager_id: managerInput.trim(),
          }, job.id);
        }
      }
      await forwardApplication(candidate, notes.trim());
      onClose();
    });
  }

  return (
    <Modal title="Chuyển tiếp cho Hiring Manager" onClose={onClose}>
      <div className="candidate-cell" style={{ marginBottom: '1.25rem', paddingBottom: '1rem', borderBottom: '1px solid var(--border)' }}>
        <Avatar name={candidate.candidate_name} />
        <div>
          <strong>{candidate.candidate_name}</strong>
          <small>{candidate.candidate_email || 'Chưa có email'}</small>
        </div>
      </div>

      <form onSubmit={submit}>
        <div style={{ marginBottom: '1rem' }}>
          <label className="field">
            Hiring Manager nhận hồ sơ
            {hasConfiguredManager && currentManagerName ? (
              <div className="note-panel" style={{ marginTop: '0.25rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <UserCheck size={18} style={{ color: 'var(--accent)' }} />
                <span>
                  <strong>{currentManagerName}</strong>
                  {currentManagerEmail && <small style={{ display: 'block', color: 'var(--muted)' }}>{currentManagerEmail}</small>}
                </span>
              </div>
            ) : (
              <>
                <input
                  type="email"
                  value={managerInput}
                  onChange={e => setManagerInput(e.target.value)}
                  placeholder="Nhập email của Hiring Manager (ví dụ: manager@company.vn)"
                  required
                />
                <small style={{ color: 'var(--muted)', display: 'block', marginTop: '0.25rem' }}>
                  <AlertCircle size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                  Đợt tuyển chưa gán Hiring Manager. Email này sẽ được lưu làm phụ trách đợt tuyển.
                </small>
              </>
            )}
          </label>
        </div>

        <label className="field" style={{ marginBottom: '1.25rem' }}>
          Ghi chú gửi kèm cho Hiring Manager
          <textarea
            rows={4}
            value={notes}
            onChange={e => setNotes(e.target.value)}
            placeholder="Ví dụ: Ứng viên có kỹ năng phù hợp, nhờ anh/chị đánh giá thêm phần kinh nghiệm thực tế…"
          />
        </label>

        <Alert>{error}</Alert>

        <div className="form-actions">
          <Button type="button" onClick={onClose} disabled={busy}>Hủy</Button>
          <Button variant="primary" type="submit" busy={busy}>
            <Send size={15} />
            {candidate.forwarded_to_manager ? 'Gửi lại cho Hiring Manager' : 'Chuyển tiếp hồ sơ'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
