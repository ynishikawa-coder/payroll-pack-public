"""年の台帳の 月の数字の口 のタブ（日の記録が無く月の合計しか無い会社の行・勤怠の形.md §5）を読む口。

形の正本は 型.json の 台帳 シートの 月の数字の口（列の名と並びはここに写さない＝型の口から引く）。
読んだ行は 芯/集計 の 月の数字の口 へそのまま渡す形（1 人×1 項目の縦の dict）。読み取りの確かめ が 要確認 の行・
原本の名前/種別 が空の行は ここでは止めず 芯 がその人を仮にする（仮が残る人は出口へ出ない）。
止めるのは 表 の形が崩れた時だけ: 見出しが型と違う・会社/支給月/NO が空・支給月が台帳の字（YYYY.MM支給）でない。
"""
from __future__ import annotations

import sys
from pathlib import Path

_根 = Path(__file__).resolve().parents[1]
if str(_根) not in sys.path:
    sys.path.insert(0, str(_根))
from 芯 import 支給月の字  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)

鍵 = "月の数字の口"
読まない列 = ("氏名", "備考")   # 氏名は写し・備考は人の書き込み（芯へ渡さない）


class 月の数字の口の誤り(ValueError):
    """月の数字の口 のタブの形が崩れている（黙って読み飛ばさない）。"""


def 読む(表, 会社: str, 支給月: str, 型の口) -> list[dict]:
    """表（get_values の形＝1 行目が見出しの 2 次元の並び）→ その会社・その支給月の行（dict・支給月は中の字）。

    型の口: 初期設定/型の口.py の口（見出しの正本）。表が None・空なら []。"""
    xs = list(表 or ())
    if not xs:
        return []
    if isinstance(表, (str, bytes, dict)) or not all(isinstance(r, (list, tuple)) for r in xs):
        raise 月の数字の口の誤り(f"{鍵} は年の台帳の get_values の形（1 行目が見出しの 2 次元の並び）で渡す")
    型 = 型の口.見出し(型の口.名("台帳"), 鍵)
    h = [str(c).strip() for c in xs[0]]
    if h != 型:
        raise 月の数字の口の誤り(f"{鍵}: 見出しが型と違う（{h} ≠ {型}）。Drive の版をそろえてから読む")
    中 = 支給月の字.そろえる(支給月, "中")
    if 中 is None:
        raise 月の数字の口の誤り(f"{鍵}: 回す支給月 {支給月!r} が読めない")
    会社 = str(会社).strip()
    out = []
    for i, r in enumerate(xs[1:], 2):
        d = {c: ("" if j >= len(r) or r[j] is None else str(r[j]).strip()) for j, c in enumerate(h)}
        if not any(d.values()):
            continue   # 空の行（台帳の末尾の空き）
        for c in ("会社", "支給月", "NO"):
            if not d[c]:
                raise 月の数字の口の誤り(f"{鍵}: {i} 行目の {c} が空")
        if not 支給月の字.その形か(d["支給月"], "殻"):
            raise 月の数字の口の誤り(f"{鍵}: {i} 行目の 支給月 {d['支給月']!r} が台帳の字（YYYY.MM支給）でない")
        if _社字(d["会社"]) != _社字(会社) or 支給月の字.そろえる(d["支給月"], "中") != 中:
            continue   # 同じ年の台帳に並ぶ よその会社・よその支給月
        out.append({**{c: v for c, v in d.items() if c not in 読まない列}, "支給月": 中})
    return out
