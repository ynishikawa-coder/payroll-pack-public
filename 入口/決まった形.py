"""勤怠の日の行（表 A の 1 行とその日の表 B の区間）の形の照らし。原本を読んで日の行を決めて台帳の勤怠のタブへ書くのは LLM
（流し込みと検品.md §5 表 1③・§5.2）で、ここは書かれた行の形を見るだけ（値を決めない・埋めない）。

  形の検査       表 A・B の形（日の種類・区間の始めと終わり・休憩と労働の重なり・休暇の単位と時間・代休の相手の日・勤務の日の労働）。
                 移行（入口/移行.py）と勤怠の検品（月次/勤怠の検品.py）が呼ぶ。
  日またぎの照らし 日またぎと読んだ労働の区間の長さが、その日の勤務の型の線（入口の文脈の 型の日またぎの線＝型の所定の幅＋余裕）か
                 口.長すぎる日またぎ より長い物（法の線）。勤怠の検品が呼ぶ。
"""
from __future__ import annotations

from .口 import 分, 外の値, 時刻, 日の種類たち, 行の組みの型, 長すぎる日またぎ


def 形の検査(a: dict, bs: list[dict], 理由=()) -> list[str]:
    """表 A の 1 行とその日の表 B の行の形（勤怠の形.md 2 節）。外れた所を並べて返す（空・形の点）。"""
    errs = []
    if a["日の種類"] not in 日の種類たち and not (a["日の種類"] == "" and any(
            行の組みの型 in r for r in (*理由, a.get("要確認の理由", "")))):
        # 組が決まらない片方だけの打刻の日は勤務か欠勤かを決めない（行の組みの印で止まる。締めが出と退の時刻か区分で答えて決まる）
        errs.append(外の値("日の種類", a["日の種類"], 日の種類たち))
    労働 = sorted((分(b["始め"]), 分(b["終わり"])) for b in bs if b["区間の種別"] == "労働")
    for b in bs:
        s, e = 分(b["始め"]), 分(b["終わり"])
        if s is None:
            errs.append(f"区間 {b['区間の番号']} の始めが無い")
        elif e is not None and not s < e:
            errs.append(f"区間 {b['区間の番号']} の始めが終わりより後")
        if b["区間の種別"] != "労働" and s is not None and e is not None:
            if not any(x <= s and (y is None or e <= y) for x, y in 労働 if x is not None):
                errs.append(f"区間 {b['区間の番号']}（{b['区間の種別']}）が労働の区間の外")
    for (s1, e1), (s2, e2) in zip(労働, 労働[1:]):
        if e1 is None or (s2 is not None and s2 < e1):
            errs.append("労働の区間が重なる")
    if a["時刻の無い休憩"] != "" and any(b["区間の種別"] == "休憩" for b in bs):
        errs.append("時刻の無い休憩と休憩の区間が同じ日にある")
    if a["時刻の無い労働時間"] != "" and 労働:
        errs.append("時刻の無い労働時間と労働の区間が同じ日にある")
    if (a["日の種類"] in ("勤務", "休日勤務") and not 労働 and a["時刻の無い労働時間"] == "" and a["働いた場所"] != "みなし"
            and not (a["日の種類"] == "勤務" and "定時扱い" in a["印"].split("、"))):
        # 定時扱いの勤務の日は時刻が無くてよい（芯/集計 が会社の所定の始業〜終業か日の所定から数える）
        errs.append("勤務の日に労働の区間も時刻の無い労働時間も無い")
    if a["日の種類"] not in ("勤務", "休日勤務") and 労働:
        errs.append(f"日の種類「{a['日の種類']}」の日に労働の区間がある")
    if a["休暇の種類"] and not a["休暇の単位"]:
        errs.append("休暇の種類があるのに単位が無い")
    if a["休暇の単位"] == "時間" and a["休暇の時間"] == "":
        errs.append("時間の休暇に時間が無い")
    if a["休暇の種類"] == "代休" and not a["代休の相手の日"]:
        errs.append("代休の相手の日が無い")
    return errs

def 日またぎの線(勤務の型: str, 型の日またぎの線: dict | None = None) -> int:
    """その日の勤務の型の日またぎの長さの線（分）。型の線が無ければ 長すぎる日またぎ。"""
    線 = 型の日またぎの線.get(勤務の型 or "") if isinstance(型の日またぎの線, dict) else None
    return max(長すぎる日またぎ, 線) if isinstance(線, int) and not isinstance(線, bool) else 長すぎる日またぎ


def 日またぎの照らし(長さたち, 勤務の型: str, 型の日またぎの線: dict | None = None) -> list[str]:
    """日またぎと読んだ労働の区間 [(名, 長さの分)] のうち、その日の勤務の型の線より長い物の理由（法の線の点）。"""
    線 = 日またぎの線(勤務の型, 型の日またぎの線)
    return [f"{名}を日またぎと読むと {時刻(長さ)} になる（長すぎる・線 {時刻(線)}）" for 名, 長さ in 長さたち if 長さ > 線]
