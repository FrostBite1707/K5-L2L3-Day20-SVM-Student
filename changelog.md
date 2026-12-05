# Changelog Guideline (v0 -> v1)

| Ngày | Phiên bản | Mã Form (CR) | Tóm tắt thay đổi | Ảnh hưởng lên nhãn đã gán |
|---|---|---|---|---|
| 2026-12-04 | v1.0 | CR-NewHorizon-01 | Chuẩn hoá quy tắc vẽ `lane` (đúng tâm vạch, 4–12 điểm, không đoán theo vệt phản chiếu ban đêm ở `c08`) và `road_curb` (đúng chân bó vỉa tiếp giáp mặt đường, không vẽ mép trên dải cỏ hay lề đất) | Vẽ lại `lane` và `road_curb` trên `c06`, `c08`; giảm độ lệch polyline từ `6.92–19.44 px` xuống `1.74–4.04 px` (`<= 5 px`) |
| 2026-12-04 | v1.0 | CR-NewHorizon-02 | Cấm để `color = chua_ro` trên `traffic_light`; chốt quy tắc chọn màu bóng tròn chính (`do`), chuyển sang `tat` khi đèn tắt/quá tối giữ `>= 2 frame` liên tiếp và không gộp bảng đếm ngược | Chuẩn hoá đủ 4 hộp đèn và thuộc tính `color` trên `c06`; nâng `Kappa (color)` từ `0.000–0.650` lên `0.924–1.000` |
| 2026-12-04 | v1.0 | CR-NewHorizon-03 | Cấm để `group = chua_ro` trên `traffic_sign`; phân biệt rõ 5 nhóm biển báo giao thông với bảng hiệu/hộp đèn cửa hàng ban đêm (`c08`) và áp ngưỡng cạnh ngắn `>= 10 px` | Bổ sung đủ biển báo hợp lệ (`nguy_hiem`, `cam`, `chi_dan`) và bỏ `chua_ro` trên `c08`; nâng F1 `c08` từ `0.311–0.854` lên `0.832–0.938` |
