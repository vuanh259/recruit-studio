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
  const rangeKey = ranges.map(range => `${range.start}:${range.end}`).join(',');
  const hasSelected = Boolean(selected);
  useEffect(() => {
    if (!scrollRequest || !selected || !ranges.length) return;
    const viewport = scrollRef.current;
    const mark = viewport?.querySelector('[data-evidence-highlight]');
    if (!mark) return;
    const markBox = mark.getBoundingClientRect();
    const viewportBox = viewport.getBoundingClientRect();
    const top = viewport.scrollTop + markBox.top - viewportBox.top - viewport.clientHeight / 2 + markBox.height / 2;
    viewport.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
  }, [scrollRequest, text, hasSelected, rangeKey]);

  return <section className="compare-document" aria-label={title}>
    <header className="compare-document-header">
      <div><span className="eyebrow">{eyebrow}</span><h3><FileText size={17} />{title}</h3></div>
      <span className="compare-match-state">{selected ? ranges.length ? `${ranges.length} đoạn liên quan` : 'Chưa xác định đoạn' : 'Toàn bộ nội dung'}</span>
    </header>
    <div className="compare-document-scroll" ref={scrollRef}>
      {text ? <div className="compare-document-text">{documentLines(text).map(line => {
        const matches = ranges.filter(range => range.start < line.end && range.end > line.start);
        const parts = [];
        let cursor = 0;
        for (const range of matches) {
          const start = Math.max(0, range.start - line.start);
          const end = Math.min(line.value.length, range.end - line.start);
          parts.push(line.value.slice(cursor, start));
          parts.push(<mark key={`${start}-${end}`} data-evidence-highlight>{line.value.slice(start, end)}</mark>);
          cursor = end;
        }
        parts.push(line.value.slice(cursor));
        return <span key={line.index} className="compare-document-line">{line.value ? parts : '\u00a0'}</span>;
      })}</div>
        : <p className="compare-document-empty">{empty}</p>}
    </div>
  </section>;
}
