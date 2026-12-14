"""調べの記録（R2）: 値を何で確かめたか（方法と出所）を 1 行ずつ残す唯一の書き口の、行の形。

移し・初期設定・毎月で値が空・間違い・分からない物は、LLM が出所つきでこの 1 行に書く。人の答えも同じ行（方法＝答え）にする
（質問と回答のシートは問いと答えの原文の置き場で、値の状態は持たない）。

1 行の列の正本は 初期設定/型.json の 2_マスタ／調べの記録 のタブ 1 か所（列・要る列・選べる値をここで読む＝写さない）。
芯は型.json を data として読むだけで、入口・出口の形（Drive の字の形・型の口）は知らない（芯/設定.py が 項目.json を読むのと同じ）。
芯の 1 行 = タブの列のうち 出所の列（資料・場所・原文・照らした月）を「出所」に束ね、ほかの列はそのままの鍵:
  {"会社", "項目", "段": 会社|勤務の型|人, "対象"(段＝会社 は None・勤務の型 は型の名・人 は社員の NO),
   "値"(決まらない時 None), "方法": 書類|検算|原本|答え|法,
   "出所": {"資料", "場所", "原文", "照らした月"(検算の時だけ・2 か月以上)},
   "効く月"(YYYY-MM＝その月から後・YYYY-MM-DD＝その日だけ・空＝全部の月〔マスタの 適用開始 が空の行の証拠〕), "日付", "資料の版"}
方法＝答え の出所: 資料＝答えの原本へのリンク（原文が在るか の相手）・場所＝問いの鍵・原文＝答えの原文・資料の版＝受付番号
・日付＝回答日。答えた問いの鍵は 出所.場所 の 1 か所に置く（問いの鍵の列を足さない＝docs/設計/問いの輪.md）。同じ 項目・会社・段・対象・効く月 の後の行が前の行を替える（訂正の番号は持たない）。
形の外の行は ValueError（黙って読み飛ばさない）。

方法＝法 の行は値の行でなく、式の道を法と書類で照らした記録（関所の照らし）: 段＝会社・対象＝None・値＝空・効く月＝YYYY-MM、
項目＝道の鍵（`道の鍵(賃金の形, 出す項目の名)`＝「形×項目」）、出所＝その道の式を照らした法・書類の資料・場所・原文。
月次は 法 の行だけを読み（`照らした道`）、確認済の人の道の鍵に照らした行が無ければその人を「初めて通る式の道・照らし待ち」で止める。
法 の行は値の出所にしない（値の列を空に限る＝値を運べない）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from 芯.字 import 会社の照らし字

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
段たち = _選べる値("段")          # 並びは広い順（会社 → 勤務の型 → 人＝狭い段が勝つ）
出所の鍵 = ("資料", "場所", "原文")
照らした月の鍵 = "照らした月"
照らした月の少なさ = 2
出所の列 = (*出所の鍵, 照らした月の鍵)
行の鍵: tuple[str, ...] = tuple(c for c in 列たち if c not in 出所の列) + ("出所",)
法 = "法"          # 式の道を照らした記録の方法（値の行でない）
道の区切り = "×"
照らし待ちの訳 = "初めて通る式の道・照らし待ち"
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
    if "効く月" in 行 and not (isinstance(効く, str) and (効く == "" or _月.match(効く) or _日.match(効く))):
        訳.append("効く月 は YYYY-MM か YYYY-MM-DD か空（空＝全部の月＝マスタの 適用開始 が空の行の証拠）")
    if "出所" in 行:
        訳 += _出所の訳(行["出所"], 方法)
    if 方法 == 法:
        訳 += _法の訳(行)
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


def _法の訳(行: dict) -> list[str]:
    訳 = []
    if 行.get("段") != 段たち[0]:
        訳.append(f"方法＝{法} の 段 は {段たち[0]}")
    if not 道の鍵か(行.get("項目")):
        訳.append(f"方法＝{法} の 項目 は道の鍵（賃金の形{道の区切り}項目の名）")
    if 行.get("値") not in (None, ""):
        訳.append(f"方法＝{法} の 値 は空（関所の照らしで値の出所にしない）")
    if not (isinstance(行.get("効く月"), str) and _月.match(行["効く月"])):
        訳.append(f"方法＝{法} の 効く月 は YYYY-MM（その月から後）")
    return 訳


def 道の鍵(形, 項目) -> str:
    """式の道の鍵＝「賃金の形×出す項目の名」。どちらかが空・区切りの字を含む時は ValueError（鍵の無い道を作らない）。"""
    形, 項目 = str(形 or "").strip(), str(項目 or "").strip()
    if not 形 or not 項目 or 道の区切り in 形 or 道の区切り in 項目:
        raise ValueError(f"道の鍵が組めない: 賃金の形「{形}」・項目「{項目}」（どちらも空でなく「{道の区切り}」を含まない）")
    return f"{形}{道の区切り}{項目}"


def 道の鍵か(字) -> bool:
    if not isinstance(字, str):
        return False
    左, 区, 右 = 字.partition(道の区切り)
    return bool(区 and 左.strip() and 右.strip() and 道の区切り not in 右 and 左 == 左.strip() and 右 == 右.strip())


def 照らした道(行たち, 会社, 月: str) -> set[str]:
    """照らした式の道の鍵: 方法＝法 の行のうち、会社（顧客ID）が合い 効く月 が 月（YYYY-MM）か前の行の 項目。
    行は 行を照らす を通した芯の行（形の外は ValueError）。法 でない行は読まない（値の行を関所の照らしにしない）。"""
    if not (isinstance(月, str) and _月.match(月)):
        raise ValueError(f"照らした道: 月「{月}」は YYYY-MM")
    社 = 会社の照らし字(str(会社 or ""))
    if not 社:
        raise ValueError("照らした道: 会社（顧客ID）が空")
    道 = set()
    for 行 in 行たち or ():
        行を照らす(行)
        if 行["方法"] == 法 and 会社の照らし字(str(行["会社"])) == 社 and 行["効く月"] <= 月:
            道.add(行["項目"])
    return 道
