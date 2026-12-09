# Nhờ trợ lý AI viết một quy tắc kiểm · TODO-3 sự kiện ↔ nhãn frame (DMS)

Người làm: Chu Thien Phu (2A202603114) · Trợ lý: Claude · Hàm: `todo3_dms_su_kien_vs_frame` trong `src/kiem_cabin.py`
Bộ thử chạy lại được: `python tests/test_prompt_ai.py` (in số cờ) hoặc `python -m unittest tests/test_prompt_ai.py`.

## Prompt đã dùng (4 phần)

> **1. Dữ liệu vào.**
> `dms/frames.csv` cột `clip, frame, face_x1..face_y2, eye, mouth, head, gaze, can_review`, mỗi dòng một frame, 30 fps.
> `dms/events.csv` cột `row, clip, event, start, end`; `event` ∈ {yawn, eyes_closed, phone}; start/end tính cả hai đầu.
> Đã nạp sẵn: `L["frames"][clip]` = list dòng frames.csv đã sắp theo frame, `L["events"][clip]` = list dòng events.csv.
> Có sẵn `runs(list_bool)` trả các đoạn True liên tiếp `(i, j)` theo chỉ số, `gop_frame(list_frame)` gộp frame liền nhau,
> `GIA_TRI` (tập giá trị hợp lệ mỗi cột), `SO_FRAME_TOI_THIEU = {"eyes_closed": 16, "yawn": 30, "phone": 30}`.
>
> **2. Quy tắc (chép từ guideline Day 21, không tự suy).**
> Sự kiện ↔ nhãn: eyes_closed ↔ eye=closed, yawn ↔ mouth=yawn, phone ↔ gaze=phone.
> a) Trong một sự kiện eyes_closed không được có frame eye=open → cờ `su_kien_vs_frame`, vị trí là đoạn frame open.
>    Sự kiện yawn/phone phải có ít nhất một nửa số frame mang nhãn tương ứng → nếu không, cờ `su_kien_vs_frame` cả sự kiện.
> b) Đoạn eye=closed liên tục ≥ 16 frame, mouth=yawn ≥ 30, gaze=phone ≥ 30 mà không có sự kiện cùng loại phủ
>    ít nhất một nửa đoạn → cờ `frame_thieu_su_kien`.
> c) Nhãn frame ngoài `GIA_TRI` (kể cả ô trống) → `gia_tri_khong_hop_le`, gộp theo đoạn.
> d) Hai sự kiện cùng loại trong một clip chồng nhau → `chong_lan`, vị trí là đoạn giao.
>
> **3. Kết quả ra.** Mỗi cờ gọi `flag("dms", clip, "a-b", quy_tac, "cao", "DMS", chi_tiet)`; một dòng trong
> `ket-qua/report_CAB-B01.csv` với cột `phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet`.
>
> **4. Ràng buộc.** Chỉ thư viện chuẩn và hàm có sẵn trong `kiem_cabin.py` / `cabin_chuan.py`; không đọc ảnh/video;
> mỗi quy tắc a–d dưới 15 dòng; không sửa hàm khác. Không gửi ảnh hay video, chỉ tên cột và vài dòng mô phỏng.

## Bộ thử 5 SAI / 5 ĐÚNG

Mỗi ca là một clip mô phỏng 60–80 frame, mặc định `eye=open, mouth=closed, head=front, gaze=road`.

| Ca | Dữ liệu | Mong đợi |
| --- | --- | --- |
| sai_1 | eye=closed 10-29; sự kiện eyes_closed 10-39 | 1 cờ `su_kien_vs_frame` 30-39 |
| sai_2 | không frame nào mouth=yawn; sự kiện yawn 0-39 | 1 cờ `su_kien_vs_frame` 0-39 |
| sai_3 | eye=closed 20-39 (20 frame); không sự kiện | 1 cờ `frame_thieu_su_kien` 20-39 |
| sai_4 | gaze=phone 10-49 (40 frame); không sự kiện | 1 cờ `frame_thieu_su_kien` 10-49 |
| sai_5 | gaze=phone 0-69; hai sự kiện phone 0-39 và 30-69 | 1 cờ `chong_lan` 30-39 |
| dung_1 | eye=closed 10-29; sự kiện eyes_closed 10-29 | 0 cờ |
| dung_2 | mouth=yawn 0-39; sự kiện yawn 0-39 | 0 cờ |
| dung_3 | eye=closed 10-19 (chớp 10 frame < 16); không sự kiện | 0 cờ |
| dung_4 | gaze=phone 10-49; sự kiện phone ghi đảo start=49, end=10 | 0 cờ ở quy tắc này (đã có `end_nho_hon_start`) |
| dung_5 | eye=closed 10-14; sự kiện eyes_closed 10-15 (6 frame) | 0 cờ ở quy tắc này (đã có `su_kien_qua_ngan`) |

## Kết quả thử

| Phiên bản | Bộ SAI (cần 5) | Bộ ĐÚNG (cần 0) | Lô luyện CAB-L01 |
| --- | --- | --- | --- |
| Bản AI viết lần 1 | 5 cờ | **2 cờ nhầm**: dung_4 `frame_thieu_su_kien` 10-49, dung_5 `su_kien_vs_frame` 15-15 | precision 86.4%, recall 73.1%, 2 cờ không khớp đáp án |
| Bản đã sửa (commit `372cad3`) | 5 cờ, đúng mã và vị trí | 0 cờ | precision 95.0%, recall 73.1%, 0 cờ không khớp |

## Chỗ phải sửa code AI viết

1. **Sự kiện gõ đảo start/end bị bỏ khỏi phép đối chiếu.** Bản đầu lọc `end >= start` trước khi so, nên đoạn
   gaze=phone có thật (cab_9003 100-239 ở lô luyện, dung_4 ở bộ thử) bị báo thiếu sự kiện. Lỗi gốc đã có cờ
   `end_nho_hon_start`, nên sửa bằng cách đổi lại `min/max(start, end)` rồi mới đối chiếu.
2. **Sự kiện quá ngắn bị cờ hai lần.** Sự kiện chớp mắt 6 frame (cab_9004 48-53, dung_5) có frame cuối mở mắt nên
   quy tắc a) cờ thêm `su_kien_vs_frame`. Sự kiện < `SO_FRAME_TOI_THIEU` đã có `su_kien_qua_ngan`, nên a) bỏ qua chúng.

Cả hai lỗi không lộ ra ở bộ SAI. Chỉ bộ ĐÚNG có ca biên (gõ đảo, chớp mắt) và lô luyện mới bắt được, nên cần thử cả hai bộ.

## Giới hạn còn lại

- Ngưỡng "một nửa" cho yawn/phone là guideline; một sự kiện lệch ít hơn nửa đoạn sẽ không bị cờ.
- Quy tắc không biết nhãn frame có đúng với video không: nhãn frame sai thì phải dùng TODO-4 (EAR) hoặc mở video.
