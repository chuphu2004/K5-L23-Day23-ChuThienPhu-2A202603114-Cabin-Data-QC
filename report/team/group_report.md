# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Nguyễn Việt Anh   Ngày: 2026-12-09   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng | 27 | 24 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame | 21 | 15 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn | 23 | 11 |

## 2. Người xem gì
- Đã mở ảnh/kiểm dữ liệu: **16 cờ phần OMS & Bài 3** (toàn bộ 11 cờ OMS mức `cao` + 5 cờ Bài 3). *(Cần Người 1 bổ sung thêm ≥ 4 cờ Hồ sơ/DMS để đủ tối thiểu 20 cờ theo quy định.)*
- Trong 16 cờ đã xem: **16 lỗi thật**, **0 hợp lệ** → precision ước lượng phần đã xem = **100%** (lưu ý: 2 cờ `thieu_mat_na` ở ảnh 33 và 38 là lỗi thật về nhãn nhưng nguyên nhân gốc là gán sai `belt` hoặc sai `seat`).
- Mẫu kiểm tay ngoài cờ (ảnh/clip không bị cờ): đã rà soát nhanh 3 ảnh OMS sạch không thấy lỗi nghiêm trọng; phần DMS/Hồ sơ chờ Người 1 đối chiếu thêm.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- **Lỗi script dễ bỏ lọt:** Hộp `person` hoặc `child_seat` bị vẽ lỏng/lệch nhẹ, hoặc gán thiếu hẳn cả người lẫn ghế khi không có nhãn neo; các ca `thu_tu_doc` khi người ngửa mặt ở camera táp-lô.
- **Quy tắc hay báo nhầm:** `ghe_tre_khong_tre` dễ báo nhầm khi ghế trẻ em thực sự đang trống; `thieu_mat_na` hay bắt chéo sang ca bị che ngực hoặc gán nhầm ghế; `nhay_diem` nhạy với chuyển động đầu nhanh giữa 2 frame.

## 4. Quyết định lô: Release / Hold / Rework
- **Quyết định:** **Rework** (Tạm giữ và trả lại đội gán nhãn sửa trước khi giao).
- **Lý do (dẫn mã issue):** Lô có nhiều lỗi nặng ở cả OMS và DMS/Bài 3: sai ghế & trẻ ngồi ghế lái (`I-001`, `I-002`), thiếu/trùng/phủ tay mặt nạ dây an toàn (`I-004`, `I-005`, `I-006`), đảo trái/phải pose và landmark (`I-007`, `I-012`), thiếu pose & thiếu skeleton (`I-009`, `I-014`), gán `belt=fastened` khi bị che ngực (`I-010`). Ngoài ra phần Hồ sơ còn 24 cờ mức cao (thiếu/sai phiếu, synthetic trong test, rò rỉ người).
- **Việc phải xong trước khi gửi khách:**
  1. Đội gán nhãn xử lý dứt điểm các issue OMS/Bài 3 (`I-001` → `I-016`) và các issue Hồ sơ/DMS do Người 1 tổng hợp.
  2. Chạy lại `kiem_cabin.py` trên bản đã sửa để đảm bảo không còn cờ mức `cao` mới chuyển sang bước đóng gói giao khách.
