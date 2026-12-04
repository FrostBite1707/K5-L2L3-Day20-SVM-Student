# K5-L2L3-Day20-SVM-Student

Bộ công cụ và template cho **Lab Ngày 20: Xưởng nhãn video Road/SVM** (hỗ trợ **Windows**, **macOS**, và **Linux**).

## Cấu trúc thư mục
- `data/raw/`: Chứa video gốc (`v01.mp4`...; không commit lên git).
- `data/frames/`: Chứa `c01/`...`c10/`, mỗi thư mục 20 frame `.jpg` rộng `1280px`.
- `data/cvat_export/`: Chứa file export định dạng `CVAT for video 1.1` XML (`nhom_clip_nguoigan.xml` và `team-gold`).
- `data/sources.csv`, `data/contact_sheet.jpg`: Bảng nguồn video và ảnh contact sheet.
- `qc/`: Các file kiểm tra chất lượng và báo cáo (`qc2_sheet.csv`, `edge_cases.csv`, `iaa_report.md`, `prelabel_report.md`, `decision.md`).
- `scripts/`: Bộ script Python hỗ trợ Task 0 -> Task 6.

---

## 1. Cài đặt môi trường

### Windows (PowerShell)
1. Cài Python 3.10+ (tích chọn **"Add python.exe to PATH"** khi cài) và `ffmpeg`:
   ```powershell
   winget install Python.Python.3.12
   winget install Gyan.FFmpeg
   ```
   *(Sau khi cài xong, đóng và mở lại PowerShell để nhận `PATH` mới, rồi kiểm tra bằng `python --version` và `ffmpeg -version`.)*
2. Cài thư viện Python:
   ```powershell
   python -m pip install -r requirements.txt
   ```

### macOS (Terminal / `zsh`)
1. Cài Homebrew (nếu chưa có), Python 3 và `ffmpeg`:
   ```zsh
   brew install python ffmpeg
   ```
2. Cài thư viện Python:
   ```zsh
   python3 -m pip install -r requirements.txt
   ```

### Linux (`fish` / `bash`)
Cài `python3` và `ffmpeg` qua package manager của distro (`pacman`, `apt`...), rồi chạy:
```fish
python3 -m pip install -r requirements.txt
```

---

## 2. Hướng dẫn chạy script

> [!NOTE]
> - Trên **Windows**, dùng `python` (hoặc `py -3`).
> - Trên **macOS / Linux**, dùng `python3`.

### Task 0 — Tải video Creative Commons (nếu cần)
Ghi URL và giấy phép vào `data/sources.csv` trước, rồi tải về `data/raw/`:
- **Windows (PowerShell):**
  ```powershell
  yt-dlp -f "bv*[height<=1080]" -o "data/raw/v05.mp4" "URL"
  ```
- **macOS / Linux:**
  ```zsh
  yt-dlp -f "bv*[height<=1080]" -o data/raw/v05.mp4 "URL"
  ```

### Task 0 — Cắt clip & tạo contact sheet (`make_clips.py`)
Điền thông tin video vào `data/sources.csv`, đặt video vào `data/raw/`, rồi chạy:
- **Windows:** `python scripts/make_clips.py --team teamA`
- **macOS / Linux:** `python3 scripts/make_clips.py --team teamA`

Chỉ tạo lại `data/contact_sheet.jpg` từ các frame đã có:
- **Windows:** `python scripts/make_clips.py --sheet-only`
- **macOS / Linux:** `python3 scripts/make_clips.py --sheet-only`

### Task 0 & Task 6 — Kiểm tra dữ liệu (`check_dataset.py`)
Kiểm tra `QCD-25` (nguồn/giấy phép trong `data/sources.csv`) và `QCD-27` (20 frame/clip, rộng `1280px`, đúng thứ tự, không trùng):
- **Windows:** `python scripts/check_dataset.py`
- **macOS / Linux:** `python3 scripts/check_dataset.py`

### Task 2 — Đánh giá Pre-label (`prelabel_acceptance.py`)
So sánh file XML của pre-label với file đã sửa trên 10 track đầu tiên:
- **Windows:** `python scripts/prelabel_acceptance.py data/cvat_export/prelabel_c03.xml data/cvat_export/teamA_c03_ann1.xml --max-tracks 10`
- **macOS / Linux:** `python3 scripts/prelabel_acceptance.py data/cvat_export/prelabel_c03.xml data/cvat_export/teamA_c03_ann1.xml --max-tracks 10`

### Task 3 & Task 6 — Tự kiểm tra track video (`check_tracks.py`)
Kiểm tra lỗi `QCV-21`..`QCV-24` (flicker, hình vẽ giật > `10px`, đứt đoạn frame):
- **Windows:** `python scripts/check_tracks.py data/cvat_export/teamA_c01_ann1.xml`
- **macOS / Linux:** `python3 scripts/check_tracks.py data/cvat_export/teamA_c01_ann1.xml`

### Task 4 & Task 6 — Đo đồng thuận IAA (`iaa_video.py`)
Tính F1 theo lớp, độ lệch đường vạch (`px`), Cohen's kappa, ID switch và flicker giữa các annotator trên overlap clip:
- **Windows:** `python scripts/iaa_video.py data/cvat_export/teamA_c01_ann1.xml data/cvat_export/teamA_c01_ann2.xml data/cvat_export/teamA_c01_ann3.xml`
- **macOS / Linux:** `python3 scripts/iaa_video.py data/cvat_export/teamA_c01_ann1.xml data/cvat_export/teamA_c01_ann2.xml data/cvat_export/teamA_c01_ann3.xml`

### Task 6 — So với team-gold & gợi ý quyết định (`gold_compare.py`)
- **Windows:**
  ```powershell
  python scripts/gold_compare.py --gold data/cvat_export/teamA_c01_gold.xml --annotators data/cvat_export/teamA_c01_ann1.xml data/cvat_export/teamA_c01_ann2.xml --qc-sheet qc/qc2_sheet.csv --pending-cr 0
  ```
- **macOS / Linux:**
  ```zsh
  python3 scripts/gold_compare.py --gold data/cvat_export/teamA_c01_gold.xml --annotators data/cvat_export/teamA_c01_ann1.xml data/cvat_export/teamA_c01_ann2.xml --qc-sheet qc/qc2_sheet.csv --pending-cr 0
  ```
