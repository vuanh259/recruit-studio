import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { trackUsage, usageEnabled } from '../../services/usage.js';

export default function UsageTracker() {
  const { pathname } = useLocation();
  useEffect(() => {
    void trackUsage('page_view');
    let lastActivity = Date.now();
    let seconds = 0;
    const activity = () => { lastActivity = Date.now(); };
    const flush = () => { if (seconds) { void trackUsage('active_time', seconds); seconds = 0; } };
    const visibility = () => { flush(); lastActivity = 0; };
    const consent = () => { seconds = 0; lastActivity = Date.now(); if (usageEnabled()) void trackUsage('page_view'); };
    for (const name of ['pointerdown', 'pointermove', 'keydown', 'scroll']) window.addEventListener(name, activity, { passive: true });
    document.addEventListener('visibilitychange', visibility);
    window.addEventListener('usage-consent', consent);
    const timer = setInterval(() => {
      if (usageEnabled() && document.visibilityState === 'visible' && Date.now() - lastActivity < 60000) seconds += 1;
      if (seconds >= 30) flush();
    }, 1000);
    return () => {
      clearInterval(timer); flush();
      for (const name of ['pointerdown', 'pointermove', 'keydown', 'scroll']) window.removeEventListener(name, activity);
      document.removeEventListener('visibilitychange', visibility);
      window.removeEventListener('usage-consent', consent);
    };
  }, [pathname]);
  return null;
}
