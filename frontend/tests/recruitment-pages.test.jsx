import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../src/services/api.js';
import { makeCandidate, makeWorkspace } from './fixtures.js';
import JobsPage from '../src/pages/JobsPage.jsx';
import DashboardPage from '../src/pages/DashboardPage.jsx';
import CandidatesPage from '../src/pages/CandidatesPage.jsx';
import ResultsPage from '../src/pages/ResultsPage.jsx';
import TalentPoolPage from '../src/pages/TalentPoolPage.jsx';

const state = vi.hoisted(() => ({ workspace: null, auth: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => state.auth }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, request: vi.fn().mockResolvedValue([]), api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});
beforeEach(() => {
  state.workspace = makeWorkspace(); state.auth = { user: { id: 'hr', role: 'RECRUITER' } };
  api.results.mockResolvedValue([makeCandidate()]); api.library.mockResolvedValue({ items: [] });
  api.resumeBlob.mockResolvedValue(new Blob(['PDF'], { type: 'application/pdf' }));
  api.jobManagerGuidelines.mockResolvedValue({}); api.interviews.mockResolvedValue([]);
});

/** Keep route changes observable without mocking React Router. */
function Location() { const value = useLocation(); return <output>{value.pathname + value.search}</output>; }
function page(element, path = '/candidates') { return render(<MemoryRouter initialEntries={[path]}>{element}<Location /></MemoryRouter>); }
function choose(label, option) { fireEvent.click(screen.getByLabelText(label)); fireEvent.click(screen.getByRole('option', { name: option, exact: true })); }

it('dashboard filters pending candidates and selects a campaign without losing navigation scope', () => {
  state.workspace.candidates = [makeCandidate(), makeCandidate({ application_id: 'p', candidate_name: 'Pending Candidate', recruiter_status: 'PENDING' })];
  page(<DashboardPage />, '/dashboard');
  fireEvent.click(screen.getByRole('button', { name: 'Chờ xem xét', exact: true }));
  expect(screen.queryByRole('button', { name: /Test Candidate candidate/ })).toBeNull();
  expect(screen.getByText('Pending Candidate')).toBeInTheDocument();
  choose('Chọn đợt tuyển cho ứng viên nổi bật', 'Tất cả đợt tuyển');
  expect(state.workspace.selectJob).toHaveBeenCalledWith('all');
  fireEvent.click(screen.getByText('Tạo JD mới')); expect(screen.getByRole('dialog')).toBeInTheDocument();
});

it('jobs search/status filters and delete confirmation preserve the selected job identity', async () => {
  page(<JobsPage />, '/jds');
  fireEvent.click(screen.getByLabelText('Xóa AI Engineer'));
  fireEvent.click(screen.getByText('Giữ lại JD')); expect(state.workspace.deleteJob).not.toHaveBeenCalled();
  fireEvent.click(screen.getByLabelText('Xóa AI Engineer')); fireEvent.click(screen.getByText('Xóa JD'));
  await waitFor(() => expect(state.workspace.deleteJob).toHaveBeenCalledWith('job-1'));
  choose('Trạng thái AI Engineer', 'Đã đóng');
  await waitFor(() => expect(state.workspace.changeJobStatus).toHaveBeenCalledWith('job-1', 'CLOSED'));
  fireEvent.change(screen.getByPlaceholderText('Tìm vị trí, phòng ban…'), { target: { value: 'missing' } });
  expect(screen.getByText('Chưa tìm thấy vị trí')).toBeInTheDocument();
});

it('candidate list distinguishes score filters, sorting and unread manager feedback', async () => {
  state.workspace.candidates = [makeCandidate({ manager_feedback_notification_id: 'n1', manager_decision: 'ACCEPTED', manager_notes: 'Confirmed' }),
    makeCandidate({ application_id: 'new', candidate_name: 'New Candidate', fit_score: null, recruiter_status: 'PENDING' })];
  page(<CandidatesPage />);
  fireEvent.click(screen.getByText('Đánh dấu đã đọc'));
  await waitFor(() => expect(state.workspace.readManagerFeedback).toHaveBeenCalled());
  choose('Lọc điểm', 'Chưa sàng lọc'); expect(screen.getByText('New Candidate')).toBeInTheDocument();
  expect(screen.queryByRole('button', { name: /Xem đánh giá Test/ })).toBeNull();
  fireEvent.click(screen.getByText(/Điểm phù hợp/));
  fireEvent.click(screen.getByRole('button', { name: /Chấm hồ sơ này/ }));
  expect(state.workspace.rescreenCandidate).toHaveBeenCalledWith(expect.objectContaining({ application_id: 'new' }));
});

it('HM sees only review actions and can filter the sender, status and approved view', () => {
  state.auth.user.role = 'HIRING_MANAGER'; state.workspace.isHiringManager = true;
  state.workspace.senderOptions = [{ value: 'all', label: 'All senders' }, { value: 's1', label: 'Recruiter One' }];
  state.workspace.candidates = [makeCandidate({ forwarded_to_manager: true, sender_name: 'Recruiter One', manager_decision: 'PENDING' }),
    makeCandidate({ application_id: 'a2', candidate_name: 'Approved Candidate', manager_decision: 'ACCEPTED' })];
  const view = page(<CandidatesPage />);
  expect(screen.getByText(/Hồ sơ chuyển tiếp cần bạn đánh giá/)).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Thêm hồ sơ' })).toBeNull();
  choose('Lọc theo người gửi', 'Recruiter One'); expect(state.workspace.setSenderFilter).toHaveBeenCalledWith('s1');
  choose('Lọc trạng thái ứng viên', 'Đã duyệt'); expect(screen.queryByRole('button', { name: /Xem đánh giá Test/ })).toBeNull();
  view.unmount(); page(<CandidatesPage view="approved" />);
  expect(screen.getByText('Approved Candidate')).toBeInTheDocument();
});

it('results load, filter a job, export safe CSV and show screened-only ranking', async () => {
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
  page(<ResultsPage />, '/results?screened=1');
  await screen.findByText('Test Candidate');
  fireEvent.click(screen.getByText('Xuất CSV'));
  expect(URL.createObjectURL).toHaveBeenCalledWith(expect.any(Blob));
  expect(click).toHaveBeenCalled();
  choose('Chọn đợt tuyển', 'AI Engineer'); expect(screen.getByText(/jd=job-1/)).toBeInTheDocument();
  fireEvent.change(screen.getByPlaceholderText('Tìm ứng viên hoặc JD…'), { target: { value: 'absent' } });
  expect(screen.getByText('Chưa có ứng viên phù hợp')).toBeInTheDocument();
});

it('results and talent pool display loading errors instead of empty success', async () => {
  api.results.mockRejectedValue(new Error('Results denied'));
  const view = page(<ResultsPage />, '/results');
  expect(await screen.findByRole('alert')).toHaveTextContent('Results denied');
  view.unmount(); api.library.mockRejectedValue(new Error('Library denied'));
  page(<TalentPoolPage />, '/pool'); expect(await screen.findByRole('alert')).toHaveTextContent('Library denied');
});

it('talent pool attaches a saved CV to an open job, previews its PDF and removes it only after confirmation', async () => {
  api.library.mockResolvedValue({ items: [{ candidate_id: 'c1', resume_id: 'r1', full_name: 'Library Candidate',
    email: 'cv@example.test', file_name: 'cv.pdf', drive_file_id: 'drive', applications: [{ job_id: 'old', job_title: 'Previous' }] }] });
  api.attach.mockResolvedValue({ application_id: 'attached' }); api.removeFromLibrary.mockResolvedValue({});
  page(<TalentPoolPage />, '/pool'); await screen.findByText('Library Candidate');
  fireEvent.click(screen.getByText('Thêm CV vào đợt tuyển')); fireEvent.click(screen.getByRole('button', { name: 'AI Engineer' }));
  expect(await screen.findByText(/Đã thêm CV của Library Candidate/)).toBeInTheDocument();
  expect(api.attach).toHaveBeenCalledWith('job-1', 'r1');
  fireEvent.click(screen.getByText('Xem CV')); expect(await screen.findByTitle('CV của Library Candidate')).toBeInTheDocument();
  fireEvent.click(screen.getByLabelText('Đóng cửa sổ'));
  fireEvent.click(screen.getByText('Xóa ứng viên')); expect(api.removeFromLibrary).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText('Xóa khỏi kho'));
  await waitFor(() => expect(api.removeFromLibrary).toHaveBeenCalledWith('c1'));
  expect(await screen.findByText('Kho ứng viên đang trống')).toBeInTheDocument();
});
