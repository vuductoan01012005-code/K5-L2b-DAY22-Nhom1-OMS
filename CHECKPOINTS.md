# Checkpoints Day 22 OMS

Các mốc tính từ lúc nhóm bắt đầu làm bài. Xem [trình tự thao tác](STUDENT_LAB.md) và [rubric](RUBRIC.md).

## CP1 — Setup và calibration, 0–45 phút

- **Mục tiêu** · Thống nhất seat map, nhãn và trường hợp cần review.
- **Cần làm** · Fork, tạo môi trường và cài đúng gói ca. Xem 4 ảnh [calibration](STUDENT_LAB.md#calibration-không-nộp), ghi nháp nhận định và đối chiếu guideline. Tạo hai task CVAT cho ảnh bài làm.
- **Sản phẩm** · Ghi chú calibration dùng trong nhóm. Task OMS có prelabel và 4 job. Task Pose có 8 ảnh đúng phạm vi, chia thành 2 job.
- **Tự kiểm** · Chạy preflight, kiểm tiền tố ảnh đúng ca, mở ảnh số 11 để kiểm prelabel và thử quyền sửa job, quyền export task.

## CP2 — Gán lần đầu, 45–150 phút

- **Mục tiêu** · Gán đúng lớp, thuộc tính và các điểm nhìn thấy của từng người đủ scope.
- **Cần làm** · Gán OMS và pose song song. Gán độc lập lần hai theo danh sách trong đề.
- **Sản phẩm** · Hai XML trong `exports/before/` và bản gán độc lập để reviewer đối chiếu.
- **Tự kiểm** · OMS có 20 ảnh. Pose có 8 ảnh đúng danh sách và mỗi skeleton đã vẽ có đủ 17 ID.

## CP3 — Review và xuất bản cuối, 150–210 phút

- **Mục tiêu** · Giải quyết bất đồng và ghi lý do cho các ca chưa đủ căn cứ.
- **Cần làm** · Điền phiếu QC, ghi review log, xuất bản sau sửa, chạy checker và so sánh hai lượt.
- **Sản phẩm** · Hai XML trong `exports/after/`, `qc/qc_form.csv` và `qc/review_log.csv`.
- **Tự kiểm** · Bản cuối qua schema. Đối chiếu lỗi và cảnh báo với ảnh gốc trước khi đưa ra quyết định.

## CP4 — Bàn giao, 210–240 phút

- **Mục tiêu** · Coach lấy được đúng bản nhóm nộp và xem lại được bằng chứng.
- **Cần làm** · Hoàn tất báo cáo, chạy `strip-metadata` và `verify-submission`, tạo tag và nộp theo [SUBMISSION.md](SUBMISSION.md).
- **Sản phẩm** · Fork public chứa commit gắn tag `day22-submission` và báo cáo của toàn nhóm.
- **Tự kiểm** · Mở tag khi chưa đăng nhập GitHub để đối chiếu danh sách tệp.
