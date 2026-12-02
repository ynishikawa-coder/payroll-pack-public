"""過去の結果の照らしの字（`過去の結果 <支給月> <資料の名> <NO>:<項目>[・…] 一致`）の形と照らしの正本（1 か所）。

初期設定の照らし（照合の段）で、その資料のその人×項目が差 0 だった事を、変更の記録の 書類の名・MD の［出所］に書く字。
組む（`過去の結果の字`）・読む（`過去の結果を読む`）・照らす（`照らしの一致`・`答えの出所`・`過去の結果の外れ`）は
ここだけに置く。使うのは 出所を見る・逆算・初期設定/始める（写さずに呼ぶ）。芯/ はこれを知らない（答え合わせは芯に入れない）。
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

_根 = Path(__file__).resolve().parents[2]
if str(_根) not in sys.path:   # 支給月の字・字のそろえの正本は 月次・出口 が読む芯（道具は芯を import しない）
    sys.path.insert(0, str(_根))
from 月次 import 支給月の字  # noqa: E402
from 出口.支払いの照らし import そろえる as _そろえる  # noqa: E402


def _字(v) -> str:
    return str(v if v is not None else "").strip()


過去の結果の印 = "過去の結果"
_括弧の組 = r"\([^\s:・、,;()「」]*\)"   # 名の中の括弧は 1 段の組だけ（`残業(作り物の数え方)`・`一覧(9月分)`）
_項目の字 = rf"(?:[^\s:・、,;()「」]|{_括弧の組})+"
_人と項目 = rf"[0-9A-Za-z]+:{_項目の字}"
_資料の名の字 = rf"「(?:[^「」()\t\n\r]|\([^「」()\t\n\r]*\))+」|(?:[^\s・、,;:()「」]|{_括弧の組})+"
_過去の結果の文法 = (rf"{過去の結果の印} (?P<月>\d{{4}}(?:[./-]\d{{1,2}}|年\d{{1,2}}月)(?:支給)?) (?P<資料>{_資料の名の字}) "
              rf"(?P<人>{_人と項目}(?:・{_人と項目})*) 一致")
過去の結果の書き方 = ("`過去の結果 <支給月> <資料の名> <NO>:<項目>[・<NO>:<項目>…] 一致`（間は半角の空白 1 つ・人×項目の間は ・ だけ。"
              "資料の名はその人×項目の答えの行の出所の file の名〔拡張子は除いてよい〕と字まで同じ名で、空白か ・ を含む名は「」で囲む。名の中の括弧は 1 段の組だけ。"
              "例 `過去の結果 2026.09支給 支給控除一覧表 000003:総支給・000003:残業手当 一致`。項目は芯の項目の名・照らしの差の表で差 0 の"
              "人×項目だけ）")


def 過去の結果の字(支給月: str, 資料の名: str, 人と項目) -> str:
    """過去の結果の照らしの字を文法どおりに組む 1 か所（読むのは `過去の結果を読む`）。支給月は文法の 月 の字（`2026-09`・`2026.09支給` など）、人と項目は [(NO, 項目)]。
    空白か ・ を含む資料の名は「」で囲む。資料の名が空なら文法に当たらない字のまま返す（読む側で止まる）。"""
    資料 = f"「{資料の名}」" if re.search(r"[\s・]", 資料の名) else 資料の名
    return " ".join((過去の結果の印, 支給月, 資料, "・".join(f"{n}:{k}" for n, k in 人と項目), "一致"))


def _過去の結果の片(m: re.Match) -> tuple[dict | None, str | None]:
    """過去の結果 の文法に当たった字 → ({支給月（中の字）, 資料の名, 人と項目: [(NO, 項目)], 字}, 止めの訳)。"""
    月 = 支給月の字.読む(m["月"])
    if 月 is None:
        return None, f"過去の結果の支給月「{m['月']}」が読めない（{過去の結果の書き方}）"
    資料 = m["資料"][1:-1].strip() if m["資料"].startswith("「") else m["資料"]
    人 = [tuple(x.split(":", 1)) for x in m["人"].split("・")]
    return {"支給月": 支給月の字.字にする(*月), "資料の名": 資料, "人と項目": 人, "字": m.group(0)}, None


def 過去の結果を読む(字) -> tuple[list[dict], str | None]:
    """出所の字（変更の記録の 書類の名・MD の［出所］など、ほかの字の混ざる字）の中の過去の結果の照らし → (片たち, 止めの訳)。
    片は `_過去の結果の文法` に全体で当たり、前後が区切り（空白・・、,;()）か字の端の字だけ。
    `過去の結果` の語が無ければ ([], None)。語が文法に当たらない所が残れば訳を返す（既定で止める）。全角半角は NFKC でそろえる。"""
    s = unicodedata.normalize("NFKC", _字(字))
    if 過去の結果の印 not in s:
        return [], None
    形 = re.compile(rf"(?<![^\s・、,;(])(?:{_過去の結果の文法})(?=\Z|[\s・、,;)\]])")
    out: list[dict] = []
    for m in 形.finditer(s):
        片, 止め = _過去の結果の片(m)
        if 止め:
            return out, 止め
        out.append(片)
    if s.count(過去の結果の印) != len(out):
        return out, f"過去の結果の照らしが形に読めない（{過去の結果の書き方}）"
    return out, None


# 答えの資料の名（過去の結果の資料の名の照らし）。
# 字のそろえは 芯/字 の正本（`そろえる`）を当て、そろえた字どうしの == だけで当てる（含む・頭が では当てない。根治・2026-11-27:
# 含むかで当てた前の当て方は、答えの名の前後に字を足した名〔`作り物の一覧ではない`〕を通した）
_拡張子 = re.compile(r"\.(?:pdf|csv|xlsx?|xlsm|tsv|txt|json|html?|md|png|jpe?g)$", re.I)


def 答えの資料の名(字) -> str:
    """答えの行の出所（file の道・`#タブ` 付きでもよい）→ file の名（道と `#タブ` を外し、芯/字 の そろえる を当てる。大小は残す）。"""
    s = unicodedata.normalize("NFKC", str(字 or "")).split("#")[0].replace("\\", "/").rsplit("/", 1)[-1]
    return _そろえる(s, 大小も=False)


def 資料の幹(字) -> str:
    """答えの行の出所 → file の名の拡張子を外した字（資料の名には拡張子を書かないことが多い）。"""
    return _拡張子.sub("", 答えの資料の名(字))


def 資料の名が当たるか(書いた, 出所) -> bool:
    """書いた資料の名が、答えの行の出所の file と字まで同じか。書いた側は 芯/字 の そろえる と拡張子を外すだけ（道・`#` で切らない）、
    出所の側は `資料の幹`。そろえた字の == だけで当てる（空は当てない）。"""
    a = _拡張子.sub("", _そろえる(書いた, 大小も=False))
    return bool(a) and a == 資料の幹(出所)


class 食い違う出所(tuple):
    """同じ鍵（支給月・会社・NO・項目）の答えの行が 2 つ以上在り、出所の資料が違う（後の行で黙って上書きしない＝照らすと止める）。"""


def 答えの出所(答えの行) -> dict | None:
    """答えの行（道具/答え合わせ の 読む の出す行・dict か 行）→ {(支給月, 会社, NO, 項目): 出所の字}。None は渡していない。
    同じ鍵の行の出所の資料（`資料の幹`）が違えば、その鍵は `食い違う出所`（どちらの字も持つ）。鍵の字は NFKC でそろえる。"""
    if 答えの行 is None:
        return None
    out: dict = {}
    for r in 答えの行:
        g = (lambda k: r.get(k)) if isinstance(r, dict) else (lambda k: getattr(r, k, ""))
        k = tuple(unicodedata.normalize("NFKC", _字(g(x))) for x in ("支給月", "会社", "NO", "項目"))
        v = unicodedata.normalize("NFKC", _字(g("出所")))
        if k not in out:
            out[k] = v
            continue
        前 = out[k] if isinstance(out[k], 食い違う出所) else (out[k],)
        if all(資料の幹(v) != 資料の幹(x) for x in 前):
            out[k] = 食い違う出所((*前, v))
    return out


def 照らしの一致(差の表) -> set[tuple[str, str, str, str]]:
    """照らしの結果の差の表（2 次元の並び・1 行目が見出し〔支給月・会社・NO・項目・差〕）→ 差 0 の (支給月, 会社, NO, 項目) の集まり。
    同じ鍵の行が 2 つ以上在り差が食い違えば（0 と 0 でない）、その鍵は一致に数えない（後の行で黙って勝たせない）。
    鍵の字は NFKC でそろえる。見出しが足りなければ ValueError。"""
    表 = [list(r) for r in 差の表]
    if not 表:
        return set()
    頭 = [_字(x) for x in 表[0]]
    要る = ("支給月", "会社", "NO", "項目", "差")
    if not set(要る) <= set(頭):
        raise ValueError(f"照らしの差の表の見出しに {'・'.join(要る)} が無い（{頭}）")
    i = {k: 頭.index(k) for k in 要る}
    零, 他 = set(), set()
    for r in 表[1:]:
        k = tuple(unicodedata.normalize("NFKC", _字(r[i[x]] if i[x] < len(r) else "")) for x in 要る[:4])
        (零 if i["差"] < len(r) and _字(r[i["差"]]) == "0" else 他).add(k)
    return 零 - 他


def 過去の結果の外れ(x: dict, 会社名: str, 一致: set, 出所: dict) -> list[tuple[str, str, str, str]]:
    """過去の結果の片（`過去の結果を読む` の 1 つ）→ 外れの並び [(何, NO, 項目, 答えの行の出所の字)]。空は通る。
    何: `一致していない`（差の表に差 0 で無い）・`資料が違う`（答えの行の出所と字まで同じでない）・`答えの行が食い違う`。
    一致: `照らしの一致` の返す物。出所: `答えの出所` の返す物。
    照らしの 1 か所。"""
    外: list[tuple[str, str, str, str]] = []
    for NO, 項目 in x["人と項目"]:
        k = (x["支給月"], unicodedata.normalize("NFKC", 会社名), unicodedata.normalize("NFKC", NO),
             unicodedata.normalize("NFKC", 項目))
        if k not in 一致:
            外.append(("一致していない", NO, 項目, ""))
        先 = 出所.get(k, "")
        if isinstance(先, 食い違う出所):
            外.append(("答えの行が食い違う", NO, 項目, "・".join(先)))
        elif not 資料の名が当たるか(x["資料の名"], 先):
            外.append(("資料が違う", NO, 項目, 先))
    return 外
