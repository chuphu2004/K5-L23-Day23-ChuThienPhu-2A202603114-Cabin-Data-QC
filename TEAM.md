# Nhóm Day 23 · Cabin Data QC

- Tên nhóm: ChuThienPhu-2A202603114
- Level/lớp: L2
- URL fork public: https://github.com/chuphu2004/K5-L23-Day23-ChuThienPhu-2A202603114-Cabin-Data-QC

| MSSV | Họ và tên | Phần việc | Người kiểm chéo |
| --- | --- | --- | --- |
| 2A202603114 | Chu Thien Phu | Người 1 · Hồ sơ + DMS: TODO-1, 2, 3, 4; issue hồ sơ/DMS; `prompt_ai.md` | Nguyễn Việt Anh |
| 2A202603095 | Nguyễn Việt Anh | Người 2 · Bài 3/4 + OMS: TODO-5, 6, 7; issue OMS/Bài 3; Ô 4; soát fork | Chu Thien Phu |

| Việc | Người phụ trách | Bằng chứng |
| --- | --- | --- |
| Setup và tích hợp script | Người 2 (giữ `main()`) | `ket-qua/report_CAB-B01.csv` |
| Đối chiếu cờ DMS, OMS và hồ sơ | Người 1: hồ sơ + DMS · Người 2: OMS + Bài 3 | `ket-qua/issue_list.csv`, `ket-qua/issue/` |
| Tổng hợp Ô 4 và quyết định lô | Người 2 (Người 1 soát) | `report/team/group_report.md` |
| Soát fork và hồ sơ nộp | Người 2 | `git status`, URL fork public |

## Quy ước làm chung

- Mỗi người **chỉ sửa hàm TODO của mình** trong `src/kiem_cabin.py` để tránh conflict. Chỉ Người 2 sửa `main()`
  (kể cả bỏ `hoso_thieu_phieu_co_ban` sau khi Người 1 xong TODO-1).
- Trước khi push: `git pull --rebase`, rồi chạy lô luyện và dán số precision/recall vào commit message:
  ```sh
  python src/kiem_cabin.py luyen/CAB-L01 --out r_luyen.csv
  python src/cham_report.py r_luyen.csv luyen/dap_an_CAB-L01.csv
  ```
- Dùng đúng mã quy tắc trong `docs/ma-quy-tac.md`. Mục tiêu lô luyện: recall ≥ 85%, precision ≥ 75%.
- Mỗi người tự làm `report/team/<MSSV>_<HoTen>.md` và tự nộp Ô 5 (`local/tu_cham_<MSSV>.csv`) trên LMS.

## Việc của Người 2 (chi tiết)

Đọc trước: `src/cabin_chuan.py` (SKELETON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE), README mục "Năm điều dễ sai".
Dữ liệu đã nạp sẵn trong `nap_lo()`: `L["diem"][(clip, frame)]` (face_points), `L["anh"][image_id]` (annotation COCO),
`L["pose"][person_ann_id][point]` (pose_points), `L["ten_lop"][category_id]`.

### TODO-5 · Bài 3 cấu trúc (`phan=dms`, `doi_tuong=clip`, `vi_tri=start-end`, gộp frame bằng `gop_frame()`)
| Mã | Quy tắc |
| --- | --- |
| `trung_point_id` | Một point_id xuất hiện > 1 lần trong cùng (clip, frame) |
| `thieu_skeleton` | Mọi điểm của một skeleton không có dòng nào |
| `occ_va_out` | Điểm có occluded=1 và outside=1 |
| `dao_trai_phai` | mean x mattrai (14–21) ≥ matphai (22–29), hoặc longmaytrai (0–4) ≥ longmayphai (5–9). **Theo ảnh** |

Lô luyện cần bắt: cab_9002 160-190 (đảo), cab_9003 40-49 (trùng ID 20), cab_9003 300-310 (điểm 33).

### TODO-7 · Bài 4 pose (`phan=oms`, `doi_tuong=image_id`, `vi_tri=ann=<id>`)
| Mã | Quy tắc |
| --- | --- |
| `thieu_pose` | Box person không có dòng nào trong pose_points |
| `pose_occ_out` | Điểm occluded=1 và outside=1 |
| `pose_thieu_scope` | < 6 điểm Visible, còn mốc đầu 1–5, mà scope ≠ `UNCERTAIN_SCOPE` |
| `pose_dao_lr` | x(7) ≥ x(6) hoặc x(13) ≥ x(12). **Không kiểm cổ tay** (khoanh tay hợp lệ) |

Lô luyện cần bắt: ảnh 10 ann=54 (đảo L/R), ảnh 12 ann=69 (thiếu scope).

### TODO-6 · Bài 2 mặt nạ dây (category `seatbelt`, attributes `part`, `seat`) — khó nhất, làm sau cùng
| Mã | Quy tắc |
| --- | --- |
| `thieu_mat_na` | person belt=fastened mà ghế đó không có mặt nạ part=diagonal |
| `mat_na_phu_tay` | Cổ tay pose 10/11 Visible nằm trong polygon dây chéo → `ann=<mask>;<person>` |
| `mat_na_trung` | Hai mặt nạ giao nhau > 30% diện tích mặt nạ nhỏ hơn (PIL `ImageDraw.polygon` + numpy) |

Lô luyện cần bắt: ảnh 8 ann=43 (thiếu mặt nạ), ảnh 9 ann=49;48 (phủ tay).

### Sau khi script xong
1. Chạy `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv`.
2. Mở **toàn bộ cờ OMS mức `cao`** bằng `python src/xem.py oms lo/CAB-B01 <image_id>`, cộng ~5 cờ Bài 3
   (`python src/xem.py dms lo/CAB-B01 <clip> <frame>`), ghi vào `ket-qua/issue_list.csv` theo `mau/issue_list.csv`
   (Người 1 ghi phần hồ sơ/DMS, tổng ≥ 20 dòng). Ảnh cắt để trong `ket-qua/issue/`.
3. Điền Ô 4 `report/team/group_report.md`: số liệu lấy từ report, cách chọn mẫu, phần lọt, quyết định lô + mã issue.
4. Soát fork: public, đủ tệp theo `SUBMISSION.md`, `git status --short` sạch.
