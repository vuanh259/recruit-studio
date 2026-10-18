import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { api, request } from '../src/services/api.js';
import { makeCandidate, makeDetail, makeWorkspace } from './fixtures.js';
import CandidateDetail from '../src/components/workspace/CandidateDetail.jsx';

const state = vi.hoisted(() => ({ workspace: null, auth: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => state.auth }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, request: vi.fn(), api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});

beforeEach(() => {
  state.workspace = makeWorkspace(); state.workspace.detail.mockResolvedValue(makeDetail({ jd_body: 'Python\nAI Engineer' }));
  state.auth = { user: { role: 'RECRUITER' } };
  api.interviews.mockResolvedValue([{ id: 'q1', level: 1, question: 'Describe your API.', score: 4, notes: 'Verified implementation', reason: 'Python' },
    { id: 'q2', level: 2, question: 'Explain a failure.', score: null }]);
  api.resumeBlob.mockResolvedValue(new Blob(['%PDF-1.7'], { type: 'application/pdf' }));
  request.mockResolvedValue([]);
});

it('recruiter reviews evidence, switches document tabs and reloads a rescored application in place', async () => {
  const candidate = makeCandidate({ drive_file_id: 'drive-1', file_name: 'cv.pdf', manager_feedback_notification_id: 'n1' });
  render(<CandidateDetail candidate={candidate} onClose={vi.fn()} onForward={vi.fn()} />);
  await screen.findByText('Python is supported.');
  fireEvent.click(screen.getAllByRole('button', { name: 'Xác nhận', exact: true })[0]);
  await waitFor(() => expect(state.workspace.review).toHaveBeenCalledWith(candidate, expect.objectContaining({ key: 'required_skills' }), 'accepted', expect.any(String)));
  fireEvent.click(screen.getByText('Vì sao AI chấm điểm?'));
  expect(await screen.findByText(/VÌ SAO HỒ SƠ ĐƯỢC ĐIỂM NÀY/)).toBeInTheDocument();
  fireEvent.click(screen.getByText(/Phỏng vấn & Đánh giá HR/));
  expect(await screen.findByText('Verified implementation')).toBeInTheDocument();
  fireEvent.click(screen.getByText('CV gốc'));
  expect(await screen.findByTitle('CV gốc của Test Candidate')).toHaveAttribute('src', 'blob:test-document');
  fireEvent.click(screen.getByText('Hồ sơ mục tiêu'));
  expect(await screen.findByText('Xây dựng hồ sơ mục tiêu đầu tiên')).toBeInTheDocument();
  fireEvent.click(screen.getByText('Chấm lại hồ sơ này'));
  await waitFor(() => expect(state.workspace.rescreenCandidate).toHaveBeenCalledWith(candidate));
  expect(state.workspace.readManagerFeedback).toHaveBeenCalledWith(candidate);
});

it('skill chips select precise matched/missing evidence and recruiter rejection persists its note', async () => {
  state.workspace.detail.mockResolvedValue(makeDetail({ skill_assessments: [
    { requirement: 'Python', candidate_skill: 'Python3', matched: true, evidence: [{ quote: 'Built Python APIs' }] },
    { requirement: 'SQL', matched: false }], criteria: [{ key: 'required_skills', label: 'Required skills', state: 'match',
    is_hm_rejection_risk: true, hm_risk_labels: ['SQL'], explanation: 'Review skills',
    evidence: [{ quote: 'Built Python APIs', requirement: 'Python' }, { quote: 'Second excerpt', requirement: 'SQL' }] }] }));
  render(<CandidateDetail candidate={makeCandidate({ recruiter_status: 'PENDING' })} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByLabelText('Đối chiếu yêu cầu SQL trên JD và CV'));
  expect(screen.getByRole('status')).toHaveTextContent('Chưa có bằng chứng đáp ứng');
  fireEvent.click(screen.getByLabelText('Đối chiếu yêu cầu Python trên JD và CV'));
  fireEvent.click(screen.getByRole('button', { name: 'Bác bỏ' }));
  await waitFor(() => expect(state.workspace.review).toHaveBeenCalledWith(expect.anything(), expect.anything(), 'rejected', expect.any(String)));
  fireEvent.change(screen.getByPlaceholderText('Có thể để trống khi duyệt hoặc loại CV'), { target: { value: 'Verify ownership' } });
  fireEvent.click(screen.getByText('Loại hồ sơ'));
  await waitFor(() => expect(state.workspace.decision).toHaveBeenCalledWith(expect.anything(), 'REJECT', 'Verify ownership', [], null));
});

it('injection warning blocks original-document fetch even when a drive ID exists', async () => {
  state.workspace.detail.mockResolvedValue(makeDetail({ security_status: 'INJECTION', explanation: 'INJECTION: hidden instructions', security: { reasons: ['hidden_text'] } }));
  render(<CandidateDetail candidate={makeCandidate({ drive_file_id: 'danger', security_status: 'INJECTION' })} onClose={vi.fn()} initialTab="original" />);
  expect(await screen.findByText(/Tạm khóa xem trước file gốc/)).toBeInTheDocument();
  await waitFor(() => expect(state.workspace.detail).toHaveBeenCalled());
  expect(api.resumeBlob).not.toHaveBeenCalled();
});

it('an unscored read-only profile does not invent evidence or expose recruiter actions', async () => {
  render(<CandidateDetail candidate={makeCandidate({ fit_score: null })} readOnly onClose={vi.fn()} />);
  expect(await screen.findByText(/chưa có kết quả sàng lọc/)).toBeInTheDocument();
  expect(state.workspace.detail).not.toHaveBeenCalled();
  expect(screen.queryByText('Duyệt hồ sơ')).toBeNull();
});

it('HM opens/resizes the review panel and accepts with an explicit comment', async () => {
  state.auth.user.role = 'HIRING_MANAGER';
  const close = vi.fn();
  render(<CandidateDetail candidate={makeCandidate({ forwarded_to_manager: true, sender_name: 'Recruiter' })} onClose={close} />);
  await screen.findByText('Python is supported.');
  fireEvent.click(screen.getByTitle('Mở bảng đánh giá của Hiring Manager'));
  const rationaleForm = document.querySelector('.manager-rationale-form');
  fireEvent.change(rationaleForm.querySelector('input'), { target: { value: 'Python' } });
  for (const [index, value] of ['Observed implementation', 'Verified implementation', 'Proceed to next round'].entries()) {
    fireEvent.change(rationaleForm.querySelectorAll('textarea')[index], { target: { value } });
  }
  const comment = screen.getByPlaceholderText(/Ghi nhận xét và lý do đánh giá chuyên môn/);
  fireEvent.change(comment, { target: { value: 'Confirmed implementation during interview.' } });
  fireEvent.mouseDown(screen.getByRole('separator'), { button: 0, clientX: 500 });
  fireEvent.mouseMove(window, { clientX: 450 });
  fireEvent.mouseUp(window, { clientX: 430 });
  expect(localStorage.getItem('rs_hm_panel_width')).not.toBeNull();
  fireEvent.doubleClick(screen.getByRole('separator'));
  expect(localStorage.getItem('rs_hm_panel_width')).toBe('460');
  fireEvent.click(screen.getByText('HM chấp thuận'));
  await waitFor(() => expect(state.workspace.decision).toHaveBeenCalledWith(expect.anything(), 'SHORTLIST', 'Confirmed implementation during interview.', [], expect.objectContaining({ criterion: 'Python', evidence_source: 'HM_ASSESSMENT', assessment: 'Verified implementation' })));
  expect(close).toHaveBeenCalled();
});

it('HM selects a criterion, captures its CV quote and sends a structured rejection', async () => {
  state.auth.user.role = 'HIRING_MANAGER';
  render(<CandidateDetail candidate={makeCandidate()} onClose={vi.fn()} />);
  await screen.findByText('Python is supported.');
  fireEvent.click(screen.getByTitle('Mở bảng đánh giá của Hiring Manager'));
  const rationaleForm = document.querySelector('.manager-rationale-form');
  fireEvent.change(rationaleForm.querySelector('input'), { target: { value: 'Python' } });
  for (const [index, value] of ['Observed implementation', 'Verified implementation', 'Proceed to next round'].entries()) {
    fireEvent.change(rationaleForm.querySelectorAll('textarea')[index], { target: { value } });
  }
  fireEvent.change(screen.getByLabelText('Nhóm lý do'), { target: { value: 'OTHER' } });
  fireEvent.change(screen.getByPlaceholderText('Chọn tiêu chí JD hoặc nhập lý do'), { target: { value: 'Ownership' } });
  fireEvent.click(screen.getByText(/Lấy trích dẫn tiêu chí/));
  expect(screen.getByPlaceholderText(/Có thể để trống. Bấm Từ chối/)).toHaveValue('Built Python APIs');
  fireEvent.change(screen.getByLabelText('Nguồn bằng chứng (Tùy chọn)'), { target: { value: 'HM_ASSESSMENT' } });
  fireEvent.click(screen.getByText('HM Từ chối (REJECTED)'));
  await waitFor(() => expect(state.workspace.decision).toHaveBeenCalledWith(expect.anything(), 'REJECT', expect.any(String), expect.any(Array), expect.objectContaining({ criterion: 'Python', evidence_source: 'HM_ASSESSMENT' })));
});

it.each(['ACCEPTED', 'REJECTED'])('shows saved HM %s feedback and preloads confirmed rejection reasons', async decision => {
  state.auth.user.role = 'HIRING_MANAGER';
  state.workspace.detail.mockResolvedValue(makeDetail({ manager_decision: decision, manager_notes: 'Saved assessment',
    manager_rejection_reasons: [{ category: 'SKILL_GAP', subject: 'SQL', evidence: 'Verified missing implementation', evidence_source: 'INTERVIEW' }] }));
  render(<CandidateDetail candidate={makeCandidate({ manager_decision: decision, manager_notes: 'Saved assessment' })} onClose={vi.fn()} />);
  await screen.findByText('Python is supported.');
  fireEvent.click(screen.getByTitle('Mở bảng đánh giá của Hiring Manager'));
  const rationaleForm = document.querySelector('.manager-rationale-form');
  fireEvent.change(rationaleForm.querySelector('input'), { target: { value: 'Python' } });
  for (const [index, value] of ['Observed implementation', 'Verified implementation', 'Proceed to next round'].entries()) {
    fireEvent.change(rationaleForm.querySelectorAll('textarea')[index], { target: { value } });
  }
  expect(screen.getByPlaceholderText('Chọn tiêu chí JD hoặc nhập lý do')).toHaveValue('SQL');
  expect(screen.getByPlaceholderText(/Ghi nhận xét et|Ghi nhận xét và lý do/)).toHaveValue('Saved assessment');
});

it('failed detail, re-screen, interview and original fetches preserve useful errors', async () => {
  state.workspace.detail.mockRejectedValue(new Error('Detail unavailable'));
  state.workspace.rescreenCandidate.mockRejectedValue(new Error('Quota exceeded'));
  api.interviews.mockRejectedValue(new Error('Interviews unavailable'));
  api.resumeBlob.mockRejectedValue(new Error('Document unavailable'));
  render(<CandidateDetail candidate={makeCandidate({ drive_file_id: 'drive' })} onClose={vi.fn()} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Detail unavailable');
  fireEvent.click(screen.getByText('Chấm hồ sơ này'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Quota exceeded');
  fireEvent.click(screen.getByText(/Phỏng vấn & Đánh giá HR/));
  expect(await screen.findByText('Interviews unavailable')).toBeInTheDocument();
  fireEvent.click(screen.getByText('CV gốc'));
  expect(await screen.findByText('Document unavailable')).toBeInTheDocument();
});
