import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';
import { GUIDE_VERSION, PAGE_ROUTES, TOURS, nextPageFor, pageKeyFor, tourKeyFor } from './guideContent.js';
import GuidePanel from './GuidePanel.jsx';
import Highlight from './Highlight.jsx';
import WelcomeModal from './WelcomeModal.jsx';

const GuideContext = createContext(null);
const EMPTY = { welcomeDone: false, panelOpen: false, seen: {} };

// Guide state is a per-browser convenience, so storage failures fall back to defaults.
function load(key) {
  try { return { ...EMPTY, ...JSON.parse(localStorage.getItem(key) || '{}') }; } catch { return { ...EMPTY }; }
}
function save(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* ignore */ }
}
export const isVisible = target => {
  const rect = document.querySelector(target)?.getBoundingClientRect();
  return Boolean(rect && rect.width && rect.height);
};

// The panel is non-modal. While a modal dialog is open everything outside it is
// inert, so the panel and highlight are portalled into that dialog.
function useLayerHost(screen) {
  const [host, setHost] = useState(null);
  useEffect(() => {
    if (!screen) { setHost(null); return undefined; }
    const frame = requestAnimationFrame(() => setHost([...document.querySelectorAll('dialog.modal[open]')].at(-1) || null));
    return () => cancelAnimationFrame(frame);
  }, [screen]);
  return host || document.body;
}

export function GuideProvider({ children }) {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const role = user?.role;
  const storageKey = `hb_guide_v${GUIDE_VERSION}:${user?.id || 'guest'}`;
  const [state, setState] = useState(() => load(storageKey));
  const [welcomeOpen, setWelcomeOpen] = useState(() => !load(storageKey).welcomeDone);
  const [screen, setScreen] = useState(null);
  const [active, setActive] = useState(null);
  // Page key on which to start step 1 automatically once it renders (after "next page" or the welcome).
  const [autoStart, setAutoStart] = useState(null);
  const pageKey = screen || pageKeyFor(location.pathname, location.search, role);
  const stepsKey = screen || tourKeyFor(pageKey, role);
  const steps = useMemo(() => TOURS[stepsKey]?.steps || [], [stepsKey]);
  const nextPage = screen ? null : nextPageFor(pageKey, role);
  const host = useLayerHost(screen);
  const panelOpen = Boolean(state.panelOpen);

  const update = useCallback(change => setState(current => {
    const next = { ...current, ...change(current) };
    save(storageKey, next);
    return next;
  }), [storageKey]);
  // The panel stays open across reloads until the user closes it.
  const setPanelOpen = useCallback(open => update(current => ({ panelOpen: typeof open === 'function' ? open(Boolean(current.panelOpen)) : open })), [update]);

  // Moving to the next visible step skips anchors the current layout does not render.
  const go = useCallback(delta => setActive(current => {
    for (let index = (current ?? -1) + delta; index >= 0 && index < steps.length; index += delta) {
      if (isVisible(steps[index].target)) return index;
    }
    return current;
  }), [steps]);

  useEffect(() => { setActive(null); }, [stepsKey]);

  // Router updates can land a render later than the click, so wait for the target page.
  useEffect(() => {
    if (!autoStart || autoStart !== pageKey || !steps.length) return undefined;
    // A timer (not requestAnimationFrame) so it also runs while the tab is in the background.
    let timer = 0;
    const started = Date.now();
    function tryStart() {
      // Prefer the real first step; fall back to the first visible one if it never renders.
      const index = isVisible(steps[0].target) ? 0 : Date.now() - started > 2500 ? steps.findIndex(item => isVisible(item.target)) : -1;
      if (index >= 0) { setActive(index); setAutoStart(null); return; }
      if (Date.now() - started > 6000) { setAutoStart(null); return; }
      timer = setTimeout(tryStart, 80);
    }
    tryStart();
    return () => clearTimeout(timer);
  }, [autoStart, pageKey, steps]);

  useEffect(() => {
    if (!panelOpen || !stepsKey || state.seen[stepsKey]) return;
    update(current => ({ seen: { ...current.seen, [stepsKey]: true } }));
  }, [panelOpen, stepsKey, state.seen, update]);

  useEffect(() => {
    function onKey(event) {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
      if (typing) return;
      if (event.key === '?') { event.preventDefault(); setPanelOpen(open => !open); return; }
      if (active == null) return;
      if (event.key === 'ArrowRight') { event.preventDefault(); go(1); }
      if (event.key === 'ArrowLeft') { event.preventDefault(); go(-1); }
      // Inside a dialog, Escape belongs to the dialog.
      if (event.key === 'Escape' && !screen) setActive(null);
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [active, screen, go, setPanelOpen]);

  const enterScreen = useCallback(name => setScreen(name), []);
  const leaveScreen = useCallback(name => setScreen(current => current === name ? null : current), []);

  const value = useMemo(() => ({
    role, pageKey, stepsKey, steps, nextPage, panelOpen, active, enterScreen, leaveScreen,
    hasUnseen: Boolean(stepsKey && !state.seen[stepsKey]),
    openPanel: () => setPanelOpen(true),
    closePanel: () => { setPanelOpen(false); setActive(null); },
    togglePanel: () => setPanelOpen(open => !open),
    highlight: index => setActive(index),
    start: () => { setActive(null); go(1); },
    next: () => go(1),
    prev: () => go(-1),
    stop: () => setActive(null),
    goNextPage: () => { if (!nextPage) return; setActive(null); setAutoStart(nextPage); setPanelOpen(true); navigate(PAGE_ROUTES[nextPage]); },
    openWelcome: () => setWelcomeOpen(true),
    resetGuide: () => { update(() => ({ ...EMPTY })); setActive(null); setWelcomeOpen(true); },
  }), [role, pageKey, stepsKey, steps, nextPage, panelOpen, active, enterScreen, leaveScreen, state.seen, setPanelOpen, go, navigate, update]);

  function finishWelcome(openGuide) {
    update(() => ({ welcomeDone: true }));
    setWelcomeOpen(false);
    if (openGuide) { setPanelOpen(true); setAutoStart(pageKey); }
  }

  return <GuideContext.Provider value={value}>
    {children}
    {welcomeOpen && <WelcomeModal role={role} name={user?.full_name} onFinish={finishWelcome} />}
    {panelOpen && createPortal(<GuidePanel />, host)}
    {panelOpen && active != null && createPortal(<Highlight />, host)}
  </GuideContext.Provider>;
}

const fallback = { steps: [], enterScreen() {}, leaveScreen() {}, openPanel() {}, closePanel() {}, togglePanel() {}, highlight() {}, start() {}, next() {}, prev() {}, stop() {}, goNextPage() {}, openWelcome() {}, resetGuide() {} };
export const useGuide = () => useContext(GuideContext) || fallback;

// Lets a modal screen (candidate detail) own the guide while it is open.
export function useGuideScreen(name) {
  const { enterScreen, leaveScreen } = useGuide();
  useEffect(() => { enterScreen(name); return () => leaveScreen(name); }, [name, enterScreen, leaveScreen]);
}
