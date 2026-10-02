import { useEffect } from 'react';
import LandingNav from '../components/landing/LandingNav.jsx';
import Hero from '../components/landing/Hero.jsx';
import ProductPreview from '../components/landing/ProductPreview.jsx';
import HowItWorks from '../components/landing/HowItWorks.jsx';
import Features from '../components/landing/Features.jsx';
import ClosingSection from '../components/landing/ClosingSection.jsx';
export default function LandingPage() { useEffect(() => { document.title = 'Recruit Studio — Tìm đúng người. Rõ từng quyết định.'; window.scrollTo(0, 0); }, []); return <div className="landing"><LandingNav /><main><Hero /><ProductPreview /><HowItWorks /><Features /><ClosingSection /></main></div>; }
