"""Import lô OMS lên CVAT local (COCO 1.0) rồi đối chiếu ngược nhãn CVAT với JSON gốc và các cờ OMS trong report.

Chạy:  python src/cvat_check.py lo/CAB-B01 ket-qua/report_CAB-B01.csv
Token: biến CVAT_TOKEN hoặc file local/cvat_token (không commit; local/ đã bị .gitignore).
"""
import csv, json, os, sys, time
from pathlib import Path
import requests

HOST = os.environ.get("CVAT_HOST", "http://localhost:8080")
lo, report = Path(sys.argv[1]), sys.argv[2]
tok = os.environ.get("CVAT_TOKEN") or Path("local/cvat_token").read_text().strip()
S = requests.Session()

def auth_ok(scheme):
    S.headers["Authorization"] = f"{scheme} {tok}"
    return S.get(f"{HOST}/api/users/self").ok
assert auth_ok("Token") or auth_ok("Bearer"), "token CVAT không hợp lệ"

def api(method, path, **kw):
    r = S.request(method, f"{HOST}/api/{path}", **kw)
    if not r.ok:
        sys.exit(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json() if r.content else {}

def cho(rq_id):
    while True:
        st = api("GET", f"requests/{rq_id}")
        if st["status"] in ("finished", "failed"):
            assert st["status"] == "finished", st.get("message")
            return
        time.sleep(1)

coco = json.load(open(lo / "oms/instances_default.json", encoding="utf-8"))
ghe = ["S1", "S2", "S3", "S4", "S5"]
def sel(name, vals): return {"name": name, "mutable": False, "input_type": "select", "default_value": vals[0], "values": vals}
labels = [
    {"name": "person", "type": "rectangle", "attributes": [
        sel("seat", ghe), sel("age", ["adult", "child"]), sel("belt", ["fastened", "not_fastened", "unknown"]),
        {"name": "can_review", "mutable": False, "input_type": "checkbox", "default_value": "false", "values": ["false"]}]},
    {"name": "child_seat", "type": "rectangle", "attributes": [sel("seat", ghe)]},
    {"name": "item", "type": "rectangle", "attributes": [sel("seat", ghe + ["floor", "other"])]},
    {"name": "seatbelt", "type": "polygon", "attributes": [sel("part", ["diagonal", "lap"]), sel("seat", ghe)]},
]

# 1. task + ảnh
task = api("POST", "tasks", json={"name": f"Day23 {lo.name} OMS QC", "labels": labels})
anh = sorted((lo / "oms/anh").glob("*.jpg"))
files = [("client_files[%d]" % i, (p.name, open(p, "rb"), "image/jpeg")) for i, p in enumerate(anh)]
rq = api("POST", f"tasks/{task['id']}/data", files=files,
         data={"image_quality": 95, "sorting_method": "natural"})
cho(rq["rq_id"])
# 2. import COCO 1.0
with open(lo / "oms/instances_default.json", "rb") as f:
    rq = api("POST", f"tasks/{task['id']}/annotations", params={"format": "COCO 1.0"},
             files={"annotation_file": ("instances_default.json", f, "application/json")})
cho(rq["rq_id"])

# 3. đọc lại từ CVAT
meta = api("GET", f"tasks/{task['id']}/data/meta")
ten_frame = {i: fr["name"].split("/")[-1] for i, fr in enumerate(meta["frames"])}
lab = {l["id"]: l for l in api("GET", f"labels?task_id={task['id']}&page_size=100")["results"]}
spec = {a["id"]: a["name"] for l in lab.values() for a in l["attributes"]}
shapes = api("GET", f"tasks/{task['id']}/annotations")["shapes"]

img_cua = {im["file_name"]: im["id"] for im in coco["images"]}
ten_lop = {c["id"]: c["name"] for c in coco["categories"]}
def bbox(pts):
    xs, ys = pts[0::2], pts[1::2]
    return min(xs), min(ys), max(xs), max(ys)
cvat = []   # (image_id, lớp, bbox, attrs)
for s in shapes:
    cvat.append((img_cua[ten_frame[s["frame"]]], lab[s["label_id"]]["name"], bbox(s["points"]),
                 {spec[a["spec_id"]]: a["value"] for a in s["attributes"]} | {"occluded": s["occluded"]}))

# 4. ghép từng annotation COCO với shape CVAT gần nhất (cùng ảnh, cùng lớp)
def lech(a, b): return sum(abs(x - y) for x, y in zip(a, b))
ghep, sai = {}, []
for a in coco["annotations"]:
    x, y, w, h = a["bbox"]
    cands = [c for c in cvat if c[0] == a["image_id"] and c[1] == ten_lop[a["category_id"]]]
    if not cands:
        sai.append(f"ảnh {a['image_id']} ann={a['id']}: không có trên CVAT"); continue
    c = min(cands, key=lambda c: lech(c[2], (x, y, x + w, y + h)))
    if lech(c[2], (x, y, x + w, y + h)) > 4:
        sai.append(f"ảnh {a['image_id']} ann={a['id']}: box lệch {lech(c[2], (x, y, x + w, y + h)):.1f}px")
    ghep[a["id"]] = c
    for k, v in a.get("attributes", {}).items():
        cv = c[3].get(k)
        if k != "occluded" and str(cv).lower() != str(v).lower():
            sai.append(f"ảnh {a['image_id']} ann={a['id']} {k}: JSON={v!r} CVAT={cv!r}")
    for k in ("seat", "age", "belt"):
        if ten_lop[a["category_id"]] == "person" and k not in a.get("attributes", {}):
            sai.append(f"ảnh {a['image_id']} ann={a['id']} {k}: JSON THIẾU, CVAT hiển thị {c[3].get(k)!r} (giá trị mặc định)")

print(f"task {task['id']}: {len(anh)} ảnh, COCO {len(coco['annotations'])} nhãn, CVAT {len(shapes)} shape")
print(f"Lệch khi import ({len(sai)}):"); [print("  " + x) for x in sai]

# 5. cờ OMS của report nhìn trên CVAT
jobs = api("GET", f"jobs?task_id={task['id']}")["results"]
print("\nCờ OMS trong report (nhãn như CVAT đang hiển thị):")
for r in csv.DictReader(open(report, encoding="utf-8")):
    if r["phan"] != "oms":
        continue
    frame = next(i for i, n in ten_frame.items() if img_cua[n] == int(r["doi_tuong"]))
    print(f"  {r['quy_tac']:20s} ảnh {r['doi_tuong']:>2} {r['vi_tri']:14s} frame {frame:>2}")
    for aid in r["vi_tri"][4:].split(";"):
        c = ghep.get(int(aid))
        print(f"      ann={aid}: {c[1] if c else '?'} {c[3] if c else 'KHÔNG CÓ TRÊN CVAT'}")
print(f"\nMở xem: {HOST}/tasks/{task['id']}/jobs/{jobs[0]['id']}")
