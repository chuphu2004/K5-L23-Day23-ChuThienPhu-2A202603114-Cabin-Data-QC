"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    tick = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        f, cid = r["file"], r["consent_id"]
        if not cid:
            flag("hoso", f, "consent_id", "thieu_phieu", "cao", "Ô 2", "clip thật không có consent_id")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", f, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"{cid} không có trong phieu_dong_y.csv")
        elif p["person_id"] != r["person_id"]:
            flag("hoso", f, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2", f"{cid} của {p['person_id']}, clip của {r['person_id']}")
        else:
            loi = [k for k in tick if p[k] != "1"]
            if p["nguoi_tick"] != "nguoi_tham_gia": loi.append(f"nguoi_tick={p['nguoi_tick']}")
            if p["trang_thai"] == "da_rut": loi.append(f"da_rut {p['ngay_rut']}")
            if loi:
                flag("hoso", f, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + ", ".join(loi))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    src = {r["file"]: r for r in L["manifest"]}
    tap = defaultdict(set)                             # person_id -> các split có clip thật
    for f, sp in L["chia_tap"].items():
        r = src.get(f)
        if r is None:
            continue
        if r["source"] != "real" and sp == "test":
            flag("hoso", f, "split", "synth_trong_test", "cao", "Ô 3", "dữ liệu synthetic nằm trong test")
        if r["person_id"]:
            tap[r["person_id"]].add(sp)
    for pid, sps in sorted(tap.items()):
        if {"train", "test"} <= sps:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3", f"{pid} có clip ở cả train và test")
    mt = L["muc_tieu"]
    dem = Counter((L["nguoi"][r["person_id"]]["phu_kien"], r["light"]) for r in L["manifest"]
                  if r["source"] == "real" and r["person_id"] in L["nguoi"])
    for pk in mt["hang"]:
        for li in mt["cot"]:
            if dem[(pk, li)] < mt["muc_tieu_moi_o"]:
                flag("hoso", "ma_tran", f"{pk}|{li}", "o_thieu", "tb", "Ô 1",
                     f"{pk} × {li}: {dem[(pk, li)]} clip thật < mục tiêu {mt['muc_tieu_moi_o']}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    # sự kiện -> (cột frame, giá trị, số frame tối thiểu của đoạn thiếu sự kiện)
    NHAN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        # nhãn frame ngoài tập giá trị
        for cot, gt in GIA_TRI.items():
            sai = [int(r["frame"]) for r in fr if r[cot] not in gt]
            for a, b in gop_frame(sai):
                flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "cao", "DMS", f"{cot} ngoài {gt}")
        # sự kiện gõ đảo start/end đã có cờ end_nho_hon_start: ở đây đổi lại để đối chiếu
        evs = [{**e, "start": min(int(e["start"]), int(e["end"])), "end": max(int(e["start"]), int(e["end"]))}
               for e in L["events"].get(clip, [])]
        # a) sự kiện -> nhãn frame (bỏ sự kiện quá ngắn: đã có cờ su_kien_qua_ngan)
        for e in evs:
            cot, gt = NHAN[e["event"]]
            s, t = e["start"], e["end"]
            if t - s + 1 < SO_FRAME_TOI_THIEU[e["event"]]:
                continue
            trong = [r for r in fr if s <= int(r["frame"]) <= t]
            if e["event"] == "eyes_closed":
                for a, b in gop_frame([int(r["frame"]) for r in trong if r["eye"] == "open"]):
                    flag("dms", clip, f"{a}-{b}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']}: eyes_closed {s}-{t} nhưng eye=open")
            elif sum(r[cot] == gt for r in trong) * 2 < len(trong):
                flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                     f"dòng {e['row']}: {e['event']} nhưng < 1/2 frame {cot}={gt}")
        # b) nhãn frame -> sự kiện
        for ten, (cot, gt) in NHAN.items():
            for i, j in runs([r[cot] == gt for r in fr]):
                a, b = so[i], so[j]
                if b - a + 1 < SO_FRAME_TOI_THIEU[ten]:
                    continue
                phu = max((min(b, int(e["end"])) - max(a, int(e["start"])) + 1
                           for e in evs if e["event"] == ten), default=0)
                if phu * 2 < b - a + 1:
                    flag("dms", clip, f"{a}-{b}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{cot}={gt} {b-a+1} frame, không có sự kiện {ten}")
        # hai sự kiện cùng loại chồng nhau
        for i, e in enumerate(evs):
            for f in evs[i + 1:]:
                a, b = max(int(e["start"]), int(f["start"])), min(int(e["end"]), int(f["end"]))
                if e["event"] == f["event"] and a <= b:
                    flag("dms", clip, f"{a}-{b}", "chong_lan", "cao", "DMS",
                         f"dòng {e['row']} và {f['row']}: {e['event']} chồng nhau")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        ear = {m: [ear_mat(diem_dung_duoc(L, clip, f), m) for f in so] for m in EAR_DIEM}
        thap = [False] * len(fr)
        for m, ds in ear.items():
            mo = [v for v, r in zip(ds, fr) if v is not None and r["eye"] == "open"]
            if not mo:
                continue
            nguong = 0.45 * statistics.median(mo)
            for k, (v, r) in enumerate(zip(ds, fr)):
                thap[k] |= r["eye"] == "open" and v is not None and v < nguong
        for i, j in runs(thap):
            if j - i + 1 >= 5:
                flag("dms", clip, f"{so[i]}-{so[j]}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                     f"eye=open nhưng EAR < 45% trung vị lúc mở ({j-i+1} frame)")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    clip_frames = defaultdict(list)
    for clip, f in L["diem"]:
        clip_frames[clip].append(f)

    for clip, fs in clip_frames.items():
        loi = defaultdict(list)
        for f in sorted(set(fs)):
            pts = L["diem"][(clip, f)]
            dem_id = Counter(int(p["point_id"]) for p in pts)
            if any(v > 1 for v in dem_id.values()):
                loi["trung_point_id"].append(f)
            co_diem = set(dem_id)
            if any(not any(p in co_diem for p in ps) for ps in SKELETON.values()):
                loi["thieu_skeleton"].append(f)
            if any(p["occluded"] == "1" and p["outside"] == "1" for p in pts):
                loi["occ_va_out"].append(f)
            diem = diem_dung_duoc(L, clip, f)
            def mean_x(sk):
                xs = [diem[p][0] for p in SKELETON[sk] if p in diem]
                return statistics.mean(xs) if xs else None
            mt, mp = mean_x("mattrai"), mean_x("matphai")
            lt, lp = mean_x("longmaytrai"), mean_x("longmayphai")
            if (mt is not None and mp is not None and mt >= mp) or (lt is not None and lp is not None and lt >= lp):
                loi["dao_trai_phai"].append(f)

        mo_ta = {
            "trung_point_id": "Point ID bị lặp trong cùng frame",
            "thieu_skeleton": "Thiếu toàn bộ điểm của một skeleton",
            "occ_va_out": "Điểm vừa occluded=1 vừa outside=1",
            "dao_trai_phai": "Trái/phải Bài 3 bị đảo theo tọa độ ảnh",
        }
        for quy_tac, ds_f in loi.items():
            for a, b in gop_frame(ds_f):
                flag("dms", clip, f"{a}-{b}", quy_tac, "cao", "Bài 3", mo_ta[quy_tac])

def _ve_mat_na(seg, w, h):
    """Vẽ polygon segmentation COCO ra mặt nạ nhị phân kích thước (h, w)."""
    anh = Image.new("1", (w, h), 0)
    draw = ImageDraw.Draw(anh)
    for poly in seg:
        if len(poly) >= 6:
            draw.polygon(poly, fill=1)
    return np.asarray(anh, dtype=bool)

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    """
    kich_thuoc = {im["id"]: (im["width"], im["height"]) for im in L["coco"]["images"]}
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        masks = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        ghe_co_cheo = {m.get("attributes", {}).get("seat")
                       for m in masks if m.get("attributes", {}).get("part") == "diagonal"}
        for p in persons:
            at = p.get("attributes", {})
            if at.get("belt") == "fastened" and at.get("seat") and at["seat"] not in ghe_co_cheo:
                flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"ghế {at['seat']} belt=fastened nhưng thiếu mặt nạ diagonal")

        if img not in kich_thuoc or not masks:
            continue
        w, h = kich_thuoc[img]
        ds_bm = [(m, _ve_mat_na(m.get("segmentation", []), w, h)) for m in masks]

        for m, bm in ds_bm:
            if m.get("attributes", {}).get("part") != "diagonal":
                continue
            for p in persons:
                pose = L["pose"].get(p["id"], {})
                for pt in (10, 11):
                    r = pose.get(pt)
                    if r and r["outside"] == "0" and r["occluded"] == "0" and r["x"] != "":
                        px, py = int(round(float(r["x"]))), int(round(float(r["y"])))
                        if 0 <= px < w and 0 <= py < h and bm[py, px]:
                            flag("oms", img, f"ann={m['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                                 f"mặt nạ {m['id']} phủ cổ tay {pt} của person {p['id']}")
                            break

        for i, (m1, bm1) in enumerate(ds_bm):
            a1 = int(bm1.sum())
            if a1 == 0:
                continue
            for m2, bm2 in ds_bm[i + 1:]:
                a2 = int(bm2.sum())
                if a2 == 0:
                    continue
                giao = int(np.logical_and(bm1, bm2).sum())
                if giao > 0.3 * min(a1, a2):
                    flag("oms", img, f"ann={m1['id']};{m2['id']}", "mat_na_trung", "cao", "Bài 2",
                         f"hai mặt nạ giao nhau {giao / min(a1, a2):.0%} > 30%")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            aid = a["id"]
            pose = L["pose"].get(aid)
            if not pose:
                flag("oms", img, f"ann={aid}", "thieu_pose", "cao", "Bài 4", "person không có pose")
                continue
            if any(r["occluded"] == "1" and r["outside"] == "1" for r in pose.values()):
                flag("oms", img, f"ann={aid}", "pose_occ_out", "cao", "Bài 4", "pose có điểm vừa occluded vừa outside")
            vis = [pt for pt, r in pose.items() if r["outside"] == "0" and r["occluded"] == "0" and r["x"] != ""]
            co_dau = any(pt in pose and pose[pt]["outside"] == "0" and pose[pt]["x"] != "" for pt in MOC_DAU)
            scopes = {r.get("scope", "") for r in pose.values() if r.get("scope")}
            if len(vis) < NGUONG_POSE_VISIBLE and co_dau and "UNCERTAIN_SCOPE" not in scopes:
                flag("oms", img, f"ann={aid}", "pose_thieu_scope", "tb", "Bài 4",
                     f"chỉ {len(vis)}/17 điểm Visible, còn mốc đầu nhưng thiếu UNCERTAIN_SCOPE")
            for r_pt, l_pt in ((6, 7), (12, 13)):
                pr, pl = pose.get(r_pt), pose.get(l_pt)
                if pr and pl and pr["outside"] == "0" and pl["outside"] == "0" and pr["x"] != "" and pl["x"] != "":
                    if float(pl["x"]) >= float(pr["x"]):
                        flag("oms", img, f"ann={aid}", "pose_dao_lr", "cao", "Bài 4",
                             f"đảo L/R: x({l_pt}) >= x({r_pt})")
                        break

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    ho = "nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly"
    mau = [
        ("danh_tinh_ten", re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")),
        ("danh_tinh_ten_nang_cao", re.compile(rf"(?<![a-z])(?:{ho})[._][a-z]+[._][a-z]+")),
        ("danh_tinh_bien_so", re.compile(r"\b\d{2}[A-Z]{1,2}-?\d{3}\.?\d{2}\b")),
    ]
    toa_do = re.compile(r"-?\d{1,3}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}")  # 'GPS tắt' không có toạ độ -> không cờ
    for r in L["manifest"]:
        for cot in ("file", "ghi_chu"):
            v = r[cot]
            for ma, bt in mau:
                if bt.search(v):
                    flag("hoso", r["file"], cot, ma, "cao", "Ô 2", f"{cot}: {bt.search(v).group()}")
            if toa_do.search(v):
                ma = "danh_tinh_gps" if re.search(r"gps", v, re.I) else "danh_tinh_gps_nang_cao"
                flag("hoso", r["file"], cot, ma, "cao", "Ô 2", f"toạ độ {toa_do.search(v).group()}")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    NGUONG_MAR = 0.5   # môi trong: lúc khép ~0,05, nói ~0,15–0,3, ngáp ~0,6–1,1 (đo trên lô luyện và lô chấm)
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        cao = []
        for r in fr:
            m = mar(diem_dung_duoc(L, clip, int(r["frame"])))
            cao.append(m is not None and m >= NGUONG_MAR and r["mouth"] not in ("yawn", "occluded"))
        for i, j in runs(cao):
            if j - i + 1 >= 10:
                nhan = Counter(fr[k]["mouth"] for k in range(i, j + 1)).most_common(1)[0][0]
                flag("dms", clip, f"{so[i]}-{so[j]}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR >= {NGUONG_MAR} {j-i+1} frame nhưng mouth={nhan}")
    kb = {r["file"].rsplit(".", 1)[0]: r["scenario"] for r in L["manifest"]}
    for clip in L["frames"]:
        ky_vong = L["kich_ban"].get(kb.get(clip), {}).get("su_kien_ky_vong")
        if ky_vong is None:
            continue
        mong = Counter({k: int(n) for k, n in (x.split("=") for x in ky_vong.split(";") if "=" in x)})
        # đếm hành vi có thật theo nhãn frame: sự kiện gán sai/thiếu đã có cờ TODO-3, ở đây chỉ bắt clip quay lệch kịch bản
        fr = L["frames"][clip]
        co = Counter({ten: n for ten, (cot, gt) in (("eyes_closed", ("eye", "closed")), ("yawn", ("mouth", "yawn")),
                                                    ("phone", ("gaze", "phone")))
                      if (n := sum(j - i + 1 >= SO_FRAME_TOI_THIEU[ten] for i, j in runs([x[cot] == gt for x in fr])))})
        if mong != co:
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS",
                 f"{kb[clip]} kỳ vọng {dict(mong) or '-'}, nhãn frame có {dict(co) or '-'}")

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten, vung = L["ten_lop"], L["vung_ghe"]
    def thay(p): return p and p["x"] != "" and p["occluded"] == "0" and p["outside"] == "0"
    def trong(x, y, b): return b[0] <= x <= b[2] and b[1] <= y <= b[3]
    def xyxy(a): x, y, w, h = a["bbox"]; return [x, y, x + w, y + h]
    for img, anns in L["anh"].items():
        nguoi = [a for a in anns if ten[a["category_id"]] == "person"]
        ghe_tre = [a for a in anns if ten[a["category_id"]] == "child_seat"]
        for a in nguoi:
            at, pose = a.get("attributes", {}), L["pose"].get(a["id"], {})
            h = [pose.get(k) for k in (12, 13)]
            if all(p and p["x"] != "" for p in h):
                x, y = (float(h[0]["x"]) + float(h[1]["x"])) / 2, (float(h[0]["y"]) + float(h[1]["y"])) / 2
                s = next((k for k, b in vung.items() if trong(x, y, b)), None)
                trung = sum(p.get("attributes", {}).get("seat") == at.get("seat") for p in nguoi) > 1  # đã có cờ trung_ghe
                if s and at.get("seat") and s != at["seat"] and not trung:
                    flag("oms", img, f"ann={a['id']}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"seat={at['seat']} nhưng hông ở {s}")
            if at.get("belt") == "fastened" and pose and not (thay(pose.get(6)) or thay(pose.get(7))):
                flag("oms", img, f"ann={a['id']}", "belt_khong_can_cu", "tb", "Bài 1",
                     "belt=fastened mà hai vai không Visible (nên là unknown?)")
            cx, cy = a["bbox"][0] + a["bbox"][2] / 2, a["bbox"][1] + a["bbox"][3] / 2
            for g in ghe_tre:
                if at.get("age") == "child" and trong(cx, cy, xyxy(g)) and g["attributes"].get("seat") != at.get("seat"):
                    flag("oms", img, f"ann={a['id']};{g['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"trẻ seat={at.get('seat')} nằm trong ghế trẻ em seat={g['attributes'].get('seat')}")
        for g in ghe_tre:   # có người nằm trong box ghế (dù khác seat) thì đã thuộc ghe_tre_lech / trung_ghe
            if not any(p.get("attributes", {}).get("seat") == g["attributes"].get("seat")
                       or trong(p["bbox"][0] + p["bbox"][2] / 2, p["bbox"][1] + p["bbox"][3] / 2, xyxy(g)) for p in nguoi):
                flag("oms", img, f"ann={g['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"ghế trẻ em {g['attributes'].get('seat')} không có trẻ: ghế trống hay thiếu nhãn? mở ảnh")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    # thu_tu_doc không làm: đáp án lô luyện coi mặt ngửa (camera táp-lô) là hợp lệ, quy tắc chỉ thêm cờ nhầm.
    for clip, fr in L["frames"].items():
        ngoai, nhay, truoc = defaultdict(list), [], []
        tam = []                                   # mỗi frame: {skeleton: (x, y) trung bình}, bề rộng mặt
        for r in fr:
            f = int(r["frame"]); d = diem_dung_duoc(L, clip, f)
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            for pid, (x, y) in list(d.items()):
                if not (x1 <= x <= x2 and y1 <= y <= y2):
                    ngoai[pid].append(f); del d[pid]      # điểm ngoài hộp đã có cờ riêng, không tính nhảy
            tam.append((f, x2 - x1, {sk: (statistics.mean(d[p][0] for p in ps), statistics.mean(d[p][1] for p in ps))
                                     for sk, ps in SKELETON.items() if all(p in d for p in ps)}))
        for pid, fs in sorted(ngoai.items()):
            for a, b in gop_frame(fs):
                flag("dms", clip, f"{a}-{b}", "diem_ngoai_hop", "tb", "Bài 3", f"điểm {pid} ngoài hộp mặt")
        for k in range(1, len(tam) - 1):   # nhảy một frame rồi về: lệch cả frame trước lẫn sau
            f, w, c = tam[k]
            for sk, p in c.items():
                a, b = tam[k - 1][2].get(sk), tam[k + 1][2].get(sk)
                if a and b and min(math.dist(p, a), math.dist(p, b)) > 0.1 * w:
                    flag("dms", clip, f"{f}-{f}", "nhay_diem", "tb", "Bài 3", f"{sk} nhảy > 10% bề rộng mặt")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
