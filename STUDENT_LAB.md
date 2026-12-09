# Day 22 — Bài lab OMS

Nhóm 4–5 người. Thời gian làm bài 3–4 giờ. Checker báo các vị trí cần xem lại và các lỗi định dạng.

## Bước 0 — Fork và clone

Một thành viên [fork repo đề](https://github.com/VinUni-AI20k/K5-L23-Day22-OMS) cho cả nhóm. Đặt fork public và đặt tên theo [quy ước](SUBMISSION.md#tên-repo-nộp). Chọn **Code → HTTPS** trên trang fork, sao chép URL rồi chạy `git clone URL_FORK` với URL vừa sao chép. Mở thư mục clone và làm [bước cài đặt](README.md#cài-và-kiểm-tra).

## Việc cần nộp

Nộp XML nhãn của 20 ảnh bài làm. Ca sáng có tên ảnh `d22_wa01.jpg`–`d22_wa20.jpg`, ca chiều dùng `d22_wb01.jpg`–`d22_wb20.jpg`. Giữ các tệp demo và calibration đã có trong starter. Chỉ thêm sản phẩm của phần bài làm vào fork, giữ JPEG của gói lớp và mọi tệp calibration làm thêm trên máy.

1. `exports/before/oms.xml` và `exports/before/pose.xml` — export sau lần gán đầu, trước khi reviewer sửa.
2. `exports/after/oms.xml` và `exports/after/pose.xml` — export sau khi đã sửa theo review.
3. `qc/qc_form.csv` — 8 câu QC 4, người kiểm, bằng chứng. Mẫu: `data/templates/qc_form.csv`.
4. `qc/review_log.csv` — từng vấn đề, người kiểm, lý do và trạng thái theo [hướng dẫn nộp](SUBMISSION.md#tệp-cần-có-trong-fork).
5. `report/team/group_report.md` — điền đủ bốn mục trong [mẫu báo cáo nhóm](report/team/group_report.md), kèm bằng chứng và lệnh chạy lại.
6. `TEAM.md`, báo cáo từng thành viên và `qc/pack_manifest.jsonl`. Xem [cây bài nộp](SUBMISSION.md#tệp-cần-có-trong-fork).

OMS và pose là hai file XML, CVAT for images 1.1. `oms.xml` chứa box của cả 20 ảnh. `pose.xml` chỉ chứa 8 ảnh có `pose_required=true`. `work_noisy.xml` là nhãn khởi tạo để sửa, không phải bản nộp.

## Lấy ảnh của lớp

Chạy các lệnh từ gốc fork trong terminal dùng `.venv` theo [hướng dẫn setup](README.md#cài-và-kiểm-tra).

Ca sáng dùng `class-a-student.zip`, ca chiều dùng `class-b-student.zip`. Giải nén ngoài fork. Từ thư mục clone, thay đường dẫn sau bằng thư mục giải nén chứa `data/` rồi chạy lệnh:

```text
python -m oms_lab install-pack --pack "../class-a-student"
```

Lệnh kiểm SHA-256 của 20 ảnh, giữ manifest demo/calibration và tạo `work/images.jsonl` cho checker. Có thể chạy lại với cùng gói. Giữ nguyên tên JPEG và `qc/pack_manifest.jsonl` để checker đối chiếu bốn XML với bộ được phát. Nếu đã cài gói cũ có tên `d22_w01.jpg`, dùng clone sạch và nhận lại gói từ Coach trước khi tạo task.

Các trường `pose_required` và `prelabel` trong manifest cho biết mỗi ảnh cần làm gì.

Seat map: `config/seat_maps/zoe_rear.json`.

Ví dụ, mã ảnh `w01` là `d22_wa01.jpg` cho ca sáng và `d22_wb01.jpg` cho ca chiều.

| Mã ảnh | Việc |
|---|---|
| `d22_c01`–`d22_c04` | Calibration, cả nhóm, không nộp |
| `w01`, `w03`, `w04`, `w05`, `w08`, `w09` | Ảnh trống (`prelabel=none`). Vẽ OMS và pose. |
| `w02`, `w06`, `w07`, `w10` | Ảnh trống. Chỉ OMS, không pose. |
| `w11`, `w12`, `w14`–`w19` | Sửa box trong `work_noisy.xml`. Không pose. |
| `w13`, `w20` | Sửa box trong `work_noisy.xml`, rồi gán pose. |

`w08`, `w11`, `w13`, `w15`, `w17` có người thứ hai gán lại từ ảnh, không mở XML của người thứ nhất cho đến khi cả hai đã export. Reviewer đối chiếu hai bản, chốt vào `exports/after`, ghi bất đồng vào `review_log.csv`.
Gán pose độc lập lần hai trên `w08`, `w13` và `w20`.

Prelabel cố ý có lỗi. Sửa theo ảnh và guideline, không nộp lại nguyên file đó. Không suy ghế từ vị trí x nếu seat map không cho.

Ảnh demo `d22_d01`–`d22_d06` có sẵn trong starter và chỉ dùng để minh họa trên lớp.

## Gợi ý chia việc (nhóm 5)

- Người A: ảnh trống `w01`–`w05`, pose trên `w01`, `w03`, `w04`, `w05`.
- Người B: ảnh trống `w06`–`w10`, pose trên `w08`, `w09`, `w13`, `w20`.
- Người C: sửa OMS trên `w11`–`w20`.
- Người D gán độc lập lần hai trên các ảnh OMS và pose đã chỉ định, rồi bàn giao cho người E.
- Người E: reviewer. Seat map, phiếu QC 4, chạy script, quyết định bàn giao.

## Tạo task CVAT

1. Dùng CVAT do lớp cấp. Thành viên có quyền tạo task hoặc Coach tạo hai task ảnh riêng cho nhóm, chẳng hạn `class-a-Nhom01-OMS` và `class-a-Nhom01-Pose`. Ca chiều thay bằng `class-b`. Chọn các JPEG gốc từ gói đã cài, giữ nguyên tên và kích thước. Task OMS lấy 20 ảnh bài làm. Task Pose lấy 8 ảnh tại mục [Pose](#pose).
2. Ở task OMS, mở **Labels → Raw**, dán nội dung [cvat_oms_labels.json](config/cvat_oms_labels.json) rồi chọn **Done**. Làm tương tự với [cvat_pose_labels.json](config/cvat_pose_labels.json) cho task Pose. Thực hiện trước khi tạo task.
3. Trong **Advanced configuration** lúc tạo task, đặt **Segment size** là 5 cho OMS và 4 cho Pose, **Overlap size** là 0. Sau khi tạo, kiểm thứ tự ảnh. Task OMS có 4 job, mỗi job 5 ảnh. Task Pose có 2 job, mỗi job 4 ảnh. Giao job theo tên ảnh ở phần chia việc. [Cấu hình task CVAT](https://docs.cvat.ai/docs/workspace/tasks-page/)
4. Tại task OMS, dùng **Actions → Upload annotations** với định dạng **CVAT 1.1** và tệp `data/prelabels/work_noisy.xml`. Mở một ảnh trong nhóm `w11`–`w20` để xác nhận box và thuộc tính hiện đúng trước khi gán tiếp. Task Pose bắt đầu với ảnh trống.
5. Gán bằng **Shape**. Sau lần gán đầu và sau khi review, lưu rồi chọn **Actions → Export task dataset → CVAT for images 1.1** ở cấp task. Tắt **Save images** nếu hiện tùy chọn. Lấy `annotations.xml` từ ZIP và lưu đúng tên `oms.xml` hoặc `pose.xml` trong `exports/before/` hoặc `exports/after/`. Làm sạch metadata trước khi nộp theo [hướng dẫn nộp](SUBMISSION.md#kiểm-tra-và-nộp). [Hướng dẫn export của CVAT](https://docs.cvat.ai/docs/dataset_management/export-datasets/)

Nếu workspace dùng CVAT Organization, Coach hoặc người có quyền quản lý giao job theo phạm vi ảnh. Thành viên có vai trò Worker mở job được giao trên trang **Jobs**. Trước khi chia việc, thử quyền sửa bằng tài khoản thành viên và quyền xuất ở cấp task bằng tài khoản trưởng nhóm hoặc Coach. Gán độc lập trong task riêng và giữ hai bản cho reviewer. [Vai trò trong CVAT](https://docs.cvat.ai/docs/account_management/user-roles/)

## Checkpoint

Theo [CHECKPOINTS.md](CHECKPOINTS.md) để kiểm sản phẩm từ lúc cài gói đến lúc nộp.

## Lệnh tự kiểm

```text
python -m oms_lab normalize --input data/prelabels/work_noisy.xml --manifest work/images.jsonl --out work/noisy
python -m oms_lab check --input work/noisy --out reports/noisy --config config/lab.yaml
```

Sau khi có export của nhóm:

```text
python -m oms_lab normalize --input exports/before --manifest work/images.jsonl --out work/before
python -m oms_lab check --input work/before --out reports/before --config config/lab.yaml
python -m oms_lab normalize --input exports/after --manifest work/images.jsonl --out work/after
python -m oms_lab check --input work/after --out reports/after --config config/lab.yaml
python -m oms_lab compare --before reports/before --after reports/after --out reports/compare
```

`check` trả exit 5 nếu còn ERROR và có cờ `--fail-on-confirmed-errors`. REVIEW không tự là lỗi. Hai người lớn cùng ghế là REVIEW; người lớn bế trẻ cũng là REVIEW và có thể bỏ qua nếu ảnh đúng như vậy.

Nếu có `R_CHILD_REVIEW_FLAG`, mở ảnh và kiểm lại nhãn tuổi. Với box xác nhận là trẻ, bật `can_review` trước khi xuất bản cuối.

Khi viết quyết định Release, Hold hoặc Rework, đối chiếu ảnh và ghi bằng chứng trong phiếu QC cùng review log. Coach tính tỷ lệ lỗi box theo gold riêng của ca. [Cách quyết định và tính điểm](RUBRIC.md#release-hold-và-rework)

`scripts/kiem_oms.py` minh họa kiểm dữ liệu COCO. Bài nộp dùng CVAT XML theo [SUBMISSION.md](SUBMISSION.md).

## Calibration (không nộp)

Mở 4 ảnh `d22_c0*` từ starter. Với mỗi ảnh, ghi nháp các lớp quan sát được, mã ghế hợp lệ, nhãn belt và ghế trống nếu có. Đối chiếu guideline, rồi áp dụng các quy ước đó khi gán ảnh bài làm trong CVAT. Giữ ghi chú calibration để nhóm tham khảo.

## Pose

Pose chỉ trên 8 ảnh `w01`, `w03`, `w04`, `w05`, `w08`, `w09`, `w13`, `w20`. Mỗi person đủ điều kiện scope trong guideline có một skeleton 17 điểm, thuộc tính `seat` trùng box của người đó. Áp dụng cùng tiêu chí cho người lớn và trẻ.

Điểm outside không đặt tọa độ giả ở (0, 0) rồi để visible. CVAT vẫn cần một cặp số khi export; cờ `outside=1` mới là trạng thái. Checker bỏ qua tọa độ của điểm outside.

## Rubric

Xem [RUBRIC.md](RUBRIC.md) để đọc cách tính điểm OMS, các mục Coach chấm tay và điểm bonus.

## Câu hỏi khi kẹt

- Script báo `E_SEAT_LAYOUT`: mã ghế không tồn tại trên camera này.
- Script không báo thiếu người. Phải nhìn ảnh. Ghế trẻ trống vẫn cần `child_seat`.
- Không suy ra trẻ bị bỏ quên trong xe từ một ảnh.
