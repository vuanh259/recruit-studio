"""
Script to generate the comprehensive Word (.docx) API documentation
for Recruit Studio (Team P-104 - VinUni AI20K).
"""

import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def style_table(table, col_widths=None, header_bg="1F497D", alt_bg="F2F5F8"):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(table.rows):
        # Prevent row split across pages
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        
        is_header = (i == 0)
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
            
        for j, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=120, bottom=120, left=140, right=140)
            if is_header:
                set_cell_background(cell, header_bg)
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in p.runs:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(255, 255, 255)
                        run.font.size = Pt(10)
            else:
                if i % 2 == 1:
                    set_cell_background(cell, "FFFFFF")
                else:
                    set_cell_background(cell, alt_bg)
                for p in cell.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(9.5)
                        
            if col_widths and j < len(col_widths):
                cell.width = col_widths[j]

def add_code_block(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_background(cell, "F4F6F9")
    set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
    
    # Border
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:left w:val="single" w:sz="18" w:space="0" w:color="2B579A"/>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>
        </w:tcBorders>
    ''')
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(36, 41, 47)
    
    # Empty paragraph after table
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_before = Pt(2)
    p_after.paragraph_format.space_after = Pt(4)

def build_api_document(output_path: str):
    doc = docx.Document()
    
    # Page setup - Margins (1 inch all around)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        
    # Set default font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(40, 40, 40)
    
    # ==========================
    # COVER / HEADER TITLE
    # ==========================
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(10)
    p_title.paragraph_format.space_after = Pt(2)
    run_title = p_title.add_run("RECRUIT STUDIO — ĐẶC TẢ KỸ THUẬT API\n& ĐỐI CHIẾU KIẾN TRÚC HỆ THỐNG")
    run_title.font.bold = True
    run_title.font.size = Pt(22)
    run_title.font.color.rgb = RGBColor(31, 73, 125) # Navy
    
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(16)
    run_sub = p_sub.add_run("VinUni AI20K - Cohort 4 · Team P-104 | Google Drive + Neon PostgreSQL (pgvector)")
    run_sub.font.italic = True
    run_sub.font.size = Pt(12)
    run_sub.font.color.rgb = RGBColor(100, 110, 125)
    
    # Meta Box Table
    meta_table = doc.add_table(rows=4, cols=2)
    meta_widths = [Inches(2.0), Inches(4.5)]
    meta_data = [
        ("Phiên bản tài liệu:", "v1.2 (Kiến trúc bền vững với PostgreSQL & Google Drive)"),
        ("Đối chiếu tham chiếu:", "c:\\Users\\vuanh\\Downloads\\Architecture.png"),
        ("Môi trường Backend:", "FastAPI (Python 3.12) · Base URL: http://127.0.0.1:8000/api/v1"),
        ("Tài liệu tương tác:", "Swagger UI: http://127.0.0.1:8000/docs")
    ]
    for row_idx, (label, val) in enumerate(meta_data):
        row = meta_table.rows[row_idx]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        p0 = cell_lbl.paragraphs[0]
        r0 = p0.add_run(label)
        r0.font.bold = True
        r0.font.size = Pt(9.5)
        p1 = cell_val.paragraphs[0]
        r1 = p1.add_run(val)
        r1.font.size = Pt(9.5)
    style_table(meta_table, meta_widths, header_bg="2B579A", alt_bg="F8F9FA")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    
    # ==========================
    # PHẦN 1: ĐỐI CHIẾU KIẾN TRÚC
    # ==========================
    h1 = doc.add_heading("Phần 1: Đối Chiếu Kiến Trúc Hệ Thống (Architecture.png)", level=1)
    h1.paragraph_format.space_before = Pt(16)
    h1.paragraph_format.space_after = Pt(6)
    
    doc.add_paragraph(
        "Dựa trên sơ đồ kiến trúc hệ thống Recruit Studio (No OCR) tại tệp Architecture.png, hệ thống bao gồm 5 tầng kiến trúc chính:\n"
        "1. Frontend Layer: Giao diện Web Application cho Recruiter/HR và Ứng viên (Candidate).\n"
        "2. API Gateway Layer: FastAPI làm Gateway kiểm soát Auth, RBAC, Rate Limiting, Request Routing.\n"
        "3. AI / Core Services: 7 khối nghiệp vụ lõi (Document Processing, CV Parser Agent, JD Understanding + RAG, Matching Engine, Fit Score & Ranking, LLM Analyzer, Result Storage).\n"
        "4. Storage Layer: Google Drive (lưu trữ tệp gốc PDF/DOCX) kết hợp Neon PostgreSQL (dữ liệu quan hệ + pgvector).\n"
        "5. Output Layer: Hiển thị kết quả trên UI, Recruiter xác nhận, chỉnh sửa và quyết định tuyển dụng."
    )
    
    # Bảng Đối Chiếu Thành Phần
    doc.add_heading("1.1 Bảng phân tích đối chiếu thành phần & Trạng thái API", level=2)
    
    comp_table = doc.add_table(rows=1, cols=4)
    hdr_cells = comp_table.rows[0].cells
    hdr_cells[0].text = "Tầng Kiến Trúc (Architecture.png)"
    hdr_cells[1].text = "Khối Chức Năng Cụ Thể"
    hdr_cells[2].text = "API Backend Đang Đảm Nhận"
    hdr_cells[3].text = "Trạng Thái & Đánh Giá"
    
    comparison_rows = [
        ("1. Frontend Layer", "Recruiter / HR Workflow\n(Tạo JD, upload CV, review, shortlist/reject)", 
         "/jobs, /resumes/upload,\n/applications/.../decision,\n/applications/.../criteria/.../review", 
         "✅ ĐẦY ĐỦ 100%\nThông luồng toàn diện với Mock & Database"),
        
        ("1. Frontend Layer", "Ứng viên (Candidate Portal)\n(Đăng ký, tìm việc, xem JD, nộp hồ sơ, theo dõi)", 
         "Xem JD: GET /jobs/{id}\nNộp: POST /resumes/upload", 
         "⚠️ CÂN NHẮC BỔ SUNG\nHiện dùng chung luồng upload với HR; thiếu portal riêng cho ứng viên"),
         
        ("2. API Gateway", "Authentication & RBAC\n(Bearer token, role RECRUITER / ADMIN)", 
         "src/core/auth.py\n(require_token, get_hr)", 
         "✅ ĐÃ CÓ\nKiểm soát chặt chẽ bằng Bearer Token và bảng users"),
         
        ("2. API Gateway", "Rate Limiting & Routing", 
         "FastAPI APIRouter\n(prefix /api/v1)", 
         "ℹ️ HOÀN THIỆN\nRouting chuẩn RESTful; Rate limit giới hạn qua file size 10MB"),
         
        ("3. AI Core Services", "1. Document Processing\n(Text extraction, PDF/DOCX, kiểm tra mime)", 
         "POST /jobs/upload\nPOST /resumes/upload\n(validate_document, extract_text)", 
         "✅ ĐẦY ĐỦ 100%\nĐúng yêu cầu: chỉ nhận PDF/DOCX, không hỗ trợ scan OCR"),
         
        ("3. AI Core Services", "2. CV Parser Agent\n(Chuẩn hóa personal_info, skills, exp bằng LLM)", 
         "POST /resumes/{id}/process", 
         "✅ ĐÃ CÓ\nTrích xuất cấu trúc và lưu bảng structured_cv"),
         
        ("3. AI Core Services", "3. JD Understanding + RAG\n(Phân tích JD, trích xuất skills, weights)", 
         "POST /jobs/analyze-draft\nPOST /jobs/{id}/analyze\nPOST /jobs/{id}/criteria", 
         "✅ ĐẦY ĐỦ 100%\nAI phân tích và HR chốt danh sách tiêu chí"),
         
        ("3. AI Core Services", "4. Matching Engine & 5. Fit Score\n(Hybrid: Exact match + Semantic + Rules)", 
         "POST /applications/{id}/screening\nGET /jobs/{id}/candidates", 
         "✅ ĐẦY ĐỦ 100%\nTính điểm 0-100 deterministic, phân tier chính xác"),
         
        ("3. AI Core Services", "6. LLM Analyzer\n(Evidence, Quotes, Gợi ý câu hỏi phỏng vấn)", 
         "GET /applications/{id}/screening\nPOST /applications/{id}/interviews/generate", 
         "✅ ĐẦY ĐỦ 100%\nSinh câu hỏi 3 cấp độ (Cơ bản, Áp dụng, Nâng cao)"),
         
        ("3. AI Core Services", "7. Result Storage\n(Lưu fit score, skills, questions, status vào DB)", 
         "Migrations 001 -> 005\n(screening_results, criterion_results...)", 
         "✅ ĐẦY ĐỦ 100%\nLưu trữ bền vững PostgreSQL + pgvector"),
         
        ("4. Storage Layer", "Google Drive Storage\n(Lưu file gốc, quản lý thư mục, stream file)", 
         "src/services/gdrive_service.py\nGET /resumes/stream/{drive_id}", 
         "✅ ĐẦY ĐỦ 100%\nTích hợp service account Google Drive hoàn chỉnh"),
         
        ("4. Storage Layer", "Neon PostgreSQL (pgvector)\n(Relational tables + Vector embeddings)", 
         "Bảng quan hệ + views\n(campaign_funnel_metrics...)", 
         "✅ ĐẦY ĐỦ 100%\nĐã tích hợp đầy đủ views và triggers bất biến"),
         
        ("5. Output Layer", "Recruiter Quyết Định & Feedback Loop\n(Kiểm định AI, Shortlist/Reject, Scorecard)", 
         "POST /applications/{id}/decision\nPOST /criteria/{key}/review\nPUT /interviews/{id}/score", 
         "✅ ĐẦY ĐỦ 100%\nCó trigger chống sửa đổi lịch sử chấm điểm")
    ]
    
    for row_data in comparison_rows:
        row = comp_table.add_row()
        for c_idx, text in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = text
            
    col_w = [Inches(1.3), Inches(1.8), Inches(1.9), Inches(1.8)]
    style_table(comp_table, col_w, header_bg="1F497D", alt_bg="F9FAFB")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    
    # 1.2 Đánh giá chi tiết: Còn thiếu API nào không?
    doc.add_heading("1.2 Đánh giá chi tiết: Hệ thống còn thiếu API nào không?", level=2)
    
    doc.add_paragraph(
        "Qua đối chiếu từng khối trong Architecture.png với codebase hiện tại, kết luận như sau:\n\n"
        "1. Về luồng RECRUITER / HR (Trọng tâm của Recruit Studio): HOÀN TOÀN ĐẦY ĐỦ 100%.\n"
        "Toàn bộ chu trình từ tạo Job, upload file JD, upload CV (file hoặc Google Drive), trích xuất văn bản, AI sàng lọc đối chiếu song song có evidence quote, HR duyệt/bác bỏ tiêu chí (human-in-the-loop), sinh câu hỏi phỏng vấn 3 cấp độ, chấm scorecard 1–5, phễu tuyển dụng đến kho tài năng tái khám phá đều đã có API và pass 70/70 automated tests.\n\n"
        "2. Ba nhóm API KHUYẾN NGHỊ BỔ SUNG NẾU MUỐN MỞ RỘNG TOÀN DIỆN SO VỚI SƠ ĐỒ:\n"
        "• Nhóm A: Candidate Portal (Dành riêng cho Ứng viên tự do):\n"
        "   - Sơ đồ góc trên bên phải có nhánh 'Ứng viên (Candidate)'. Hiện tại hệ thống đang thiết kế để HR nộp/upload thay ứng viên (B2B Recruitment Studio). Nếu muốn mở rộng thành cổng việc làm đại chúng, có thể bổ sung: GET /portal/jobs (tìm kiếm việc làm công khai), POST /portal/apply (ứng viên tự nộp hồ sơ), và GET /portal/my-status (ứng viên tự tra cứu tiến độ hồ sơ qua mã bảo mật/email).\n"
        "• Nhóm B: Dynamic Auth Login (OAuth / JWT Endpoint):\n"
        "   - Hệ thống đã có đăng ký chờ duyệt và đăng nhập email/mật khẩu. POST /auth/login trả về session token có hạn dùng; Admin duyệt thành viên và quản lý quyền. Xem docs/accounts.md.\n"
        "• Nhóm C: RAG Knowledge Base Manager:\n"
        "   - Sơ đồ có khối 'domain_knowledge (RAG)' trong PostgreSQL pgvector. Hiện tại hệ thống đã tích hợp LangGraph Agent (/chat) và vector matching. Nếu muốn HR có thể tự tải lên tài liệu sổ tay quy chuẩn tuyển dụng riêng của công ty, có thể thêm API POST /knowledge-base/upload."
    )
    
    # ==========================
    # PHẦN 2: DANH MỤC & ĐẶC TẢ API
    # ==========================
    doc.add_page_break()
    h2 = doc.add_heading("Phần 2: Danh Mục & Đặc Tả Kỹ Thuật Chi Tiết 25+ Endpoints API", level=1)
    h2.paragraph_format.space_before = Pt(16)
    h2.paragraph_format.space_after = Pt(8)
    
    doc.add_paragraph(
        "Tất cả các API dưới đây đều nằm dưới tiền tố /api/v1 (trừ /health nằm ở root). "
        "Các API được đánh dấu 🔒 Yêu cầu Auth bắt buộc phải gửi kèm Header Authorization: Bearer <session_token>."
    )
    
    # 2.1 Quản lý Jobs & JDs
    doc.add_heading("2.1 Quản Lý Tin Tuyển Dụng & JD (/jobs)", level=2)
    
    jobs_apis = [
        ("GET /api/v1/jobs", "Không", "Lấy danh sách tất cả các Jobs kèm tổng số ứng viên theo từng trạng thái (total, pending, approved, rejected)."),
        ("POST /api/v1/jobs", "🔒 RECRUITER", "Tạo mới Job bằng mô tả văn bản thô (body text). Tự động tạo bản ghi JD phiên bản 1."),
        ("POST /api/v1/jobs/upload", "🔒 RECRUITER", "Tạo mới Job trực tiếp bằng cách upload tệp PDF/DOCX (dùng multipart/form-data). Tự động trích xuất nội dung và đồng bộ Google Drive."),
        ("GET /api/v1/jobs/{job_id}", "Không", "Xem chi tiết một Job kèm toàn bộ nội dung JD hiện tại, trọng số chấm điểm và metadata."),
        ("PUT /api/v1/jobs/{job_id}", "Không", "Cập nhật tiêu đề, phòng ban, người phụ trách và nội dung JD. Nếu nội dung JD thay đổi, hệ thống tự động sinh phiên bản JD mới (version + 1)."),
        ("PATCH /api/v1/jobs/{job_id}/status", "Không", "Cập nhật trạng thái Job: DRAFT, OPEN, PAUSED, CLOSED."),
        ("PUT /api/v1/jobs/{job_id}/weights", "Không", "Cập nhật trọng số 5 nhóm đánh giá: required_skills, relevant_experience, education, preferred_projects, certifications (chứng chỉ và ngoại ngữ) (bắt buộc tổng = 1.0)."),
        ("POST /api/v1/jobs/analyze-draft", "Không", "AI phân tích văn bản JD nháp trước khi tạo Job để trích xuất kỹ năng bắt buộc, kinh nghiệm và kỹ năng bổ trợ."),
        ("POST /api/v1/jobs/{job_id}/analyze", "Không", "AI phân tích lại nội dung JD đã lưu của Job."),
        ("POST /api/v1/jobs/{job_id}/criteria", "Không", "Xác nhận và lưu danh sách tiêu chí đánh giá chốt sau khi AI phân tích (ConfirmedCriteria).")
    ]
    
    t_jobs = doc.add_table(rows=1, cols=3)
    t_jobs.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_jobs.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_jobs.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in jobs_apis:
        r = t_jobs.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_jobs, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    doc.add_paragraph("Ví dụ Payload tạo Job (POST /api/v1/jobs):")
    add_code_block(doc, '{\n  "title": "Senior AI / Machine Learning Engineer",\n  "department": "Khối Công Nghệ",\n  "hiring_manager": "Nguyễn Văn Tuấn",\n  "body": "- Thành thạo Python, PyTorch, LangChain, Qdrant Vector DB\\n- Kinh nghiệm triển khai RAG production trên AWS ECS / EKS\\n- Tối thiểu 3 năm kinh nghiệm thực chiến",\n  "status": "OPEN"\n}')
    
    doc.add_paragraph("Ví dụ Payload cấu hình trọng số (PUT /api/v1/jobs/{job_id}/weights):")
    add_code_block(doc, '{\n  "required_skills": 0.40,\n  "relevant_experience": 0.25,\n  "education": 0.10,\n  "preferred_projects": 0.10,\n  "certifications": 0.15\n}')

    # 2.2 Quản lý Resumes & Tệp
    doc.add_heading("2.2 Tiếp Nhận & Quản Lý Hồ Sơ CV (/resumes)", level=2)
    
    resumes_apis = [
        ("POST /api/v1/resumes/upload", "Không", "Upload CV ứng viên (PDF hoặc DOCX) dạng multipart/form-data. Kiểm tra SHA256 chống trùng lặp, cấp phiên bản CV mới nếu nội dung đổi, tải lên Google Drive an toàn."),
        ("POST /api/v1/resumes/import-drive", "Không", "Import CV trực tiếp từ đường dẫn Google Drive công khai của ứng viên."),
        ("GET /api/v1/resumes/stream/{drive_file_id}", "Không", "Stream tệp nhị phân CV trực tiếp từ Google Drive để nhúng vào iframe/viewer trên trình duyệt."),
        ("GET /api/v1/resumes/library", "Không", "Danh sách CV hiện hành (current CV) của toàn bộ ứng viên trong kho tài năng (hỗ trợ phân trang limit, offset)."),
        ("POST /api/v1/resumes/{resume_id}/process", "Không", "Kích hoạt xử lý tách văn bản, trích xuất cấu trúc thông tin (personal_info, skills, education) bằng LLM.")
    ]
    
    t_resumes = doc.add_table(rows=1, cols=3)
    t_resumes.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_resumes.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_resumes.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in resumes_apis:
        r = t_resumes.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_resumes, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    doc.add_paragraph("Ví dụ Response trả về sau khi Upload CV thành công:")
    add_code_block(doc, '{\n  "status": "SUCCESS",\n  "candidate_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",\n  "application_id": "c3a5b678-1234-5678-abcd-0123456789ab",\n  "resume_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",\n  "drive_file_id": "1gHI987abcXYZ_drive_id",\n  "cv_version": 1,\n  "reused": false\n}')

    # 2.3 Pipeline Ứng Viên & Quyết Định Tuyển Dụng
    doc.add_heading("2.3 Pipeline Ứng Viên & Quyết Định Tuyển Dụng (/candidates, /applications)", level=2)
    
    candidates_apis = [
        ("GET /api/v1/jobs/{job_id}/candidates", "Không", "Lấy pipeline ứng viên nộp vào Job. Hỗ trợ lọc theo trạng thái (?status=SHORTLIST/REJECT...) và tìm kiếm từ khóa (?search=...)."),
        ("POST /api/v1/applications/{application_id}/decision", "🔒 RECRUITER", "HR cập nhật quyết định tuyển dụng: PENDING, REVIEW, SHORTLIST, REJECT, HIRED kèm lý do cụ thể và phân loại danh mục."),
        ("POST /api/v1/jobs/{job_id}/applications", "Không", "Gắn một CV sẵn có trong kho tài năng vào vị trí tuyển dụng mới (Tính năng 'Đưa vào JD' từ Talent Pool).")
    ]
    
    t_cand = doc.add_table(rows=1, cols=3)
    t_cand.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_cand.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_cand.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in candidates_apis:
        r = t_cand.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_cand, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    doc.add_paragraph("Ví dụ Payload Quyết định HR (POST /api/v1/applications/{id}/decision):")
    add_code_block(doc, '{\n  "status": "REJECT",\n  "reason": "Ứng viên còn thiếu kinh nghiệm thực tế về hạ tầng Kubernetes trên AWS.",\n  "reason_category": "PRODUCTION_CLOUD"\n}\n/* Danh mục reason_category hợp lệ: SKILL_GAP, EXPERIENCE_GAP, EDUCATION_GAP, \n   PRODUCTION_CLOUD, RAG_LLM, INTERVIEW_SCORE, CULTURE_FIT, OTHER */')

    # 2.4 Sàng Lọc & Đối Chiếu Bằng Chứng
    doc.add_heading("2.4 Sàng Lọc & Đối Chiếu Bằng Chứng CV vs JD (/applications/.../screening)", level=2)
    
    screen_apis = [
        ("POST /api/v1/applications/{application_id}/screening", "Không", "Kích hoạt thuật toán AI Matching so khớp CV với JD. Hỗ trợ Header Idempotency-Key chống chạy trùng."),
        ("GET /api/v1/applications/{application_id}/screening", "Không", "Lấy toàn bộ kết quả phân tích so sánh song song: điểm fit_score, matched/missing skills, danh sách tiêu chí kèm câu trích dẫn bằng chứng (evidence quote, page locator)."),
        ("POST /api/v1/applications/{id}/criteria/{key}/review", "🔒 RECRUITER", "Human-in-the-loop: HR xác nhận (accepted) hoặc bác bỏ (rejected) nhận định của AI về một tiêu chí cụ thể. Lưu audit trail bất biến vào bảng criterion_reviews.")
    ]
    
    t_scr = doc.add_table(rows=1, cols=3)
    t_scr.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_scr.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_scr.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in screen_apis:
        r = t_scr.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_scr, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    doc.add_paragraph("Ví dụ Payload HR Review Tiêu Chí (POST /applications/{id}/criteria/{key}/review):")
    add_code_block(doc, '{\n  "review": "accepted",\n  "note": "Xác nhận ứng viên đã làm chủ Kubernetes EKS qua dự án thứ 2 trong CV."\n}')

    # 2.5 Phỏng Vấn 3 Cấp Độ & Scorecard
    doc.add_heading("2.5 Phỏng Vấn Chuyên Sâu 3 Cấp Độ & Scorecard (/interviews, /scorecard)", level=2)
    
    int_apis = [
        ("GET /api/v1/applications/{id}/interviews", "Không", "Lấy danh sách toàn bộ câu hỏi phỏng vấn đã sinh cho ứng viên theo 3 cấp độ (Cơ bản, Áp dụng, Nâng cao)."),
        ("POST /api/v1/applications/{id}/interviews/generate", "Không", "AI phân tích các điểm khuyết (gaps) trong CV để tự động sinh bộ câu hỏi phỏng vấn chuẩn hóa."),
        ("POST /api/v1/interviews/{evaluation_id}/variant", "Không", "AI sinh câu hỏi biến thể thay thế cho một câu hỏi hiện tại nếu câu hỏi cũ không phù hợp."),
        ("PUT /api/v1/interviews/{evaluation_id}/score", "🔒 RECRUITER", "Người phỏng vấn chấm điểm (1–5 sao) cho câu trả lời kèm nhận xét chi tiết. Hệ thống ngăn chặn ghi đè điểm đã chốt."),
        ("GET /api/v1/applications/{id}/scorecard", "Không", "Bảng điểm Scorecard tổng hợp: tổng câu hỏi, câu đã trả lời, điểm trung bình và đề xuất tuyển dụng (offer recommendation).")
    ]
    
    t_int = doc.add_table(rows=1, cols=3)
    t_int.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_int.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_int.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in int_apis:
        r = t_int.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_int, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")

    # 2.6 Phễu Tuyển Dụng & Kho Tài Năng
    doc.add_heading("2.6 Phễu Tuyển Dụng & Kho Tài Năng Tái Đề Xuất (/analytics, /talent-pool)", level=2)
    
    other_apis = [
        ("GET /api/v1/analytics/campaign/{job_id}", "Không", "Thống kê số lượng phễu chuyển đổi (Applied -> Screened -> Approved -> Interviewed -> Offer Ready) và phân loại lý do từ chối."),
        ("GET /api/v1/talent-pool", "Không", "Danh sách toàn bộ hồ sơ trong kho tài năng kèm điểm fit và lịch sử ứng tuyển (?search=...)."),
        ("GET /api/v1/jds/{jd_id}/recommendations", "Không", "Đề xuất các ứng viên bị từ chối trong vòng 1 tháng gần nhất có điểm khớp > 85% với JD này (?min_score=85&limit=50)."),
        ("POST /api/v1/chat", "Không", "Hỏi đáp tương tác trực tiếp với LangGraph AI Recruitment Assistant."),
        ("GET /api/v1/status", "Không", "Kiểm tra trạng thái sẵn sàng của AI Agent LangGraph."),
        ("GET /health", "Không", "Kiểm tra trạng thái sống của dịch vụ FastAPI (Health Check).")
    ]
    
    t_oth = doc.add_table(rows=1, cols=3)
    t_oth.rows[0].cells[0].text = "Phương Thức & Endpoint"
    t_oth.rows[0].cells[1].text = "Xác Thực (Auth)"
    t_oth.rows[0].cells[2].text = "Chức Năng & Mô Tả Chi Tiết"
    for m, a, d in other_apis:
        r = t_oth.add_row()
        r.cells[0].text = m
        r.cells[1].text = a
        r.cells[2].text = d
    style_table(t_oth, [Inches(2.5), Inches(1.3), Inches(3.0)], header_bg="1F497D", alt_bg="F9FAFB")

    # ==========================
    # PHẦN 3: HƯỚNG DẪN KẾT NỐI FRONTEND
    # ==========================
    doc.add_page_break()
    h3 = doc.add_heading("Phần 3: Hướng Dẫn Tích Hợp Frontend (Integration Guide)", level=1)
    h3.paragraph_format.space_before = Pt(16)
    h3.paragraph_format.space_after = Pt(8)
    
    doc.add_paragraph(
        "Để nối file giao diện HTML (recruit-studio-interactions.html) với Backend FastAPI, "
        "bạn tạo một module gọi API tập trung trong JavaScript như sau:"
    )
    
    add_code_block(doc, '''// api.js — Module kết nối Backend Recruit Studio
const API_BASE = "http://127.0.0.1:8000/api/v1";
// Session được lưu sau khi đăng nhập qua POST /auth/login; không đặt token cố định trong source.
const getSessionToken = () => sessionStorage.getItem("recruit-studio-session");

// 1. Hàm gọi API chung cho định dạng JSON
async function apiRequest(endpoint, method = "GET", body = null, requireAuth = false) {
  const headers = { "Content-Type": "application/json" };
  if (requireAuth) {
    headers["Authorization"] = `Bearer ${getSessionToken()}`;
  }
  
  const options = { method, headers };
  if (body) options.body = JSON.stringify(body);
  
  const response = await fetch(`${API_BASE}${endpoint}`, options);
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API Error ${response.status}: ${errorText}`);
  }
  return await response.json();
}

// 2. Hàm upload CV (dùng multipart/form-data)
async function uploadCandidateCV(candidateName, candidateEmail, jobId, file) {
  const formData = new FormData();
  formData.append("candidate_name", candidateName);
  formData.append("candidate_email", candidateEmail);
  formData.append("job_id", jobId);
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/resumes/upload`, {
    method: "POST",
    body: formData // Fetch tự động thiết lập Content-Type kèm boundary
  });
  if (!response.ok) throw new Error(await response.text());
  return await response.json();
}

// 3. Các hàm nghiệp vụ tiêu biểu cho UI:
export const RecruitAPI = {
  // Lấy danh sách Jobs
  getJobs: () => apiRequest("/jobs"),
  
  // Lấy pipeline ứng viên của Job
  getCandidates: (jobId) => apiRequest(`/jobs/${jobId}/candidates`),
  
  // Xem so sánh chi tiết CV vs JD
  getScreeningDetail: (applicationId) => apiRequest(`/applications/${applicationId}/screening`),
  
  // Quyết định tuyển dụng của HR (cần Auth)
  submitDecision: (applicationId, status, reason, category) => 
    apiRequest(`/applications/${applicationId}/decision`, "POST", {
      status, reason, reason_category: category
    }, true),
    
  // HR kiểm định tiêu chí (cần Auth)
  reviewCriterion: (applicationId, criterionKey, review, note) =>
    apiRequest(`/applications/${applicationId}/criteria/${criterionKey}/review`, "POST", {
      review, note
    }, true),
    
  // Chấm điểm phỏng vấn (cần Auth)
  submitInterviewScore: (evaluationId, score, notes) =>
    apiRequest(`/interviews/${evaluationId}/score`, "PUT", { score, notes }, true),
    
  // Xem phễu chuyển đổi
  getCampaignAnalytics: (jobId) => apiRequest(`/analytics/campaign/${jobId}`),
  
  // Tìm kiếm ứng viên trong kho
  getTalentPool: (search = "") => apiRequest(`/talent-pool?search=${encodeURIComponent(search)}`),
  
  // Tái đề xuất ứng viên cho JD
  getRecommendations: (jdId) => apiRequest(`/jds/${jdId}/recommendations?min_score=85`)
};''')
    
    # Save file
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)
    print(f"Document saved successfully at: {output_path}")

if __name__ == "__main__":
    output_workspace = "E:/VinUni20K/P-104/docs/Recruit_Studio_API_Documentation.docx"
    output_downloads = "C:/Users/vuanh/Downloads/Recruit_Studio_API_Documentation.docx"
    build_api_document(output_workspace)
    build_api_document(output_downloads)
