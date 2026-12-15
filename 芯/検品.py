"""検品の字の段: 流し込んだセルの字が、その項目の書き方（芯/設定の表.json の `書き方`）の 1 つに合っているか。

役の分け（docs/設計/流し込みと検品.md）: LLM が書く → 流し込みが字のまま入れる → 検品が見る。検品は 2 段で、
先に字の段（ここ＝書き方が 1 つに決まった形か）、字に合格したセルだけ中身の段（範囲・法の線・選べる値・読み手＝
芯/設定.形で読めない訳 の 1 か所）を見る。どちらの段も値を直さない・見当で埋めない。不合格は訳と書き方を付けて LLM へ返す。

字の段は書き方の表の 1 つだけを合格にする（読む処理も同じ 1 つだけを読む＝段 7 で別の書き方の解きを外した）。やめる形（JSON・組・休憩の表・日の並び）は段 5 で分けるまで字の段を飛ばし、
中身の段だけを見る。
"""
from __future__ import annotations

import json
import re
from decimal import Decimal

from 芯 import 設定

字の段 = "字"
中身の段 = "中身"
作りの段 = "作り"   # 中身を見るコードが落ちた（セルの字の誤りでない＝書き直さない・コードを直す）

_数 = r"-?\d+(\.\d+)?"   # \d は re.ASCII で半角の数字だけ（全角の数字を合格にしない）
_時刻 = r"([0-3]?\d|4[0-7]):[0-5]\d"
_形の字 = {
    "額": re.compile(r"-?\d+", re.ASCII),
    "数": re.compile(_数, re.ASCII),
    "率": re.compile(_数, re.ASCII),
    "日数": re.compile(r"\d+(\.\d+)?", re.ASCII),
    "分": re.compile(r"\d+", re.ASCII),
    "時間": re.compile(r"\d+:[0-5]\d", re.ASCII),
    "日付": re.compile(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", re.ASCII),
    "時刻": re.compile(_時刻, re.ASCII),
    "時間帯": re.compile(_時刻 + "〜" + _時刻, re.ASCII),
    "年度": re.compile(r"\d{4}", re.ASCII),
}
_日の字 = re.compile(r"([1-9]|1\d|2[0-8]|末)", re.ASCII)   # 支払.締め日・支払.支給日（書き方の表の 項目の書き方＝1〜28 か 末）
_語の形 = ("選ぶ", "字の選び", "式の語", "端数の語")
_曜日 = "月火水木金土日"
区分の区切り = "＋"


def 字(v) -> str:
    """セルの値を字に（数のセルは整数なら小数点を付けない＝drive口 が読んだ字と同じ）。前後の空白は落とさない（字のまま見る）。"""
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def やめる形か(名: str) -> bool:
    return "やめる" in 設定.書き方(名)


_時間の線 = {"より大きい": lambda a, b: a > b, "以上": lambda a, b: a >= b,
           "以下": lambda a, b: a <= b, "未満": lambda a, b: a < b}


def _時間の線の内(s: str, 線: dict) -> bool:
    """半角の時:分 s が `字の決まり` の時間の線（時間の数）の内か。読みは時間の欄と同じ `芯/時間の字.分`（秒・全角・空白は読めない）。"""
    from 芯 import 時間の字
    try:
        分 = 時間の字.整数の分(s)
    except 時間の字.読めない時間の字:
        return False
    if 分 is None:
        return False
    時 = Decimal(分) / Decimal(60)
    return all(_時間の線[k](時, Decimal(str(線[k]))) for k in _時間の線 if k in 線)


def _字の決まりの訳(s: str, e: dict) -> str | None:
    """行の `字の決まり`（芯/設定の表.json・その行が字の段で語の完全一致のほかに通す形の正本）。
    合うなら ""。時:分 が範囲の外なら訳。形が字の行で決まりの外なら訳（緩い字を通さない）。
    決まりが無い行と、式の語の追加の形に当たらない字は None（形の規則へ。読み手へは渡さない）。"""
    k = e.get("字の決まり")
    if not isinstance(k, dict):
        return None
    if s in tuple(k.get("語") or ()):
        return ""
    for pat in k.get("正規") or ():
        if re.fullmatch(pat, s, re.ASCII):
            線 = k.get("時間")
            if isinstance(線, dict) and not _時間の線の内(s, 線):
                return "時:分の範囲の外"
            return ""
    if e.get("形") == "字":
        return "字の決まりの外"
    return None


def 字の訳(名: str, v) -> str:
    """名のセル v の字が書き方の 1 つに合うか → 合えば ""・合わなければ訳。空は ""（空は中身の段が数える）。
    無い（その項目が無いと答えた字）は字の段では合格にし、無いと答えてよい項目かは中身の段が見る。
    やめる形（段 5 で分ける前の JSON の項目）だけは字の段を飛ばす。ほかの項目の `{…}`・`[…]` は形の書き方に合わないので不合格。"""
    s = 字(v)
    if not s.strip():
        return ""
    w = 設定.書き方(名)
    形 = w["形"]
    if "やめる" in w:
        return ""
    if s == 設定.無いの字:
        return ""
    e = 設定.名を確かめる(名) or {}
    # 端数の語は、前後や間の空白（半角・全角）だけ違う正しい語を通す（前後の空白の拒否より先）。
    # 改行・送り仮名・読点は通さない。空白を外して 2 つ以上の語に当たる字も通さない（設定.空白だけが違う語）。
    if 形 == "端数の語" and 設定.空白だけが違う語(s, 設定.選べる語(e)) is not None:
        return ""
    if s != s.strip():
        return "前か後ろに空白がある"
    if "\n" in s or "\r" in s:
        return "改行がある"
    if (訳 := _字の決まりの訳(s, e)) is not None:
        return 訳
    if s.startswith("{") and 名 in 設定.曜日ごとに置ける項目():
        return _曜日ごとの訳(名, 形, s)
    if 名 in 設定.段の直し("日のそろえ"):
        return "" if _日の字.fullmatch(s) else "1〜28 の日の数か 末 でない"
    if 形 in _形の字:
        return "" if _形の字[形].fullmatch(s) else f"{形}の書き方でない"
    if 形 in _語の形:
        語 = 設定.選べる語(e)
        if s in 語:
            return ""
        if not 語:
            return "この項目の選べる値が書き方の表に無い（項目.json に選べる値を足すまで合格にしない）"
        return "選べる値の字そのままでない"
    if 形 == "区分":
        語 = 設定.選べる語(e)
        外 = [x for x in s.split(区分の区切り) if x not in 語]
        return "" if 語 and not 外 else f"選べる値の外の字（{'・'.join(外) or s}）"
    if 形 == "1行の字" and not s:
        return "空"
    return ""   # 名・字・1行の字（改行と空白は上で見た）


def _曜日ごとの訳(名: str, 形: str, s: str) -> str:
    """曜日ごとの値 {曜日: 値}（段 5 でタブの行に分けるまでの形）→ 鍵が曜日の 1 字か・値がその項目の形の書き方か空か。"""
    try:
        d = json.loads(s)
    except ValueError:
        return "曜日ごとの値の形（{\"月\": \"8:00\"}）でない"
    if not isinstance(d, dict) or not d:
        return "曜日ごとの値の形（{\"月\": \"8:00\"}）でない"
    外 = [k for k in d if not (isinstance(k, str) and len(k) == 1 and k in _曜日)]
    if 外:
        return f"曜日の鍵が 月火水木金土日 の 1 字でない（{'・'.join(map(str, 外))}）"
    for k, v in d.items():
        if not isinstance(v, str):
            return f"{k} の値が字でない（\"8:00\" のように字で書く）"
        if v and not _形の字[形].fullmatch(v):
            return f"{k} の値が{形}の書き方でない（{v}）"
    return ""


def 書き方の字(名: str) -> str:
    """不合格の行に付ける書き方の 1 文（形の書き方・項目の書き方・見本）。"""
    w = 設定.書き方(名)
    if "やめる" in w:
        return w["やめる"]
    out = w["書き方"]
    if w.get("項目の書き方"):
        out += f"。この項目は {w['項目の書き方']}"
    語 = 設定.選べる値(名) if w["形"] in (*_語の形, "区分") else ()
    if 語:
        out += f"（選べる値: {'・'.join(語)}）"
    見本 = 語[0] if 語 else ("末" if 名 in 設定.段の直し("日のそろえ") else w["見本"])   # 形の見本が項目に合わない時は項目の字
    return out + f"（見本 {見本}）"


def 一つを検品(名: str, v, 中身の訳) -> tuple[str, str] | None:
    """名のセル v を 字の段 → 中身の段 の順に見る → 合格なら None・不合格なら (段, 訳)。
    中身の訳: 名と字 → 訳（呼ぶ側が渡す＝マスタのセルなら 段の解決.セルの誤り。芯は入口の読みを知らない）。"""
    訳 = 字の訳(名, v)
    if 訳:
        return 字の段, 訳
    s = 字(v)
    if s.startswith("{") and 名 in 設定.曜日ごとに置ける項目():   # 曜日ごとの値は曜日ごとに中身を見る（字の段で形は見た）
        for k, x in json.loads(s).items():
            r = 中身を見る(名, x, 中身の訳) if x else None
            if r:
                return r[0], f"{k}: {r[1]}"
        return None
    return 中身を見る(名, v, 中身の訳)


def 中身を見る(名: str, v, 中身の訳) -> tuple[str, str] | None:
    """中身の段の 1 つ → 合格なら None・不合格なら (段, 訳)。
    中身の訳が訳を返した＝セルの字の誤り（中身の段・LLM が書き直す）。中身の訳が落ちた（例外）＝読む側が想定していない値＝
    コードの誤り（作りの段）。作りの段も不合格のまま（値は計算へ流れない）だが、セルは書き直さない
    （書き直させると、正しい値を別の字に書き換える道になる）。直すのは読むコード（芯・入口）。"""
    try:
        訳 = 中身の訳(名, v)
    except Exception as e:  # noqa: BLE001  1 つのセルで検品を止めず、残りのセルを見続ける
        return 作りの段, f"中身を見るコードが落ちた（{type(e).__name__}: {e}）＝セルは書き直さない・読むコードを直す"
    return (中身の段, 訳) if 訳 else None
