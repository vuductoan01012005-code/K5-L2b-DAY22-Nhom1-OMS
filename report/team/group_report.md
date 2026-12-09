# Báo cáo nhóm Day 22 OMS

## 1. Seat map và bộ dữ liệu

Nhóm sử dụng bộ dữ liệu SVIRO để thực hiện bài toán gán nhãn Occupant Monitoring System (OMS).

- **Seat map:** `config/seat_maps/zoe_rear.json`.
- **Dataset:** `class-a-student.zip`, `class-b-student.zip`.
- **Phạm vi OMS:** 20 ảnh, từ `w01` đến `w20`.
- **Phạm vi Pose:** 8 ảnh gồm `w01`, `w03`, `w04`, `w05`, `w08`, `w09`, `w13`, `w20`.
- **Định dạng xuất:** `oms.xml` và `pose.xml`.
- **Giấy phép:** SVIRO (tuân thủ điều kiện sử dụng và attribution của bộ dữ liệu).

Seat map được sử dụng để xác định vị trí ghế và hỗ trợ gán nhãn vị trí người ngồi trong xe.

## 2. Before/after và các ca khó

### 2.1. Quy trình trước và sau chỉnh sửa

Nhóm thực hiện hai lượt annotation:

- **Before:** Sử dụng dữ liệu prelabel ban đầu, kiểm tra và chuẩn hóa annotation.
- **After:** Reviewer kiểm tra, chỉnh sửa nhãn sai, bổ sung nhãn còn thiếu và xử lý các trường hợp không chắc chắn.

Phân công dữ liệu:
- `w01–w10`: Gán nhãn OMS từ ảnh trống.
- `w11–w20`: Kiểm tra và chỉnh sửa OMS từ prelabel.
- Pose được thực hiện trên 8 ảnh thuộc phạm vi phân công.

### 2.2. Các ca khó và cách xử lý

| Trường hợp | Vấn đề | Cách xử lý |
|---|---|---|
| Người bị che khuất | Khó xác định đầy đủ bounding box | Chỉ gán phần cơ thể quan sát được |
| Seatbelt không rõ | Không đủ bằng chứng xác định trạng thái | Sử dụng `unknown`, không tự suy đoán |
| Face bị che khuất | Không xác định rõ phạm vi khuôn mặt | Chỉ gán khi đủ căn cứ |
| Child seat / Infant seat | Khó phân biệt khi vật thể bị che khuất | Reviewer kiểm tra lại hình ảnh |
| Pose thiếu keypoint | Một số điểm cơ thể không quan sát được | Đánh dấu điểm khuất theo quy định |

### 2.3. Quy tắc xử lý Pose

- Skeleton sử dụng 17 keypoints.
- Điểm khuất được đánh dấu `outside=1` theo quy định.
- Ảnh không có người thì không tạo skeleton.
- Chỉ thực hiện Pose trên 8 ảnh thuộc phạm vi yêu cầu.

Các bất đồng giữa hai lượt annotation được ghi trong `qc/review_log.csv`, gồm tên ảnh, mã annotation, nhãn ban đầu, nhãn sau review và lý do chỉnh sửa.

## 3. QC và quyết định bàn giao

Các tài liệu kiểm soát chất lượng:

- Phiếu QC: `qc/qc_form.csv`.
- Review log: `qc/review_log.csv`.
- Manifest bộ dữ liệu: `qc/pack_manifest.jsonl`.

Quy trình QC:
1. Kiểm tra tính đầy đủ của annotation.
2. Kiểm tra nhãn OMS và thuộc tính.
3. Kiểm tra bounding box và các trường hợp bị che khuất.
4. Kiểm tra skeleton Pose và 17 keypoints.
5. Đối chiếu bất đồng giữa hai lượt annotation.
6. Ghi nhận lỗi và kết quả xử lý vào phiếu QC và review log.

**Quyết định bàn giao:** Căn cứ vào kết quả checker, phiếu QC, review log và rubric để xác nhận Release, Hold hoặc Rework.

## 4. Phân công và lệnh chạy lại

### 4.1. Phân công

Chi tiết phân công được lưu tại `TEAM.md`.

| Công việc | Phạm vi |
|---|---|
| OMS annotation | `w01–w10` |
| OMS review / sửa prelabel | `w11–w20` |
| Pose annotation | 8 ảnh theo danh sách yêu cầu |
| QC và kiểm tra | Đối chiếu Before/After, ghi phiếu QC |
| Tổng hợp và bàn giao | Hoàn thiện báo cáo, kiểm tra sản phẩm |

### 4.2. Lệnh chuẩn hóa

```bash
python -m oms_lab normalize --input data/prelabels/work_noisy.xml --manifest work/images.json
python -m oms_lab check --input <annotation.xml> --manifest work/images.json
python -m oms_lab compare --ref <before.xml> --pred <after.xml>
python -m oms_lab strip-metadata
python -m oms_lab verify-submission