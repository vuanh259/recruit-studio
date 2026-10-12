"""Export the current Recruit Studio architecture as editable SVG and PNG."""
from html import escape
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "architecture"
W, H = 1800, 1370
parts = []
INK = "#142b49"
MUTED = "#506580"


def rect(x, y, w, h, fill, stroke="none", radius=14):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')


def text(x, y, value, size=18, color=INK, bold=False, anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" '
                 f'font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>')


def lines(x, y, values, size=17, gap=27, color=MUTED):
    for i, value in enumerate(values):
        text(x, y + i * gap, value, size, color)


def arrow(x1, y1, x2, y2, color="#536f98", dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    parts.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="2" fill="none"{dash} marker-end="url(#arrow)"/>')
    if x1 == x2:
        dy = 8 if y2 > y1 else -8
        points = f"{x2},{y2} {x2-4},{y2-dy} {x2+4},{y2-dy}"
    else:
        dx = 8 if x2 > x1 else -8
        points = f"{x2},{y2} {x2-dx},{y2-4} {x2-dx},{y2+4}"
    parts.append(f'<polygon points="{points}" fill="{color}"/>')


def panel(y, h, number, title, subtitle, fill, border):
    rect(24, y, 1752, h, fill, border, 17)
    rect(44, y + 18, 34, 34, INK, radius=10)
    text(61, y + 42, str(number), 20, "#ffffff", True, "middle")
    text(92, y + 40, title, 24, bold=True)
    text(92, y + 67, subtitle, 16, MUTED)


def card(x, y, w, h, title, subtitle, body, accent="#366fca"):
    rect(x, y, w, h, "#ffffff", "#d5dfed", 12)
    rect(x, y, 5, h, accent, radius=2)
    text(x + 20, y + 32, title, 21, accent, True)
    text(x + 20, y + 58, subtitle, 15, MUTED)
    lines(x + 20, y + 92, body, 17, 27)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts.clear()
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    parts.append('<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#536f98"/></marker></defs>')
    rect(0, 0, W, H, "#ffffff", radius=0)
    text(40, 48, "RECRUIT STUDIO", 19, "#366fca", True)
    text(40, 91, "System Architecture · PostgreSQL + AI providers", 36, bold=True)
    text(40, 122, "React · FastAPI · OpenAI hoặc Google · PostgreSQL/pgvector · Supabase hoặc Google Drive", 19, MUTED)
    rect(1375, 37, 385, 69, "#fff3d4", "#e9ca80")
    text(1397, 65, "AI_MODE=live", 22, "#177c58", True)
    text(1397, 91, "AI và dữ liệu thật; cấu hình bắt buộc", 16, "#177c58")

    panel(148, 216, 1, "FRONTEND", "Giao diện phục vụ Admin, Recruiter và Hiring Manager", "#eff6ff", "#bbd5f5")
    card(46, 235, 398, 106, "Recruiter / Admin", "Tạo JD • Upload CV • Xác minh • Duyệt", [], "#366fca")
    text(66, 323, "Đánh giá phỏng vấn và xem kết quả", 17, MUTED)
    card(469, 235, 762, 106, "Recruit Studio Web", "React + Vite • / • frontend/src", [], "#366fca")
    text(489, 323, "JD → hồ sơ ứng viên → screening → shortlist → phỏng vấn", 17, MUTED)
    card(1256, 235, 495, 106, "Candidate Evidence Viewer", "JD · CV · AI explanation", [], "#366fca")
    text(1276, 323, "Dữ liệu tải từ backend có xác thực", 17, MUTED)
    arrow(444, 287, 465, 287)
    arrow(850, 345, 850, 380)

    panel(380, 151, 2, "API / BACKEND ENTRY", "REST API • FastAPI • /api/v1", "#eefaf4", "#b9dfcc")
    rect(477, 399, 1274, 110, "#ffffff", "#b9dfcc")
    text(501, 433, "FastAPI + Pydantic + psycopg2", 23, "#177c58", True)
    text(501, 466, "Bearer session token → kiểm tra phiên / trạng thái / vai trò → validation → service → transaction", 18, MUTED)
    text(501, 491, "Jobs · Resumes · Screening · Matching · Documents / RAG · Interviews · Analytics", 17, MUTED)
    arrow(850, 514, 850, 548)

    panel(548, 365, 3, "CORE SERVICES", "Xử lý tài liệu và đối chiếu bằng provider AI đã cấu hình", "#faf5ff", "#d9c8ed")
    card(46, 637, 325, 247, "01  Document I/O", "PDF / DOCX → văn bản", [
        "• Kiểm tra loại file và dung lượng", "• PyMuPDF / python-docx", "• File gốc → Supabase Storage",
        "• Tải lại để đọc / xử lý CV", "• PDF scan: yêu cầu file có text", "• Theo dõi upload và cleanup"], "#366fca")
    card(392, 637, 325, 247, "02  Parse & RAG", "Structured CV / JD + chunks", [
        "• Chuẩn hóa kỹ năng CV / JD", "• Chia đoạn và tạo embedding", "• Truy xuất pgvector",
        "• Trả lời kèm nguồn tài liệu", "• LLM parser / matching", "• Embedding theo cấu hình"], "#7954b8")
    card(738, 637, 325, 247, "03  Matching", "CV ↔ JD • Fit Score 0–100", [
        "• Exact / alias / semantic", "• Kinh nghiệm và học vấn", "• Trọng số theo JD",
        "• Hành vi: phỏng vấn, không chấm CV", "• Giải thích và bằng chứng", "• Lưu screening vào PostgreSQL"], "#a37114")
    card(1084, 637, 325, 247, "04  Recruiter Workflow", "Recruiter kiểm tra và quyết định", [
        "• Xác minh từng tiêu chí", "• Shortlist / Reject / Pending", "• Câu hỏi phỏng vấn 3 mức",
        "• Lưu điểm 1–5 và ghi chú", "• Scorecard / thống kê", "• Lịch sử quyết định / review"], "#a75072")
    card(1430, 637, 321, 247, "05  AI Provider", "Bắt buộc dùng dịch vụ thật", [
        "LLM: OpenAI hoặc Google", "• Khóa theo AI_PROVIDER", "• LLM phân tích JD / CV",
        "Embedding theo cấu hình", "• Semantic matching", "• Không có mock fallback"], "#177c58")
    for x in (375, 721, 1067):
        arrow(x, 756, x + 12, 756)
    arrow(1428, 756, 1413, 756, dashed=True)

    panel(929, 255, 4, "STORAGE", "PostgreSQL: dữ liệu + vector; file gốc: Supabase/Drive", "#fff9ec", "#ead7a6")
    card(46, 1018, 523, 144, "Supabase Storage", "Bucket theo SUPABASE_BUCKET • thao tác từ backend", [
        "CV / JD gốc (PDF, DOCX) • Upload / đọc / xóa", "ID: supabase:<bucket>:<uuid>"], "#177c58")
    card(646, 1018, 571, 144, "PostgreSQL · Relational", "DATABASE_URL • DATABASE_SCHEMA", [
        "users, jobs, jds, candidates, candidate_resumes", "structured_cv/jd, screening, reviews, interviews"], "#366fca")
    card(1240, 1018, 511, 144, "PostgreSQL · pgvector", "Document knowledge & embeddings", [
        "document_chunks • embedding_models", "chunk_embeddings • domain_knowledge"], "#7954b8")
    parts.append('<path d="M209,884 L209,920 L600,920 L600,1005 L209,1005" fill="none" stroke="#536f98" stroke-width="2"/>')
    arrow(209, 1005, 209, 1013)
    arrow(901, 884, 901, 1013)
    parts.append('<path d="M555,884 L555,902 L1539,902" fill="none" stroke="#536f98" stroke-width="2"/>')
    arrow(1539, 902, 1539, 1013)
    arrow(570, 1091, 640, 1091, dashed=True)
    text(607, 1071, "ID", 15, MUTED, anchor="middle")

    panel(1200, 122, 5, "OUTPUT", "Dữ liệu đọc lại từ backend", "#eff6ff", "#bbd5f5")
    text(479, 1245, "Fit Score + bằng chứng → recruiter duyệt → phỏng vấn → scorecard + analytics", 23, bold=True)
    text(479, 1281, "Lưu hồ sơ, điểm và bằng chứng trên PostgreSQL • Thiếu dịch vụ thật sẽ trả lỗi", 18, MUTED)
    arrow(932, 1164, 932, 1196)
    text(40, 1353, "Phạm vi: web cho Admin / Recruiter / Hiring Manager, tuyển dụng, evidence review, scorecard, analytics và talent pool.", 16, MUTED)
    text(1760, 1353, "01.10.2026", 16, MUTED, anchor="end")
    parts.append("</svg>")
    svg = OUT / "recruit-studio-architecture.svg"
    svg.write_text("\n".join(parts), encoding="utf-8")
    with pymupdf.open(svg) as document:
        document[0].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(OUT / "recruit-studio-architecture.png")
    print("Exported SVG + PNG to docs/architecture")


if __name__ == "__main__":
    main()
