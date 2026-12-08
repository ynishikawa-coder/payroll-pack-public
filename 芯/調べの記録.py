"""調べの記録（R2）: 値を何で確かめたか（方法と出所）を 1 行ずつ残す唯一の書き口の、行の形。

移し・初期設定・毎月で値が空・間違い・分からない物は、LLM が出所つきでこの 1 行に書く。人の答えも同じ行（方法＝答え）にする
（質問と回答のシートは問いと答えの原文の置き場で、値の状態は持たない）。

1 行の列の正本は 初期設定/型.json の 2_マスタ／調べの記録 のタブ 1 か所（列・要る列・選べる値をここで読む＝写さない）。
芯は型.json を data として読むだけで、入口・出口の形（Drive の字の形・型の口）は知らない（芯/設定.py が 項目.json を読むのと同じ）。
芯の 1 行 = タブの列のうち 出所の列（資料・場所・原文・照らした月）を「出所」に束ね、ほかの列はそのままの鍵:
  {"会社", "項目", "段": 会社|勤務の型|人, "対象"(段＝会社 は None・勤務の型 は型の名・人 は社員の NO),
   "値"(決まらない時 None), "方法": 書類|検算|原本|答え,
   "出所": {"資料", "場所", "原文", "照らした月"(検算の時だけ・2 か月以上)},
   "効く月"(YYYY-MM＝その月から後・YYYY-MM-DD＝その日だけ・空を許さない), "日付", "資料の版"}
方法＝答え の出所: 資料＝答えの原本へのリンク（原文が在るか の相手）・場所＝問いの鍵・原文＝答えの原文・資料の版＝受付番号
（2_答え から移した行は 答えの番号）・日付＝回答日。同じ 項目・会社・段・対象・効く月 の後の行が前の行を替える（訂正の番号は持たない）。
形の外の行は ValueError（黙って読み飛ばさない）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

シート, タブの役 = "2_マスタ", "調べの記録"
_型の置き場 = Path(__file__).resolve().parents[1] / "初期設定" / "型.json"


def _タブの型() -> dict:
    for s in json.loads(_型の置き場.read_text(encoding="utf-8"))["シート"]:
        if s["シート"] == シート:
            for t in s["タブ"]:
                if t["タブ"] == タブの役:
                    return t
    raise KeyError(f"初期設定/型.json に {シート}/{タブの役} が無い")


_型 = _タブの型()
列たち: tuple[str, ...] = tuple(c["名"] for c in _型["列"])
要る列: tuple[str, ...] = tuple(_型["要る列"])


def _選べる値(名: str) -> tuple[str, ...]:
    return tuple(next(c for c in _型["列"] if c["名"] == 名)["選べる値"])


方法たち = _選べる値("方法")
段たち = _選べる値("段")          # 並びは広い順（会社 → 勤務の型 → 人＝狭い段が勝つ。人ごとの当て方は 入口/調べの記録.py の 人に効く行たち）
出所の鍵 = ("資料", "場所", "原文")
照らした月の鍵 = "照らした月"
照らした月の少なさ = 2
出所の列 = (*出所の鍵, 照らした月の鍵)
行の鍵: tuple[str, ...] = tuple(c for c in 列たち if c not in 出所の列) + ("出所",)
_月 = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_日 = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")

if not set(出所の列) <= set(列たち) or not {"会社", "項目", "段", "対象", "値", "方法", "効く月", "日付", "資料の版"} <= set(列たち):
    raise ValueError("初期設定/型.json の 調べの記録 の列が 芯/調べの記録 の束ね方と合わない（列を直したら束ね方も直す）")


def _字か(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def 行を照らす(行) -> None:
    """1 行の形を照らし、外れていれば ValueError（訳を全部並べる）。"""
    if not isinstance(行, dict):
        raise ValueError("調べの記録の行が表（dict）でない")
    訳: list[str] = []
    無い = [k for k in 行の鍵 if k not in 行]
    余り = [k for k in 行 if k not in 行の鍵]
    if 無い:
        訳.append(f"鍵が無い: {'・'.join(無い)}")
    if 余り:
        訳.append(f"知らない鍵: {'・'.join(map(str, 余り))}")
    for k in 要る列:
        if k in 行 and k not in 出所の列 and k not in ("段", "効く月") and not _字か(行[k]):
            訳.append(f"{k} が空か字でない")
    if "段" in 行 and 行["段"] not in 段たち:
        訳.append(f"段「{行['段']}」が {'|'.join(段たち)} の外")
    elif "段" in 行 and "対象" in 行:
        if 行["段"] == 段たち[0] and 行["対象"] is not None:
            訳.append(f"段＝{段たち[0]} の 対象 は None")
        elif 行["段"] != 段たち[0] and not _字か(行["対象"]):
            訳.append(f"段＝{行['段']} の 対象 が空か字でない")
    方法 = 行.get("方法")
    if "方法" in 行 and 方法 not in 方法たち:
        訳.append(f"方法「{方法}」が {'|'.join(方法たち)} の外")
    効く = 行.get("効く月")
    if "効く月" in 行 and not (isinstance(効く, str) and (_月.match(効く) or _日.match(効く))):
        訳.append("効く月 は YYYY-MM か YYYY-MM-DD（空を許さない）")
    if "出所" in 行:
        訳 += _出所の訳(行["出所"], 方法)
    if 訳:
        raise ValueError("調べの記録の行が形の外: " + "／".join(訳))


def _出所の訳(出所, 方法) -> list[str]:
    if not isinstance(出所, dict):
        return ["出所 が表（dict）でない"]
    訳 = [f"出所.{k} が空か字でない" for k in 出所の鍵 if not _字か(出所.get(k))]
    余り = [k for k in 出所 if k not in 出所の列]
    if 余り:
        訳.append(f"出所に知らない鍵: {'・'.join(map(str, 余り))}")
    if 方法 == "検算":
        月 = 出所.get(照らした月の鍵)
        if not isinstance(月, list) or not all(_字か(m) for m in 月) or len(set(月)) < 照らした月の少なさ:
            訳.append(f"検算の出所.照らした月 は {照らした月の少なさ} か月以上の重ならない月の並び")
    elif 照らした月の鍵 in 出所:
        訳.append("出所.照らした月 は検算の時だけ")
    return 訳


def 調べ直すか(記録の行たち, 項目: str, 会社: str, 段: str, 対象: str | None, 資料の版: str) -> bool:
    """その項目・会社・段・対象を、その資料の版で調べた行が在れば False（調べ直さない）・無ければ True。
    記録の行は全部照らす（形の外の行が 1 つでも在れば ValueError）。"""
    在る = False
    for 行 in 記録の行たち:
        行を照らす(行)
        if (行["項目"], 行["会社"], 行["段"], 行["対象"], 行["資料の版"]) == (項目, 会社, 段, 対象, 資料の版):
            在る = True
    return not 在る
