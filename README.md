# K5-L2L3-Day20-SVM-Student

Bộ công cụ và template cho **Lab Ngày 20: Xưởng nhãn video Road/SVM**.

## Cấu trúc thư mục
- `raw/`: Chứa video gốc (`v01.mp4`...; không commit lên git).
- `frames/`: Chứa `c01/`...`c10/`, mỗi thư mục 20 frame `.jpg` rộng `1280px`.
- `cvat_export/`: Chứa file export định dạng `CVAT for video 1.1` XML (`nhom_clip_nguoigan.xml` và `team-gold`).
- `scripts/`: Bộ script Python hỗ trợ Task 0 -> Task 6.

## Hướng dẫn chạy script (Python 3 + `ffmpeg` + `Pillow`)

### 1. Task 0 — Cắt clip & tạo contact sheet (`make_clips.py`)
Điền thông tin video vào `sources.csv`, đặt video vào `raw/`, rồi chạy:
```fish
python3 scripts/make_clips.py --team teamA
```
Chỉ tạo lại `contact_sheet.jpg` từ các frame đã có:
```fish
python3 scripts/make_clips.py --sheet-only
```

### 2. Task 0 & Task 6 — Kiểm tra dữ liệu (`check_dataset.py`)
Kiểm tra `QCD-25` (nguồn/giấy phép trong `sources.csv`) và `QCD-27` (20 frame/clip, rộng `1280px`, đúng thứ tự, không trùng):
```fish
python3 scripts/check_dataset.py
```

### 3. Task 2 — Đánh giá Pre-label (`prelabel_acceptance.py`)
So sánh file XML của pre-label với file đã sửa trên 10 track đầu tiên:
```fish
python3 scripts/prelabel_acceptance.py cvat_export/prelabel_c03.xml cvat_export/teamA_c03_ann1.xml --max-tracks 10
```

### 4. Task 3 & Task 6 — Tự kiểm tra track video (`check_tracks.py`)
Kiểm tra lỗi `QCV-21`..`QCV-24` (flicker, hình vẽ giật > `10px`, đứt đoạn frame):
```fish
python3 scripts/check_tracks.py cvat_export/teamA_c01_ann1.xml
```

### 5. Task 4 & Task 6 — Đo đồng thuận IAA (`iaa_video.py`)
Tính F1 theo lớp, độ lệch đường vạch (`px`), Cohen's kappa, ID switch và flicker giữa các annotator trên overlap clip:
```fish
python3 scripts/iaa_video.py cvat_export/teamA_c01_ann1.xml cvat_export/teamA_c01_ann2.xml cvat_export/teamA_c01_ann3.xml
```

### 6. Task 6 — So với team-gold & gợi ý quyết định (`gold_compare.py`)
```fish
python3 scripts/gold_compare.py --gold cvat_export/teamA_c01_gold.xml --annotators cvat_export/teamA_c01_ann1.xml cvat_export/teamA_c01_ann2.xml --qc-sheet qc2_sheet.csv --pending-cr 0
```
