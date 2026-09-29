# Đối chiếu HTML Recruit Studio với backend

Nguồn đã đọc: `C:\Users\vuanh\Downloads\recruit-studio-app.html`.
Chỉ đọc file tham chiếu, không chỉnh bản trong Downloads.

## Luồng hiện có

HR tạo/chọn JD → chỉnh tiêu chí/trọng số → thêm CV tại máy hoặc link Drive →
xem sàng lọc → đánh dấu pending/approved/review/rejected → xem kho ứng viên →
đối chiếu JD hiện tại → bấm “Đưa vào JD”. Có màn hình so sánh CV cũ/mới và phỏng vấn.

## Lưu trữ thực tế trong HTML

- Dòng 934–946: `save()` ghi trạng thái JSON vào localStorage với key
  `recruit-studio-openai-mock-v1`. Không phải lưu database phía server.
- Dòng 1054: `receiveFiles()` lưu key, name, size, lastModified; không lưu bytes của file,
  không upload file. Phát hiện trùng bằng tên/kích thước/lastModified, không nhận diện ứng viên.
- Dòng 1056–1063: link Drive chỉ được tách ID và lưu URL; tên được giả định là PDF, chưa tải
  file hay kiểm tra MIME/quyền truy cập/nội dung thực tế.
- Dòng 1549, 1591–1597: metadata upload gắn với từng JD và uploadRegistry, được persist qua
  state.jobs. Refresh có thể giữ danh sách tệp nhưng không khôi phục nội dung tệp gốc.
- Dòng 1408: quyết định HR lưu trong records của mock. Dòng 1608–1617 lấy hồ sơ bị rejected
  ở JD khác và nối thêm talentPool mẫu; loại `kind === 'file'` khỏi pool này.
- Dòng 917–922: thông tin nộp lại, confidence nhận diện và cải thiện CV là dữ liệu mẫu.
  Không có ghép ứng viên thật theo email hay so sánh nội dung CV upload.
- Dòng 1622–1632: poolFit dùng aiMatch/backendMatch mẫu theo tên JD, fallback keyword coverage;
  chưa phải gọi bộ chấm backend. Dòng 1646–1650 dùng >=85 và không lọc thời gian upload.
- Dòng 1654–1659: “Đưa vào JD” thêm ID vào danh sách ở client, chưa tạo application trong DB.

## Các điểm cần đồng bộ khi tích hợp

1. Backend hiện chỉ đề xuất **score > 85**, đúng 85 bị loại, đồng thời CV phải được upload
   trong một tháng theo lịch UTC. Chỉ lọc nhóm đề xuất; kho lưu trữ vẫn giữ hồ sơ cũ.
2. Sau khi JD đã parse, gọi `GET /api/v1/jds/{jd_id}/recommendations`. Dùng score/matched/missing
   và thời gian upload server trả về, bỏ aiMatch/backendMatch mẫu và confidence giả lập.
3. CV ở dòng 419/1054 còn cho ảnh; JD ở dòng 378/1559 còn cho DOC/TXT/MD. Cần đổi cả accept,
   validation và nhãn giao diện thành PDF/DOCX. PDF scan-only không được hỗ trợ OCR.
4. Dòng 1556–1568 chưa đọc PDF/DOCX JD, yêu cầu HR dán text; backend cũng chưa có pipeline
   upload/parse JD hoàn chỉnh. Cần triển khai bước này trước khi tự động gọi đề xuất.
5. File thật phải gửi multipart đến upload API. Backend nhận diện candidate bằng email HR
   cung cấp, trả UUID và tự cấp phiên bản; UI không tự suy danh tính từ tên file.
6. UI đang dùng ID như jd-ai, jd-backend, jd-<uuid>, p1; API dùng UUID. Cần giữ mapping ID thật
   từ backend, không chuyển các ID mock trực tiếp vào API.
7. Trạng thái UI rejected → REJECT, approved → SHORTLIST, review → REVIEW; pending là trạng
   thái chờ xử lý cần tách khỏi quyết định tuyển dụng. API cập nhật quyết định HR chưa được nối.
8. “Đưa vào JD” cần endpoint gắn resume đã có vào job sau khi HR chọn; không chỉ sửa poolIds
   hoặc upload lại file cũ. Luồng gắn từ kho không nên gia hạn last_uploaded_at vì không có
   file mới gửi lên. Endpoint riêng này chưa có trong backend hiện tại.
9. Giữ CV cũ cho lịch sử/so sánh, chỉ CV hiện tại xuất hiện trong kho hiện tại và đề xuất.
   Không dùng dữ liệu improvement mẫu để hiển thị như kết quả phân tích thật.

Thay đổi của lượt này: siết ngưỡng đề xuất backend và cập nhật test/tài liệu.
Chưa sửa HTML hoặc nối toàn bộ frontend với API.
