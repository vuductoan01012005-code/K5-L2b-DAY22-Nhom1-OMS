# Day 22 — OMS annotation lab

Lab K5 L2–L3 về gán nhãn hệ thống giám sát người ngồi trong xe (OMS), làm theo nhóm 4–5 người. Ca sáng dùng `class-a`, ca chiều dùng `class-b`. Nhận gói từ Lab Coach của đúng ca.

Nhóm thực hành gán box, thuộc tính ghế và pose 17 điểm trong CVAT. Nhóm dùng bản gán độc lập, phiếu QC và kết quả trước/sau review để quyết định Release, Hold hoặc Rework.

Bắt đầu bằng [fork và clone](STUDENT_LAB.md#bước-0--fork-và-clone). Nộp URL fork public của nhóm theo [hướng dẫn nộp bài](SUBMISSION.md#tên-repo-nộp).

| Tài liệu | Việc |
|---|---|
| [STUDENT_LAB.md](STUDENT_LAB.md) | đề bài 3–4 giờ, nhóm 4–5 người |
| [SUBMISSION.md](SUBMISSION.md) | tên repo, tệp cần nộp và kênh LMS |
| [CHECKPOINTS.md](CHECKPOINTS.md) | sản phẩm và cách tự kiểm theo từng mốc |
| [RUBRIC.md](RUBRIC.md) | tiêu chí, điểm và điều kiện chấm |
| [RULES.md](RULES.md) | quy tắc làm nhóm, sử dụng dữ liệu và công cụ |
| [TEAM.md](TEAM.md) | mẫu thông tin nhóm và phân công |
| [docs/GUIDELINE.md](docs/GUIDELINE.md) | lớp nhãn, seat map, pose, QC 4 |
| [docs/DECISIONS.md](docs/DECISIONS.md) | chỗ thu nhỏ so với plan 60 ảnh, và chỗ gold không chấm |
| [docs/DATA_USAGE.md](docs/DATA_USAGE.md) | SVIRO, CC BY-NC-SA 4.0 |
| [INSTRUCTOR_RUNBOOK.md](INSTRUCTOR_RUNBOOK.md) | demo 60 phút trên 6 ảnh |

## Cài và kiểm tra

Kiểm tra `git --version` và dùng Python 3.10 trở lên. Từ gốc repo, tạo `.venv` một lần rồi kích hoạt trong terminal đang dùng.

**PowerShell**

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Nếu PowerShell nhận `py` nhưng không nhận `python` trước khi kích hoạt, dùng `py -3 --version` và `py -3 -m venv .venv`.

**macOS/Linux**

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
```

Giữ terminal đã kích hoạt để cài dependency và chạy các lệnh `python` trong cả guide lẫn hướng dẫn nộp. Nếu mở terminal mới, kích hoạt lại `.venv`. Nếu PowerShell chặn `Activate.ps1`, dùng `& .\.venv\Scripts\python.exe` thay cho `python` trong mọi lệnh, kể cả lệnh cài gói ảnh và kiểm bài nộp.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m oms_lab preflight --config config/lab.yaml
```

Checker chạy cục bộ. Dùng CVAT đã được lớp cấp để tạo và xuất bài gán nhãn. Xem [Tạo task CVAT](STUDENT_LAB.md#tạo-task-cvat).

## Ảnh

Repo có 6 ảnh demo và 4 ảnh calibration. Làm theo [Lấy ảnh của lớp](STUDENT_LAB.md#lấy-ảnh-của-lớp) để cài 20 ảnh bài làm của ca mình.

## Góp ý bài lab (30 giây)

- Lớp L3: mở [form góp ý](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform) và chọn mục **L3 · Day22**.
- Lớp L2: form chưa có mục cho L2, gửi góp ý vào kênh chat của lớp.
