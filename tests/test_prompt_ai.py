"""Bộ thử cho quy tắc nhờ AI viết (ket-qua/prompt_ai.md): TODO-3 sự kiện <-> nhãn frame.
5 clip SAI cố ý -> mỗi clip đúng 1 cờ; 5 clip ĐÚNG -> 0 cờ.  Chạy: python -m unittest tests/test_prompt_ai.py
"""
import sys, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kiem_cabin as qc


def clip(n=60, **doan):
    """doan: cot=[(a, b, gia_tri), ...] ghi đè nhãn mặc định open/closed/front/road."""
    fr = [dict(frame=str(i), eye="open", mouth="closed", head="front", gaze="road") for i in range(n)]
    for cot, ds in doan.items():
        for a, b, v in ds:
            for i in range(a, b + 1):
                fr[i][cot] = v
    return fr


def ev(row, clip_id, ten, s, t):
    return dict(row=str(row), clip=clip_id, event=ten, start=str(s), end=str(t))


SAI = {  # clip -> (frames, events, mã quy tắc mong đợi)
    "sai_1": (clip(eye=[(10, 29, "closed")]), [ev(1, "sai_1", "eyes_closed", 10, 39)], "su_kien_vs_frame"),
    "sai_2": (clip(), [ev(2, "sai_2", "yawn", 0, 39)], "su_kien_vs_frame"),
    "sai_3": (clip(eye=[(20, 39, "closed")]), [], "frame_thieu_su_kien"),
    "sai_4": (clip(gaze=[(10, 49, "phone")]), [], "frame_thieu_su_kien"),
    "sai_5": (clip(80, gaze=[(0, 69, "phone")]),
              [ev(3, "sai_5", "phone", 0, 39), ev(4, "sai_5", "phone", 30, 69)], "chong_lan"),
}
DUNG = {
    "dung_1": (clip(eye=[(10, 29, "closed")]), [ev(5, "dung_1", "eyes_closed", 10, 29)]),
    "dung_2": (clip(mouth=[(0, 39, "yawn")]), [ev(6, "dung_2", "yawn", 0, 39)]),
    "dung_3": (clip(eye=[(10, 19, "closed")]), []),                                # chớp mắt 10 frame
    "dung_4": (clip(gaze=[(10, 49, "phone")]), [ev(7, "dung_4", "phone", 49, 10)]),  # gõ đảo: cờ ở checker khác
    "dung_5": (clip(eye=[(10, 14, "closed")]), [ev(8, "dung_5", "eyes_closed", 10, 15)]),  # quá ngắn: cờ ở checker khác
}


def chay(bo):
    L = {"frames": {c: v[0] for c, v in bo.items()}, "events": {c: v[1] for c, v in bo.items()}}
    with patch.object(qc, "FLAGS", []):
        qc.todo3_dms_su_kien_vs_frame(L)
        return list(qc.FLAGS)


class PromptAITest(unittest.TestCase):
    def test_5_ca_sai_ra_dung_5_co(self):
        co = chay(SAI)
        self.assertEqual(sorted((f["doi_tuong"], f["quy_tac"]) for f in co),
                         sorted((c, v[2]) for c, v in SAI.items()))

    def test_5_ca_dung_ra_0_co(self):
        self.assertEqual(chay(DUNG), [])


if __name__ == "__main__":
    for ten, bo in (("SAI", SAI), ("ĐÚNG", DUNG)):
        co = chay(bo)
        print(f"{ten}: {len(co)} cờ")
        for f in co:
            print(f"  {f['doi_tuong']} {f['vi_tri']} {f['quy_tac']}")
