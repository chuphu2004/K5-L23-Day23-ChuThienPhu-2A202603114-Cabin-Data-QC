# Báo cáo cá nhân · Day 23

- **MSSV:** 2A202603095
- **Họ và tên:** Nguyễn Việt Anh
- **Tên nhóm:** Cabin Data QC (Người 2, làm việc trên nhánh `vanh`)

## Phần việc và bằng chứng

- **Cập nhật phân công & code script QC ([src/kiem_cabin.py](file:///d:/01_Projects/ai-thuc-chien/day23/src/kiem_cabin.py)):**
  - Hoàn thành 3 phần bắt buộc: `TODO-5` (cấu trúc Bài 3: `trung_point_id`, `thieu_skeleton`, `occ_va_out`, `dao_trai_phai`), `TODO-7` (pose Bài 4: `thieu_pose`, `pose_occ_out`, `pose_thieu_scope`, `pose_dao_lr`), `TODO-6` (mặt nạ Bài 2: `thieu_mat_na`, `mat_na_phu_tay`, `mat_na_trung`).
  - Hoàn thành 2 phần tuỳ chọn: `tuychon_oms_nang_cao` và `tuychon_bai3_vi_tri`.
  - Kết quả trên lô luyện `CAB-L01`: đạt **100% Recall (26/26)** và **89.7% Precision** phần bắt buộc (**40/40 điểm**), cùng **100% Recall (5/5)** phần điểm cộng.
- **Kiểm tra lô `CAB-B01` & lập danh sách lỗi ([ket-qua/issue_list.csv](file:///d:/01_Projects/ai-thuc-chien/day23/ket-qua/issue_list.csv)):**
  - Chạy xuất [ket-qua/report_CAB-B01.csv](file:///d:/01_Projects/ai-thuc-chien/day23/ket-qua/report_CAB-B01.csv) (71 cờ).
  - Mở ảnh kiểm tra toàn bộ 11 cờ OMS mức `cao` (lưu ảnh trong `ket-qua/issue/`) và đối chiếu 5 cờ Bài 3 (`I-001` → `I-016`).
  - Tổng hợp Ô 4 tại [report/team/group_report.md](file:///d:/01_Projects/ai-thuc-chien/day23/report/team/group_report.md) với đề xuất **Rework**.

## Điều rút ra

Khi máy báo cờ `thieu_mat_na` (thiếu mặt nạ dây chéo ở ghế đã thắt dây), không nên chỉ nhìn cờ rồi vẽ thêm mặt nạ ngay mà **phải mở ảnh lên xem**. Thực tế ở lô `CAB-B01` có 2 ca rất điển hình:
- Ảnh `33` (`ann=219`): vùng ngực bị hộp đen che kín, thực chất không đủ căn cứ gán `fastened` nên lỗi gốc là phải sửa `belt=unknown`, không phải vẽ thêm mặt nạ.
- Ảnh `38` (`ann=246`): người nghiêng đầu sang S4 nhưng hông và dây an toàn đều nằm ở S3, nên lỗi gốc là gán nhầm `seat=S4` thay vì `S3`.
Nhờ mở ảnh kiểm tra mới sửa đúng gốc rễ thay vì sửa chồng lỗi mới lên dữ liệu.
