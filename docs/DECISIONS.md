# Quyết định khi dựng lab

Học viên làm theo `STUDENT_LAB.md` và `docs/GUIDELINE.md`. File này ghi vì sao bộ dữ liệu khác plan gốc. Đoạn về gold pose là ghi chú khi chấm, không phải lý do để bỏ mũi, mắt, tai hay bỏ skeleton của trẻ.

Những điểm khác plan 60 ảnh / 24 giờ, và những chỗ schema gốc không nói hết.

## Quy mô (giảng viên yêu cầu 3–4 giờ, nhóm 4–5 người)

Plan gốc: 60 ảnh OMS + 18 pose, hoàn thiện trong 24 giờ. Buổi này thu lại để nhóm làm xong trong một buổi thực hành:

| Tập | Số ảnh | Việc của nhóm |
|---|---:|---|
| Demo giảng viên | 6 | xem, không chấm |
| Calibration | 4 | làm chung, khoảng 25 phút; lời giải chỉ ở repo coach |
| Bài làm OMS | 20 mỗi lớp | 10 ảnh vẽ mới, 10 ảnh sửa prelabel có lỗi |
| Pose 17 | 8 ảnh nằm trong 20 ảnh trên | `w01`, `w03`, `w04`, `w05`, `w08`, `w09`, `w13`, `w20` |
| Gán độc lập lần 2 | 5 OMS và 3 pose | OMS gồm `w08`, `w11`, `w13`, `w15`, `w17`. Pose gồm `w08`, `w13`, `w20`. |
| Hai lớp | 2 bộ, không giao ảnh | `class-a` và `class-b`. Gói gửi sinh viên không có gold |

Các mốc 3–4 giờ giả định nhóm gán OMS, pose và lượt gán độc lập song song. Hai ca dùng cùng thứ tự công việc, nhưng JPEG mang mã ca trong tên để nhận diện đúng bộ khi xuất XML.

## Dữ liệu

- Nguồn: SVIRO RGB Renault Zoe, train, CC BY-NC-SA 4.0. Ảnh render, `capture_kind=synthetic`.
- TICaM thật nằm sau trang đăng nhập. CabNIR / Drive&Act / DriPE không tự xin quyền. ISU ảnh thật không được nhét vào gói học viên.
- Một xe, một camera hàng sau. `S1` và `S2` là `not_present`. Băng sau có ba chỗ: trái ảnh S3, giữa S4, phải ảnh S5. GT middle của các cảnh đã chọn là 0 (không có người giữa), nên S4 để trống chứ không phải ghế không tồn tại.
- Box nguồn nằm hết ở nửa trái hoặc nửa phải (tâm x < 0.35 hoặc > 0.65), nên gold gán S3/S5. Không dùng tâm box làm quy tắc cho học viên.
- Tuổi lấy từ mã GT nguồn (1 hoặc 2 = child, 3 = adult), không đoán bằng chiều cao. Người nguồn là người tổng hợp: `subject_kind=synthetic_person`. Recall trẻ thật = N/A (`real_child_support=0`). Bỏ sót child tổng hợp vẫn là Rework trong lab vì học viên phải gán đúng người trong ảnh.
- Dây an toàn: nguồn không có nhãn belt. Gold để `belt=unknown` và `belt_adjudicated=false`, nên accuracy belt không được tính (không báo 100%). Học viên vẫn phải điền belt theo những gì nhìn thấy và ghi review khi không đủ căn cứ.
- Pose nguồn là xương Unreal (`upperarm`, `hand`, …), không phải 17 điểm của lớp. Gold pose chỉ giữ vai, khuỷu, cổ tay, hông, gối, cổ chân sau khi thử hướng mặt bằng cặp vai. Mũi, mắt, tai không có trong nguồn nên không đưa vào mẫu số PCK. Cờ nguồn `2` = visible; `0` và còn trong khung = occluded; ra ngoài khung = outside. Người sơ sinh hoặc người nghiêng hết vai thường không đủ xương map được, nên gold pose có thể thiếu skeleton đó. Chấm tay, không báo là đã có PCK cho trẻ sơ sinh.
- Ảnh bài làm không nằm trong repo học viên dùng chung. Mỗi lớp một gói `send/class-a` hoặc `send/class-b`. Gold và mã nguồn SVIRO nằm ở `private/<lớp>/gold`, không gửi kèm.

## Schema

- Giữ đúng tên lớp và enum của slide: `person`, `child_seat`, `item`, seat, age, belt, `can_review`.
- Không thêm giá trị `unknown` cho seat. Ghế không có trên xe là `not_present` trong seat map, gán mã đó ra `E_SEAT_LAYOUT`.
- `can_review` thiếu trong XML là missing (`E_SCHEMA`). Chuỗi `false` parse thành false.
- Checker nền giao cho học viên: `E_SCHEMA`, `E_BBOX`, `E_SEAT_LAYOUT`, `R_DUP_SEAT`, `R_CHILD_DRIVER`, `R_CHILD_REVIEW_FLAG`, `R_BELT_OCC`, `R_PENDING`, `R_SMALL_ITEM`, `E_POSE_IDS`, `R_SCOPE`. Không giao detector bỏ sót trẻ dựa trên ảnh. Việc đó nằm ở gold của coach.
- Ngưỡng IoU: cạnh ngắn gold `< 20` không chấm; `[20, 50)` cần IoU ≥ 0.70; `≥ 50` cần ≥ 0.85. Ghép box bằng greedy, hòa theo annotation id, ngưỡng ghép 0.5, ghép xuyên class khi IoU đủ để một vật bị gán nhầm class chỉ tính một đơn vị.
- Dùng [rubric](../RUBRIC.md#release-hold-và-rework) để đối chiếu các ngưỡng và trường hợp trẻ bị gán nhầm.

## Trạng thái nghiệm thu

`OFFLINE_READY`. Đã đọc ảnh SVIRO, dựng gold từ nhãn nguồn, chạy checker và pytest trên conda `ai-lab`. Chưa provision CVAT, chưa có ảnh cabin thật, chưa có belt được người duyệt từng ảnh, chưa có trẻ thật. Không ghi `LIVE_READY`.
