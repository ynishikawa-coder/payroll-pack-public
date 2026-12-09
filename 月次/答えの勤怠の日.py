"""答えの勤怠の日 — 締めが人の答えのうち その日だけ効く 人の行（確定した勤怠のその日の欄の値）を直に読む口。

人の答えは 11_調べの記録 の 方法＝答え の行（`質問と回答.答えの行たち`＝13 列の芯の行）。ここが読むのは そのうち
段＝人・対象＝社員ID（NO）・効く月＝`YYYY-MM-DD`（その日だけ）・項目＝台帳「確定した勤怠」の見出しの名 の行だけ。
同じ人・同じ日・同じ項目の行が並べば、勝つ行は 入口/調べの記録 の `決まった値` の 1 か所で決める（ここで選び方を写さない）。
締めはこの口の返りをその月の日の答えとして確定した勤怠の日の行へ当て（`月次.日の答えを行へ当てる`）、書く道 `月次/台帳へ書く.勤怠` で書く（計算は書いた確定した勤怠だけを読む＝重ねた写しを読まない）。

返りの行の形（重ねる側が読む形）: 資料の版（受付番号）・問いの鍵＝出所の場所・顧客ID・対象・
何を＝`YYYY-MM-DD.<項目>`・値・効く月・答えの原本へのリンク＝出所の資料・回答日＝日付・当てられない訳。
<項目> が確定した勤怠の直せる見出し（`直せる列`）に無い行も 行 に返し、`当てられない訳` に訳を書く（黙って落とさない・締めはその人を止める）。
読めない支給月・読めない調べの記録 は 赤（行を返さない）。
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

根 = Path(__file__).resolve().parent.parent
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

from 芯.字 import 会社の照らし字 as _社字  # noqa: E402
from 芯 import 支給月の字  # noqa: E402
from 入口 import 調べの記録 as 記録  # noqa: E402  効く月の読みと勝つ行の正本
from 初期設定 import 質問と回答 as qa  # noqa: E402  答えの行（調べの記録 方法＝答え）の読みの正本


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    import importlib.util
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


_台帳の名 = _読み込む("月次_台帳の名", 根 / "月次" / "台帳の名.py")   # 月次/勤怠の照らし.py と同じ名で 1 つを共有する
_型 = _台帳の名.型の口()
_台帳 = _型.名("台帳")
確定した勤怠の見出し = tuple(_型.見出し(_台帳, _台帳の名.タブの名(_台帳, "確定した勤怠")))
# 答えで直せる列: 見出しのうち 行の鍵（会社・支給月・NO・日付）と 締めが足す 直した訳 を除く物
直せる列 = tuple(c for c in 確定した勤怠の見出し if c not in ("会社", "支給月", "NO", "日付", "直した訳"))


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


def _月(支給月) -> str:
    try:
        return 支給月の字.そろえる(str(支給月 or "").strip(), "中") or ""
    except Exception:  # noqa: BLE001  読めない月の字＝赤
        return ""


def 勤怠の日の答え(本, 顧客ID: str, 支給月: str, *, 答えの表=None) -> dict:
    """→ {"行": [{列: 字, "当てられない訳": 字}], "赤": [訳]}。本＝質問と回答の格子たち（か読んだ 表）。
    この顧客ID・この支給月に効く、段＝人・効く月＝その日 の答えの行だけ。赤が在る時は 行 を空で返す。
    答えの表 は前の呼び口の名残（読まない）。"""
    月 = _月(支給月)
    if not 月:
        return {"行": [], "赤": [f"支給月「{支給月}」を YYYY-MM と読めない"]}
    try:
        t = 本 if isinstance(本, qa.表) else qa.読む(本)
        行たち = qa.答えの行たち(t)
    except ValueError as e:
        return {"行": [], "赤": [f"調べの記録 の答えの行が読めない: {e}"]}
    組: dict[tuple, list[dict]] = {}
    for r in 行たち:
        if (r["段"] != "人" or len(r["効く月"]) != 10 or _社字(r["会社"]) != _社字(顧客ID)
                or not 記録.効く行か(r, 月)):
            continue
        組.setdefault((r["対象"], r["効く月"], r["項目"]), []).append(r)
    out = []
    for (対象, 効く, 項目), xs in 組.items():
        r = 記録.決まった値(xs, 項目, 顧客ID, "人", 対象, 月)
        if r is None:
            continue
        出所 = r.get("出所") or {}
        何を = f"{効く}.{項目}"
        out.append({"資料の版": r.get("資料の版") or "", "問いの鍵": 出所.get("場所") or "", "顧客ID": r["会社"],
                    "対象": 対象 or "", "何を": 何を, "値": "" if r["値"] is None else str(r["値"]), "効く月": 効く,
                    "答えの原本へのリンク": 出所.get("資料") or "", "回答日": r.get("日付") or "",
                    "当てられない訳": 何をの訳(何を)})
    return {"行": out, "赤": []}
