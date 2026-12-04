# Guideline v1 — Nhóm NewHorizon (Road v2.0, video 20 frame / 4 s)

Cập nhật từ [guideline_v0.md](guideline_v0.md) dựa trên kết quả đo đồng thuận (IAA) Round 1 trên 2 overlap clip (`c06`, `c08`).

Phạm vi: chỉ gán **phần tử đường**. Không gán xe máy, ô tô, xe tải, xe buýt, người; khi chúng che phần tử đường thì đánh dấu phần tử đó **occluded** (nút *Occluded* có sẵn của CVAT, không phải thuộc tính riêng).

---

## Tóm tắt thay đổi từ v0 → v1 (xử lý 3 điểm đồng thuận thấp nhất)

| Điểm yếu ở v0 (số liệu IAA) | Quy tắc bổ sung / làm rõ ở v1 |
|---|---|
| **1. `lane` & `road_curb` lệch cao** (`c06` `lane` F1 `0.000–0.256`, `road_curb` `0.000–0.667`; `Polyline dev` `6.92–19.44 px` > `5 px`; `c08` `Dieu` chưa khớp với `Binh/Phi/Tuong`) | Chuẩn hóa điểm bắt đầu/kết thúc và vẽ đúng **tâm vạch** (`lane`) / **chân bó vỉa tiếp giáp mặt đường** (`road_curb`); chốt rõ trường hợp không vẽ `road_curb` (lề đất, nền nhà bằng mặt đường) và ngưỡng nhìn rõ ở clip đêm mưa `c08`. |
| **2. `Kappa (color)` của `traffic_light` thấp** (`c06` đạt `0.000–0.650`) | Cấm để `chua_ro`; chuẩn hóa cách chọn màu khi đèn tối/chói (`tat`) và quy tắc giữ màu cũ nếu chỉ lóe 1 frame. |
| **3. `traffic_sign` & `Kappa (group)` lệch mạnh ở `c08`** (F1 `0.233–0.440`, `Kappa (group) = 0.000` ở một số cặp) | Phân biệt rõ biển báo giao thông với bảng hiệu/hộp đèn cửa hàng ban đêm; cấm để `group = chua_ro`; chỉ gán khi thấy rõ mặt biển & cạnh ngắn `>= 10 px`. |

---

## 1. Lớp nhãn đã chọn (5/9 lớp)

| Lớp | Hình vẽ | Thuộc tính bắt buộc | Lý do chọn |
|---|---|---|---|
| `drivable` | polygon | — | Có ở 10/10 clip; các clip hẻm/vạch mờ (`c02`, `c03`, `c05`, `c08`) lấy vùng xe chạy làm chính |
| `lane` | polyline | `type`: `lien` / `dut` / `lien_doi` / `dut_doi` / `lien_dut`; `color`: `trang` / `vang` | Vạch thấy rõ ở 8/10 clip (`c01`, `c03`, `c04`, `c06`, `c07`, `c08`, `c09`, `c10`); `c07` có vạch vàng |
| `road_curb` | polyline | — | Mép đường / dải phân cách có bó vỉa rõ ở 6/10 clip (`c03`, `c05`, `c06`, `c08`, `c09`, `c10`) |
| `traffic_light` | rectangle | `color`: `do` / `vang` / `xanh` / `tat` | Có ở các clip giao lộ (`c04`, `c06`, `c10`) |
| `traffic_sign` | rectangle | `group`: `cam` / `nguy_hiem` / `hieu_lenh` / `chi_dan` / `phu` | Có ở nhiều clip (`c02`, `c04`, `c06`, `c08`, `c09`, `c10`) |

- Không chọn ở v1: `crosswalk`, `road_arrow`, `stop_line`, `road_text`.
- **Cấm để `chua_ro`** (giá trị mặc định của pre-label) ở tất cả các thuộc tính (`type`, `color`, `group`) sau khi chỉnh tay. Nếu thật sự không nhìn ra → xem quy tắc loại bỏ bên dưới hoặc ghi `qc/edge_cases.csv`.

---

## 2. Quy tắc vẽ chi tiết từng lớp (cập nhật v1)

### `drivable` (polygon)
- Vẽ phần mặt đường nhựa **cùng chiều** xe quay, giới hạn bởi mép đường / chân bó vỉa / dải phân cách / vạch giữa hai chiều.
- Không bao gồm vỉa hè, lề đất, đảo giao thông. **Không khoét lỗ** quanh xe đang chạy trên đường.
- Tối đa ~20 điểm; ở giao lộ (`c04`, `c10`) chỉ lấy phần mặt đường nối thẳng hướng đi của xe (không kéo dài sang hai nhánh đường ngang).

### `lane` (polyline — mục tiêu độ lệch `<= 5 px`)
- Vẽ đúng **đường giữa (tâm)** của vạch sơn, không vẽ lệch sang mép trái/phải của vạch.
- Kéo từ **điểm gần camera nhất** (thường sát mép dưới ảnh hoặc taplo) tới **điểm xa nhất còn phân biệt được vạch**.
- Đặt tối thiểu 4–6 điểm cho đoạn thẳng, 8–12 điểm cho đoạn cong để bám sát đường cong (giảm lệch > 5 px).
- Vạch đứt vẽ **một** polyline nối liền qua các khoảng trống. Không gán vạch qua đường, vạch dừng, mũi tên thành `lane`.
- `type` và `color` lấy theo **đoạn gần camera nhất** (nửa dưới ảnh).
- **Clip đêm mưa (`c08`):** chỉ vẽ khi nhìn thấy thân vạch sơn thật; **không** vẽ đoán theo vệt đèn phản chiếu trên mặt đường ướt.

### `road_curb` (polyline — mục tiêu độ lệch `<= 5 px`)
- Vẽ đúng **đường chân** vỉa hè / dải phân cách / bó vỉa **phía tiếp giáp mặt đường nhựa** (không vẽ trên đỉnh hay mép trên vỉa hè).
- **Có vẽ:** dải phân cách sơn sọc đỏ trắng (`c09`, `c10`), chân hàng rào giữa đường (`c03`), bó vỉa bê tông cao hơn mặt đường (`c06`, `c08`).
- **Không vẽ:** mép đường lề đất không có bó vỉa (`c04`), hoặc đoạn cửa nhà/hẻm bằng phẳng cùng cao độ mặt đường.

### `traffic_light` (rectangle)
- Khung ôm sát **cả hộp đèn** đang quay mặt về phía camera; mỗi hộp đèn một track riêng (một cần vươn có 2 hộp → 2 track). **Không** bao gồm bảng đếm ngược và cột đèn.
- `color`: chọn đúng màu bóng tròn đang sáng (`do` / `vang` / `xanh`). Nếu đèn tắt hẳn hoặc ngược sáng/quá tối không phân biệt được bóng sáng → chọn `tat` (không để `chua_ro`).
- Nếu hộp đèn có cả bóng tròn đỏ và mũi tên xanh cùng sáng (`c04`) → lấy theo bóng tròn chính (`do`).
- Chỉ đổi `color` tại đúng frame chuyển màu khi màu mới giữ **≥ 2 frame liền nhau**; 1 frame lóe sáng/tối do camera giữ màu cũ.

### `traffic_sign` (rectangle)
- Khung ôm sát **mặt biển**, không bao gồm cột sắt.
- **Phân biệt `group` (cấm để `chua_ro`):**
  - `cam`: biển tròn viền đỏ nền trắng (cấm đi ngược chiều, cấm rẽ, giới hạn tốc độ…).
  - `nguy_hiem`: biển tam giác viền đỏ nền vàng.
  - `hieu_lenh`: biển tròn nền xanh dương hình trắng.
  - `chi_dan`: biển chữ nhật/vuông nền xanh dương hoặc xanh lá (tên đường, hướng đi, làn đường).
  - `phu`: biển chữ nhật nhỏ nền trắng gắn ngay dưới biển chính (làm track `phu` riêng).
- **Không gán:** biển quảng cáo, bảng hiệu/hộp đèn cửa hàng ban đêm (`c08`), logo/hoa trang trí, hoặc biển nhìn từ **mặt sau / nghiêng hẳn** không đọc được mặt biển.
- **Kích thước tối thiểu:** cạnh ngắn **< 10 px** thì không gán; khi xe tiến lại gần và cạnh ngắn đạt **≥ 10 px** mới bắt đầu track.

---

## 3. 5 quy tắc cho chuỗi video (giữ ID & chống lỗi QCV)

1. **Giữ ID:** 1 vật thật = 1 track xuyên suốt thời gian xuất hiện trong clip. Không gộp 2 vật vào 1 ID, không tách 1 vật thành 2 ID. Sửa ở keyframe (khoảng 3–5 frame/lần), để CVAT nội suy và chỉnh lại frame nào bị lệch/nhảy > 10 px (tránh lỗi QCV-23).
2. **Che khuất (`Occluded` vs `Outside`):**
   - Che một phần: giữ track, bật *Occluded*, vẽ đủ cả phần bị che theo vị trí hợp lý.
   - Che hoàn toàn **≤ 5 frame**: bật *Outside* ở các frame bị che, khi hiện lại đúng vị trí dự kiến thì tắt *Outside* và **giữ nguyên ID cũ**. Không để hở 1–2 frame vô lý giữa track (lỗi QCV-21/24 `Frame gaps`).
3. **Kết thúc track:** bật *Outside* ở frame **đầu tiên** vật ra khỏi khung hình, nhỏ hơn 10 px, hoặc bị che hoàn toàn > 5 frame. Không để track "treo" tới frame cuối khi vật đã biến mất.
4. **Mở track mới:** khi vật mới vào khung hình / đạt 10 px, hiện lại sau > 5 frame bị che, hoặc vạch đứt đoạn hẳn qua giao lộ rồi xuất hiện đoạn vạch mới. Vạch đổi kiểu (`dut` → `lien`) trên cùng một đường thì **giữ nguyên ID**, chỉ đổi thuộc tính `type`.
5. **Đổi thuộc tính ổn định:** chỉ đổi tại frame thực tế thay đổi và giữ ổn định ≥ 2 frame; không để thuộc tính nhảy qua lại giữa 2 frame liên tiếp (lỗi QCV-22 `Flicker`).

---

## 4. Vùng không gán

- **Bảng taplo, tay lái, đồng hồ** ở 1/3 dưới ảnh (`c08`) và **nắp capo / taplo** ở 1/4 dưới ảnh (`c07`).
- **Gương chiếu hậu, giá camera** phía trên giữa ảnh (`c08`), **cần gạt nước, giọt mưa, phản chiếu trên kính lái** (`c08`).
- **Một phần xe / mũ bảo hiểm / gương** của người quay lọt vào mép ảnh (`c05`).
- **Ánh đèn phản chiếu trên mặt đường ướt** (`c07`, `c08`): không phải đèn giao thông.

---

## 5. Checklist tự kiểm trước khi nộp Round 2

1. Chạy kiểm tra track cho từng file của mình:
   ```powershell
   python scripts/check_tracks.py data/cvat_export/NewHorizon_<clip>_<Ten>.xml
   ```
   Đảm bảo `Flicker = 0`, `Frame gaps = 0`, và rà soát các cảnh báo `Jitter (> 10px)`.
2. Không còn giá trị `chua_ro` trong file export.
3. Export bằng `create_cvat_tasks.py --export` (không export tay từ UI CVAT).
