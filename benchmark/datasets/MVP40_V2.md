# MVP40 v2 — dataset và kết quả tham khảo

Bộ dữ liệu và output của phiên chạy ngày 15/10/2026 được giữ nguyên để tra cứu,
không phải kết quả đánh giá code hiện hành.

- Dataset: `mvp40_8jd_40cv_v2.json`, SHA-256
  `f1ea236eed90b7ff9943d5ff7f0854b1149964b33089f5d699d7757ec9080748`.
- Phiếu duyệt: `MVP40_V2_REVIEW.md`; hồ sơ chấp thuận Dat ngày 15/10 giữ nguyên.
  Đây không phải chứng nhận mọi mục đã được chuyên gia độc lập kiểm tra.
- [Báo cáo](../BAO_CAO_BENCHMARK_MVP40_V2_20261015.md).
- Chi tiết: `../reports/mvp40-v2-20261015/`.
- Journal gốc và output: `../runs/mvp40_v2_gemini_two_projects/`.
- Bản review kết quả: `../runs/mvp40_v2_gemini_two_projects_review_20261015/`.

Protocol v2 ghi 360 đánh giá trên 40 cặp/8 JD; trọng số mặc định là
40% kỹ năng bắt buộc, 25% kinh nghiệm, 10% học vấn, 10% ưu tiên/dự án,
15% chứng chỉ/ngoại ngữ. Đọc cùng giới hạn, coverage, khoảng điểm và phiên bản
code/model được ghi trong báo cáo; không dùng số liệu đó làm kết quả của v3.

Bộ benchmark hiện hành: [MVP40 v3](MVP40_V3.md), với generator, phiếu duyệt và
thư mục kết quả riêng. Không nối tiếp output v2 bằng runtime hiện tại, không
đổi nhãn hoặc điểm đã ghi để khớp bộ đáp án mới. Runner live hiện hành chỉ nhận
dataset v3 để tránh trộn protocol; dataset v2 vẫn có thể validate offline.
