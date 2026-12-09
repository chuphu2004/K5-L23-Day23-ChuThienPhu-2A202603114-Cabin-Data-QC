# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Nguyễn Việt Anh, Chu Thien Phu   Ngày: 2026-12-09   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng | 29 | 26 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame | 18 | 15 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn | 21 | 11 |

## 2. Người xem gì
- Report tái tạo: 68 cờ (`ket-qua/report_CAB-B01.csv`). Đã mở ảnh/kiểm bảng **46 issue** (`ket-qua/issue_list.csv`) phủ **57/68 cờ**:
  toàn bộ 11 cờ OMS mức `cao` (I-027 – I-037), 5 cờ Bài 3 (I-038 – I-042), cờ pose mức `tb` (I-046), toàn bộ cờ Hồ sơ (I-001 – I-016 và I-043 – I-045, kiểm trong bảng gốc)
  và toàn bộ cờ DMS sự kiện/EAR (I-017 – I-026, mở frame bằng `xem.py`). 11 cờ còn lại là cờ điểm cộng mức `tb`/`thap` (ghế trẻ em, MAR, Bài 3 vị trí), đã mở và ghi trong `ket-qua/diem_cong.md`.
- Trong 46 issue: **45 lỗi thật**, **1 hợp lệ** (I-016: "GPS tắt khi thu", cờ của checker cơ bản, quy tắc nâng cao đã bỏ)
  → precision ước lượng phần đã xem ≈ **98%**. Ở phần điểm cộng, `ghe_tre_khong_tre` chỉ 1/5 là lỗi thật (ảnh 36).
- Hai cờ "đúng nhưng sửa khác chỗ": I-022 (cab_1003, EAR thấp do lóa kính → sửa điểm Bài 3, giữ nhãn `eye=open`)
  và `thieu_mat_na` ảnh 33, 38 (I-036, I-037: nguyên nhân gốc là `belt` không căn cứ / `seat` sai, không phải thiếu mặt nạ).
- Mẫu kiểm tay ngoài cờ: 3 ảnh OMS sạch không thấy lỗi nghiêm trọng. Đối chiếu lại toàn bộ nhãn OMS trên CVAT local
  (`src/cvat_check.py`): 264/264 nhãn khớp JSON.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- **Lỗi script dễ bỏ lọt:** Hộp `person` hoặc `child_seat` bị vẽ lỏng/lệch nhẹ, hoặc gán thiếu hẳn cả người lẫn ghế khi không có nhãn neo; các ca `thu_tu_doc` khi người ngửa mặt ở camera táp-lô (nhóm không chạy quy tắc này vì đáp án lô luyện coi là hợp lệ). Trên CVAT, thuộc tính thiếu được điền giá trị mặc định (ảnh 12 ann=85 hiện `belt=fastened`), nên kiểm trên CVAT có thể bỏ lọt `thieu_thuoc_tinh`.
- **Quy tắc hay báo nhầm:** `ghe_tre_khong_tre` dễ báo nhầm khi ghế trẻ em thực sự đang trống; `thieu_mat_na` hay bắt chéo sang ca bị che ngực hoặc gán nhầm ghế; `nhay_diem` nhạy với chuyển động đầu nhanh giữa 2 frame.

## 4. Quyết định lô: Release / Hold / Rework
- **Quyết định:** **Rework** (Tạm giữ và trả lại đội gán nhãn sửa trước khi giao).
- **Lý do (dẫn mã issue):** Lô có nhiều lỗi nặng ở cả OMS và DMS/Bài 3: sai ghế & trẻ ngồi ghế lái (`I-027`, `I-028`), thiếu/trùng/phủ tay mặt nạ dây an toàn (`I-030`, `I-031`, `I-032`), đảo trái/phải pose và landmark (`I-033`, `I-038`), thiếu pose & thiếu skeleton (`I-035`, `I-040`), gán `belt=fastened` khi bị che ngực (`I-036`). Hồ sơ: P021 đã rút đồng ý nhưng 5 clip còn trong lô (`I-003`), phiếu C026 thiếu mục và C045 do nhân viên tick (`I-004`, `I-005`), 2 clip thật thiếu phiếu (`I-001`, `I-002`), lộ tên/toạ độ/biển số (`I-014`, `I-015`, `I-043` – `I-045`), synthetic trong test và P002 rò rỉ train/test (`I-007` – `I-010`). DMS: sự kiện lệch/thiếu/chồng và nhãn mắt sai (`I-019` – `I-025`).
- **Việc phải xong trước khi gửi khách:**
  1. Xoá ngay 5 clip của P021 (đã rút đồng ý, `I-003`) và tạm giữ clip có phiếu chưa hợp lệ (`I-001` – `I-006`) trước mọi bước khác.
  2. Đội gán nhãn xử lý các issue DMS/Bài 3/OMS (`I-017` – `I-042`); team model sửa chia tập (`I-007` – `I-010`); thu thêm clip cho 3 ô ma trận thiếu (`I-011` – `I-013`).
  3. Chạy lại `kiem_cabin.py` trên bản đã sửa để đảm bảo không còn cờ mức `cao` mới chuyển sang bước đóng gói giao khách.
