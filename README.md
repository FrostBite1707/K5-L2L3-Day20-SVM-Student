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

## 2. Hướng dẫn chạy script theo từng task

> [!NOTE]
> - Mọi lệnh chạy ở **thư mục gốc của repo** (thư mục có `README.md`). Lệnh mẫu viết cho **Windows PowerShell**;
>   trên **macOS / Linux** thay `python` bằng `python3`, thay `\` bằng `/` nếu có.
> - Trước mỗi buổi làm: `git pull` để lấy bản mới nhất (frame, pre-label, phân công, nhãn).
> - Nhóm **NewHorizon**, 5 người đều gán nhãn. Tên gõ trong lệnh (không dấu): `hieu`, `phi`, `tuong`, `binh`, `dieu`.

**Lỗi chung hay gặp**
- `python : The term 'python' is not recognized` → chưa cài Python hoặc chưa tích *Add python.exe to PATH*; cài lại
  hoặc dùng `py -3` thay cho `python`. Cài xong phải đóng và mở lại PowerShell.
- `ModuleNotFoundError: No module named 'cv2'` / `'cvat_sdk'` / `'PIL'` → chưa cài thư viện:
  `python -m pip install -r requirements.txt`. Nếu dùng venv, nhớ kích hoạt venv trước (`.venv\Scripts\Activate.ps1`).
- `Activate.ps1 cannot be loaded because running scripts is disabled` → chạy một lần
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, rồi kích hoạt lại venv.
- `can't open file ... scripts\...py: No such file or directory` → đang đứng sai thư mục; `cd` về thư mục gốc của repo.
- `git push` bị `rejected (fetch first)` → người khác vừa push; chạy `git pull --rebase` rồi `git push` lại.

---

### Task 0 — Thu thập dữ liệu, cắt frame, kiểm tra (Data lead) ✅ đã xong

Phần này nhóm đã làm xong và đã push: `data/frames/c01…c10` (10 × 20 frame), `data/sources.csv`,
`data/contact_sheet.jpg`. **Các thành viên khác không cần chạy lại**, chỉ cần `git pull`.
Chỉ chạy lại khi thay video hoặc đổi `start_time` trong `sources.csv`.

**0.1. (Nếu cần) tải video Creative Commons** — ghi nguồn và giấy phép vào `data/sources.csv` **trước**, rồi tải về `data/raw/`:
```powershell
yt-dlp -f "bv*[height<=1080]" -o "data/raw/v05.mp4" "URL"
```
Video Pexels thì tải bằng nút *Free download* trên trang video rồi đổi tên thành `vXX.mp4`.

Lỗi hay gặp:
- `yt-dlp : The term 'yt-dlp' is not recognized` → `python -m pip install yt-dlp` rồi chạy `python -m yt_dlp ...`.
- Tải về file `.webm` / `.mkv` thay vì `.mp4` → đổi tên theo đúng cột `video_file` trong `sources.csv`
  hoặc thêm `--remux-video mp4`.

**0.2. Cắt clip 20 frame và tạo contact sheet** (`make_clips.py`) — đọc `data/sources.csv`, cắt đoạn 4 s từ
`start_time`, ra 20 ảnh rộng 1280 px tên `NewHorizon_cXX_001.jpg …`:
```powershell
python scripts/make_clips.py --team NewHorizon
```
Chỉ tạo lại `data/contact_sheet.jpg` từ frame đã có (không cần video gốc):
```powershell
python scripts/make_clips.py --sheet-only
```

Lỗi hay gặp:
- `[ERROR] 'ffmpeg' not found in PATH` → `winget install Gyan.FFmpeg`, đóng/mở lại PowerShell, kiểm tra `ffmpeg -version`.
- `[SKIP] cXX: raw video not found at data/raw/vXX.mp4` → video gốc **không có trên GitHub** (`data/raw/` bị
  `.gitignore`). Máy khác clone về sẽ thiếu video: đừng cắt lại, dùng frame đã có; nếu bắt buộc cắt lại thì xin
  Data lead file video hoặc tải lại từ URL trong `sources.csv`.
- `[WARN] cXX: extracted 1x/20 frames` → `start_time` quá gần cuối video (không đủ 4 s); lùi `start_time` lại.
- Quên `--team NewHorizon` → frame bị đặt tên `teamA_cXX_…`; xoá thư mục `data/frames/cXX` đó và chạy lại đúng tên nhóm.
- Mở `sources.csv` bằng Excel rồi lưu → Excel có thể đổi dấu phẩy thành `;` hoặc làm hỏng chữ có dấu; nên sửa bằng
  VS Code / Notepad, hoặc *Save As → CSV UTF-8*.

**0.3. Kiểm tra dữ liệu QCD-25, QCD-27** (`check_dataset.py`) — kiểm `sources.csv` đủ cột và có giấy phép, mỗi
clip đúng 20 frame rộng 1280 px, đúng tên và thứ tự, không trùng frame, đủ 2 overlap clip:
```powershell
python scripts/check_dataset.py
```
Kết quả đúng: `PASSED: 0 errors, 0 warning(s).`

Lỗi hay gặp:
- `QCD-25: sources.csv missing columns` / `missing url_or_owner` / `missing licence_or_consent` → điền đủ cột cho dòng đó.
- `invalid source_type` → chỉ được dùng `tu_quay`, `dashcam_nguoi_than`, `creative_commons`.
- `start_time '...' is not hh:mm:ss` → Excel tự đổi `00:00:24` thành `0:00:24` hoặc số thập phân; sửa lại dạng `00:00:24`.
- `Need at least 2 overlap clips` → cột `overlap` phải ghi `yes` cho đúng 2 clip (nhóm mình: `c06`, `c08`).
- `QCD-27 [cXX]: expected 20 frames, found N` / `frame sequence mismatch` → thư mục có file thừa/thiếu; xoá cả
  thư mục `data/frames/cXX` rồi cắt lại bằng `make_clips.py`.
- `width is ...px (expected 1280px)` → frame không cắt bằng `make_clips.py` (thiếu `scale=1280:-2`); cắt lại.
- `[WARN] consecutive duplicate frame` → video gốc bị giật/lặp frame; ghi vào cột `note` (lỗi loại D) hoặc đổi `start_time`.

---

### Task 1 — Guideline v0 và danh sách lớp nhãn (cả nhóm, Guideline owner giữ file)

Không có script chạy model. Việc cần làm:
1. Xem `data/contact_sheet.jpg`, chọn 4–5 lớp Road v2.0, viết guideline v0 một trang, ghi ít nhất 3 dòng vào `qc/edge_cases.csv`.
2. **Chốt danh sách lớp/thuộc tính vào `scripts/cvat_labels.json`** (task CVAT tạo theo file này). Mỗi lớp có
   `name`, `type` (`polyline` / `polygon` / `rectangle`) và `attributes`. Sửa xong kiểm tra file còn hợp lệ:
   ```powershell
   python -c "import json; print(len(json.load(open('scripts/cvat_labels.json', encoding='utf-8'))), 'lop OK')"
   python scripts/sam3_to_cvat.py
   ```
   Kết quả đúng: `5 lop OK` (hoặc số lớp bạn chọn) và dòng `self-test OK`.
3. Commit + push `scripts/cvat_labels.json` **trước khi** chạy pre-label (Task 2) và trước khi ai tạo task CVAT (Task 3).

Lỗi hay gặp:
- `json.decoder.JSONDecodeError: Expecting ',' delimiter ...` → thiếu/thừa dấu phẩy hoặc ngoặc; sửa đúng dòng báo lỗi.
- Đổi tên lớp (ví dụ `lane` → `lane_marking`) thì phải sửa cả bảng `PROMPTS` trong `scripts/sam3_to_cvat.py`
  cho khớp, nếu không pre-label sẽ dùng tên lớp cũ và CVAT báo lỗi khi nạp.
- Sửa nhãn **sau khi** đã tạo task CVAT → task cũ vẫn giữ nhãn cũ. Phải xoá task trên CVAT rồi chạy lại lệnh tạo task.

---

### Task 2 — Pre-label bằng SAM3 và đánh giá (1 người chạy, cần GPU)

**2.1. Chạy pre-label trên Google Colab** (`notebooks/prelabel_sam3.ipynb`) — làm **một lần cho cả nhóm**:
1. Vào https://huggingface.co/facebook/sam3, đăng nhập, bấm chấp nhận điều khoản (chờ được duyệt).
   Tạo token loại *Read* tại https://huggingface.co/settings/tokens.
2. Mở Colab → *File → Open notebook → GitHub* → dán `https://github.com/FrostBite1707/K5-L2L3-Day20-SVM-Student` → chọn `notebooks/prelabel_sam3.ipynb`.
3. *Runtime → Change runtime type → T4 GPU*, rồi *Runtime → Run all*. Ô đăng nhập HF sẽ hỏi token.
4. Ô cuối tải về `prelabel.zip`. Giải nén vào `data/prelabel/` (ra `c01.xml … c10.xml`, `preview.jpg`), rồi:
   ```powershell
   git add data/prelabel
   git commit -m "Add SAM3 pre-label"
   git push
   ```
Có thể chạy thử 1 clip trước: sửa `CLIPS_TO_RUN = ["c04"]` trong ô cấu hình.

Lỗi hay gặp:
- `GatedRepoError` / `401 Unauthorized` / `Access to model facebook/sam3 is restricted` → chưa chấp nhận điều khoản
  trên trang model, chưa được duyệt, hoặc token sai loại; tạo lại token *Read* và chạy lại ô đăng nhập.
- `CUDA out of memory` → *Runtime → Restart session*, đặt `IMAGE_SIZE = 560` (hoặc chạy ít clip hơn mỗi lần).
- `No GPU` / chạy rất chậm → chưa chọn T4 GPU, hoặc đã hết quota GPU miễn phí; đổi tài khoản Google khác.
- `fatal: repository not found` khi clone → repo chưa public hoặc sai link; notebook chỉ clone được repo public.
- Không thấy frame mới → frame/notebook chưa được push lên GitHub; push rồi chạy lại từ ô clone.
- Máy local (GTX 1650 4 GB) không đủ bộ nhớ cho SAM3 → dùng Colab, không chạy local.

**2.2. Đánh giá pre-label** (`prelabel_acceptance.py`) — chọn 1 clip riêng có giao lộ (gợi ý `c04` của Phi).
Người đó tạo task (Task 3.1), sửa 10 track đầu theo guideline, export (Task 3.3), rồi so file pre-label với file đã sửa:
```powershell
python scripts/prelabel_acceptance.py data/prelabel/c04.xml data/cvat_export/NewHorizon_c04_Phi.xml --max-tracks 10
```
Ra số track `Accept (giu)` / `Edit (sua)` / `Delete (xoa)`, `Missed obs` (bỏ sót) và `ID switches` → ghi vào
`qc/prelabel_report.md` cùng 3 chỗ model bỏ sót (đưa thêm vào `qc/edge_cases.csv`).

Lỗi hay gặp:
- `FileNotFoundError: ... data/cvat_export/...xml` → chưa export, hoặc sai tên; xem tên thật bằng `ls data/cvat_export`.
- Mọi track đều `Delete`, `Missed obs` rất lớn → hai file khác clip (ví dụ so `c04.xml` với file `c03`), hoặc file
  export không phải *CVAT for video 1.1*.
- `Edit = 0`, `Accept = 10` → chưa thật sự sửa trên CVAT (hoặc export trước khi bấm *Save*). Tỉ lệ sửa 0 là dấu hiệu chưa xem kỹ.
- Nếu SAM3 không chạy được: dùng pre-label dự phòng của lớp, đặt vào `data/prelabel/cXX.xml` và ghi rõ trong báo cáo.

---

### Task 3 — Round 1: tạo task CVAT, gán nhãn độc lập, tự kiểm (mỗi người)

Phân công cố định trong `scripts/cvat_assignment.json`. Cả 5 người đều gán nhãn; ai cũng làm 2 overlap clip
(`c06`, `c08`) **trước** và **không trao đổi** với nhau, sau đó mới làm clip riêng:

| Gõ tên | Task CVAT (job 1, 2, …) | Frame |
|---|---|---|
| `hieu` | `NewHorizon_Hieu`: c06, c08 (overlap) + c01, c02 | 80 |
| `phi` | `NewHorizon_Phi`: c06, c08 (overlap) + c03, c04 | 80 |
| `tuong` | `NewHorizon_Tuong`: c06, c08 (overlap) + c05, c07 | 80 |
| `binh` | `NewHorizon_Binh`: c06, c08 (overlap) + c09 | 60 |
| `dieu` | `NewHorizon_Dieu`: c06, c08 (overlap) + c10 | 60 |

**3.1. Tạo task trên CVAT của mình** (`create_cvat_tasks.py`). Gói Free của CVAT Online chỉ cho **tối đa 3 task
mỗi tài khoản**, nên mỗi người chỉ có **1 task** `NewHorizon_<Tên>` (ví dụ `NewHorizon_Hieu`) trong **workspace cá
nhân** trên https://app.cvat.ai, gồm tất cả clip của mình theo thứ tự trong bảng, **mỗi clip là 1 job** (job 1 = c06,
job 2 = c08, …), đã nạp sẵn pre-label `data/prelabel/<clip>.xml` của từng clip.
0. Vào https://app.cvat.ai/tasks xem tài khoản còn chỗ không: cần ít nhất **1 chỗ trống** (Reviewer chốt team-gold
   ở Task 6 cần thêm **2 chỗ**). Task cũ không dùng nữa thì *Actions → Backup Task* (nếu muốn giữ) rồi *Actions → Delete*.
1. Đăng ký/đăng nhập https://app.cvat.ai. Vào *avatar (góc phải) → Profile → Security → Personal access tokens →
   Create*, copy token (chỉ hiện một lần).
2. Xem trước (không cần token), rồi tạo thật:
   ```powershell
   git pull
   python scripts/create_cvat_tasks.py hieu --dry-run
   python scripts/create_cvat_tasks.py hieu
   ```
   Script hỏi token (dán vào, không hiện trên màn hình, không lưu lại). Muốn khỏi dán mỗi lần thì đặt trước trong
   cửa sổ PowerShell đó: `$env:CVAT_TOKEN = "<token>"`.

Kết quả đúng: `[OK] NewHorizon_Hieu (80 frame, da nap pre-label): https://app.cvat.ai/tasks/...` và link từng job
(`Job 1 = c06: https://app.cvat.ai/tasks/.../jobs/...`). Chạy lại bao nhiêu lần, trên máy nào cũng ra đúng task đó:
task đã có thì `[SKIP]` (in lại link các job), không tạo trùng; task trống
(lần trước bị ngắt) được nạp bổ sung pre-label.

Lỗi hay gặp:
- `[ERROR] Khong tim thay thanh vien 'xxx'` → gõ sai tên; dùng đúng một trong `hieu, phi, tuong, binh, dieu`.
- `[ERROR] Thieu access token` → chạy trong cửa sổ không nhập được (ví dụ IDE chạy nền); đặt `$env:CVAT_TOKEN` rồi chạy lại.
- `401 Unauthorized` / `Invalid token` → token sai, hết hạn hoặc copy thiếu ký tự; tạo token mới.
- `[WARN] Chua co pre-label cho: cXX` → chưa `git pull` sau Task 2, hoặc pre-label chưa được push; nên dừng lại,
  `git pull`, xoá task vừa tạo rồi chạy lại (nếu mọi clip đều thiếu thì chỉ cần chạy lại, task trống sẽ được nạp).
- `[WARN] ... da ton tai nhung co N frame` → task cũ tạo sai; xoá task đó trên CVAT (*Actions → Delete*) rồi chạy lại.
- Lỗi khi nạp pre-label kiểu `label ... not found` / `attribute ... not found` → `cvat_labels.json` đã đổi sau khi
  chạy pre-label; chạy lại notebook với nhãn mới, hoặc xoá task và tạo lại.
- `[ERROR] Tai khoan CVAT mien phi da dung het so task` (CVAT trả `403 ... maximum number of tasks`) → tài khoản đã
  có 3 task. Script liệt kê các task đang có kèm link; xoá task không dùng (Backup trước nếu cần) rồi chạy lại.
- `[WARN] Ban con task kieu cu (moi clip 1 task)` → task dạng `NewHorizon_c06_Phi` tạo bằng bản script cũ; xoá đi để
  lấy chỗ, nhãn sẽ làm trong task mới `NewHorizon_<Tên>`.
- `ConnectionError` / `timed out` → mạng chậm khi upload 60–80 ảnh; chạy lại lệnh (task đã tạo xong sẽ được bỏ qua).

**3.2. Gán nhãn trên CVAT** — mở link từng job (job 1 = c06, job 2 = c08 làm trước). Mỗi job là đúng 1 clip;
không kéo track sang job khác. Sửa ở **keyframe**, để CVAT nội suy frame giữa; vật còn trong
cảnh thì giữ nguyên ID; đèn đổi màu thì đổi thuộc tính `color` đúng frame đổi. Bấm **Save** (Ctrl+S) thường xuyên.

**3.3. Export nhãn về repo** — tải *CVAT for video 1.1* của task rồi **tự tách theo clip** thành
`data/cvat_export/NewHorizon_<clip>_<Tên>.xml` (frame đánh số lại 0–19, giống file của các script QC):
```powershell
python scripts/create_cvat_tasks.py hieu --export
git add data/cvat_export
git commit -m "Round 1 export - hieu"
git pull --rebase
git push
```

Lỗi hay gặp:
- `[ERROR] Chua co task NewHorizon_<Tên> tren CVAT` → task chưa tạo hoặc đã đổi tên trên CVAT; không đổi tên task.
- File export rỗng / thiếu nhãn vừa sửa → chưa bấm *Save* trên CVAT trước khi export.
- Luôn export bằng lệnh `--export`: export bằng giao diện CVAT sẽ ra **một** file cho cả task (frame 0–79), các
  script QC không đọc đúng được.

**3.4. Tự kiểm track video QCV-21…24** (`check_tracks.py`) — chạy cho từng file của mình trước khi nộp:
```powershell
python scripts/check_tracks.py data/cvat_export/NewHorizon_c06_Hieu.xml
```
Ra số `Flicker` (QCV-22: thuộc tính nhảy qua lại), `Jitter` (QCV-23: hình nhảy > 10 px giữa 2 frame), `Frame gaps`
(QCV-21/24: track đứt đoạn). Mở lại CVAT sửa các track bị liệt kê rồi export lại.

Lỗi hay gặp / cách đọc:
- `Checked 0 track(s)` → file export dạng *CVAT for images* (chỉ có `<image>`, không có `<track>`); export lại đúng định dạng.
- Jitter ở vật gần camera chạy nhanh có thể là thật; chỉ sửa khi hình vẽ lệch khỏi vật. Đổi ngưỡng: `--jitter-px 15`.
- Gap do vật bị che rồi hiện lại: đúng nếu guideline cho mở track mới; nếu cùng vật thì nối lại cùng ID.

---

### Task 4 — Đo đồng thuận v0 trên overlap clip (cả nhóm)

Cần đủ 5 file của overlap clip trong `data/cvat_export/` (mọi người đã push ở 3.3, chạy `git pull`).
Chạy cho từng overlap clip (`iaa_video.py` so từng cặp, 5 người = 10 cặp):
```powershell
git pull
python scripts/iaa_video.py (Get-ChildItem data/cvat_export/NewHorizon_c06_*.xml -Exclude *_gold.xml).FullName
python scripts/iaa_video.py (Get-ChildItem data/cvat_export/NewHorizon_c08_*.xml -Exclude *_gold.xml).FullName
```
(macOS / Linux: `python3 scripts/iaa_video.py $(ls data/cvat_export/NewHorizon_c06_*.xml | grep -v _gold)`.)

Ghi F1 theo lớp, độ lệch vạch (đạt ≤ 5 px), kappa (≥ 0,8 tốt; < 0,6 phải sửa quy tắc), ID switch, flicker vào
`qc/iaa_report.md` (phần v0) và tab *Bảng đồng thuận* của lớp; chọn 3 chỗ thấp nhất cho Task 5.

**Giữ bản v0** trước khi sửa ở Round 2 (vì export lại sẽ ghi đè cùng tên file):
```powershell
New-Item -ItemType Directory -Force data/cvat_export/v0
Copy-Item data/cvat_export/NewHorizon_c0[68]_*.xml data/cvat_export/v0/ -Exclude *_gold.xml
git add data/cvat_export/v0; git commit -m "Keep IAA v0 exports"; git push
```

Lỗi hay gặp:
- `[ERROR] Provide at least 2 XML files to compare.` → mới có ≤ 1 file khớp mẫu; `git pull` và kiểm tra tên bằng
  `ls data/cvat_export`.
- `Get-ChildItem : Cannot find path` → chưa có file nào cho clip đó.
- F1 = 0 cho một lớp → hai người dùng tên lớp khác nhau, hoặc một người chưa gán lớp đó.
- `Kappa (...) : N/A` → không có cặp hình nào khớp có thuộc tính đó (hoặc mọi người đều để `chua_ro`); điền thuộc tính rồi đo lại.
- F1 > 0,95 bất thường → cả nhóm giữ nguyên pre-label hoặc nhìn bài nhau; kiểm lại theo mục 9 của guide.

---

### Task 5 — Xử lý bất đồng, sửa guideline (cả nhóm + coach)

Không có script. Dùng kết quả Task 4 để:
- Ghi ít nhất 5 ca vào `qc/edge_cases.csv` (clip, frame, mô tả, nhãn của từng người, loại A–D, mã form).
- Gửi ít nhất 3 form đề xuất qua Google Form của lớp; Guideline owner cập nhật guideline v1 và `changelog.md`.
- Lỗi loại D (chữ in trên hình, chói, kính bẩn…) ghi vào cột `note` của `data/sources.csv`, rồi chạy lại
  `python scripts/check_dataset.py` để chắc file vẫn hợp lệ.

Lỗi hay gặp:
- Sửa `edge_cases.csv` bằng Excel làm hỏng dấu tiếng Việt / dấu phân cách → *Save As → CSV UTF-8 (Comma delimited)*.

---

### Task 6 — Round 2, team-gold, kiểm tra mẫu, quyết định (đổi vai)

**6.1. Round 2** — theo guideline v1, mỗi người sửa lại track bị ảnh hưởng trên 2 overlap clip trong **chính task
CVAT cũ** của mình, rồi export và đo lại đồng thuận v1 (đã giữ bản v0 ở Task 4):
```powershell
python scripts/create_cvat_tasks.py hieu --export
python scripts/iaa_video.py (Get-ChildItem data/cvat_export/NewHorizon_c06_*.xml -Exclude *_gold.xml).FullName
python scripts/iaa_video.py (Get-ChildItem data/cvat_export/NewHorizon_c08_*.xml -Exclude *_gold.xml).FullName
```
Ghi v0 → v1 vào `qc/iaa_report.md`.

**6.2. Chốt team-gold** (Reviewer, làm trên giao diện CVAT cho từng overlap clip; tài khoản cần 2 chỗ trống,
xem 3.1 bước 0):
1. *Tasks → + → Create a new task*, tên `NewHorizon_c06_gold`; ở mục *Labels* chọn tab *Raw*, dán nội dung
   `scripts/cvat_labels.json`, bấm *Done*; *Select files* chọn 20 ảnh `data/frames/c06`; *Submit & Open*.
2. *Actions → Upload annotations*, định dạng **CVAT 1.1**, chọn bản tốt nhất (ví dụ `data/cvat_export/NewHorizon_c06_Hieu.xml`).
3. Sửa theo kết luận của nhóm, *Save*, rồi *Actions → Export task dataset → CVAT for video 1.1*; giải nén,
   đổi `annotations.xml` thành `data/cvat_export/NewHorizon_c06_gold.xml`. Làm tương tự cho `c08`.

**6.3. Kiểm tra mẫu và gợi ý quyết định** (`gold_compare.py`) — điền ít nhất 60 nhãn kiểm từ các clip riêng vào
`qc/qc2_sheet.csv` (`severity`: `nang` / `chinh` / `nhe`), rồi so bản của từng người với team-gold:
```powershell
python scripts/gold_compare.py --gold data/cvat_export/NewHorizon_c06_gold.xml --annotators (Get-ChildItem data/cvat_export/NewHorizon_c06_*.xml -Exclude *_gold.xml).FullName --qc-sheet qc/qc2_sheet.csv --pending-cr 0
python scripts/gold_compare.py --gold data/cvat_export/NewHorizon_c08_gold.xml --annotators (Get-ChildItem data/cvat_export/NewHorizon_c08_*.xml -Exclude *_gold.xml).FullName --qc-sheet qc/qc2_sheet.csv --pending-cr 0
```
`--pending-cr` = số form còn chờ coach duyệt (Need info / chưa trả lời). Kiểm lại dữ liệu lần cuối:
```powershell
python scripts/check_dataset.py
```
Ghi quyết định Release / Hold / Rework và memo 5 dòng vào `qc/decision.md`.

Lỗi hay gặp / cách đọc:
- `Suggested Decision: Hold — Mau kiem moi co N/60 nhan` → `qc2_sheet.csv` chưa đủ 60 dòng có `sample_id`.
- Có dòng `severity` = `nang` → gợi ý `Rework` (hoặc `Hold` nếu chỉ là lỗi nguồn QCD-25); lỗi `chinh` > 5% → `Rework`.
- `the following arguments are required: --gold` → thiếu `--gold`; kiểm tra đã có file `..._gold.xml` chưa.
- `FileNotFoundError` → sai tên file gold; xem bằng `ls data/cvat_export`.
- Chạy `gold_compare` nhầm file v0 (trong `data/cvat_export/v0/`) → mẫu `NewHorizon_c06_*.xml` ở thư mục gốc
  `data/cvat_export` chỉ lấy bản mới nhất (v1), không lấy thư mục `v0`.

---

### Task 7 — Present và nộp bài

Không có script. Điền khuôn 5 slide (`present.pdf`) từ số liệu trong `qc/prelabel_report.md`, `qc/iaa_report.md`,
`qc/decision.md`. Gói nộp lên Drive nhóm: `data/sources.csv`, `data/contact_sheet.jpg`, `data/frames/`,
guideline v0/v1 + `changelog.md`, `data/cvat_export/` (mỗi người một file cho overlap clip + file team-gold),
và các file trong `qc/`. **Không** gửi video gốc.
