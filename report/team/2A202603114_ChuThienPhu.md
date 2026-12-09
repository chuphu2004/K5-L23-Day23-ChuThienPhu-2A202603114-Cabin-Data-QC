# Báo cáo cá nhân · Day 23

- MSSV: 2A202603114
- Họ và tên: Chu Thien Phu
- Tên nhóm: ChuThienPhu-2A202603114

## Phần việc và bằng chứng

Tôi là Người 1 (hồ sơ + DMS) theo `TEAM.md`. Code viết cùng trợ lý AI (Claude); quy tắc lấy từ guideline, mỗi bước kiểm bằng
`cham_report.py` trên lô luyện CAB-L01 và mở ảnh trước khi ghi issue.

| Việc | Bằng chứng |
| --- | --- |
| TODO-1 phiếu đồng ý: chỉ clip `source=real`; `thieu_phieu`, `phieu_khong_ton_tai`, `phieu_sai_nguoi`, `phieu_khong_hop_le` (thiếu tick, người tick khác, đã rút). Bỏ checker phiếu cơ bản khỏi `main()` | `src/kiem_cabin.py` commit `cc481f0` |
| TODO-2 chia tập + ma trận phủ: `synth_trong_test`, `ro_ri_nguoi`, `o_thieu` (đếm clip thật theo phụ kiện × ánh sáng) | commit `cc481f0` |
| TODO-3 sự kiện ↔ nhãn frame: `su_kien_vs_frame`, `frame_thieu_su_kien`, `gia_tri_khong_hop_le`, `chong_lan` | commit `372cad3` |
| TODO-4 EAR theo từng clip: ngưỡng 45% trung vị EAR lúc mở của chính clip, mỗi mắt riêng, đoạn ≥ 5 frame | commit `372cad3` |
| Issue list phần hồ sơ (I-001 – I-016) và DMS (I-017 – I-026), ảnh frame trong `ket-qua/issue/` | `ket-qua/issue_list.csv` |
| Quy tắc nhờ AI (TODO-3) với bộ thử 5 sai / 5 đúng | `ket-qua/prompt_ai.md`, `tests/test_prompt_ai.py` |

Kết quả trên lô luyện (phần bắt buộc):

| Mốc | Cờ | Precision | Recall |
| --- | ---: | ---: | ---: |
| Bản gốc | 30 | 26.7% | 30.8% (8/26) |
| Sau TODO-1, 2 | 25 | 94.1% | 61.5% (16/26) — hồ sơ 12/12 |
| Sau TODO-3, 4 | 30 | 95.0% | 73.1% (19/26) — DMS 6/8, 2 lỗi còn lại thuộc TODO-5 của Người 2 |

Trên lô chấm CAB-B01, phần hồ sơ có 27 cờ (24 từ TODO-1, 2 và 3 cờ danh tính có sẵn) và 11 cờ DMS. Tôi đã kiểm hết cờ hồ sơ trong bảng gốc (15 lỗi thật, 1 hợp lệ:
cab_2019 "GPS tắt khi thu") và mở ảnh 10 cờ DMS (cả 10 là lỗi thật).

## Điều rút ra

**Cờ đúng nhưng sửa khác chỗ: cab_1003 frame 154-171 (I-022).** TODO-4 cờ đoạn này vì `eye=open` mà EAR dưới 45% mức mở của
clip. Nếu tin cờ ngay, sẽ sửa nhãn thành `closed`. Mở frame 160 (`ket-qua/issue/xem_cab_1003_f160.png`) thì mắt mở thật, người
đeo kính và có vệt lóa trên tròng trái ảnh, làm các điểm mắt 14–21 bị đặt dẹt. Nhãn `eye=open` đúng; việc cần làm là đặt lại
điểm Bài 3, không đổi nhãn. Ngược lại, cab_1004 frame 92-109 (I-023) cũng là cờ EAR, nhưng ảnh cho thấy mắt nhắm thật, nên ở đó
mới sửa nhãn. Cùng một cờ, hai cách sửa: phải mở ảnh mới biết.

**Lỗi có thể bỏ lọt.** Bản đầu TODO-3 qua hết 5 ca sai nhưng ra 2 cờ nhầm ở bộ ca đúng (sự kiện ghi đảo start/end, sự kiện
chớp mắt quá ngắn). Tôi chỉ thấy khi thêm ca biên vào bộ đúng. Ngoài ra, TODO-3 tin nhãn frame: nếu cả nhãn frame lẫn sự kiện
cùng sai một cách khớp nhau (ví dụ annotator quên cả đoạn nhắm mắt), script không thấy. Phần này chỉ TODO-4 (EAR) hoặc mở video
theo mẫu mới bắt được; tôi sẽ đề nghị nhóm mở thêm một mẫu clip không bị cờ khi điền Ô 4.
