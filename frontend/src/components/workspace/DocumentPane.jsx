import { useEffect, useRef } from 'react';
import { FileText } from 'lucide-react';

function documentLines(text) {
  let offset = 0;
  return text.split('\n').map((value, index) => {
    const line = { value, index, start: offset, end: offset + value.length };
    offset = line.end + 1;
    return line;
  });
}

export default function DocumentPane({ title, eyebrow, text, ranges, selected, empty, scrollRequest = 0 }) {
  const scrollRef = useRef(null);
  useEffect(() => {
    if (!scrollRequest || !selected || !ranges.length) return;
    const viewport = scrollRef.current;
    const mark = viewport?.querySelector('[data-evidence-highlight]');
    if (!mark) return;
    const markBox = mark.getBoundingClientRect();
    const viewportBox = viewport.getBoundingClientRect();
    const top = viewport.scrollTop + markBox.top - viewportBox.top - viewport.clientHeight / 2 + markBox.height / 2;
    viewport.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
  }, [scrollRequest]);

  return <section className="compare-document" aria-label={title}>
    <header className="compare-document-header">
      <div><span className="eyebrow">{eyebrow}</span><h3><FileText size={17} />{title}</h3></div>
      <span className="compare-match-state">{selected ? ranges.length ? `${ranges.length} đoạn liên quan` : 'Chưa xác định đoạn' : 'Toàn bộ nội dung'}</span>
    </header>
    <div className="compare-document-scroll" ref={scrollRef}>
      {text ? <div className="compare-document-text">{documentLines(text).map(line => {
        const active = ranges.some(range => range.start === line.start && range.end === line.end);
        return <span key={line.index} className={`compare-document-line ${active ? 'is-highlighted' : ''}`} {...(active ? { 'data-evidence-highlight': true } : {})}>{line.value || '\u00a0'}</span>;
      })}</div>
        : <p className="compare-document-empty">{empty}</p>}
    </div>
  </section>;
}
