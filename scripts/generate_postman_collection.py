"""
Script to generate the complete Postman Collection v2.1.0 JSON
for Recruit Studio (Team P-104 - VinUni AI20K).
"""

import json
import os
import uuid

def create_postman_collection():
    collection = {
        "info": {
            "_postman_id": str(uuid.uuid4()),
            "name": "Recruit Studio API — Team P-104",
            "description": "Bộ sưu tập Postman đầy đủ 25+ Endpoints cho hệ thống Recruit Studio (VinUni AI20K). Hỗ trợ sẵn các biến môi trường baseUrl, hrToken, mẫu JSON request và form-data.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "variable": [
            {
                "key": "baseUrl",
                "value": "http://127.0.0.1:8000/api/v1",
                "type": "string"
            },
            {
                "key": "hrToken",
                "value": "your_hr_api_token_at_least_32_characters",
                "type": "string"
            },
            {
                "key": "jobId",
                "value": "11111111-1111-1111-1111-111111111111",
                "type": "string"
            },
            {
                "key": "applicationId",
                "value": "c3a5b678-1234-5678-abcd-0123456789ab",
                "type": "string"
            },
            {
                "key": "resumeId",
                "value": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                "type": "string"
            },
            {
                "key": "evaluationId",
                "value": "e1234567-1234-5678-abcd-0123456789ab",
                "type": "string"
            },
            {
                "key": "criterionKey",
                "value": "hung_aws",
                "type": "string"
            },
            {
                "key": "driveFileId",
                "value": "1gHI987abcXYZ_drive_id",
                "type": "string"
            }
        ],
        "item": []
    }

    def auth_header():
        return {
            "key": "Authorization",
            "value": "Bearer {{hrToken}}",
            "type": "text"
        }

    # -------------------------------------------------------------
    # 1. Jobs & JDs
    # -------------------------------------------------------------
    jobs_folder = {
        "name": "1. Jobs & JDs",
        "item": [
            {
                "name": "1.1 Danh sách Jobs",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/jobs",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs"]
                    },
                    "description": "Lấy danh sách tất cả các Jobs kèm số lượng hồ sơ theo từng trạng thái."
                }
            },
            {
                "name": "1.2 Tạo mới Job (Text) [Auth]",
                "request": {
                    "method": "POST",
                    "header": [
                        auth_header(),
                        {"key": "Content-Type", "value": "application/json", "type": "text"}
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "title": "Senior AI / Machine Learning Engineer",
                            "department": "Khối Công Nghệ",
                            "hiring_manager": "Nguyễn Văn Tuấn",
                            "body": "- Thành thạo Python, PyTorch, LangChain, Qdrant Vector DB\n- Kinh nghiệm triển khai RAG production trên AWS ECS / EKS\n- Tối thiểu 3 năm kinh nghiệm thực chiến",
                            "status": "OPEN"
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs"]
                    },
                    "description": "Tạo Job mới bằng text mô tả. Yêu cầu Bearer Token."
                }
            },
            {
                "name": "1.3 Tạo Job bằng Upload Tệp JD (PDF/DOCX) [Auth]",
                "request": {
                    "method": "POST",
                    "header": [auth_header()],
                    "body": {
                        "mode": "formdata",
                        "formdata": [
                            {"key": "title", "value": "Senior Backend Engineer (Go/Python)", "type": "text"},
                            {"key": "file", "type": "file", "src": ""}
                        ]
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/upload",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "upload"]
                    },
                    "description": "Tạo Job trực tiếp từ file PDF hoặc DOCX tải lên."
                }
            },
            {
                "name": "1.4 Phân tích JD nháp bằng AI (Analyze Draft)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "body": "Tuyển AI Engineer thành thạo Python, LangChain, Qdrant, Docker, Kubernetes. Kinh nghiệm 2-4 năm."
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/analyze-draft",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "analyze-draft"]
                    },
                    "description": "AI trích xuất kỹ năng bắt buộc, kinh nghiệm và kỹ năng bổ trợ từ text nháp."
                }
            },
            {
                "name": "1.5 Chi tiết Job & JD",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}"]
                    },
                    "description": "Xem chi tiết một Job kèm nội dung JD phiên bản mới nhất."
                }
            },
            {
                "name": "1.6 Cập nhật thông tin Job & Nội dung JD",
                "request": {
                    "method": "PUT",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "title": "Lead AI / ML Engineer",
                            "department": "Khối Công Nghệ",
                            "hiring_manager": "Nguyễn Văn Tuấn",
                            "body": "- Thành thạo Python, PyTorch, LangChain, Qdrant Vector DB\n- Kinh nghiệm triển khai RAG production trên AWS ECS / EKS\n- Tối thiểu 5 năm kinh nghiệm thực chiến",
                            "status": "OPEN"
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}"]
                    },
                    "description": "Cập nhật Job. Tự động nâng phiên bản JD version + 1 nếu nội dung đổi."
                }
            },
            {
                "name": "1.7 Đổi trạng thái Job (Status)",
                "request": {
                    "method": "PATCH",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({"status": "PAUSED"}, indent=2)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/status",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "status"]
                    },
                    "description": "Chuyển trạng thái Job: DRAFT, OPEN, PAUSED, CLOSED."
                }
            },
            {
                "name": "1.8 Cấu hình trọng số chấm điểm (Weights)",
                "request": {
                    "method": "PUT",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "required_skills": 0.40,
                            "relevant_experience": 0.25,
                            "education": 0.10,
                            "preferred_projects": 0.10,
                            "certifications": 0.15
                        }, indent=2)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/weights",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "weights"]
                    },
                    "description": "Cấu hình trọng số 4 nhóm tiêu chí (bắt buộc tổng = 1.0)."
                }
            },
            {
                "name": "1.9 Phân tích lại JD của Job đã lưu",
                "request": {
                    "method": "POST",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/analyze",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "analyze"]
                    },
                    "description": "Kích hoạt AI phân tích lại nội dung JD đã lưu của Job."
                }
            },
            {
                "name": "1.10 Xác nhận danh sách tiêu chí chốt (Confirm Criteria)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "required_skills": ["Python", "PyTorch", "LangChain", "Qdrant"],
                            "preferred_skills": ["AWS ECS", "Docker", "Kubernetes"],
                            "experience_requirements": ["Tối thiểu 3 năm kinh nghiệm AI/ML"],
                            "education_requirements": ["Cử nhân Công nghệ Thông tin hoặc liên quan"]
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/criteria",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "criteria"]
                    },
                    "description": "Lưu các tiêu chí đánh giá chính thức cho Job sau khi HR rà soát."
                }
            }
        ]
    }
    collection["item"].append(jobs_folder)

    # -------------------------------------------------------------
    # 2. Resumes & Uploads
    # -------------------------------------------------------------
    resumes_folder = {
        "name": "2. Resumes & Uploads",
        "item": [
            {
                "name": "2.1 Upload CV ứng viên (PDF/DOCX)",
                "request": {
                    "method": "POST",
                    "header": [],
                    "body": {
                        "mode": "formdata",
                        "formdata": [
                            {"key": "candidate_name", "value": "Trần Quốc Hùng", "type": "text"},
                            {"key": "candidate_email", "value": "hung.tran@example.com", "type": "text"},
                            {"key": "job_id", "value": "{{jobId}}", "type": "text"},
                            {"key": "file", "type": "file", "src": ""}
                        ]
                    },
                    "url": {
                        "raw": "{{baseUrl}}/resumes/upload",
                        "host": ["{{baseUrl}}"],
                        "path": ["resumes", "upload"]
                    },
                    "description": "Upload file CV. Tự động kiểm tra trùng lặp SHA256 và lưu lên Google Drive."
                }
            },
            {
                "name": "2.2 Import CV từ Link Google Drive",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "candidate_name": "Nguyễn Văn Nam",
                            "candidate_email": "nam.nguyen@example.com",
                            "job_id": "{{jobId}}",
                            "url": "https://drive.google.com/file/d/1abcXYZ123_sample/view"
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/resumes/import-drive",
                        "host": ["{{baseUrl}}"],
                        "path": ["resumes", "import-drive"]
                    },
                    "description": "Import CV từ link Drive chia sẻ công khai."
                }
            },
            {
                "name": "2.3 Stream xem trực tiếp CV từ Google Drive",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/resumes/stream/{{driveFileId}}",
                        "host": ["{{baseUrl}}"],
                        "path": ["resumes", "stream", "{{driveFileId}}"]
                    },
                    "description": "Tải stream nhị phân của CV để hiển thị trong iframe hoặc viewer."
                }
            },
            {
                "name": "2.4 Danh sách CV hiện hành trong Kho (Library)",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/resumes/library?limit=20&offset=0",
                        "host": ["{{baseUrl}}"],
                        "path": ["resumes", "library"],
                        "query": [
                            {"key": "limit", "value": "20"},
                            {"key": "offset", "value": "0"}
                        ]
                    },
                    "description": "Xem các CV hiện hành của tất cả ứng viên."
                }
            },
            {
                "name": "2.5 Kích hoạt trích xuất cấu trúc CV (Process CV)",
                "request": {
                    "method": "POST",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/resumes/{{resumeId}}/process",
                        "host": ["{{baseUrl}}"],
                        "path": ["resumes", "{{resumeId}}", "process"]
                    },
                    "description": "Chạy trích xuất văn bản và cấu trúc thông tin (skills, exp) bằng LLM."
                }
            }
        ]
    }
    collection["item"].append(resumes_folder)

    # -------------------------------------------------------------
    # 3. Candidates & Pipeline
    # -------------------------------------------------------------
    cand_folder = {
        "name": "3. Candidates & Pipeline",
        "item": [
            {
                "name": "3.1 Danh sách ứng viên của Job",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/candidates?status=SHORTLIST&search=Python",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "candidates"],
                        "query": [
                            {"key": "status", "value": "SHORTLIST", "disabled": True},
                            {"key": "search", "value": "Python", "disabled": True}
                        ]
                    },
                    "description": "Lấy pipeline ứng viên nộp vào Job. Hỗ trợ lọc theo trạng thái và tìm kiếm."
                }
            },
            {
                "name": "3.2 Quyết định tuyển dụng của HR (Decision) [Auth]",
                "request": {
                    "method": "POST",
                    "header": [
                        auth_header(),
                        {"key": "Content-Type", "value": "application/json", "type": "text"}
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "status": "SHORTLIST",
                            "reason": "Ứng viên có kiến trúc RAG vững và kinh nghiệm vận hành production thực tế.",
                            "reason_category": "RAG_LLM"
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/decision",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "decision"]
                    },
                    "description": "HR chốt duyệt/từ chối: PENDING, REVIEW, SHORTLIST, REJECT, HIRED. Yêu cầu Bearer Token."
                }
            },
            {
                "name": "3.3 Đưa CV từ kho vào Job mới (Attach Resume)",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "resume_id": "{{resumeId}}"
                        }, indent=2)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/jobs/{{jobId}}/applications",
                        "host": ["{{baseUrl}}"],
                        "path": ["jobs", "{{jobId}}", "applications"]
                    },
                    "description": "Gắn một CV sẵn có trong Talent Pool vào Job mới mà không cần nộp lại."
                }
            }
        ]
    }
    collection["item"].append(cand_folder)

    # -------------------------------------------------------------
    # 4. Screening & Verification
    # -------------------------------------------------------------
    scr_folder = {
        "name": "4. Screening & Verification",
        "item": [
            {
                "name": "4.1 Chạy AI Sàng Lọc Hồ Sơ (Run Screening)",
                "request": {
                    "method": "POST",
                    "header": [
                        {"key": "Idempotency-Key", "value": "11111111-2222-3333-4444-555555555555", "disabled": True}
                    ],
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/screening",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "screening"]
                    },
                    "description": "Kích hoạt AI đối chiếu so khớp CV với JD. Hỗ trợ Idempotency-Key."
                }
            },
            {
                "name": "4.2 Chi tiết Sàng Lọc & Bằng Chứng (Screening Details)",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/screening",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "screening"]
                    },
                    "description": "Lấy chi tiết bảng so khớp song song: fit_score, match/warn/err, trích dẫn evidence quotes và locators."
                }
            },
            {
                "name": "4.3 HR Kiểm Định Tiêu Chí (Human-in-the-loop) [Auth]",
                "request": {
                    "method": "POST",
                    "header": [
                        auth_header(),
                        {"key": "Content-Type", "value": "application/json", "type": "text"}
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "review": "accepted",
                            "note": "Xác nhận ứng viên có đủ kinh nghiệm Kubernetes ở dự án DataFlow."
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/criteria/{{criterionKey}}/review",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "criteria", "{{criterionKey}}", "review"]
                    },
                    "description": "HR duyệt (accepted) hoặc bác bỏ (rejected) nhận định của AI. Ghi audit trail bất biến."
                }
            }
        ]
    }
    collection["item"].append(scr_folder)

    # -------------------------------------------------------------
    # 5. Interviews & Scorecards
    # -------------------------------------------------------------
    int_folder = {
        "name": "5. Interviews & Scorecards",
        "item": [
            {
                "name": "5.1 Lấy danh sách câu hỏi phỏng vấn",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/interviews",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "interviews"]
                    },
                    "description": "Lấy bộ câu hỏi phỏng vấn 3 cấp độ (Level 1, 2, 3)."
                }
            },
            {
                "name": "5.2 AI sinh câu hỏi phỏng vấn 3 cấp độ",
                "request": {
                    "method": "POST",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/interviews/generate",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "interviews", "generate"]
                    },
                    "description": "AI phân tích điểm khuyết (gaps) trong CV để sinh câu hỏi tương ứng."
                }
            },
            {
                "name": "5.3 Sinh câu hỏi biến thể thay thế (Variant)",
                "request": {
                    "method": "POST",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/interviews/{{evaluationId}}/variant",
                        "host": ["{{baseUrl}}"],
                        "path": ["interviews", "{{evaluationId}}", "variant"]
                    },
                    "description": "Sinh câu hỏi thay thế nếu câu hỏi hiện tại không phù hợp."
                }
            },
            {
                "name": "5.4 Chấm điểm câu hỏi phỏng vấn (1–5) [Auth]",
                "request": {
                    "method": "PUT",
                    "header": [
                        auth_header(),
                        {"key": "Content-Type", "value": "application/json", "type": "text"}
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "score": 4,
                            "notes": "Ứng viên trả lời rành mạch về cách debug chỉ số CloudWatch và chiến lược canary rollback."
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/interviews/{{evaluationId}}/score",
                        "host": ["{{baseUrl}}"],
                        "path": ["interviews", "{{evaluationId}}", "score"]
                    },
                    "description": "Người phỏng vấn chấm điểm (1 đến 5). Không thể ghi đè nếu đã chốt."
                }
            },
            {
                "name": "5.5 Tổng hợp bảng điểm Scorecard",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/applications/{{applicationId}}/scorecard",
                        "host": ["{{baseUrl}}"],
                        "path": ["applications", "{{applicationId}}", "scorecard"]
                    },
                    "description": "Tổng hợp điểm trung bình, số câu đã trả lời và đề xuất tuyển dụng."
                }
            }
        ]
    }
    collection["item"].append(int_folder)

    # -------------------------------------------------------------
    # 6. Campaign Analytics
    # -------------------------------------------------------------
    analytics_folder = {
        "name": "6. Campaign Analytics",
        "item": [
            {
                "name": "6.1 Thống kê Phễu Tuyển Dụng & Lý do từ chối",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/analytics/campaign/{{jobId}}",
                        "host": ["{{baseUrl}}"],
                        "path": ["analytics", "campaign", "{{jobId}}"]
                    },
                    "description": "Thống kê số lượng phễu (Applied -> Screened -> Approved -> Interviewed -> Offer Ready) và phân loại lý do từ chối."
                }
            }
        ]
    }
    collection["item"].append(analytics_folder)

    # -------------------------------------------------------------
    # 7. Talent Pool & Recommendations
    # -------------------------------------------------------------
    pool_folder = {
        "name": "7. Talent Pool & Recommendations",
        "item": [
            {
                "name": "7.1 Tra cứu Kho Tài Năng (Talent Pool)",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/talent-pool?search=Python",
                        "host": ["{{baseUrl}}"],
                        "path": ["talent-pool"],
                        "query": [{"key": "search", "value": "Python", "disabled": True}]
                    },
                    "description": "Xem danh sách hồ sơ trong kho tài năng kèm điểm fit và gợi ý nộp lại."
                }
            },
            {
                "name": "7.2 Tái Đề Xuất Ứng Viên cho JD (> 85%)",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/jds/{{jobId}}/recommendations?min_score=85&limit=50",
                        "host": ["{{baseUrl}}"],
                        "path": ["jds", "{{jobId}}", "recommendations"],
                        "query": [
                            {"key": "min_score", "value": "85"},
                            {"key": "limit", "value": "50"}
                        ]
                    },
                    "description": "Tự động quét các hồ sơ bị reject trong vòng 1 tháng gần nhất có độ khớp > 85% với JD này."
                }
            }
        ]
    }
    collection["item"].append(pool_folder)

    # -------------------------------------------------------------
    # 8. AI Agent & System
    # -------------------------------------------------------------
    sys_folder = {
        "name": "8. AI Agent & System",
        "item": [
            {
                "name": "8.1 Chat với LangGraph AI Agent",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json", "type": "text"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps({
                            "message": "Hãy phân tích nhanh 3 tiêu chí quan trọng nhất khi tuyển dụng vị trí Senior AI Engineer."
                        }, indent=2, ensure_ascii=False)
                    },
                    "url": {
                        "raw": "{{baseUrl}}/chat",
                        "host": ["{{baseUrl}}"],
                        "path": ["chat"]
                    },
                    "description": "Hỏi đáp tương tác trực tiếp với AI Agent của Recruit Studio."
                }
            },
            {
                "name": "8.2 Trạng thái AI Agent (Status)",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "{{baseUrl}}/status",
                        "host": ["{{baseUrl}}"],
                        "path": ["status"]
                    },
                    "description": "Kiểm tra phiên bản và trạng thái sẵn sàng của AI Agent."
                }
            },
            {
                "name": "8.3 Health Check Hệ Thống",
                "request": {
                    "method": "GET",
                    "header": [],
                    "url": {
                        "raw": "http://127.0.0.1:8000/health",
                        "protocol": "http",
                        "host": ["127", "0", "0", "1"],
                        "port": "8000",
                        "path": ["health"]
                    },
                    "description": "Kiểm tra xem FastAPI Backend Server có đang hoạt động không."
                }
            }
        ]
    }
    collection["item"].append(sys_folder)

    return collection

if __name__ == "__main__":
    col = create_postman_collection()
    out1 = "E:/VinUni20K/P-104/docs/Recruit_Studio.postman_collection.json"
    out2 = "C:/Users/vuanh/Downloads/Recruit_Studio.postman_collection.json"
    
    with open(out1, "w", encoding="utf-8") as f:
        json.dump(col, f, indent=2, ensure_ascii=False)
    with open(out2, "w", encoding="utf-8") as f:
        json.dump(col, f, indent=2, ensure_ascii=False)
        
    print(f"Collection created at: {out1}")
    print(f"Collection created at: {out2}")
