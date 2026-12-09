# Quy tắc nâng cao (+) · bằng chứng

Code: 4 hàm `tuychon_*` trong `src/kiem_cabin.py`. `tuychon_danh_tinh_nang_cao` **thay** `hoso_danh_tinh_co_ban` trong `main()`
(bắt được mọi thứ bản cơ bản bắt, và bỏ cờ nhầm "GPS tắt").

## Lô luyện CAB-L01 (`cham_report`)

| | Trước (+) | Sau (+) |
| --- | --- | --- |
| Bắt buộc | precision 95.0%, recall 73.1% | **precision 100%**, recall 73.1% (cờ nhầm `gps_bay` cab_2019 đã hết) |
| Điểm cộng | 0/5 | **recall 5/5**, precision 71.4% (2 cờ nhầm, đều `ghe_tre_khong_tre`, xem giới hạn) |

Bắt được: `nhay_diem` cab_9001 150, `diem_ngoai_hop` cab_9004 260, `seat_theo_hong` ảnh 3 ann=19,
`belt_khong_can_cu` ảnh 13 ann=73, `ghe_tre_khong_tre` ảnh 15 ann=83. Mẫu hợp lệ đối chứng không bị cờ:
cab_2019 "GPS tắt" (danh tính), ảnh 14 ann=77 (che chân nhưng thấy dây, vai Visible), ảnh 2 ann=13 (lệch ghế nhưng đã có `trung_ghe`).

## Lô chấm CAB-B01 — đã mở ảnh

| Nhóm | Cờ | Bằng chứng | Kết luận |
| --- | --- | --- | --- |
| Danh tính | `tran.thi.binh_dms03.mp4` · file · `danh_tinh_ten_nang_cao` | manifest.csv cột file | lỗi thật: tên người chữ thường, đổi tên P031_… |
| Danh tính | cab_2078.mp4 · ghi_chu · `danh_tinh_gps_nang_cao` | ghi_chu "bãi thử 21.0131, 105.7768" (không có chữ GPS) | lỗi thật: xoá toạ độ |
| Danh tính | cab_2276.mp4 · ghi_chu · `danh_tinh_bien_so` | ghi_chu "xe 30A-512.34, cửa trái" | lỗi thật: xoá biển số |
| Danh tính | cab_2019.mp4 "GPS tắt khi thu" | không cờ | hợp lệ đối chứng |
| MAR | cab_1008 124-175 · `mar_vs_nhan` | `ket-qua/issue/xem_cab_1008_f150.png`: miệng há to, MAR ~1, nhãn xen kẽ closed/talk | lỗi thật: ngáp bị gán talk/closed |
| Bài 3 | cab_1001 180 · `nhay_diem` | `ket-qua/issue/xem_cab_1001_f180.png`: vòng môi ngoài lệch sang phải miệng | lỗi thật: đặt lại điểm frame 180 |
| Bài 3 | cab_1007 90 · `diem_ngoai_hop` | `ket-qua/issue/xem_cab_1007_f90.png`: điểm 11 (sống mũi) ở x≈850, ngoài hộp mặt | lỗi thật |
| OMS | ảnh 15 ann=107;106 · `ghe_tre_lech` (+ `seat_theo_hong` ann=107) | `ket-qua/issue/xem_oms_15.png`: trẻ ngồi trong ghế trẻ em S4 nhưng gán seat=S5 | lỗi thật: sửa seat=S4 |
| OMS | ảnh 33 ann=219 · `belt_khong_can_cu` | `ket-qua/issue/xem_oms_33.png`: vật che ngực S5, hai vai Occluded, không có mặt nạ dây | lỗi thật: belt=unknown |
| OMS | ảnh 38 ann=246 · `seat_theo_hong` | `ket-qua/issue/xem_oms_38.png`: đầu nghiêng sang S4, hông ở S3, dây gán S3 | lỗi thật: sửa seat=S3 |
| OMS | ảnh 36 ann=237 · `ghe_tre_khong_tre` | `ket-qua/issue/xem_oms_36.png`: có trẻ trong ghế S3 nhưng không có box person | lỗi thật: thêm person child S3 |
| OMS | ảnh 10, 18, 37, 39 · `ghe_tre_khong_tre` | `ket-qua/issue/xem_oms_10.png` (các ảnh khác tương tự): ghế trống | hợp lệ: giữ nguyên |
| Kịch bản | `lech_kich_ban` | 0 cờ trên cả hai lô | — |

## Giới hạn và chỗ đã sửa

- **`ghe_tre_khong_tre` không phân biệt được ghế trống với trẻ thiếu nhãn** (script không nhìn ảnh). Để mức `thap`; trên CAB-B01
  1/5 là lỗi thật. Đã bỏ cờ khi có người nằm trong box ghế (trường hợp đó thuộc `ghe_tre_lech`/`trung_ghe`).
- **`lech_kich_ban` đếm hành vi theo nhãn frame** (đoạn đủ dài), không đếm dòng events.csv. Bản đầu đếm events và cờ lại
  đúng những clip TODO-3 đã cờ (cab_9002 thiếu sự kiện, cab_9004 sự kiện chớp mắt), nên mới sửa thành bắt clip quay lệch kịch bản.
- **`seat_theo_hong`** bỏ qua người đã trùng ghế (đã có `trung_ghe` mức cao). **`nhay_diem`** bỏ điểm ngoài hộp (đã có `diem_ngoai_hop`)
  và chỉ cờ khi lệch cả frame trước lẫn sau, để quay đầu nhanh không bị cờ.
- **Ngưỡng MAR 0,5 là tuyệt đối**, đo trên hai lô (khép ~0,05, nói ~0,15–0,3, ngáp ~0,6–1,1). Bỏ qua mouth=occluded (khẩu trang).
- **`thu_tu_doc` không làm**: đáp án lô luyện coi mặt ngửa (camera táp-lô, kịch bản DMS-06) là hợp lệ, quy tắc chỉ thêm cờ nhầm.
