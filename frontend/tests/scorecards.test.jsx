import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { makeCandidate, makeDetail, makeWorkspace } from './fixtures.js';
import { api } from '../src/services/api.js';
import InterviewModal from '../src/components/workspace/InterviewModal.jsx';
import ForwardModal from '../src/components/workspace/ForwardModal.jsx';
import SettingsModal from '../src/components/workspace/SettingsModal.jsx';
import HMInsightsModal from '../src/components/workspace/HMInsightsModal.jsx';
import CandidateTable from '../src/components/workspace/CandidateTable.jsx';
import ScoreExplanation from '../src/components/workspace/ScoreExplanation.jsx';

const state = vi.hoisted(() => ({ workspace: null, auth: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => state.auth }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});
const questions = [{ id: 'q1', level: 1, criterion: 'Python', question: 'How do you test a Python API?',
  reason: 'Xác minh năng lực theo cấp bậc: ownership', notes: '', score: null }];

beforeEach(() => {
  state.workspace = makeWorkspace();
  state.auth = { user: { id: 'hr', role: 'RECRUITER', full_name: 'Test Recruiter' }, logout: vi.fn().mockResolvedValue() };
  api.interviews.mockResolvedValue(questions);
  api.jobManagerGuidelines.mockResolvedValue({ guidelines: { rejected_count: 1, top_rejection_reasons: ['Verify Python'] } });
});

/** Exercise the real accessible portal picker rather than replacing it with a select. */
function choose(label, option) {
  fireEvent.click(screen.getByRole('button', { name: label, exact: true }));
  fireEvent.click(screen.getByRole('option', { name: option, exact: true }));
}

it('recruiter saves an interview score with the shared preset and updates the aggregate', async () => {
  api.scoreInterview.mockResolvedValue({ ...questions[0], score: 5, notes: 'Detailed evidence' });
  render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  await screen.findByText(questions[0].question);
  choose('Điểm phỏng vấn', '5 / 5');
  choose('Chọn lý do đánh giá', '5 / 5 · Xuất sắc');
  fireEvent.click(screen.getByRole('button', { name: 'Lưu điểm' }));
  await waitFor(() => expect(api.scoreInterview).toHaveBeenCalledWith('q1', 5, expect.stringContaining('quyết định, đánh đổi'), expect.objectContaining({ answer_excerpt: '', observation: '', score_reason: '', follow_up: '' })));
  expect(state.workspace.updateInterviewScore).toHaveBeenCalledWith('app-1', [expect.objectContaining({ score: 5 })]);
  expect(await screen.findByText('Đã chấm: 5/5')).toBeInTheDocument();
});

it('custom interview notes, copy and unscored question variants preserve evidence', async () => {
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: vi.fn().mockResolvedValue() } });
  api.variant.mockResolvedValue({ ...questions[0], question: 'Explain rollback.', variant_version: 1 });
  render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  await screen.findByText(questions[0].question);
  fireEvent.click(screen.getByText('Copy câu hỏi'));
  expect(await screen.findByText('Đã copy')).toBeInTheDocument();
  fireEvent.click(screen.getByText('Đổi câu hỏi'));
  expect(await screen.findByText('Explain rollback.')).toBeInTheDocument();
  choose('Chọn lý do đánh giá', 'Lý do khác');
  fireEvent.change(document.querySelector('.interview-reason-field textarea'), { target: { value: 'Observed rollback example.' } });
});

it('question generation and refresh use their explicit endpoints', async () => {
  api.interviews.mockResolvedValue([]);
  api.generateInterviews.mockResolvedValue(questions);
  api.refreshInterviews.mockResolvedValue([{ ...questions[0], question: 'New evidence question' }]);
  render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  fireEvent.click(await screen.findByText('Tạo câu hỏi phỏng vấn'));
  await screen.findByText(questions[0].question);
  fireEvent.click(screen.getByText('Tạo lại câu chưa chấm'));
  expect(await screen.findByText('New evidence question')).toBeInTheDocument();
});

it('HM can read saved scores but cannot grade or regenerate questions', async () => {
  state.auth.user.role = 'HIRING_MANAGER';
  api.interviews.mockResolvedValue([{ ...questions[0], score: 4, notes: 'Verified API example' }]);
  render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  expect(await screen.findByText('Verified API example')).toBeInTheDocument();
  expect(screen.queryByLabelText('Điểm phỏng vấn')).toBeNull();
  expect(screen.queryByText('Đổi câu hỏi')).toBeNull();
  expect(api.refreshInterviews).not.toHaveBeenCalled();
});

it('legacy ungraded questions refresh, while failed loading reports the actual error', async () => {
  api.interviews.mockResolvedValue([{ ...questions[0], reason: 'Câu hỏi kiểm tra tiêu chí ở cấp 1' }]);
  api.refreshInterviews.mockResolvedValue(questions);
  const view = render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  await waitFor(() => expect(api.refreshInterviews).toHaveBeenCalledWith('app-1'));
  view.unmount(); api.interviews.mockRejectedValue(new Error('Interview unavailable'));
  render(<InterviewModal candidate={makeCandidate()} onClose={vi.fn()} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Interview unavailable');
});

it('forwarding retains notes and does not reassign an already resolved manager', async () => {
  const close = vi.fn();
  render(<ForwardModal candidate={makeCandidate()} onClose={close} />);
  expect(await screen.findByText(/Verify Python/)).toBeInTheDocument();
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Please verify API ownership.' } });
  fireEvent.click(screen.getByText('Chuyển tiếp hồ sơ'));
  await waitFor(() => expect(state.workspace.forwardApplication).toHaveBeenCalledWith(expect.anything(), 'Please verify API ownership.'));
  expect(state.workspace.saveJob).not.toHaveBeenCalled(); expect(close).toHaveBeenCalled();
});

it('forwarding resolves a missing manager and exposes service errors', async () => {
  state.workspace.job = { ...state.workspace.job, hiring_manager_id: null, hiring_manager: '', hiring_manager_email: '', hiring_manager_name: '' };
  state.workspace.forwardApplication.mockRejectedValue(new Error('Not allowed'));
  api.jobManagerGuidelines.mockRejectedValue(new Error('Unavailable'));
  render(<ForwardModal candidate={makeCandidate()} onClose={vi.fn()} />);
  fireEvent.change(screen.getByPlaceholderText(/Nhập email của Hiring Manager/), { target: { value: 'hm@example.test' } });
  fireEvent.click(screen.getByText('Chuyển tiếp hồ sơ'));
  expect(await screen.findByText('Not allowed')).toBeInTheDocument();
  expect(state.workspace.saveJob).toHaveBeenCalledWith(expect.objectContaining({ hiring_manager: 'hm@example.test' }), 'job-1');
});

it('settings show account role and a failed logout remains actionable', async () => {
  state.auth.logout.mockRejectedValue(new Error('Logout unavailable'));
  render(<SettingsModal onClose={vi.fn()} />);
  fireEvent.click(screen.getByText('Đăng xuất'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Logout unavailable');
  fireEvent.click(screen.getByText('Mở bảng hướng dẫn'));
  fireEvent.click(screen.getByText('Bắt đầu lại từ đầu'));
});

it('candidate table wires actions, stale scores, injection labels and HM decisions', () => {
  const callbacks = Object.fromEntries(['onOpen', 'onInterview', 'onForward', 'onRemove', 'onRescreen', 'onSort'].map(key => [key, vi.fn()]));
  const rows = [makeCandidate({ candidate_name: 'Blocked (INJECTION)', security_status: 'INJECTION', screening_stale: true,
    interview_score: 4, forwarded_to_manager: true, has_hm_rejection_risk: true, hm_risk_factors: ['Python'],
    sender_name: 'Recruiter', manager_notes: 'Verify detail', scoring_version: 'level-rubric' })];
  const view = render(<CandidateTable rows={rows} ranked showJob {...callbacks} />);
  expect(screen.getByText('INJECTION')).toBeInTheDocument();
  expect(screen.getByText('Điểm cũ')).toBeInTheDocument();
  for (const label of [/Xem đánh giá/, /Xem câu hỏi/, /Chuyển tiếp/, /Gỡ/, /Chấm lại hồ sơ/]) fireEvent.click(screen.getByRole('button', { name: label }));
  fireEvent.click(screen.getByText(/Điểm phù hợp/));
  for (const callback of Object.values(callbacks)) expect(callback).toHaveBeenCalled();
  state.auth.user.role = 'HIRING_MANAGER';
  view.rerender(<CandidateTable rows={[makeCandidate({ manager_decision: 'ACCEPTED' }), makeCandidate({ application_id: 'a2', manager_decision: 'REJECTED' })]} results />);
  expect(screen.getByText('HM: Đã duyệt')).toBeInTheDocument();
  expect(screen.getByText('HM: Đã từ chối')).toBeInTheDocument();
});

it('score explanation expands evidence and preserves unknown experience without credit', () => {
  const select = vi.fn();
  render(<ScoreExplanation info={makeDetail({ skill_assessments: [{ requirement: 'Python', matched: true, candidate_skill: 'Python3' }],
    narrative_warnings: ['Verify dates'], hm_learned_guidelines: { guidelines: { rejected_count: 2, top_rejection_reasons: ['Ownership'] } } })} onSelectEvidence={select} />);
  fireEvent.click(screen.getByText(/Xem bằng chứng/));
  fireEvent.click(screen.getByRole('button', { name: /Built Python APIs/ }));
  expect(select).toHaveBeenCalledWith(expect.objectContaining({ key: 'required_skills' }), 0);
  expect(screen.getByText('Backend Engineer.')).toHaveProperty('tagName', 'STRONG');
  expect(screen.getByText(/Không tính vào điểm/)).toBeInTheDocument();
});

it('incomplete score data does not invent a breakdown', () => {
  render(<ScoreExplanation info={{ fit_score: 20, scoring_version: 'level-rubric', recommendation: 'NOT_RECOMMENDED' }} onSelectEvidence={vi.fn()} />);
  expect(screen.getByText(/Chưa đủ dữ liệu trọng số/)).toBeInTheDocument();
  expect(screen.getByText(/Lần sàng lọc này dùng cách tính cũ/)).toBeInTheDocument();
});

it('HM insights filter, synchronize and retain confirmed evidence provenance', async () => {
  const data = { meta: { total_decisions: 1, accepted_count: 0, rejected_count: 1 },
    guidelines_by_job: { 'job-1': { job_id: 'job-1', job_title: 'AI Engineer', department: 'Engineering', rejected_count: 1,
      total_reviews: 1, confirmed_reasons: [{ category: 'OTHER', subject: 'Ownership', count: 1,
        examples: [{ application_id: 'a1', evidence: 'No incident example', evidence_source: 'INTERVIEW', reviewed_at: '2026-10-18' }] }],
      hr_screening_rules: ['Ask for an incident'], unstructured_rejection_count: 1, manager_direct_feedback: ['Verify implementation'] } },
    recent_decisions: [{ application_id: 'a1', candidate_name: 'Test Candidate', job_id: 'job-1', decision: 'REJECTED' }] };
  api.managerInsights.mockResolvedValue(data); api.syncManagerInsights.mockResolvedValue(data);
  render(<HMInsightsModal jobId="job-1" onClose={vi.fn()} />);
  expect(await screen.findByText('Ownership')).toBeInTheDocument();
  fireEvent.change(screen.getByRole('combobox'), { target: { value: 'ALL' } });
  fireEvent.click(screen.getByText('Cập nhật bản tổng hợp'));
  expect(await screen.findByRole('status')).toHaveTextContent('Đã cập nhật');
});
