"""答えの勤怠の日 — 締めが 2_答え の採る行のうち 書き先 が 確定した勤怠の日 の物を直に読む口（docs/設計/答えの表.md §4）。

確定した勤怠の日 の答えは台帳へ書き戻して回し直さない。締めはこの口の返りをその月の日の答えとして読む。
読むのは答えの表の口（初期設定/答えの表.py）の 答えの行を読む → 採る行 の 1 本だけ（3_振り分け は読まない）。
採る行が同じ組で 2 つ残った時は 赤 を返し、行を返さない（どちらかを推して締めない）。

行の形: 対象＝社員ID（NO）・何を＝`YYYY-MM-DD.<列の名>`・値＝その欄の値。<列の名> は台帳「確定した勤怠」の見出しと同じ名
（見出しの正本は 型.json・ここに写さない。`直せる列` に在る名だけ）。支給月と効く月は どちらも `YYYY-MM` にそろえてから比べる
（`YYYY.MM支給`・`YYYY-M` も同じ月と読む）。読めない支給月・読めない効く月は 赤（その月と読まずに止める）。
形の違う 何を の行も 行 に返し、`当てられない訳` に訳を書く（黙って落とさない・締めはその人を止める）。
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

根 = Path(__file__).resolve().parent.parent
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from 芯.字 import 会社の照らし字 as _社字  # noqa: E402


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    import importlib.util
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


_書 = _読み込む("月次_答えの書き戻し", 根 / "月次" / "答えの書き戻し.py")   # 月次/__init__.py と同じ名で 1 つを共有する

_台帳の名 = _読み込む("月次_台帳の名", 根 / "月次" / "台帳の名.py")   # 月次/勤怠の照らし.py と同じ名で 1 つを共有する
_型 = _台帳の名.型の口()
_台帳 = _型.名("台帳")
確定した勤怠の見出し = tuple(_型.見出し(_台帳, _台帳の名.タブの名(_台帳, "確定した勤怠")))
# 答えで直せる列: 見出しのうち 行の鍵（会社・支給月・NO・日付）と 締めが足す 直した訳 を除く物
直せる列 = tuple(c for c in 確定した勤怠の見出し if c not in ("会社", "支給月", "NO", "日付", "直した訳"))

書き先 = next(k for k, v in _書._台帳の反映先.items() if v == _書._確定)   # 確定した勤怠の日（書き先の名の正本から引く）
_列 = ("答えの番号", "問いの鍵", "顧客ID", "対象", "書き先", "何を", "値", "効く月", "答えの原本へのリンク", "回答日")


def 何をの訳(何を: str) -> str:
    """何を が `YYYY-MM-DD.<確定した勤怠の見出しの名>` の形なら ''、違えば訳。"""
    日付, 点, 列 = str(何を or "").strip().partition(".")
    try:
        ok_日 = bool(点) and len(日付) == 10 and date.fromisoformat(日付).isoformat() == 日付
    except ValueError:
        ok_日 = False
    if not ok_日:
        return f"何を「{何を}」が `YYYY-MM-DD.<確定した勤怠の列の名>` の形でない"
    if 列 not in 直せる列:
        return f"何を「{何を}」の列「{列}」が確定した勤怠の直せる見出しに無い"
    return ""


def 勤怠の日の答え(本, 顧客ID: str, 支給月: str, *, 答えの表=None) -> dict:
    """→ {"行": [{列: 字, "当てられない訳": 字}], "赤": [訳]}。この顧客ID・この支給月（効く月が空なら支給月に効く）の
    書き先 確定した勤怠の日 の採る行だけ。赤が在る時は 行 を空で返す。"""
    月 = _書.月の字(支給月)
    if not 月:
        return {"行": [], "赤": [f"支給月「{支給月}」を YYYY-MM と読めない"]}
    m = _書._答えの表の口(答えの表)
    行たち, 赤 = _書._採る行と赤(m, 本)
    if 赤:
        return {"行": [], "赤": 赤}
    out, 赤 = [], []
    for 行 in 行たち:
        if _社字(_書._欄(行, "顧客ID")) != _社字(顧客ID) or _書._欄(行, "書き先") != 書き先:
            continue
        効く = _書._欄(行, "効く月")
        if 効く and not _書.月の字(効く):
            赤.append(f"答え {_書._欄(行, '答えの番号')} の効く月「{効く}」を YYYY-MM と読めない")
            continue
        if 効く and _書.月の字(効く) != 月:
            continue
        out.append({**{c: _書._欄(行, c) for c in _列}, "当てられない訳": 何をの訳(_書._欄(行, "何を"))})
    return {"行": [], "赤": 赤} if 赤 else {"行": out, "赤": []}
