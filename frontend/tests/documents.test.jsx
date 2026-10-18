import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { renderAsync } from 'docx-preview';
import DocumentViewer from '../src/components/workspace/DocumentViewer.jsx';

vi.mock('docx-preview', () => ({ renderAsync: vi.fn() }));
beforeEach(() => { renderAsync.mockResolvedValue(undefined); });

it('PDFs use an embedded document with the supplied URL and title', () => {
  render(<DocumentViewer url="blob:cv" mime="application/pdf" filename="cv.pdf" title="Original CV" />);
  expect(screen.getByTitle('Original CV')).toHaveAttribute('src', 'blob:cv');
  expect(renderAsync).not.toHaveBeenCalled();
});

it('Word preview renders its blob and retains the original download', async () => {
  const blob = new Blob(['Synthetic DOCX']);
  render(<DocumentViewer url="blob:word" blob={blob} filename="cv.docx" />);
  await waitFor(() => expect(renderAsync).toHaveBeenCalled());
  await waitFor(() => expect(screen.queryByRole('status')).toBeNull());
  expect(screen.getByRole('link')).toHaveAttribute('download', 'cv.docx');
});

it('Word preview failure offers download instead of claiming successful extraction', async () => {
  vi.spyOn(console, 'warn').mockImplementation(() => {});
  renderAsync.mockRejectedValue(new Error('Unsupported document'));
  render(<DocumentViewer url="blob:word" blob={new Blob(['bad'])} />);
  expect(await screen.findByText(/Không thể hiển thị bản xem trước/)).toBeInTheDocument();
  expect(screen.getByText(/Tải tệp về máy để xem/).closest('a')).toHaveAttribute('href', 'blob:word');
});

it('missing Word blob and unmounted pending previews are safe', async () => {
  const { unmount } = render(<DocumentViewer filename="cv.docx" />);
  expect(screen.queryByRole('status')).toBeNull(); unmount();
  let finish;
  renderAsync.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
  const pending = render(<DocumentViewer blob={new Blob(['pending'])} />);
  pending.unmount(); finish();
});
