# Guideline v0 (Nhóm ...)

## 1. Các lớp nhãn đã chọn (4–5 lớp chính theo Road v2.0)
| Lớp | Hình vẽ | Thuộc tính bắt buộc | Lý do chọn |
|---|---|---|---|
| `lane` | polyline | `type`, `color`, `occluded` | ... |
| `road_curb` | polyline | `occluded` | ... |
| `drivable` | polygon | `occluded` | ... |
| `traffic_light` | bbox | `color`, `occluded` | ... |
| `traffic_sign` | bbox | `group`, `occluded` | ... |

## 2. 5 quy tắc quan trọng cho chuỗi video
1. **Giữ ID:** ...
2. **Xử lý khi bị xe máy che (occluded):** ...
3. **Khi nào kết thúc một track:** ...
4. **Khi nào mở track mới:** ...
5. **Đổi thuộc tính theo thời gian (tránh flicker):** ...

## 3. Vùng không gán (Ignore regions)
- Chữ giờ, tốc độ, tọa độ GPS in trên hình dashcam.
- Nắp capo xe quay, giá đỡ điện thoại, vết bẩn/phản chiếu trên kính lái.

## 4. Danh sách ca còn chưa rõ (Open questions)
- ...
