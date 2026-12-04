# Guideline v0 — Nhóm NewHorizon (Road v2.0, video 20 frame / 4 s)

Phạm vi: chỉ gán **phần tử đường**. Không gán xe máy, ô tô, xe tải, xe buýt, người; khi chúng che phần tử đường thì
đánh dấu phần tử đó **occluded** (nút *Occluded* có sẵn của CVAT, không phải thuộc tính riêng).

## 1. Lớp nhãn đã chọn (5/9 lớp) và lý do

| Lớp | Hình vẽ | Thuộc tính bắt buộc | Lý do chọn (đếm trên contact sheet 10 clip) |
|---|---|---|---|
| `drivable` | polygon | — | Có ở 10/10 clip; 4/10 là hẻm / vạch mờ (c02, c03, c05, c08) nên vùng xe chạy là thông tin chính |
| `lane` | polyline | `type`: `lien` / `dut` / `lien_doi` / `dut_doi` / `lien_dut`; `color`: `trang` / `vang` | Vạch thấy rõ ở 8/10 clip (c01, c03, c04, c06, c07, c08, c09, c10); c07 có vạch vàng |
| `road_curb` | polyline | — | Mép đường / dải phân cách rõ ở 6/10 clip (c03, c05, c06, c08, c09, c10) |
| `traffic_light` | rectangle | `color`: `do` / `vang` / `xanh` / `tat` | 3 clip giao lộ có đèn (c04, c06, c10), trong đó c06 là overlap clip |
| `traffic_sign` | rectangle | `group`: `cam` / `nguy_hiem` / `hieu_lenh` / `chi_dan` / `phu` | Có ở 5/10 clip (c02, c04, c06, c09, c10); c06 có biển chỉ dẫn lớn |

Không chọn ở v0: `crosswalk` (chỉ rõ ở c04), `road_arrow` (chỉ c10), `stop_line`, `road_text` (không thấy rõ).
Giá trị `chua_ro` (mặc định của pre-label) **không được để lại** sau Round 1, trừ khi thật sự không nhìn ra (ghi edge-case log).

**Cách vẽ từng lớp**
- `drivable`: phần mặt đường nhựa **cùng chiều** xe quay, giới hạn bởi mép đường / dải phân cách / vạch giữa
  hai chiều. Không gồm vỉa hè, lề đất, đảo giao thông. **Không khoét lỗ** quanh xe đang chạy trên đường. Tối đa ~20 điểm.
- `lane`: vẽ theo **đường giữa** của vạch sơn, từ điểm gần camera nhất tới điểm xa nhất còn phân biệt được.
  Vạch đứt vẽ **một** polyline nối qua các khoảng trống. Không tính vạch qua đường, vạch dừng, mũi tên là `lane`.
  `type` và `color` lấy theo **đoạn gần camera nhất** (nửa dưới ảnh).
- `road_curb`: vẽ theo **chân** vỉa hè / dải phân cách / bó vỉa, phía tiếp giáp mặt đường. Gồm cả dải phân cách
  sơn sọc đỏ trắng (c09, c10) và chân hàng rào giữa đường (c03). Mép đường lề đất không có bó vỉa: **không** vẽ.
- `traffic_light`: khung ôm **cả hộp đèn** đang quay về phía camera; mỗi hộp đèn một khung (một cần vươn có 2 hộp
  → 2 track). Không gồm bảng đếm ngược. `color` = màu bóng tròn đang sáng; tắt hẳn hoặc không thấy rõ → `tat`.
- `traffic_sign`: khung ôm mặt biển, không gồm cột. Biển tên đường, biển hướng đi → `chi_dan`; biển phụ dưới
  biển chính là track `phu` riêng. Biển quảng cáo, bảng hiệu cửa hàng, hoa / logo trang trí **không phải** biển báo.
- **Kích thước tối thiểu:** đèn / biển có cạnh ngắn < 10 px thì không gán; khi lớn dần qua 10 px thì bắt đầu track.

## 2. 5 quy tắc cho chuỗi video

1. **Giữ ID:** một vật thật = một track suốt thời gian nó ở trong hình. Không gộp hai vật vào một ID, không tách
   một vật thành hai ID. Vẽ ở keyframe (khoảng 5 frame một lần), để CVAT nội suy, chỉ sửa frame nào lệch.
2. **Bị xe máy che:** che một phần → giữ track, bật *Occluded*, vẽ cả phần bị che theo vị trí hợp lý (nối từ phần
   còn thấy). Che **hoàn toàn**: bật *Outside* ở các frame đó; hiện lại trong ≤ 5 frame (≤ 1 s) đúng vị trí dự kiến
   → tắt *Outside*, **giữ ID cũ**. Không chắc là cùng vật → mở track mới và ghi edge-case log.
3. **Kết thúc track:** bật *Outside* ở frame **đầu tiên** vật không còn trong hình, nhỏ hơn 10 px, hoặc bị che hoàn
   toàn quá 5 frame. Không để track "treo" tới frame 20 khi vật đã ra khỏi hình.
4. **Mở track mới:** khi vật mới đi vào hình / đạt 10 px; khi vật hiện lại sau > 5 frame bị che; khi vạch đứt
   đoạn hẳn rồi có một vạch khác bắt đầu (ví dụ qua giao lộ). Vạch **đổi kiểu** (đứt → liền) trên cùng một đường thì
   **không** mở track mới, chỉ đổi thuộc tính `type` (quy tắc 5).
5. **Đổi thuộc tính theo thời gian:** chỉ đổi đúng tại frame ngoài thực tế đổi (đèn chuyển màu, đoạn vạch gần
   camera đổi kiểu). Màu chỉ được đổi khi màu mới giữ **≥ 2 frame liền nhau**; 1 frame lóe / tối do camera thì giữ
   màu cũ. Không để thuộc tính nhảy qua lại giữa hai frame liền nhau (lỗi QCV-22).

## 3. Vùng không gán

- **Bảng taplo, tay lái, đồng hồ** ở 1/3 dưới hình (c08) và **nắp capo / taplo** ở 1/4 dưới hình (c07).
- **Gương chiếu hậu và giá camera** phía trên giữa hình (c08), **cần gạt nước, giọt mưa, phản chiếu trên kính** (c08).
- **Một phần xe / người quay** lọt vào mép hình (mũ bảo hiểm, gương ở mép phải c05).
- **Ánh đèn phản chiếu trên mặt đường ướt** (c07, c08): không phải đèn giao thông, không gán. Vạch nhìn xuyên qua
  vệt phản chiếu vẫn gán nếu còn thấy rõ.
- Chữ giờ / tốc độ / GPS in trên hình: 10 clip hiện **không có**; nếu gặp thì không gán và ghi cột `note` của `sources.csv`.
- Đèn / biển nhìn từ **mặt sau** hoặc nghiêng hẳn (không đọc được mặt biển / không thấy bóng đèn).

## 4. Ca còn chưa rõ (theo dõi trong `qc/edge_cases.csv`)

- Đèn có **bóng tròn đỏ và mũi tên xanh cùng sáng** (c04): v0 lấy màu bóng tròn (`do`); có cần thêm thuộc tính mũi tên không?
- **Bảng đếm ngược** cạnh đèn (c06, c10): v0 không gán, không tính vào khung đèn.
- **Dải phân cách sọc đỏ trắng** (c09, c10) là `road_curb` hay vùng không gán?
- **Mép đường lề đất** không bó vỉa (c04): v0 không vẽ `road_curb`, chỉ là biên của `drivable`.
- `drivable` ở giao lộ (c04, c10) và chỗ mở dải phân cách: có lấy cả mặt đường ngang không?
- Đêm mưa (c08): vạch mờ dưới vệt phản chiếu — khi nào coi là "không nhìn ra" để không gán?
