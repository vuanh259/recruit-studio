import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../src/services/api.js';
import { readDrafts, writeDrafts } from '../src/services/drafts.js';
import { makeCandidate, makeJob, makeWorkspace } from './fixtures.js';
import ResumeIntake from '../src/components/workflow/ResumeIntake.jsx';
import WorkflowPage from '../src/pages/WorkflowPage.jsx';

const state = vi.hoisted(() => ({ workspace: null }));
vi.mock('../src/context/WorkspaceContext.jsx', () => ({ useWorkspace: () => state.workspace }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => ({ user: { role: 'RECRUITER' } }) }));
vi.mock('../src/services/drafts.js', async original => ({ ...await original(), readDrafts: vi.fn(), writeDrafts: vi.fn() }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])), request: vi.fn().mockResolvedValue([]) };
});
beforeEach(() => {
  state.workspace = makeWorkspace(); readDrafts.mockResolvedValue([]); writeDrafts.mockResolvedValue();
  state.workspace.screen.mockResolvedValue({ status: 'COMPLETED' });
  state.workspace.uploadResume.mockResolvedValue({ application_id: 'uploaded', cv_version: 1 });
  api.checkResumes.mockResolvedValue({ items: [] }); api.preflightResume.mockResolvedValue({ warnings: ['Check dates'] });
});

/** Add a Drive entry through the visible UI. */
async function driveEntry() {
  fireEvent.click(screen.getByRole('button', { name: 'Link Google Drive' }));
  const input = screen.getByPlaceholderText('https://drive.google.com/file/d/.../view');
  await waitFor(() => expect(input.closest('fieldset')).not.toBeDisabled());
  fireEvent.change(input, { target: { value: 'https://drive.google.com/file/d/example123/view' } });
  fireEvent.click(screen.getByText('Thêm liên kết'));
}

it('Drive entry uploads then screens once and completes without leaving the workflow', async () => {
  const complete = vi.fn();
  render(<ResumeIntake confirmed onComplete={complete} />);
  await driveEntry();
  fireEvent.click(screen.getByText('Tải lên và sàng lọc'));
  await waitFor(() => expect(complete).toHaveBeenCalled());
  expect(state.workspace.uploadResume).toHaveBeenCalledWith(expect.objectContaining({ source: 'drive' }), expect.any(AbortSignal));
  expect(state.workspace.screen).toHaveBeenCalledTimes(1);
  expect(writeDrafts).toHaveBeenCalled();
});

it('rejects unsupported Drive hosts, folders and duplicate links before upload', async () => {
  render(<ResumeIntake confirmed onComplete={vi.fn()} />); await driveEntry();
  const input = screen.getByPlaceholderText('https://drive.google.com/file/d/.../view');
  fireEvent.change(input, { target: { value: 'https://evil.example/file/d/example123/view' } });
  fireEvent.keyDown(input, { key: 'Enter' }); expect(screen.getByRole('alert')).toHaveTextContent('Nhập liên kết HTTPS');
  fireEvent.change(input, { target: { value: 'https://drive.google.com/file/d/example123/view' } });
  fireEvent.click(screen.getByText('Thêm liên kết')); expect(screen.getByRole('alert')).toHaveTextContent('đã có trong lượt');
  expect(state.workspace.uploadResume).not.toHaveBeenCalled();
});

it('local file preflight hashes CVs, rejects duplicates and retains extraction warnings', async () => {
  const view = render(<ResumeIntake confirmed onComplete={vi.fn()} />);
  await waitFor(() => expect(readDrafts).toHaveBeenCalled());
  const file = new File(['%PDF-1.7 CV'], 'cv.pdf', { type: 'application/pdf' });
  file.arrayBuffer = async () => new TextEncoder().encode('%PDF-1.7 CV').buffer;
  const input = view.container.querySelector('input[type=file]');
  await waitFor(() => expect(input.closest('fieldset')).not.toBeDisabled());
  fireEvent.change(input, { target: { files: [file, file] } });
  expect(await screen.findByText('Đã có · không tải lại')).toBeInTheDocument();
  expect(api.preflightResume).toHaveBeenCalledTimes(1);
  expect(screen.getByText('Check dates')).toBeInTheDocument();
  fireEvent.click(screen.getAllByRole('button', { name: 'Bỏ cv.pdf khỏi danh sách' })[1]);
  expect(screen.getAllByText('cv.pdf')).toHaveLength(1);
});

it('known saved CV attaches without uploading the same document again', async () => {
  readDrafts.mockResolvedValue([{ id: 'entry', source: 'file', label: 'Saved CV', status: 'ready',
    known: { resume_id: 'resume-1', candidate_name: 'Saved Candidate', cv_version: 2 } }]);
  api.attach.mockResolvedValue({ application_id: 'existing' });
  render(<ResumeIntake confirmed onComplete={vi.fn()} />);
  fireEvent.click(await screen.findByText('Tải lên và sàng lọc'));
  await waitFor(() => expect(state.workspace.screen).toHaveBeenCalled());
  expect(api.attach).toHaveBeenCalledWith('job-1', 'resume-1');
  expect(state.workspace.uploadResume).not.toHaveBeenCalled();
});

it('quota failure is retained for retry instead of continuing to call AI for the batch', async () => {
  readDrafts.mockResolvedValue([{ id: 'e1', source: 'drive', label: 'CV1', upload: { application_id: 'a1' } },
    { id: 'e2', source: 'drive', label: 'CV2', upload: { application_id: 'a2' } }]);
  state.workspace.screen.mockRejectedValue(Object.assign(new Error('Quota reached'), { status: 429 }));
  render(<ResumeIntake confirmed onComplete={vi.fn()} />);
  fireEvent.click(await screen.findByText('Tải lên và sàng lọc'));
  expect(await screen.findAllByText(/Quota reached/)).not.toHaveLength(0);
  await waitFor(() => expect(screen.getByText('Tải lên và sàng lọc')).not.toBeDisabled());
  expect(state.workspace.screen).toHaveBeenCalledTimes(1);
});

it('existing injection rows show invalid labels and can be detached without deleting the library CV', async () => {
  state.workspace.candidates = [makeCandidate({ security_status: 'INJECTION', candidate_name: 'Blocked (INJECTION)' })];
  api.detachApplication.mockResolvedValue({});
  render(<ResumeIntake confirmed onComplete={vi.fn()} />);
  fireEvent.click(screen.getByText(/Xem danh sách CV đã có/));
  expect(screen.getByText(/Chưa hợp lệ.*Injection/i)).toBeInTheDocument();
  fireEvent.click(screen.getByText('Gỡ'));
  await waitFor(() => expect(api.detachApplication).toHaveBeenCalledWith('app-1'));
  fireEvent.click(screen.getByText('Chọn từ kho ứng viên'));
});

/** Show navigation state while keeping the real workflow page mounted. */
function Location() { return <output>{useLocation().search}</output>; }

it('step navigation keeps the current JD and refuses to proceed without a selected job', async () => {
  const view = render(<MemoryRouter initialEntries={['/workflow?step=1']}><WorkflowPage /><Location /></MemoryRouter>);
  await waitFor(() => expect(state.workspace.loadCriteria).toHaveBeenCalled());
  fireEvent.click(screen.getByText(/Thiết lập tiêu chí/, { selector: '.step-footer button' }));
  expect(screen.getByText(/step=2/)).toBeInTheDocument();
  view.unmount(); state.workspace.job = null;
  render(<MemoryRouter initialEntries={['/workflow?step=4']}><WorkflowPage /><Location /></MemoryRouter>);
  fireEvent.click(screen.getByText('Quay về bước 1'));
  expect(screen.getByText(/step=1/)).toBeInTheDocument();
});

it('step four scores only new/stale CVs and requires confirmation before rescoring all', async () => {
  state.workspace.candidates = [makeCandidate(), makeCandidate({ application_id: 'old', fit_score: 40, screening_stale: true }),
    makeCandidate({ application_id: 'invalid', cv_processing_status: 'FAILED' })];
  render(<MemoryRouter initialEntries={['/workflow?step=4']}><WorkflowPage /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText('Tiêu chí đã xác nhận')).toBeInTheDocument());
  fireEvent.click(screen.getByText('Sàng lọc 1 CV chưa chấm / điểm cũ'));
  await waitFor(() => expect(state.workspace.screen).toHaveBeenCalledTimes(1));
  expect(state.workspace.screen.mock.calls[0][0].application_id).toBe('old');
  await waitFor(() => expect(screen.getByText('Chấm lại tất cả')).not.toBeDisabled());
  fireEvent.click(screen.getByText('Chấm lại tất cả'));
  expect(state.workspace.screen).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByText('Chấm lại 2 CV'));
  await waitFor(() => expect(state.workspace.screen).toHaveBeenCalledTimes(3));
  expect(state.workspace.screen.mock.calls.every(([row]) => row.application_id !== 'invalid')).toBe(true);
});

it('step four summarizes partial failures without inventing scores', async () => {
  state.workspace.candidates = [makeCandidate({ fit_score: null })];
  state.workspace.screen.mockRejectedValue(new Error('Provider unavailable'));
  render(<MemoryRouter initialEntries={['/workflow?step=4']}><WorkflowPage /></MemoryRouter>);
  await screen.findByText('Tiêu chí đã xác nhận');
  fireEvent.click(screen.getByText('Sàng lọc 1 CV chưa chấm / điểm cũ'));
  expect(await screen.findByRole('alert')).toHaveTextContent('Đã chấm 0/1 CV');
  expect(state.workspace.notify).not.toHaveBeenCalled();
});
