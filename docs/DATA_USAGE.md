# Dữ liệu được phép dùng trong lab

Chỉ dùng ảnh trong `data/images/`. Manifest gốc `data/manifests/images.jsonl` mô tả ảnh demo/calibration. Sau khi cài gói, dùng `work/images.jsonl` để chạy checker cho cả phần bài làm.

- Giấy phép: CC BY-NC-SA 4.0, SVIRO / DFKI. Chi tiết ở `data/licenses/SVIRO.md`.
- Ảnh là render cabin, không phải hành khách thật. Không đăng ảnh lên dịch vụ ngoài nếu buổi học chưa cho phép, kể cả khi ảnh là tổng hợp: giữ dữ liệu trong máy lab.
- Không có nhãn tuổi, ghế hay dây trong manifest học viên. Tên tệp chỉ ghi mã ca và số thứ tự ảnh, ví dụ `d22_wa01.jpg` hoặc `d22_wb01.jpg`.
- Ảnh bài làm không có sẵn trong repo dùng chung. Mỗi lớp nhận một zip. Cách copy nằm ở `STUDENT_LAB.md`. `work_noisy.xml` là nhãn khởi tạo có lỗi trên 10 ảnh, không phải đáp án và không phải file nộp.
- Đáp án calibration và bài làm nằm ở repo coach, không copy vào repo này.
