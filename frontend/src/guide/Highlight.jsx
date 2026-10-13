import { useLayoutEffect, useRef } from 'react';
import { useGuide } from './GuideContext.jsx';

const PAD = 6;

// A thin, click-through ring around the active step's element; the explanation
// lives in the docked panel so nothing floats over the page. The ring tracks the
// element every frame and writes styles directly, so it never lags behind.
export default function Highlight() {
  const { steps, active } = useGuide();
  const step = steps[active];
  const ringRef = useRef(null);

  useLayoutEffect(() => {
    const ring = ringRef.current;
    if (!step || !ring) return undefined;
    let element = document.querySelector(step.target);
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    element?.scrollIntoView({ block: 'center', inline: 'nearest', behavior: reduced ? 'auto' : 'smooth' });
    let frame = 0;
    let last = '';
    function track() {
      if (!element?.isConnected) element = document.querySelector(step.target);
      const rect = element?.getBoundingClientRect();
      const key = rect && rect.width && rect.height ? `${Math.round(rect.left)},${Math.round(rect.top)},${Math.round(rect.width)},${Math.round(rect.height)}` : '';
      if (key !== last) {
        last = key;
        ring.hidden = !key;
        if (key) {
          ring.style.transform = `translate(${rect.left - PAD}px, ${rect.top - PAD}px)`;
          ring.style.width = `${rect.width + PAD * 2}px`;
          ring.style.height = `${rect.height + PAD * 2}px`;
        }
      }
      frame = requestAnimationFrame(track);
    }
    ring.hidden = true;
    track();
    return () => cancelAnimationFrame(frame);
  }, [step]);

  if (!step) return null;
  return <div ref={ringRef} key={step.target} className="guide-ring" hidden aria-hidden="true"><span className="guide-ring-badge">{active + 1}</span></div>;
}
