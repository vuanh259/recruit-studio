import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { makeJob, makeWorkspace } from './fixtures.js';
import { api, request } from '../src/services/api.js';
import JobEditor from '../src/components/workspace/JobEditor.jsx';
import TargetProfilePanel from '../src/components/workflow/TargetProfilePanel.jsx';
import CriteriaEditor from '../src/components/workflow/CriteriaEditor.jsx';
import CandidateLibraryPicker from '../src/components/workflow/CandidateLibraryPicker.jsx';

const state = vi.hoisted(() => ({ workspace: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, request: vi.fn(), api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});
beforeEach(() => {
  state.workspace = makeWorkspace();
  request.mockResolvedValue([]);
  state.workspace.analyze.mockResolvedValue({ criteria: { required_skills: ['Python'] } });
});

it('JD editor persists edited text fields and status', async () => {
  const saved = vi.fn(); const close = vi.fn();
  state.workspace.saveJob.mockResolvedValue(makeJob());
  render(<JobEditor job={makeJob()} onClose={close} onSaved={saved} />);
  fireEvent.change(screen.getByLabelText('Tên vị trí *'), { target: { value: 'Backend Engineer' } });
  fireEvent.change(screen.getByLabelText('Phòng ban'), { target: { value: 'Platform' } });
  fireEvent.change(screen.getByLabelText('Hiring Manager'), { target: { value: 'hm@example.test' } });
  fireEvent.change(screen.getByLabelText('Mô tả công việc *'), { target: { value: 'Build Python APIs with SQL.' } });
  fireEvent.click(screen.getByLabelText('Trạng thái JD'));
  fireEvent.click(screen.getByRole('option', { name: 'Bản nháp' }));
  fireEvent.click(screen.getByText('Lưu thay đổi'));
  await waitFor(() => expect(state.workspace.saveJob).toHaveBeenCalledWith(expect.objectContaining({ status: 'DRAFT', title: 'Backend Engineer' }), 'job-1'));
  expect(saved).toHaveBeenCalled(); expect(close).toHaveBeenCalled();
});

it('JD file upload validates missing file and sends the selected PDF', async () => {
  render(<JobEditor onClose={vi.fn()} />);
  fireEvent.click(screen.getByText('Tải tệp JD'));
  fireEvent.submit(screen.getByRole('dialog').querySelector('form'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Vui lòng chọn tệp JD.');
  const file = new File(['%PDF-1.7'], 'jd.pdf', { type: 'application/pdf' });
  fireEvent.change(screen.getByRole('dialog').querySelector('input[type=file]'), { target: { files: [file] } });
  fireEvent.submit(screen.getByRole('dialog').querySelector('form'));
  await waitFor(() => expect(state.workspace.uploadJob).toHaveBeenCalledWith('', file));
});

it('criteria prefill, rescan, weights and confirmation preserve the five scoring groups', async () => {
  const confirmed = vi.fn();
  render(<CriteriaEditor onConfirmed={confirmed} />);
  await waitFor(() => expect(screen.getByRole('textbox', { name: /^Kỹ năng bắt buộc/ })).toBeEnabled());
  fireEvent.change(screen.getByRole('textbox', { name: /^Kỹ năng bắt buộc/ }), { target: { value: 'Python\nSQL' } });
  expect(screen.getByRole('textbox', { name: /^Kỹ năng bắt buộc/ })).toHaveValue('Python\nSQL');
  expect(screen.getAllByRole('spinbutton')).toHaveLength(5);
  const scans = state.workspace.analyze.mock.calls.length;
  vi.spyOn(window, 'confirm').mockReturnValue(false);
  fireEvent.click(screen.getByText('Quét lại JD'));
  expect(window.confirm).toHaveBeenCalled();
  expect(state.workspace.analyze).toHaveBeenCalledTimes(scans);
  window.confirm.mockReturnValue(true); fireEvent.click(screen.getByText('Quét lại JD'));
  await waitFor(() => expect(screen.getByRole('textbox', { name: /^Kỹ năng bắt buộc/ })).toHaveValue('Python'));
  fireEvent.click(screen.getByText('Xác nhận & thêm hồ sơ'));
  await waitFor(() => expect(state.workspace.confirmCriteria).toHaveBeenCalled());
  expect(confirmed).toHaveBeenCalled();
});

it('criteria level edits do not add behavioral credit and invalid total prevents confirmation', async () => {
  state.workspace.loadCriteria.mockResolvedValue({ confirmed: true, criteria: { required_skills: ['Python'] } });
  render(<CriteriaEditor onConfirmed={vi.fn()} />);
  await screen.findByRole('textbox', { name: /^Kỹ năng bắt buộc/ });
  fireEvent.click(screen.getByLabelText('Cấp bậc tuyển dụng'));
  const option = screen.getAllByRole('option').find(item => /Senior/i.test(item.textContent));
  fireEvent.click(option);
  const names = screen.getAllByLabelText('Tên năng lực');
  fireEvent.change(names[0], { target: { value: 'Ownership verified' } });
  fireEvent.click(screen.getByText('Thêm năng lực'));
  expect(screen.getAllByLabelText('Tên năng lực').length).toBeGreaterThan(names.length);
  fireEvent.click(screen.getByRole('button', { name: 'Xóa Năng lực mới' }));
  fireEvent.change(screen.getByLabelText('Trọng số Kỹ năng bắt buộc'), { target: { value: '1' } });
  expect(screen.getByText('Xác nhận & thêm hồ sơ')).toBeDisabled();
  expect(screen.getByText(/Năng lực hành vi không cộng hay trừ điểm CV/)).toBeInTheDocument();
});

it('criteria rejects empty professional requirements and exposes analysis failures', async () => {
  state.workspace.loadCriteria.mockResolvedValue({ confirmed: true, criteria: {} });
  render(<CriteriaEditor onConfirmed={vi.fn()} />);
  await screen.findByRole('textbox', { name: /^Kỹ năng bắt buộc/ });
  fireEvent.click(screen.getByText('Xác nhận & thêm hồ sơ'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Hãy xác nhận ít nhất một tiêu chí');
  state.workspace.analyze.mockRejectedValue(new Error('JD unavailable'));
  fireEvent.click(screen.getByText('Quét lại JD'));
  expect(await screen.findByRole('alert')).toHaveTextContent('JD unavailable');
});

it('target profile creates, edits, saves a new version and approves only saved criteria', async () => {
  const profile = { id: 'p1', version: 1, status: 'DRAFT', stale: false,
    data: { criteria: { required_skills: ['Python'] }, provenance: { reviews: 1, confirmed_feedback: [{ subject: 'SQL', count: 1, resolved_skills: ['SQL'] }] } } };
  let existing = [];
  request.mockImplementation(async (_path, options) => { if (options) { existing = [profile]; return profile; } return existing; });
  const approved = vi.fn();
  render(<TargetProfilePanel jobId="job-1" onApproved={approved} />);
  await screen.findByText('Xây dựng hồ sơ mục tiêu đầu tiên');
  fireEvent.click(screen.getByText('Tạo bản nháp từ JD'));
  await screen.findByText('CV mẫu minh họa');
  fireEvent.change(screen.getByLabelText(/Kỹ năng bắt buộc/), { target: { value: 'Python\nSQL' } });
  expect(screen.getByText('Duyệt & áp dụng')).toBeDisabled();
  fireEvent.click(screen.getByText('Lưu bản nháp mới'));
  await waitFor(() => expect(screen.getByText('Duyệt & áp dụng')).toBeEnabled());
  fireEvent.click(screen.getByText('Duyệt & áp dụng'));
  await waitFor(() => expect(approved).toHaveBeenCalled());
  expect(request).toHaveBeenCalledWith('/jobs/job-1/target-profiles/p1/approve', { method: 'POST' });
});

it('stale approved profile is read-only and load errors remain visible', async () => {
  request.mockResolvedValue([{ id: 'p1', version: 1, status: 'APPROVED', stale: true, data: { criteria: { required_skills: ['Python'] } } }]);
  const view = render(<TargetProfilePanel jobId="job-1" />);
  expect(await screen.findByText('JD đã thay đổi')).toBeInTheDocument();
  expect(screen.queryByRole('textbox')).toBeNull();
  expect(screen.getByText('Duyệt & áp dụng')).toBeDisabled();
  view.unmount(); request.mockRejectedValue(new Error('Profiles unavailable'));
  render(<TargetProfilePanel jobId="job-1" />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Profiles unavailable');
});

it('inline CV picker attaches directly to the current job and does not navigate', async () => {
  const person = { candidate_id: 'c1', resume_id: 'r1', full_name: 'Library Candidate', email: 'cv@example.test', file_name: 'cv.pdf' };
  api.library.mockResolvedValue({ items: [person] }); api.attach.mockResolvedValue({ application_id: 'new' });
  const attached = vi.fn(); const close = vi.fn();
  render(<CandidateLibraryPicker job={makeJob()} candidates={[]} onAttached={attached} onClose={close} />);
  fireEvent.click(await screen.findByText('Chọn CV'));
  await waitFor(() => expect(api.attach).toHaveBeenCalledWith('job-1', 'r1'));
  expect(attached).toHaveBeenCalledWith(person);
  expect(screen.getByText('Đã có trong đợt tuyển').closest('button')).toBeDisabled();
  expect(close).not.toHaveBeenCalled();
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'absent' } });
  expect(screen.getByText('Không tìm thấy ứng viên')).toBeInTheDocument();
  fireEvent.click(screen.getByText('Hoàn tất')); expect(close).toHaveBeenCalled();
});

it('inline CV picker does not reattach existing CVs and surfaces attach failures', async () => {
  api.library.mockResolvedValue({ items: [{ candidate_id: 'c1', resume_id: 'r1', full_name: 'Already attached', applications: [{ job_id: 'job-1' }] },
    { candidate_id: 'c2', resume_id: 'r2', full_name: 'New candidate' }] });
  api.attach.mockRejectedValue(new Error('Attach denied'));
  render(<CandidateLibraryPicker job={makeJob()} candidates={[]} onAttached={vi.fn()} onClose={vi.fn()} />);
  expect((await screen.findByText('Đã có trong đợt tuyển')).closest('button')).toBeDisabled();
  fireEvent.click(screen.getByText('Chọn CV'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Attach denied');
});
