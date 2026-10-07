import '../../styles/progress.css';

export default function TaskProgress({ label, completed, total, current, failed = 0, active = false }) {
  if (!total) return null;
  const percent = Math.round((Math.min(total, Math.max(0, completed)) / total) * 100);
  return <section className="task-progress" aria-live="polite">
    <div className="task-progress-heading"><strong>{label}</strong><span>{percent}%</span></div>
    <div className={`task-progress-track ${active ? 'is-active' : ''}`} role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}>
      <span style={{ width: `${percent}%` }} />
    </div>
    <p>{completed}/{total} CV đã xử lý{failed ? ` · ${failed} lỗi` : ''}{current ? ` · Đang xử lý: ${current}` : ''}</p>
  </section>;
}
