const items = ['Đọc JD', 'Thiết lập tiêu chí', 'Đối chiếu bằng chứng', 'Chấm điểm minh bạch', 'Shortlist rõ ràng', 'Recruiter quyết định'];

export default function Marquee() {
  const row = [...items, ...items];
  return <div className="landing-marquee" aria-hidden="true"><div className="marquee-track">{row.map((text, i) => <span key={i}>{text}<i /></span>)}</div></div>;
}
