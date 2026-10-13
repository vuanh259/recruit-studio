import { ArrowUpRight, Search, LoaderCircle, AlertCircle, FolderOpen } from 'lucide-react';
import { Link } from 'react-router-dom';
import hireBriefLight from '../../assets/brand/hirebrief-light.png';
import hireBriefDark from '../../assets/brand/hirebrief-dark.png';
import { initials, scoreLabel } from '../../utils/format.js';
import { candidateStatus } from '../../utils/candidateStatus.js';

export function Brand({ light = false, onClick }) { return <Link to="/" onClick={onClick} className={`brand ${light ? 'on-dark' : ''}`} aria-label="HireBrief — Trang chủ"><img className="brand-logo brand-logo-light" src={hireBriefLight} alt="HireBrief" /><img className="brand-logo brand-logo-dark" src={hireBriefDark} alt="" aria-hidden="true" /></Link>; }
export function Button({ children, variant = 'default', busy = false, className = '', ...props }) { return <button className={`button ${variant} ${className}`} disabled={busy || props.disabled} {...props}>{busy && <LoaderCircle className="spin" size={16} />}{children}</button>; }
export function LinkButton({ to, children, variant = 'primary', ...props }) { return <Link to={to} className={`button ${variant}`} {...props}>{children}</Link>; }
export function Arrow() { return <ArrowUpRight size={18} strokeWidth={1.8} />; }
const statuses = { OPEN: ['Đang tuyển', 'green'], DRAFT: ['Bản nháp', 'neutral'], PAUSED: ['Tạm dừng', 'amber'], CLOSED: ['Đã đóng', 'neutral'], PENDING: ['Chờ xem xét', 'neutral'], SHORTLIST: ['Đã duyệt', 'green'], REJECT: ['Đã loại', 'red'] };
export function Badge({ status, children, tone = 'neutral' }) { const pair = statuses[candidateStatus(status)]; return <span className={`badge ${pair?.[1] || tone}${status ? ' has-dot' : ''}`}>{children || pair?.[0] || status}</span>; }
export function Avatar({ name, size = '' }) { return <span className={`avatar ${size}`} aria-hidden="true">{initials(name)}</span>; }
export function scoreTier(value) { return value == null ? 'none' : value >= 85 ? 'high' : value >= 70 ? 'mid' : 'low'; }
const TIER_TONE = { 'tier-high': 'high', 'tier-interview': 'interview', 'tier-potential': 'mid', 'tier-low': 'low' };
export function Score({ value, tier }) { if (value == null) return <span className="score score-none">Chưa chấm</span>; const tone = TIER_TONE[tier] || scoreTier(value); return <div className={`score score-${tone}`}><strong>{scoreLabel(value)}</strong><span className="score-track"><i style={{ width: `${Math.min(100, Math.max(0, value))}%` }} /></span></div>; }
export function SearchInput({ value, onChange, placeholder = 'Tìm kiếm…' }) { return <div className="search-input"><Search size={17} /><input value={value} onChange={event => onChange(event.target.value)} placeholder={placeholder} aria-label={placeholder} />{value && <button onClick={() => onChange('')} aria-label="Xóa tìm kiếm">×</button>}</div>; }
export function Alert({ children }) { return children ? <div className="alert" role="alert"><AlertCircle size={18} /><span>{children}</span></div> : null; }
export function EmptyState({ title = 'Chưa có dữ liệu', children, action }) { return <div className="empty-state"><FolderOpen size={30} strokeWidth={1.2} /><h3>{title}</h3>{children && <p>{children}</p>}{action}</div>; }
export function Loading() { return <div className="loading" role="status"><LoaderCircle className="spin" size={20} />Đang tải dữ liệu…</div>; }
export function PageHeading({ eyebrow, title, description, children }) { return <div className="page-heading"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{children && <div className="heading-actions">{children}</div>}</div>; }
export function Metrics({ items, guide }) { return <div className="metrics" data-guide={guide}>{items.map(({ label, value }) => <div className="metric" key={label}><strong>{value ?? 0}</strong><span>{label}</span></div>)}</div>; }
