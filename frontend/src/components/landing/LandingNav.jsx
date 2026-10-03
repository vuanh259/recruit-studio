import { useState } from 'react';
import { Menu, X } from 'lucide-react';
import { Brand, LinkButton, Arrow } from '../ui/Primitives.jsx';
export default function LandingNav() {
  const [open, setOpen] = useState(false);
  return <header className="landing-nav"><Brand /><button className="icon-button mobile-only" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Menu">{open ? <X /> : <Menu />}</button><nav className={open ? 'open' : ''} aria-label="Điều hướng trang chủ"><a href="#solution" onClick={() => setOpen(false)}>Giải pháp</a><a href="#how-it-works" onClick={() => setOpen(false)}>Cách hoạt động</a><a href="#features" onClick={() => setOpen(false)}>Tính năng</a></nav><div className="landing-nav-actions"><LinkButton to="/login" variant="text">Đăng nhập</LinkButton><LinkButton to="/register">Đăng ký <Arrow /></LinkButton></div></header>;
}
