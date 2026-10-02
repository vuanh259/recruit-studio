import { useEffect, useRef, useState } from 'react';
import { Download, ExternalLink, FileText } from 'lucide-react';
import { renderAsync } from 'docx-preview';
import { Loading } from '../ui/Primitives.jsx';

export default function DocumentViewer({ url, mime, blob, filename = 'CV.docx', title }) {
  const containerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const isPdf = mime === 'application/pdf' || filename?.toLowerCase().endsWith('.pdf');

  useEffect(() => {
    if (isPdf) {
      setLoading(false);
      return undefined;
    }
    if (!blob) {
      setLoading(false);
      return undefined;
    }

    let active = true;
    setLoading(true);
    setError(null);

    if (containerRef.current) {
      containerRef.current.innerHTML = '';
    }

    renderAsync(blob, containerRef.current, undefined, {
      inWrapper: true,
      ignoreWidth: false,
      ignoreHeight: false,
      breakPages: true,
      experimental: true,
      useBase64URL: true,
    })
      .then(() => {
        if (active) setLoading(false);
      })
      .catch(err => {
        if (active) {
          console.warn('Docx preview error:', err);
          setError(err?.message || 'Không thể hiển thị định dạng Word này trực tiếp.');
          setLoading(false);
        }
      });

    return () => {
      active = false;
      if (containerRef.current) {
        containerRef.current.innerHTML = '';
      }
    };
  }, [blob, isPdf]);

  if (isPdf) {
    return (
      <div className="original-cv">
        <iframe title={title || `Tài liệu ${filename}`} src={url} />
      </div>
    );
  }

  return (
    <div className="original-cv docx-preview-layout">
      <div className="docx-toolbar">
        <span className="docx-title">
          <FileText size={15} />
          <strong>{filename}</strong>
        </span>
        {url && (
          <a href={url} download={filename} className="docx-download-btn">
            <Download size={14} /> Tải bản gốc
          </a>
        )}
      </div>
      {loading && <Loading />}
      {error && (
        <div className="docx-fallback">
          <p>Không thể hiển thị bản xem trước của tệp Word này trong trình duyệt.</p>
          {url && (
            <a href={url} download={filename} className="docx-download-btn">
              <Download size={14} /> Tải tệp về máy để xem <ExternalLink size={13} />
            </a>
          )}
        </div>
      )}
      <div
        ref={containerRef}
        className="docx-render-area"
        style={{ display: loading || error ? 'none' : 'block' }}
      />
    </div>
  );
}
