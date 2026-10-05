# Evaluation Report

> Báo cáo đánh giá chất lượng sản phẩm theo tiêu chí BTC.

---

## 1. Metrics

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Response accuracy | >80% | — | ⏳ |
| Response latency | <3s | — | ⏳ |
| User satisfaction | >4/5 | — | ⏳ |
| Test coverage | >60% | — | ⏳ |

## 2. Test Results

### Unit Tests
```
pytest tests/ -v
# Paste output here
```

### Integration Tests
```
# Mô tả test scenarios và kết quả
```

## 3. User Feedback

| User | Feedback | Rating |
|------|----------|--------|
| [User 1] | [feedback] | [1-5] |
| [User 2] | [feedback] | [1-5] |

## 4. Demo Results

- Ngày demo: [YYYY-MM-DD]
- Người tham gia: [số người]
- Feedback chung: [tóm tắt]
- Issues phát hiện: [danh sách]

## 5. Action Items

- [ ] [Cần cải thiện 1]
- [ ] [Cần cải thiện 2]

## 6. Kiểm tra tính năng học từ quyết định HM — 2026-10-05

Đã sửa luồng ghi nhận lý do có cấu trúc (nhóm lý do, tiêu chí, bằng chứng),
phân quyền tổng hợp, trả cảnh báo qua schema API và xuất file sau khi commit.
Không suy ra lý do từ chối từ gaps của AI; không tự tạo ngưỡng Fit Score.
Gợi ý được giới hạn theo từng job_id và quyền xem hồ sơ, không tự áp dụng sang JD khác.

| Kiểm tra | Kết quả |
| --- | --- |
| Backend: HM insights, screening freshness, matching, batch screening, manager access, direct collaboration, screening API | 60 passed, 8 skipped |
| Frontend: `npm test` | 18 passed |
| Frontend: `npm run build` | Thành công |
| Ruff trên các file backend/test của thay đổi | Passed |
| Migration `013_manager_rejection_reasons.sql` qua `python -m scripts.migrate` | Workspace `recruit_studio` đã cập nhật |
| Xuất snapshot JSON v2 từ database đang cấu hình | Thành công; 0 quyết định HM hợp lệ ở thời điểm kiểm tra |

Lệnh kiểm tra backend đã chạy với Python trong `.venv`:

```powershell
python -m pytest tests/test_services/test_manager_insights.py tests/test_services/test_screening_freshness.py tests/test_services/test_matching_service.py tests/test_services/test_batch_screening.py tests/test_api/test_manager_query_access.py tests/test_api/test_direct_collaboration.py tests/test_api/test_screenings.py tests/test_api/test_manager_insights_access.py -q -p no:cacheprovider
```

Các test mới kiểm tra: không học từ gaps/ghi chú cũ, không trộn JD cùng tên,
lọc quyền truy cập, tránh tự dùng ứng viên làm tiền lệ, xác nhận lý do và lưu nhật ký,
xóa lý do hiện hành khi đổi quyết định, giữ các trường cảnh báo trong phản hồi HTTP,
chỉ xuất sau commit và không xuất khi rollback, bảo toàn file cũ khi ghi file lỗi.

Giới hạn xác minh: 8 test PostgreSQL tích hợp bị skip do chưa có `TEST_DATABASE_URL`;
Docker daemon chưa chạy. Chưa kiểm tra giao diện thủ công trong trình duyệt.
Các test frontend hiện có là test tiện ích; build xác nhận JSX biên dịch được.

File thống nhất hiện hành: `data/recruit_studio/hiring_manager_decisions_summary.json`.
Các file v1 ở thư mục `data/` gốc không còn được đọc; không nhập dữ liệu mẫu vào lịch sử thực tế.
Database là nguồn gốc; JSON là snapshot riêng tư có thể xuất lại.
Hướng dẫn và giới hạn vận hành: [manager-decision-insights.md](../../docs/manager-decision-insights.md).
