# Báo cáo Pre-label (Task 2)

- **Clip thử nghiệm:** `c04` (20 frames, giao lộ ban ngày có đèn giao thông, biển báo và vạch qua đường)
- **Model sử dụng:** `facebook/sam3` (chạy trên Google Colab T4 GPU qua `notebooks/prelabel_sam3.ipynb`, xuất định dạng CVAT for video 1.1 vào `data/prelabel/c01.xml … c10.xml`)
- **Lý do chọn cho Round 1:** Giữ pre-label SAM3 làm lớp gợi ý ban đầu cho `drivable` và vị trí sơ bộ các cụm `traffic_light` / `traffic_sign` giúp tiết kiệm thời gian khoanh vùng lớn, nhưng **bắt buộc phải chỉnh tay và xoá track nhiễu** (đặc biệt là các polyline `lane` tách mảnh và thuộc tính mặc định `chua_ro`).

## Thống kê trên 10 track đầu tiên
*(Đo bằng `python scripts/prelabel_acceptance.py data/prelabel/c04.xml data/cvat_export/NewHorizon_c04_Phi.xml --max-tracks 10`)*

| Chỉ số | Số lượng | Tỉ lệ (%) |
|---|---|---|
| Giữ (`accept`) | 0 | 0.0% |
| Sửa (`edit`) | 1 | 10.0% |
| Xoá (`delete`) | 9 | 90.0% |
| Bỏ sót (`missed`, obs ở mức frame) | 119 | - |
| ID switch trước khi sửa | 0 | - |

## 3 chỗ model bỏ sót / sai trên cảnh Việt Nam
1. **Nhận nhầm vạch qua đường, mép lề đất và bóng xe máy thành nhiều polyline `lane` vụn:** Trong 10 track đầu của `c04`, SAM3 sinh tới 9 track `lane` nhiễu/đứt đoạn không đúng chuẩn guideline (phải xoá toàn bộ 9/10 track), đồng thời polygon `drivable` vẫn cần chỉnh lại biên quanh mép đường và xe máy che khuất.
2. **Nhận nhầm bảng hiệu cửa hàng / đồng hồ đếm ngược thành `traffic_sign` và `traffic_light`:** Model tạo 5 track `traffic_light` và 4 track `traffic_sign` (dư so với 4 đèn và 2 biển thật trong `NewHorizon_c04_Phi.xml`), đồng thời không phân biệt được mặt trước/mặt sau biển và bỏ sót các vật nhỏ gần ngưỡng `10 px`.
3. **Không gán được thuộc tính chi tiết (toàn bộ mặc định `chua_ro`):** Pre-label không nhận diện được màu đèn (`do`/`vang`/`xanh`/`tat`), nhóm biển báo (`cam`/`nguy_hiem`/`chi_dan`…), kiểu/màu vạch (`lien`/`dut`, `trang`/`vang`), và dễ nhầm phản chiếu đèn trên mặt đường ướt ban đêm (`c08`).
