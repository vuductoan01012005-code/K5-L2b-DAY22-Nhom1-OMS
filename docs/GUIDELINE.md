# Guideline nhãn — OMS và Pose 17

Áp dụng cho mọi ảnh trong lab. Seat map của camera này nằm ở `config/seat_maps/zoe_rear.json`.

## Camera Zoe hàng sau

Ảnh nhìn hàng ghế sau của Renault Zoe (render SVIRO).

| Mã | Trạng thái trên camera này |
|---|---|
| S1 ghế lái | `not_present` — không nhìn thấy, không gán |
| S2 ghế phụ | `not_present` |
| S3 | ghế bên trái ảnh, `observable` |
| S4 ghế giữa | `observable`. Băng sau có chỗ giữa. Trong bộ ảnh này chỗ giữa thường trống, nhưng S4 vẫn hợp lệ khi hông nằm giữa. |
| S5 | ghế bên phải ảnh, `observable` |

Seat là chỗ hông đặt lên bệ ghế, không phải chỗ đầu hay tay. Camera này không thấy hàng trước: gán S1 hoặc S2 là lỗi layout. S4 chỉ dùng khi hông nằm ở giữa băng sau.

## Lớp

| Lớp | Thuộc tính |
|---|---|
| `person` | `seat` S1–S5, `age` adult/child, `belt` fastened/not_fastened/unknown, `can_review` |
| `child_seat` | `seat` S1–S5. Ghế trống vẫn gán. |
| `item` | `seat` S1–S5, floor hoặc other. Không gán phần cố định của xe. |

`occluded` là cờ của shape trong CVAT.

- Box ôm phần nhìn thấy, không vẽ nốt phần khuất.
- Hai `person` cùng seat: báo review. Người lớn bế trẻ là ngoại lệ hợp lệ (hai person, cùng seat, trẻ là `child`), không xóa box.
- `child_seat` và `person` cùng seat là bình thường.
- `age=child` khi có căn cứ đó là trẻ (trong lab: người nhỏ trên ghế trẻ / ghế sơ sinh). Bật `can_review`. Nếu cờ đang tắt, checker báo `R_CHILD_REVIEW_FLAG` để nhóm xem lại nhãn tuổi và cờ review. Không đoán tuổi bằng pixel.
- Búp bê không phải `person`. Bộ ảnh này là người render, không dùng búp bê làm trẻ.
- `belt=fastened` chỉ khi thấy dây chéo vai–hông. Không thấy dây ở vùng quan sát được: `not_fastened`. Thiếu bằng chứng: `unknown`. Dây bị che không được gọi là fastened chỉ vì box người có `occluded`.
- Item cạnh ngắn dưới 20 px thì đưa review, không dùng ngưỡng đó để bỏ người.

## Pose 17

Một skeleton cho mỗi người đủ điều kiện. ID 1–17 theo ảnh, không theo trái/phải giải phẫu và không theo COCO 0-based.

| ID | Điểm | ID | Điểm |
|---|---|---|---|
| 1 | mũi | 10, 11 | cổ tay phải ảnh, trái ảnh |
| 2, 3 | mắt phải ảnh, trái ảnh | 12, 13 | hông phải ảnh, trái ảnh |
| 4, 5 | tai phải ảnh, trái ảnh | 14, 15 | gối phải ảnh, trái ảnh |
| 6, 7 | vai phải ảnh, trái ảnh | 16, 17 | cổ chân phải ảnh, trái ảnh |
| 8, 9 | khuỷu phải ảnh, trái ảnh | | |

ID chẵn 2–16 là bên phải ảnh. ID lẻ 3–17 là bên trái ảnh. Mũi giữ ID 1.

Trạng thái từng điểm: `visible` (±5 px), `occluded` khi còn căn cứ (±20 px), `outside` khi ra ngoài ảnh hoặc không suy được. Outside không lấy tọa độ để chấm.

Scope: ít nhất 6/17 điểm visible, và có ít nhất một mốc đầu (ID 1–5) visible hoặc occluded. Có mốc đầu nhưng dưới 6 visible: `UNCERTAIN_SCOPE`, người phụ trách quyết, không xóa box OMS.

Skeleton mang thêm thuộc tính `seat` để nối với box. Không dùng `shape_id` của CVAT làm khóa giữa hai task.

## Phiếu QC 4

Trả lời yes / no / N/A, có ảnh và id làm bằng chứng.

1. Mọi person, kể cả trẻ, đã có box?
2. Mọi child_seat, kể cả ghế trống, đã có box?
3. Seat đúng với seat map? Trùng ghế có lý do?
4. Age có căn cứ? Ca nghi trẻ đã bật `can_review`?
5. Belt khớp bằng chứng nhìn thấy?
6. Item đủ cỡ và không phải bộ phận xe?
7. Box ôm phần nhìn thấy, cờ occluded đúng?
8. Đã lưu và export CVAT for images 1.1, không mất thuộc tính?

Chọn Release, Hold hoặc Rework theo [rubric](../RUBRIC.md#release-hold-và-rework). Sau khi sửa, kiểm lại trên cùng mẫu.
