# Memo Quyết Định (Task 6)

Nhóm: NewHorizon   Guideline: v1   Ngày: 2026-12-05   Dữ liệu: 10 clip / 200 frame (0 tự quay, 10 Creative Commons — Pexels License)
Mẫu kiểm: 60 nhãn (>= 60) · lỗi nặng: 0 · lỗi chính: 3.3% (2/60) · lỗi nhẹ: 8.3% (5/60) · lỗi dữ liệu (QCD): 0 (PASSED: 0 errors, 0 warnings)
Đồng thuận (2 overlap clip `c06` / `c08`): F1 `0.731 / 0.514` -> `0.890 / 0.888` (`0.832–0.939`), polyline dev `12.08 / 10.25 px` -> `2.59 / 2.57 px` (`<= 5 px`), kappa `0.588 / 0.410` -> `0.985 / 1.000`, ID switch `0 -> 0`, Mean F1 vs team-gold `0.946` (`c06`) & `0.944` (`c08`)
Quyết định: **Release** — lý do: Đạt toàn bộ tiêu chí QC (`check_dataset.py` 0 lỗi, `qc2_sheet.csv` đủ 60 nhãn với 0 lỗi nặng và lỗi chính 3.3% <= 5%, IAA v1 trên 5 thành viên đều đạt 0.832–0.939, không có ID switch/flicker).
Rủi ro còn lại: Clip đêm mưa (`c08`) có giọt mưa trên kính và vệt phản chiếu đèn làm mờ vạch ở khoảng cách xa; cần bổ sung export 2 clip riêng `c01`, `c02` (phân công của Hiếu) và xác nhận đủ >= 3 form CR đã nộp trên Google Form của lớp trước khi đóng gói nộp Drive.
