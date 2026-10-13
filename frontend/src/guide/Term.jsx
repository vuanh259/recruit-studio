import { useEffect, useId, useRef, useState } from 'react';
import { GLOSSARY } from './guideContent.js';

const terms = Object.fromEntries(GLOSSARY.map(([key, title, text]) => [key, { title, text }]));

// Small "?" next to a term of art; opens its glossary definition in place.
export default function Term({ k }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const id = useId();
  const term = terms[k];
  useEffect(() => {
    if (!open) return undefined;
    const close = event => { if (!ref.current?.contains(event.target)) setOpen(false); };
    const esc = event => { if (event.key === 'Escape') setOpen(false); };
    document.addEventListener('pointerdown', close);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', close); document.removeEventListener('keydown', esc); };
  }, [open]);
  if (!term) return null;
  return <span className="guide-term" ref={ref}>
    <button type="button" aria-label={`Giải thích: ${term.title}`} aria-expanded={open} aria-describedby={open ? id : undefined} onClick={event => { event.preventDefault(); event.stopPropagation(); setOpen(value => !value); }}>?</button>
    {open && <span className="guide-term-pop" role="tooltip" id={id}><strong>{term.title}</strong>{term.text}</span>}
  </span>;
}
