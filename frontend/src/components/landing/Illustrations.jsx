const INK = '#171717';
const YELLOW = '#f5ff00';
const GREY = '#e4e4df';

export function StepIllustration({ index }) {
  const art = [
    // 01 Chọn JD: tài liệu có tiêu đề vàng và các dòng mô tả
    <g key="jd">
      <rect x="62" y="22" width="116" height="116" rx="12" fill="#fff" stroke={INK} strokeWidth="2" />
      <rect x="80" y="40" width="70" height="12" rx="4" fill={YELLOW} stroke={INK} strokeWidth="1.5" />
      <rect x="80" y="64" width="80" height="6" rx="3" fill={GREY} />
      <rect x="80" y="78" width="66" height="6" rx="3" fill={GREY} />
      <rect x="80" y="92" width="80" height="6" rx="3" fill={GREY} />
      <rect x="80" y="106" width="48" height="6" rx="3" fill={GREY} />
      <circle cx="176" cy="38" r="12" fill={INK} />
      <path d="M170 38 l4 4 l8 -8" fill="none" stroke={YELLOW} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </g>,
    // 02 Thiết lập tiêu chí: ba thanh trọng số
    <g key="criteria">
      {[46, 80, 114].map((y, i) => {
        const knob = [150, 118, 170][i];
        return (
          <g key={y}>
            <rect x="40" y={y} width="160" height="8" rx="4" fill={GREY} />
            <rect x="40" y={y} width={knob - 40} height="8" rx="4" fill={i === 1 ? YELLOW : INK} stroke={INK} strokeWidth="1" />
            <circle cx={knob} cy={y + 4} r="9" fill="#fff" stroke={INK} strokeWidth="2.5" />
          </g>
        );
      })}
    </g>,
    // 03 Thêm CV: các tệp xếp chồng và mũi tên thả xuống khay
    <g key="cv">
      <rect x="70" y="26" width="82" height="62" rx="8" fill="#fff" stroke={INK} strokeWidth="2" transform="rotate(-6 111 57)" />
      <rect x="84" y="34" width="82" height="62" rx="8" fill="#fff" stroke={INK} strokeWidth="2" transform="rotate(4 125 65)" />
      <rect x="92" y="46" width="44" height="6" rx="3" fill={GREY} />
      <rect x="92" y="58" width="56" height="6" rx="3" fill={GREY} />
      <rect x="92" y="70" width="36" height="6" rx="3" fill={GREY} />
      <path d="M120 108 v18" stroke={INK} strokeWidth="2.5" strokeLinecap="round" />
      <path d="M110 118 l10 10 l10 -10" fill="none" stroke={INK} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="66" y="132" width="108" height="10" rx="5" fill={YELLOW} stroke={INK} strokeWidth="1.5" />
    </g>,
    // 04 Sàng lọc & đánh giá: vòng điểm và dấu tick
    <g key="review">
      <rect x="54" y="20" width="132" height="120" rx="14" fill="#fff" stroke={INK} strokeWidth="2" />
      <circle cx="120" cy="80" r="34" fill="none" stroke={GREY} strokeWidth="10" />
      <circle cx="120" cy="80" r="34" fill="none" stroke={YELLOW} strokeWidth="10" strokeLinecap="round" strokeDasharray="160 214" transform="rotate(-90 120 80)" />
      <circle cx="120" cy="80" r="34" fill="none" stroke={INK} strokeWidth="1" opacity="0" />
      <path d="M106 80 l10 10 l18 -20" fill="none" stroke={INK} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="74" y="122" width="92" height="6" rx="3" fill={GREY} />
    </g>,
  ][index];
  return <svg className="step-illus" viewBox="0 0 240 160" role="img" aria-hidden="true">{art}</svg>;
}

export function AboutIllustration() {
  return (
    <svg className="about-illus" viewBox="0 0 480 240" role="img" aria-label="Minh họa đội tuyển dụng cùng xem hồ sơ">
      <rect x="40" y="30" width="400" height="180" rx="22" fill="#f4f4f2" stroke={INK} strokeWidth="2" />
      <rect x="70" y="60" width="200" height="120" rx="14" fill="#fff" stroke={INK} strokeWidth="2" />
      <rect x="92" y="82" width="110" height="10" rx="5" fill={YELLOW} stroke={INK} strokeWidth="1.5" />
      <rect x="92" y="104" width="150" height="7" rx="3.5" fill={GREY} />
      <rect x="92" y="120" width="120" height="7" rx="3.5" fill={GREY} />
      <rect x="92" y="136" width="136" height="7" rx="3.5" fill={GREY} />
      <circle cx="350" cy="90" r="26" fill={INK} />
      <circle cx="350" cy="84" r="9" fill={YELLOW} />
      <path d="M334 110 q16 -14 32 0" fill={YELLOW} stroke={INK} strokeWidth="2" />
      <circle cx="310" cy="150" r="20" fill="#fff" stroke={INK} strokeWidth="2" />
      <circle cx="390" cy="150" r="20" fill={YELLOW} stroke={INK} strokeWidth="2" />
      <circle cx="350" cy="172" r="0" fill="none" />
      <path d="M380 46 l8 8 l14 -14" fill="none" stroke={INK} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
