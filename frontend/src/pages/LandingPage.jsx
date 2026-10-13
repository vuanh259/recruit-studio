import { useEffect } from 'react';
import LandingNav from '../components/landing/LandingNav.jsx';
import Hero from '../components/landing/Hero.jsx';
import ProductPreview from '../components/landing/ProductPreview.jsx';
import HowItWorks from '../components/landing/HowItWorks.jsx';
import Features from '../components/landing/Features.jsx';
import ClosingSection from '../components/landing/ClosingSection.jsx';
import AboutSection from '../components/landing/AboutSection.jsx';
import Marquee from '../components/landing/Marquee.jsx';
export default function LandingPage() {
  useEffect(() => {
    document.title = 'HireBrief — Tìm đúng người. Rõ từng quyết định.';
    window.scrollTo(0, 0);
    const targets = document.querySelectorAll('.landing main > section, .landing-footer');
    if (!('IntersectionObserver' in window)) { targets.forEach(el => el.classList.add('is-visible')); return undefined; }
    targets.forEach(el => el.classList.add('reveal'));
    const io = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); io.unobserve(entry.target); }
    }), { threshold: 0.12 });
    targets.forEach(el => io.observe(el));
    return () => io.disconnect();
  }, []);
  return <div className="landing"><div className="landing-bg" aria-hidden="true"><span /><span /><span /></div><LandingNav /><main><Hero /><Marquee /><ProductPreview /><Features /><HowItWorks /><AboutSection /><ClosingSection /></main></div>; }
