# Nộp bài Day 22 OMS

## Loại bài

Bài nhóm 4–5 thành viên. Mỗi thành viên nộp cùng URL fork của nhóm bằng tài khoản LMS cá nhân.

## Tên repo nộp

Mỗi nhóm dùng một fork public của [repo đề](https://github.com/VinUni-AI20k/K5-L23-Day22-OMS). Tên repo theo mẫu `K5-<Level>-DAY22-<TenNhom>-OMS`, ví dụ `K5-L3-DAY22-Nhom01-OMS`. Lấy Level đúng theo lớp trên LMS và viết tên nhóm không dấu, không khoảng trắng.

## Tệp cần có trong fork

```text
TEAM.md
exports/before/oms.xml
exports/before/pose.xml
exports/after/oms.xml
exports/after/pose.xml
qc/pack_manifest.jsonl
qc/qc_form.csv
qc/review_log.csv
report/team/group_report.md
report/team/<MSSV>_<HoTen>.md
src/                            # mã bonus nếu làm
```

Giữ các tệp demo và calibration đã có trong starter. Chỉ đặt XML của ảnh bài làm vào `exports/`. Giữ JPEG của gói lớp và mọi tệp gán nhãn demo hoặc calibration làm thêm trên máy.

Điền [TEAM.md](TEAM.md) và đủ bốn mục trong [mẫu báo cáo nhóm](report/team/group_report.md). Mỗi thành viên sao chép [mẫu cá nhân](report/team/MSSV_HoTen.md), đổi tên theo MSSV và họ tên không dấu, không có khoảng trắng. Có thể viết liền tên hoặc dùng dấu gạch dưới giữa các phần tên, ví dụ `2A20260000_NguyenVanAn.md` hoặc `2A20260000_Nguyen_Van_An.md`. Giữ cùng MSSV giữa `TEAM.md` và tên tệp.

Sao chép [mẫu phiếu QC](data/templates/qc_form.csv), trả lời đủ 8 mục bằng `yes`, `no` hoặc `N/A` kèm bằng chứng và người kiểm. Lưu hai tệp ở dạng CSV UTF-8. Checker đọc dấu phẩy hoặc dấu chấm phẩy theo dòng tiêu đề. Giữ nguyên tên và thứ tự các cột trong mẫu.

Dùng [mẫu review log](data/templates/review_log.csv) để ghi từng vấn đề. Với lỗi từ checker, chép cột `file_name` trong `reports/before/issues.csv` hoặc `reports/after/issues.csv` vào cột `image` của review log. Điền mô tả vào `issue`, trạng thái `open`, `confirmed`, `ignored` hoặc `fixed` vào `status`, lý do vào `reason` và tên người kiểm vào `reviewer`. Nếu hai lượt gán không có vấn đề cần ghi, giữ tiêu đề CSV và giải thích kết quả đối chiếu trong báo cáo nhóm. Giữ nguyên `qc/pack_manifest.jsonl` do lệnh cài gói tạo.

## Kiểm tra và nộp

1. Dùng terminal đã [kích hoạt `.venv`](README.md#cài-và-kiểm-tra) để chạy [lệnh tự kiểm](STUDENT_LAB.md#lệnh-tự-kiểm). Xác nhận cả hai bản OMS có 20 ảnh và hai bản Pose có 8 ảnh đúng phạm vi. Xử lý mục `R_CHILD_REVIEW_FLAG` và dùng bằng chứng trong báo cáo để giải thích các mục REVIEW còn lại.
2. Chạy `python -m oms_lab strip-metadata` từ gốc fork sau khi đã đặt đủ bốn XML. Lệnh bỏ toàn bộ khối `<meta>` khỏi các tệp trong `exports/before/` và `exports/after/`, giữ nguyên nhãn và tọa độ. Nếu xuất lại XML, chạy lại lệnh này trước khi stage.
3. Chạy `python -m oms_lab verify-submission` từ gốc fork. Lệnh đối chiếu tên và kích thước ảnh trong bốn XML theo manifest, kiểm hai CSV, báo cáo theo MSSV và schema của bản cuối. Nếu tên hoặc kích thước lệch manifest, xuất lại từ task của đúng ca dùng JPEG gốc. Mỗi skeleton bản cuối cần nhãn `person` và box `person` cùng ảnh, cùng ghế. Đối chiếu độ đầy đủ của pose và bằng chứng bằng mắt.
4. Trước commit đầu, chạy `git var GIT_AUTHOR_IDENT`. Nếu Git báo `Author identity unknown`, đặt tên và email cho repo bằng hai lệnh dưới đây. Dùng email `noreply` của tài khoản GitHub nếu muốn giữ kín email cá nhân. Kiểm `git status --short`, stage các tệp cần nộp rồi chạy `git diff --cached --name-only` trước khi commit và push. Giữ ảnh lớp, gói ZIP, prelabel và thông tin đăng nhập trên máy lab. [Cài email commit trên GitHub](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address)

   ```text
   git config user.name "TEN_CUA_BAN"
   git config user.email "EMAIL_COMMIT_CUA_BAN"
   ```

5. Tại commit nộp cuối, chạy `git tag day22-submission` và `git push origin refs/tags/day22-submission`. Mở fork trong cửa sổ riêng tư để xác nhận người chấm thấy tag và đủ tệp. Mỗi thành viên nộp cùng URL fork public tại mục Day 22 trên LMS. Nếu LMS yêu cầu SHA, lấy bằng `git rev-parse day22-submission`.

## Cập nhật bài trước hạn

Trưởng nhóm chạy lại checker, commit và push nhánh chứa bản sửa. Nếu tag đã có trên GitHub, chạy lệnh đầu để lấy SHA tag cũ. Thay `SHA_TAG_CU` ở lệnh thứ ba bằng SHA vừa thấy. Nếu tag đã được người khác đổi, Git sẽ từ chối cập nhật và nhóm cần kiểm lại bản nào sẽ nộp.

```text
git ls-remote --tags origin refs/tags/day22-submission
git tag -f day22-submission
git push --force-with-lease=refs/tags/day22-submission:SHA_TAG_CU origin refs/tags/day22-submission
git ls-remote --tags origin refs/tags/day22-submission
git rev-parse day22-submission
```

Nếu lệnh đầu không hiện tag và tag chỉ tồn tại trên máy, chạy `git tag -f day22-submission` rồi push như bước nộp lần đầu. Kiểm lại SHA trên GitHub. URL fork giữ nguyên. Nếu đã gửi SHA trên LMS, cập nhật SHA mới hoặc báo Coach khi LMS đã khóa chỉnh sửa.

## Hạn nộp

Dùng ngày, giờ và mục nộp do lớp công bố trên LMS. Nếu mục nộp chưa hiển thị hạn GMT+7, hỏi Coach của ca trước khi bàn giao.
