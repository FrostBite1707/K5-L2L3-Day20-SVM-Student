# Báo cáo Đồng thuận (IAA) — v0 và v1 (Nhóm NewHorizon)

- **2 Overlap Clips:** `c06` (giao lộ ban ngày, có đèn giao thông và biển chỉ dẫn), `c08` (đêm mưa, mặt đường ướt phản chiếu, dải phân cách bên trái)
- **Thành viên tham gia:** v0, v1 gồm 5 thành viên (`Binh`, `Dieu`, `Phi`, `Tuong`, `Hieu` — 10 cặp)
- **Bản lưu v0:** `data/cvat_export/v0/`

---

## 1. Bảng so sánh v0 -> v1 (Trung bình trên 2 overlap clip)

| Chỉ số | v0 (`c06` / `c08`) | v1 (`c06` / `c08`) | Ghi chú |
|---|---|---|---|
| F1 tổng thể (mean) | `0.731` / `0.514` (min `0.311`, max `0.854`) | **`0.890` / `0.888`** (min `0.832`, max `0.939`) | Đạt ngưỡng >=`0.8` trên toàn bộ 20 cặp |
| Độ lệch đường vạch (px) | `12.08 px` / `10.25 px` (max `19.44 px`) | **`2.59 px` / `2.57 px`** (1.74–4.04 px) | Đạt chuẩn `<= 5 px` trên 100% các cặp |
| Cohen's kappa (mean) | `0.588` / `0.410` (min `0.000`) | **`0.985` / `1.000`** (min `0.924`) | Đạt chuẩn `>= 0.8` (đã loại bỏ `chua_ro`) |
| ID switch | `0` / `0` | **`0` / `0`** | Không nhảy ID track |
| Flicker | `0` / `0` | **`0` / `0`** | Đạt QCV-22 (không nhấp nháy thuộc tính) |

---

## 2. Độ đồng thuận v1 theo từng thành viên (Min / Mean / Max F1)

| Thành viên | `c06` (Min / Mean / Max) | `c08` (Min / Mean / Max) | Đánh giá |
|---|---|---|---|
| `Binh` | `0.852` / `0.891` / `0.928` | `0.832` / `0.876` / `0.908` | Đạt (trong ngưỡng >=`0.8`) |
| `Dieu` | `0.857` / `0.885` / `0.914` | `0.861` / `0.897` / `0.938` | Đạt (trong ngưỡng >=`0.8`) |
| `Hieu` | `0.857` / `0.898` / `0.939` | `0.872` / `0.892` / `0.920` | Đạt (trong ngưỡng >=`0.8`) |
| `Phi` | `0.852` / `0.862` / `0.883` | `0.832` / `0.863` / `0.881` | Đạt (trong ngưỡng >=`0.8`) |
| `Tuong` | `0.883` / `0.916` / `0.939` | `0.881` / `0.912` / `0.938` | Đạt (trong ngưỡng >=`0.8`) |

---

## 3. Chi tiết F1 từng cặp ở v1

| Cặp thành viên | `c06` F1 (Polyline dev) | `c08` F1 (Polyline dev) |
|---|---|---|
| `Binh` vs `Dieu` | `0.879` (`4.04 px`) | `0.890` (`2.82 px`) |
| `Binh` vs `Hieu` | `0.906` (`2.86 px`) | `0.872` (`2.15 px`) |
| `Binh` vs `Phi` | `0.852` (`1.98 px`) | `0.832` (`2.57 px`) |
| `Binh` vs `Tuong` | `0.928` (`1.74 px`) | `0.908` (`3.12 px`) |
| `Dieu` vs `Hieu` | `0.890` (`2.23 px`) | `0.901` (`2.53 px`) |
| `Dieu` vs `Phi` | `0.857` (`3.27 px`) | `0.861` (`2.57 px`) |
| `Dieu` vs `Tuong` | `0.914` (`1.80 px`) | `0.938` (`2.35 px`) |
| `Hieu` vs `Phi` | `0.857` (`3.95 px`) | `0.877` (`2.13 px`) |
| `Hieu` vs `Tuong` | `0.939` (`1.87 px`) | `0.920` (`2.11 px`) |
| `Phi` vs `Tuong` | `0.883` (`2.20 px`) | `0.881` (`3.33 px`) |

---

## 4. 3 chỗ đồng thuận thấp nhất ở v0 (đã xử lý sang v1)

1. **`road_curb` trên `c08` (F1 = `0.000` giữa `{Binh, Phi}` và `{Dieu, Tuong}`):** Một nửa nhóm vẽ theo mép trên dải cỏ, nửa còn lại vẽ theo chân bó vỉa tiếp giáp mặt đường nhựa. Đã thống nhất theo guideline vẽ đúng **chân bó vỉa** (phía tiếp giáp mặt đường).
2. **`lane` trên cả `c06` và `c08` (F1 = `0.000`–`0.256`, polyline dev lên tới `19.44 px`):** Có thành viên bỏ sót vạch (`Binh` ở `c06`, `Dieu` ở `c08`), nhầm vạch trái thành `road_curb` (`Binh` ở `c06`), bất đồng `type` (`lien` vs `dut`) và còn để `chua_ro` (`Tuong`, `Binh`). Đã thống nhất vị trí đường giữa vạch và thuộc tính (`c06`: `lien`/`trang`; `c08`: `dut`/`trang`).
3. **`traffic_light` (`c06`) & `traffic_sign` (`c08`) (Kappa `0.000`–`0.650`, F1 `traffic_sign` `c08` = `0.293`–`0.421`):** Ở `c06`, `Phi` thiếu hộp đèn dọc trên cột bên phải và một số người để `color = chua_ro` hoặc đổi sang `tat` không đồng bộ; ở `c08`, `Binh` và `Phi` bỏ sót biển cấm bên trái (`cam`) và biển chỉ dẫn xuất hiện cuối clip (`chi_dan`). Đã thống nhất đủ đối tượng đạt kích thước tối thiểu `>= 10 px` và điền đầy đủ thuộc tính.
