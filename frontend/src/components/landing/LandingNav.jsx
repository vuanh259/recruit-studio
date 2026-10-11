import { useState } from 'react';
import { Menu, X } from 'lucide-react';
import { Brand, LinkButton, Arrow } from '../ui/Primitives.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
export default function LandingNav() {
  const [open, setOpen] = useState(false);
  const { user } = useAuth();
  const scrollToTop = () => window.scrollTo({ top: 0, behavior: 'smooth' });
  return <header className="landing-nav"><Brand light onClick={scrollToTop} /><button className="icon-button mobile-only" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Menu">{open ? <X /> : <Menu />}</button><nav className={open ? 'open' : ''} aria-label="Điều hướng trang chủ"><a href="#features" onClick={() => setOpen(false)}>Tính năng</a><a href="#how-it-works" onClick={() => setOpen(false)}>Cách hoạt động</a><a href="#about" onClick={() => setOpen(false)}>Về chúng tôi</a></nav><div className="landing-nav-actions">{user ? <LinkButton to="/dashboard" variant="outline">{user.full_name || user.email}<Arrow /></LinkButton> : <><LinkButton to="/login" variant="outline">Đăng nhập</LinkButton><LinkButton to="/register">Đăng ký <Arrow /></LinkButton></>}</div></header>;
}
