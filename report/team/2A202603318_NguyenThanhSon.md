# Báo cáo cá nhân Day 22 OMS

## Phần việc phụ trách

- Thực hiện gán nhãn và kiểm tra dữ liệu Occupant Monitoring System (OMS).
- Phạm vi OMS: `w01–w10`.
- Phạm vi Pose: `w01`, `w03`, `w04`, `w05`, `w08`, `w09`, `w13`, `w20`.
- Kiểm tra bounding box, nhãn đối tượng và các thuộc tính liên quan.
- Kiểm tra skeleton Pose với 17 keypoints, đảm bảo các điểm khuất được đánh dấu đúng quy định.
- Tham gia chuẩn hóa annotation và kiểm tra chất lượng dữ liệu trước khi bàn giao.

## Đóng góp và kiểm chéo

- Thực hiện annotation và kiểm tra các ảnh thuộc phạm vi được phân công.
- Kiểm tra tính nhất quán giữa dữ liệu Before và After.
- Hỗ trợ kiểm tra nhãn OMS, bounding box và các trường hợp bị che khuất.
- Kiểm chéo kết quả annotation của thành viên khác, phát hiện các trường hợp nhãn chưa chính xác hoặc thiếu thông tin.
- Xử lý trường hợp ảnh không có người: không tạo skeleton Pose.
- Đảm bảo các keypoint không quan sát được được xử lý theo đúng quy định, không tự suy đoán vị trí.

## Bằng chứng

- Seat map: `config/seat_maps/zoe_rear.json`.
- Manifest ảnh: `work/images.json`.
- Dữ liệu prelabel: `data/prelabels/work_noisy.xml`.
- Annotation OMS: `oms.xml`.
- Annotation Pose: `pose.xml`.
- Phiếu QC: `qc/qc_form.csv`.
- Review log: `qc/review_log.csv`.
- Báo cáo nhóm: `report/team/group_report.md`.

Các ảnh thuộc phạm vi thực hiện: `w01–w20` đối với OMS và 8 ảnh được phân công đối với Pose.

Kết quả thực hiện được đối chiếu thông qua annotation XML, kết quả checker và review log.