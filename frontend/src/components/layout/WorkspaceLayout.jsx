import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useSearchParams } from 'react-router-dom';
import { LayoutGrid, FileText, Users, CircleCheck, ChartNoAxesColumn, Database, Settings, Menu, X, ArrowUpRight, RefreshCw, BookOpen, CircleHelp } from 'lucide-react';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { Brand, Alert, Loading } from '../ui/Primitives.jsx';
import Select from '../ui/Select.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import SettingsModal from '../workspace/SettingsModal.jsx';
import { GuideProvider, useGuide } from '../../guide/GuideContext.jsx';
import UsageTracker from '../workspace/UsageTracker.jsx';

const groups = [
  { title: 'TUYỂN DỤNG', items: [['dashboard', 'Tổng quan', LayoutGrid], ['jds', 'Quản lý JD', FileText], ['candidates', 'Ứng viên', Users], ['approved', 'Hồ sơ đã duyệt', CircleCheck]] },
  { title: 'ĐÁNH GIÁ', items: [['results', 'Kết quả tuyển dụng', ChartNoAxesColumn]] },
  { title: 'TÁI SỬ DỤNG', items: [['pool', 'Kho ứng viên', Database]] },
];

export default function WorkspaceLayout() {
  return <GuideProvider><UsageTracker /><WorkspaceShell /></GuideProvider>;
}

function HelpButton() {
  const { togglePanel, panelOpen, hasUnseen } = useGuide();
  return <button type="button" className={`help-button ${panelOpen ? 'is-open' : ''}`} data-guide="help" onClick={togglePanel} aria-pressed={panelOpen} aria-label="Hướng dẫn"><CircleHelp size={16} /><span>Hướng dẫn</span>{hasUnseen && !panelOpen && <i className="help-button-dot" aria-hidden="true" />}</button>;
}

function WorkspaceShell() {
  const { user, manager } = useAuth();
  // The component mounts only inside the authenticated workspace.
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const workspace = useWorkspace();
  const {
    connected, jobs, job, jobGroups, selectJob, candidates, error, loading, notice,
    settingsOpen, setSettingsOpen, refresh, senderFilter, setSenderFilter,
    senderOptions,
  } = workspace;
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const page = location.pathname.slice(1);
  const baseNavGroups = isHiringManager
    ? [{ title: 'ĐÁNH GIÁ ỨNG VIÊN', items: [['dashboard', 'Tổng quan', LayoutGrid], ['candidates', 'Hồ sơ chuyển tiếp', Users], ['approved', 'Hồ sơ đã duyệt', CircleCheck]] }]
    : manager
    ? [...groups, { title: 'QUẢN TRỊ', items: [['admin/users', 'Đội ngũ & phân quyền', Users]] }]
    : [...groups];
  const navGroups = [...baseNavGroups,
    { title: 'SẢN PHẨM', items: [['usage', 'Mức độ sử dụng', ChartNoAxesColumn]] },
    { title: 'TRỢ GIÚP', items: [['guide', 'Hướng dẫn sử dụng', BookOpen]] }];
  const label = navGroups.flatMap(group => group.items).find(item => item[0] === page)?.[1] || 'Sàng lọc ứng viên';

  useEffect(() => { setMenuOpen(false); window.scrollTo(0, 0); }, [location.pathname]);
  useEffect(() => {
    const sender = params.get('sender');
    if (isHiringManager && sender) setSenderFilter(sender);
  }, [params, isHiringManager, setSenderFilter]);

  function changeJob(id) {
    if (page !== 'results') { selectJob(id); return; }
    const next = new URLSearchParams(params);
    if (id === 'all') next.set('jd', 'all');
    else next.set('jd', id);
    setParams(next, { replace: true });
  }

  function changeSender(value) {
    setSenderFilter(value);
    const next = new URLSearchParams(params);
    next.set('sender', value);
    setParams(next, { replace: true });
  }
  const navigationParams = new URLSearchParams();
  if (job) navigationParams.set('jd', job.id);
  if (isHiringManager) navigationParams.set('sender', senderFilter);
  const search = navigationParams.size ? `?${navigationParams}` : '';
  const jobOptions = isHiringManager
    ? [
        { value: 'all', label: 'Hiện tất cả đợt tuyển' },
        ...(jobGroups || []).map(g => ({ value: g.id, label: g.label })),
      ]
    : page === 'results'
    ? [{ value: 'all', label: 'Tất cả đợt tuyển' }, ...jobs.map(item => ({ value: item.id, label: item.label || item.title }))]
    : jobs.length ? jobs.map(item => ({ value: item.id, label: item.label || item.title })) : [{ value: '', label: connected ? 'Chưa có JD' : 'Chưa tải được JD' }];

  return <div className="workspace"><a href="#workspace-content" className="skip-link">Đến nội dung chính</a>{menuOpen && <button className="sidebar-scrim" onClick={() => setMenuOpen(false)} aria-label="Đóng điều hướng" />}<aside className={`sidebar ${menuOpen ? 'is-open' : ''}`}><div className="sidebar-brand"><Brand /><button className="icon-button mobile-only" onClick={() => setMenuOpen(false)} aria-label="Đóng điều hướng"><X size={20} /></button></div><nav aria-label="Điều hướng chính" data-guide="nav">{navGroups.map(group => <div className="nav-group" key={group.title}><p>{group.title}</p>{group.items.map(([route, title, Icon]) => <NavLink key={route} data-guide={`nav-${route}`} to={`/${route}${route === 'results' || route === 'pool' ? '' : search}`} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}><Icon size={19} strokeWidth={1.6} /><span>{title}</span>{route === 'candidates' && <small>{candidates.length}</small>}</NavLink>)}</div>)}</nav><div className="sidebar-footer"><span className={`mode-label ${connected ? 'live' : 'disconnected'}`}><i />{connected ? 'Hệ thống hoạt động' : 'Mất kết nối'}</span><button className="profile" data-guide="profile" onClick={() => setSettingsOpen(true)}><span className="avatar">{isHiringManager ? 'HM' : manager ? 'AD' : 'HR'}</span><span><strong>{user?.full_name || 'Tài khoản'}</strong><small>{isHiringManager ? 'Hiring Manager' : manager ? 'Admin' : 'Recruiter'}</small></span><Settings size={18} /></button></div></aside><div className="workspace-main"><header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-only" onClick={() => setMenuOpen(true)} aria-label="Mở điều hướng"><Menu size={20} /></button><span>Workspace</span><span>/</span><strong>{label}</strong></div><div className="topbar-actions"><HelpButton /><span className="saved-state"><i />{connected ? 'Đã đồng bộ' : 'Mất kết nối'}</span><button className="icon-button" onClick={refresh} aria-label="Làm mới dữ liệu"><RefreshCw size={16} /></button><NavLink to="/" className="site-link">Trang chủ <ArrowUpRight size={15} /></NavLink></div></header>{page !== 'dashboard' && page !== 'guide' && <div className="workspace-toolbar"><span className="eyebrow">{isHiringManager ? 'HIRING MANAGER WORKSPACE' : manager ? 'ADMIN WORKSPACE' : 'RECRUITER WORKSPACE'}</span><div className="workspace-toolbar-controls" data-guide="toolbar-filters" style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>{page !== 'jds' && page !== 'pool' && page !== 'results' && (isHiringManager || (page !== 'candidates' && page !== 'approved')) && <label className="job-selector"><span>Đợt tuyển</span><Select value={page === 'results' ? params.get('jd') || 'all' : job?.id || ''} onChange={changeJob} ariaLabel="Chọn đợt tuyển" options={jobOptions} /></label>}{isHiringManager && (page === 'candidates' || page === 'approved') && (<label className="job-selector"><span>Người gửi</span><Select value={senderFilter} onChange={changeSender} ariaLabel="Lọc người gửi" options={senderOptions} /></label>)}</div></div>}<main id="workspace-content" className="workspace-content"><Alert>{error}</Alert>{loading && <Loading />}<Outlet /></main><footer className="workspace-footer"><span>AI gợi ý. Bạn quyết định.</span><span>© 2026 HireBrief. Bảo lưu mọi quyền.</span></footer></div>{notice && <div className="toast" role="status"><CircleCheck size={19} />{notice}</div>}{settingsOpen && <SettingsModal onClose={() => setSettingsOpen(false)} />}</div>;
}
