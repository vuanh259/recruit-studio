import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, BookOpen, Check, ChevronDown, Play, X } from 'lucide-react';
import { useGuide, isVisible } from './GuideContext.jsx';
import { GLOSSARY, PAGE_TIPS, PAGE_TITLES } from './guideContent.js';

// Re-check which anchors are visible when the page renders new content, at most twice a second.
function useDomTick(enabled) {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!enabled) return undefined;
    let timer = null;
    const observer = new MutationObserver(() => {
      if (timer) return;
      timer = setTimeout(() => { timer = null; setTick(value => value + 1); }, 500);
    });
    observer.observe(document.body, { childList: true, subtree: true });
    return () => { observer.disconnect(); clearTimeout(timer); };
  }, [enabled]);
  return tick;
}

export default function GuidePanel() {
  const guide = useGuide();
  const navigate = useNavigate();
  const { pageKey, steps, active, nextPage } = guide;
  useDomTick(steps.length > 0);
  const present = steps.map((step, index) => index === active || isVisible(step.target));
  const visible = present.map((ok, index) => ok ? index : -1).filter(index => index >= 0);
  const isFirst = active === visible[0];
  const isLast = active === visible.at(-1);
  const [query, setQuery] = useState('');
  const terms = GLOSSARY.filter(([, title, text]) => `${title} ${text}`.toLowerCase().includes(query.trim().toLowerCase()));
  const activeRef = useRef(null);
  const nextRef = useRef(null);

  useEffect(() => {
    document.documentElement.classList.add('has-guide-panel');
    return () => document.documentElement.classList.remove('has-guide-panel');
  }, []);
  useEffect(() => {
    if (active == null) return;
    activeRef.current?.scrollIntoView({ block: 'nearest' });
    nextRef.current?.focus({ preventScroll: true });
  }, [active]);

  const nextButton = !isLast ? <button type="button" ref={nextRef} className="guide-btn is-dark" onClick={guide.next}>Tiếp<ArrowRight size={15} /></button>
    : nextPage ? <button type="button" ref={nextRef} className="guide-btn is-primary" onClick={guide.goNextPage}>Sang {PAGE_TITLES[nextPage]}<ArrowRight size={15} /></button>
      : <button type="button" ref={nextRef} className="guide-btn is-primary" onClick={guide.stop}><Check size={15} />Xong</button>;

  return <aside className={`guide-panel ${active != null ? 'is-guiding' : ''}`} aria-label="Hướng dẫn">
    <header className="guide-panel-head">
      <div><span className="guide-eyebrow">Hướng dẫn</span><h2>{PAGE_TITLES[pageKey] || 'Workspace'}</h2></div>
      <button type="button" className="guide-icon" onClick={guide.closePanel} aria-label="Đóng hướng dẫn"><X size={18} /></button>
    </header>

    <div className="guide-panel-body">
      {steps.length > 0 ? <section aria-label="Các bước trên trang này">
        {active == null && <button type="button" className="guide-start-btn" onClick={guide.start} disabled={!visible.length}><Play size={15} />Xem từng bước trên trang này</button>}
        <ol className="guide-steps">{steps.map((step, index) => {
          const isActive = index === active;
          return <li key={step.target} ref={isActive ? activeRef : null} className={`${isActive ? 'is-active' : ''} ${present[index] ? '' : 'is-missing'}`}>
            <button type="button" className="guide-step" disabled={!present[index]} aria-expanded={isActive} onClick={() => guide.highlight(isActive ? null : index)}>
              <span className="guide-step-num">{index + 1}</span>
              <span className="guide-step-text"><strong>{step.title}</strong>{!present[index] && <small>Hiện khi trang có dữ liệu tương ứng</small>}</span>
            </button>
            {isActive && <div className="guide-step-body" aria-live="polite">
              <p>{step.body}</p>
              {step.tip && <p className="guide-step-tip">{step.tip}</p>}
              <div className="guide-step-nav">
                <button type="button" className="guide-btn" onClick={guide.prev} disabled={isFirst}><ArrowLeft size={15} />Lùi</button>
                <span className="guide-count">{visible.indexOf(index) + 1}/{visible.length}</span>
                {nextButton}
              </div>
            </div>}
          </li>;
        })}</ol>
        {nextPage && active == null && <button type="button" className="guide-next-page" onClick={guide.goNextPage}><span><small>Tiếp theo trong quy trình</small><strong>{PAGE_TITLES[nextPage]}</strong></span><ArrowRight size={17} /></button>}
      </section> : <section><h3 className="guide-section-label">Trên trang này</h3><ul className="guide-tips">{(PAGE_TIPS[pageKey] || PAGE_TIPS.default).map(tip => <li key={tip}>{tip}</li>)}</ul></section>}

      <details className="guide-fold">
        <summary><span>Thuật ngữ</span><ChevronDown size={16} /></summary>
        <input className="guide-search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Tìm thuật ngữ…" aria-label="Tìm thuật ngữ" />
        <dl className="guide-terms">{terms.length ? terms.map(([key, title, text]) => <div key={key}><dt>{title}</dt><dd>{text}</dd></div>) : <p className="guide-muted">Không tìm thấy thuật ngữ.</p>}</dl>
      </details>
    </div>

    <footer className="guide-panel-foot">
      <button type="button" className="guide-link" onClick={() => navigate('/guide')}><BookOpen size={15} />Hướng dẫn đầy đủ</button>
      <span className="guide-muted" title="← → chuyển bước khi đang xem"><kbd>?</kbd> mở/đóng</span>
    </footer>
  </aside>;
}
