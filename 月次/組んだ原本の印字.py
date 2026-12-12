"""組んだ原本の印字 — 組んだ原本から 原本に印字された合計 を読む口（`出口/出す.py` が 月を回す の 印字の合計 へ渡す）。

組んだ原本は 1 回目（`python3 月次/口.py 確定した勤怠を作る`）が月の 1_届いた物 へ置く
`組んだ原本_<会社>_<YYYY-MM>_<印>.json`（名は 型.json の 名の形 組んだ原本・名を組むのは 月次/口.py の `組んだ原本の名`）。
答えで確定した勤怠を直すのは `月次/口.py 答えを書く`（書く手順を組むのは 月次/台帳へ書く.答えを書く手順 の 1 本だけ）。
この file に残すのは 出口/出す.py が呼ぶ `印字の合計`・`元から当てる`（1 命令 `--元` の頭）とその部品だけ（命令ではない）。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 出口 import 出す as 出す口  # noqa: E402  台帳・質問と回答の読み方の正本
from 芯 import 支給月の字  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


当てる口 = _読み込む("月次_書く手順を当てる", ここ / "書く手順を当てる.py")
口の口 = _読み込む("月次_口の命令", ここ / "口.py")


class _止める(Exception):
    """読む所・組む所で止めた（何も書いていない）。訳は人に見せる字。"""


def _一番新しい組んだ原本を読む(口, 置き場: dict, 支給月: str) -> dict | None:
    """月の 1_届いた物 の組んだ原本のうち Drive で一番新しく作られた 1 本（＝最後に回した 1 回目）を読んで本を返す
    （作った時が同じなら名の字の順の後）。候補 0 個は None。その 1 本が読めない・中が違う（支給月・会社名・台帳の名）・
    鍵が欠ければ古い物へ落ちず止める（_止める）。古い組んだ原本は読まない・消さない。"""
    try:
        月の物 = 当てる口._月の物(口, 置き場, 支給月)   # 月のフォルダの引き方の正本（書く側と同じ）
    except 当てる口._止める as e:
        raise _止める(str(e)) from None
    会社 = 置き場.get("会社", "")
    届いた物 = 型の口.名(型の口.名の形("組んだ原本")["置き場"][1])
    候補 = [c for c in 口.子を並べる(月の物[届いた物]) if 口の口.組んだ原本の名か(c.get("name"), 会社, 支給月)]
    if not 候補:
        return None
    x = max(候補, key=lambda c: (c.get("createdTime") or "", c["name"]))
    名 = x["name"]
    台帳の名 = 型の口.台帳の名(int(支給月[:4]))
    try:
        本 = json.loads(口.ファイルを読む(x["id"]).decode("utf-8"))
    except drive口.Googleの物は読めない as e:   # ValueError の一種＝下の JSON の崩れより先に受ける
        raise _止める(f"一番新しい組んだ原本 {名} が読めない（{drive口.Googleの物は読めない.わけ(e.mime)}）") from None
    except (UnicodeDecodeError, ValueError) as e:
        raise _止める(f"一番新しい組んだ原本 {名} が JSON として読めない（{e}）") from None
    欠け = [k for k in 口の口.組んだ原本の鍵 if not isinstance(本, dict) or k not in 本]
    if 欠け:
        raise _止める(f"一番新しい組んだ原本 {名} に {'・'.join(欠け)} が無い")
    if (支給月の字.そろえる(本["支給月"], "中"), _社字(本["会社名"]), 本["台帳の名"]) != (支給月, _社字(会社), 台帳の名):
        raise _止める(f"一番新しい組んだ原本 {名} の中の 支給月・会社名・台帳の名 {本['支給月']!r}・{本['会社名']!r}・"
                    f"{本['台帳の名']!r} が {支給月}・{会社}・{台帳の名} と違う")
    return 本


def 印字の合計(口, 置き場: dict, 支給月: str, 知らせ: list | None = None) -> dict | None:
    """その会社×支給月の 1_届いた物 の組んだ原本のうち Drive で一番新しく作られた 1 本（最後に回した 1 回目）が持つ
    原本に印字された合計 {NO: {項目: 値}} をそのまま読む（月を回す の 印字の合計 へ渡す口＝出口/出す.py はこれを読んで
    渡すだけ）。組み直さない・台帳と照らさない（パックの版で組み直した字が変わっても読める）。古い組んだ原本は読まない・
    消さない。組んだ原本が無い・その 1 本が印字の合計を持たない月は None。その 1 本が読めない・中が違う・形が崩れて
    いれば古い物へ落ちず止める（ValueError の訳）。知らせ は呼び口を変えないために受けるだけ（足す物は無い）。"""
    月 = 支給月の字.そろえる(支給月, "中")
    if not 月:
        raise ValueError(f"支給月: {支給月!r} が YYYY-MM でない")
    try:
        本 = _一番新しい組んだ原本を読む(口, 置き場, 月)
        if 本 is None:
            return None
        v = 本.get("印字の合計")
        return None if v is None else 口の口.印字の合計の形(v)
    except (_止める, 口の口.拒む) as e:
        raise ValueError(f"印字の合計: {e}") from None


def _組む共を読む(口, 置き場: dict, 月: str) -> dict:
    """元から当てる が組むのに要る 共〔マスタ・台帳の今〔日・区間・締まった勤怠〕・社員〕を Drive から読む。読めない・足りない物は止める（_止める）。"""
    from drive口 import 置き場 as 置
    台帳の名 = 型の口.台帳の名(int(月[:4]))
    赤: list[str] = []
    if not 置き場.get(台帳の名):
        赤.append(f"置き場: 会社の置き場に {台帳の名} が無い")
    シート = 型の口.名("マスタ")
    マスタ = {}
    for t in 型の口.マスタのタブたち():
        if 置き場.get(型の口.タブの本(シート, t)):
            try:
                マスタ[t] = 置.マスタを読む(口, 置き場, t)
            except drive口.上限:
                raise
            except Exception as e:  # noqa: BLE001  読めない＝組む元が欠ける＝止める
                赤.append(f"{型の口.タブの本(シート, t)} の「{型の口.タブの名(シート, t)}」が読めない（{type(e).__name__}: {e}）")
    if 置き場.get("事務所"):
        try:
            マスタ["事務所"] = 置.タブを読む(口, 置き場["事務所"], 型の口.名("管理表"), "既定")
        except drive口.上限:
            raise
        except Exception as e:  # noqa: BLE001
            赤.append(f"{型の口.Driveの名('管理表') + '「既定」'} が読めない（{type(e).__name__}: {e}）")
    if "社員" not in マスタ and not 赤:
        赤.append(f"置き場: {型の口.タブの本(シート, '社員')} の 社員 が読めない（無い）")
    import 月次
    形 = 月次.台帳の形
    台帳 = {}
    if 置き場.get(台帳の名):
        # 締まった勤怠（人×月の印）も読む＝締めた人の日が替わった時、確定した勤怠へ書くこの道がその場で締めの印を当て直す
        from 月次 import 締めの関所
        台帳 = 出す口._台帳を読む(口, 置き場[台帳の名], (*形.日のタブ, *形.区間のタブ, 締めの関所.締めのタブ), 赤, [], 台帳の名)
    if 赤:
        raise _止める("／".join(赤))
    return {"タブ": マスタ, "今の台帳": 台帳, "社員": マスタ["社員"]}


def 元から当てる(口, 置き場: dict, 月: str, 元) -> tuple[int, dict]:
    """1 命令の頭（出口/出す.py --元）: 元〔確定した勤怠を作る の入力の JSON。手元の path か、月の 1_届いた物 の file の名〕に
    Drive の 共 と原本の在り処（月の 1_届いた物 の一覧＝窓が URL を書かない）を足して 1 回目（月次/口.py 確定した勤怠を作る）を回し、
    書く手順を台帳へ当てる（書く手順を当てる.当てる）。在る口を呼ぶだけ（計算は足さない）。返りは 当てる の (code, out)・読めない元は (2, 赤)。"""
    try:
        届 = 当てる口._月の物(口, 置き場, 月)[型の口.名("届いた物")]
        たち = 出す口._原本のfileたち(口, 届)
        p = Path(元)
        合う = [x for x in たち if x.get("name") == 元]
        if not p.is_file() and len(合う) != 1:
            raise _止める(f"{元!r} が手元の file にも {月} の {型の口.名('届いた物')} にも 1 つに決まらない（{len(合う)} 個）")
        本 = json.loads(p.read_text(encoding="utf-8") if p.is_file() else 口.ファイルを読む(合う[0]["id"]).decode("utf-8"))
        if 支給月の字.そろえる(str(本.get("支給月", "")), "中") != 月:
            raise _止める(f"元の 支給月 {本.get('支給月')!r} が {月} と違う")
        リンク = {**{x["name"]: 口.リンク(x["id"]) for x in たち}, **(本.get("原本のリンク") or {})}
        組んだ = 口の口.口たち["確定した勤怠を作る"]({**本, "原本のリンク": リンク, **_組む共を読む(口, 置き場, 月)})
    except (_止める, 当てる口._止める, 口の口.拒む, ValueError, KeyError) as e:
        return 2, {"当てた": [], "赤": [f"元: {e}"]}
    return 当てる口.当てる(口, 置き場, 組んだ, 支給月=月)
