"""芯が読む会社の決まりの 1 枚の表（`芯/設定の表.json`）の読み口。芯/集計 と 芯/計算 の両方がここだけを通して設定を照らす。

- 表に無い名は芯が読めない（`名を確かめる` が `表に無い名` を投げる＝試験で落ちる。芯/集計 の 決まり.引く が呼ぶ）。
- `照らす(値たち, 読む所)`: 計算の最初に、表の形が 選ぶ・端数の語・区分・組・休憩の表 の項目を全部照らす。
  字は 芯/字.py の そろえる 1 つでならして表の字に当て（言い方の読み替えの辞書は持たない）、選べる値の外の字は値を外して「外れ」を返す
  （外した値は足りない値＝呼ぶ側がその名を挙げて止める）。外の字を別の値に替えて計算する道を作らない。
  形が 額・数・率・時間・日数 の項目は、値（年度つき・組の dict の中も）に有限でない数（NaN・Infinity）があれば同じく外れにする
  （芯に有限でない数が入る道を入口の 1 か所で断つ。読む所ごとに確かめを足さない）。
  値が「無い」（無いの字）の時は形を照らす前に門を通す: 表の `無い` を持つ名は値を外して読み手の道（値の無い時の道）へ渡し、
  選べる値に「無い」が在る名はその値として照らし、ほかの名は「無いの道が無い」の外れ（値を外す＝その事実を問う）。
  空＝まだ答えていない（足りない名で止める）と「無い」＝無いと答えた、を分けて持つ。
- `足りない名(値たち, 読む所)`: 読む所が読む項目のうち値が空の名を返すだけ（何も埋めない）。呼ぶ側はその名を挙げて止める
  ＝足りない値を当て推量で埋めて計算しない（docs/設計/締めと計算.md §6）。答えは事務所の既定か会社のマスタに書く（どの本のどのタブかは殻が知り、読んで渡す）。
- `足りない訳の字(名, 様子, 値, 訳)`／`足りない訳の名(字)`: 足りない・読めない値の問いの字と、その字から名へ戻す口。
- `選べる値の一覧()`: 殻がシートの欄をプルダウンにする材料（形が 選ぶ・区分・組 の項目の名・選べる値）。
- `休憩の表を読む(字の並び)`: `時間.休憩の表` の 1 つの表の 3 つの形（時間帯 `12:00〜13:00`・長さ `6:00超45分`・退勤の境 `退勤18:00超30分（パート）`／`退勤19:45超15分（女）`／`退勤10:45超15分（10:30〜）`＝始まりを持つ境は出勤がその時刻以後の日に引かない）。
  所定と同じ曜日ごとの書き方 {曜日: 表} も置ける（照らす が曜日ごとに照らし、芯/集計 が 決.曜日の値 でその日の表を引く）。

形の正本はこの表。意味と置ける段は 初期設定/項目.json。
"""
from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

from 芯.字 import そろえる

表の置き場 = Path(__file__).resolve().parent / "設定の表.json"
# 要る値と事実で決まる印の正本（空なら止める・要る人だけ・必ず埋める・要る時・要る人・当たる時・勤怠を使う計算だけ・使わない時）。設定の表.json は形だけを持つ
印の置き場 = Path(__file__).resolve().parents[1] / "初期設定" / "項目.json"
印の名 = ("空なら止める", "要る人だけ", "必ず埋める", "要る時", "要る人", "当たる時", "勤怠を使う計算だけ", "使わない時")
照らす形 = ("選ぶ", "端数の語", "区分", "組", "休憩の表", "式の語", "名", "分", "日の数", "範囲")
# 選べる値の種（R4・窓1→窓5 の契約）: 表の行の `種` が持ち方を決める。
#   形の決まり＝形と範囲で照らす（法や制度で閉じた語の組だけ `選べる値` を持ってよい）／
#   名の並び＝`形`:"名"・`照らす表`（会社の表の名）。並びを持たない＝並びの外で止めない（1 行の字なら通す）／
#   計算のやり方の語＝`形`:"式の語"・`式の登録`（芯/計算 の登録）。並びは 式の語(名) が登録から出す（JSON に写さない）。
# `種` の無い行は 形の決まり と読む（窓1 の表が入る前の行も同じ読み）。
種たち = ("形の決まり", "名の並び", "計算のやり方の語")
# 数の形: 照らす が有限の数かだけを照らす（NaN・Infinity は Decimal の字として読めてしまい、比べると落ち・掛けると無限の額になる）。
# 数として読めない字（末・無し など項目ごとの語）は読む所が形の誤りとして止める＝ここでは照らさない
数の形 = ("額", "数", "率", "時間", "日数")
有限でない訳 = "有限の数でない（NaN・Infinity は数として扱わない）"   # 数の形の外れの訳（芯/計算の入力の数も同じ字で問う）
# 段の解決.解く が 決まり・人 に作る内の鍵（芯/設定の表.json の名でない）。名の正本はここ 1 か所（段の解決・試験はここから引く）
内の鍵 = ("勤務の型", "項目.人の額", "項目.行")


class 表に無い名(KeyError):
    """芯が設定の表に無い名を読んだ（表に足すか、読む名を直す）。"""


@lru_cache(maxsize=1)
def 表() -> dict:
    """名 → 表の行（形は 設定の表.json・印は 初期設定/項目.json から足す＝印を持つ所は項目.json 1 つ）。"""
    d = json.loads(表の置き場.read_text(encoding="utf-8"))
    out = {e["名"]: dict(e) for e in d["項目"]}
    for e in out.values():   # 選べる語の並びは種ごとに 1 か所（形の決まり＝`選べる値`・計算のやり方の語＝式の登録）＝写しを読み込まない
        if 種(e) != "形の決まり" and "選べる値" in e:
            raise ValueError(f"芯/設定の表.json の「{e['名']}」（種 {種(e)}）が 選べる値 を持つ＝並びの正本は"
                             f"{' 式の登録' if 種(e) == '計算のやり方の語' else 'その会社の表'}（写しを消す）")
    k = json.loads(印の置き場.read_text(encoding="utf-8"))
    印の行 = [(it["項目"], it) for it in k["項目"]] + [(n, it) for n, it in k.get("社員の列", {}).items() if not n.startswith("_")]
    for 名, it in 印の行:
        印 = {m: it[m] for m in 印の名 if m in it}
        if 名 in out and _並びを持つ(out[名]) and ({"選べる値", "選択肢"} & set(it)):
            raise ValueError(f"初期設定/項目.json の「{名}」が 選べる値・選択肢 を持つが、並びの正本は 芯/設定（芯.設定.選べる値）"
                             "＝写すと食い違う（語の説明は 意味 に書き、並びは消す）")
        if 名 in out:
            out[名].update(印)
        elif set(印) - {"要る時"}:   # 芯が読まない名に芯の印を付けても効かない＝黙って捨てず落とす（名の打ち違い・表に足し忘れ）。要る時 は初期設定の問いの条件にも使う
            raise 表に無い名(f"初期設定/項目.json の「{名}」に印 {sorted(印)} があるが 芯/設定の表.json に無い")
    return out


@lru_cache(maxsize=1)
def _項目の辞書() -> dict:
    return json.loads(印の置き場.read_text(encoding="utf-8"))


def 数え方(名: str) -> dict:
    """初期設定/項目.json の項目の行の `数え方`（選べる値 → その値の数え方のデータ）。数え方の正本は項目.json の行 1 か所で、
    芯は読むだけ（語を写さない）。行か `数え方` が無ければ {}。"""
    for it in _項目の辞書()["項目"]:
        if it["項目"] == 名:
            return dict(it.get("数え方") or {})
    return {}


def 委託の式(語: str) -> dict | None:
    """初期設定/項目.json の `委託の式`＝委託.式 の語 → 委託分の項目ごとの行（芯/計算/委託.py の評価器が回す）。行の無い語は None。"""
    x = (_項目の辞書().get("委託の式") or {}).get(語)
    return None if 語.startswith("_") or x is None else dict(x)


def 量の数え方(頭: str) -> dict:
    """初期設定/項目.json の `量の数え方`＝月の数字の語の頭 → 芯/軸.量を絞る の条件（芯/集計 が日の時間をこれで絞る）。無ければ {}。"""
    return dict((_項目の辞書().get("量の数え方") or {}).get(頭) or {})


回数の頭 = "回数:"   # 量の数え方 の 回数の行（数える＝日）の頭。数量の元 `勤怠の数:回数:<名>`（単位 回）で引く


def 回数の語() -> tuple[str, ...]:
    """初期設定/項目.json `量の数え方` の 回数の行（`回数:<名>`）。芯/集計 が日の労働の時刻で日を数え、芯/計算 が 回 の語として引く。"""
    return tuple(k for k in (_項目の辞書().get("量の数え方") or {}) if k.startswith(回数の頭))


def 名を確かめる(名: str) -> dict | None:
    if 名 in 内の鍵:
        return None
    e = 表().get(名)
    if e is None:
        raise 表に無い名(f"「{名}」は 芯/設定の表.json に無い（表に足してから読む）")
    return e


def _空(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip()) or v == {} or v == []


# 「無い」＝どの名にも書ける 1 つの答え（会社・その人に無いと答えた）。空（まだ答えていない＝止めて問う）と別の物。
# 門は 照らす の 1 か所: 表の `無い`（意味の字）を持つ名は値を外して読み手の道（値の無い時の道）へ渡し、
# 選べる値に「無い」が在る名はその値として照らし、ほかの名は 無いの道が無い訳 の外れにしてその事実（値）を問う。
無いの字 = "無い"
無いの道が無い訳 = "「無い」と答えられない名（無い時の計算の道が無い）"


def 無いか(v) -> bool:
    """値が「無い」の答えか（前後の空白は吸う）。"""
    return isinstance(v, str) and v.strip() == 無いの字


def 無いの答え(e: dict, v) -> str | None:
    """v が「無い」の答えで、選べる値に「無い」の無い名の時の扱い: 表の `無い`（値の無い時の道）を持つ名は ""（値を外して読み手の道へ渡す）・
    ほかは 無いの道が無い訳。「無い」の答えでない・選べる値に「無い」が在る（その値として照らす）時は None。
    読む側（照らす）と書く側（形で読めない訳）の 1 か所（片方だけが受けると、書けない「無い」か読めない「無い」が出る）。"""
    if not 無いか(v) or 無いの字 in 選べる語(e):
        return None
    return "" if e.get("無い") else 無いの道が無い訳


def 種(e: dict) -> str:
    """表の行の種（形の決まり・名の並び・計算のやり方の語）。無ければ 形の決まり。外の字は ValueError（表の書き違い）。"""
    x = e.get("種") or "形の決まり"
    if x not in 種たち:
        raise ValueError(f"{e.get('名', '')} の 種「{x}」は {'・'.join(種たち)} のどれでもない（芯/設定の表.json）")
    return x


# 芯/設定の表.json が `芯.<module>:<名>` で指せる module の並び（式の登録 と 読み手 の 1 つの表）。
# module は字で書く（芯の境 の照らしが import の名を字で読めるように。式の file を足したらここに 1 行足す）。
# 計算・集計が先に 設定 を読むので、引く時に読む。
_芯の置き場 = {
    "芯.式の語": lambda: importlib.import_module("芯.式の語"),
    "芯.形": lambda: importlib.import_module("芯.形"),
    "芯.暦": lambda: importlib.import_module("芯.暦"),
    "芯.引く口": lambda: importlib.import_module("芯.引く口"),
    "芯.払う休み": lambda: importlib.import_module("芯.払う休み"),
    "芯.計算.支給控除": lambda: importlib.import_module("芯.計算.支給控除"),
    "芯.計算.委託": lambda: importlib.import_module("芯.計算.委託"),
    "芯.計算.平均賃金": lambda: importlib.import_module("芯.計算.平均賃金"),
    "芯.計算.賞与": lambda: importlib.import_module("芯.計算.賞与"),
    "芯.集計.月": lambda: importlib.import_module("芯.集計.月"),
    "芯.集計.日": lambda: importlib.import_module("芯.集計.日"),
}


def _登録を引く(名: str, 登録: str):
    """`芯.<module>:<名>`（芯/計算 の物は `芯.計算.<module>:<名>`・計算と集計が共有する 芯の根の物は `芯.<module>:<名>`。読み手 と同じ書き方）→ その物。
    `_芯の置き場` に無い module・無い名は ValueError（開発の穴）。
    計算のやり方の語の並びは 芯/式の語.py の 1 つ（import を持たない芯の根の file＝読んでも 芯/計算 を読み込まない）。"""
    m, _, f = str(登録 or "").partition(":")
    if not m.startswith("芯.") or not m[len("芯."):] or not f:
        raise ValueError(f"{名} の 式の登録「{登録}」は 芯.<module>:<名> の形でない（芯/設定の表.json）")
    if m not in _芯の置き場:
        raise ValueError(f"{名} の 式の登録「{登録}」の module が 式の並び に無い（芯/設定の表.json）")
    mod = _芯の置き場[m]()
    if not hasattr(mod, f):
        raise ValueError(f"{名} の 式の登録「{登録}」が その module に無い（読み替えられない計算のやり方＝開発の穴。パックを直さずに止め、決まり「計算」の 3 択をオーナーに聞く）")
    return getattr(mod, f)


def _式の語(e: dict) -> list[str]:
    登録 = _登録を引く(e.get("名", ""), e.get("式の登録"))
    if callable(登録) and not isinstance(登録, (dict, tuple, list, set, frozenset)):
        登録 = 登録()
    if isinstance(登録, (str, bytes)) or not isinstance(登録, (dict, tuple, list, set, frozenset)):
        raise ValueError(f"{e.get('名', '')} の 式の登録「{e.get('式の登録')}」は語の並び（dict の鍵・tuple・list）でない")
    語 = list(登録.keys() if isinstance(登録, dict) else (sorted(登録) if isinstance(登録, (set, frozenset)) else 登録))
    if not 語 or not all(isinstance(w, str) and w.strip() for w in 語):
        raise ValueError(f"{e.get('名', '')} の 式の登録「{e.get('式の登録')}」の語が空か字でない: {語!r}")
    return 語


def 式の語(名: str) -> list[str]:
    """計算のやり方の語の名 → 芯/計算 の式の登録が持つ語の並び（JSON に写さない＝登録が正本）。
    種が 計算のやり方の語 でない名は ValueError。登録が無ければ ValueError（読み替えられない計算のやり方は開発の穴）。"""
    e = 名を確かめる(名) or {}
    if 種(e) != "計算のやり方の語":
        raise ValueError(f"{名} は 計算のやり方の語 でない（種 {種(e)}）")
    return _式の語(e)


def 照らす形の名(e: dict) -> str:
    """表の行を照らす形。`種` で分ける（名の並び・計算のやり方の語 の行の `形` は読まない）:
    名の並び＝名／計算のやり方の語＝式の語（式の登録が丸めの語の並び＝芯/形.py の 丸めの語の並び の行は 端数の語＝
    丸め方の言葉で読み問う。ほかの登録〔端数.時間外の時間 の「しない」と 30 分の丸め など〕は登録の語だけ＝並びの正本は登録 1 つ）／
    形の決まり＝`形`。"""
    k = 種(e)
    if k == "名の並び":
        return "名"
    if k == "計算のやり方の語":
        return "端数の語" if _丸めの語の登録か(e) else "式の語"
    if _範囲で読む(e):
        return "範囲"
    return e["形"]



@lru_cache(maxsize=1)
def 書き方の表() -> dict:
    """形 → 書き方の行（芯/設定の表.json の `書き方`＝形ごとに書き方は 1 つ。`_` で始まる鍵は説明）。
    項目の行の形（照らす形の名。範囲で読む行は数の形）が 1 つでも表に無ければ ValueError（LLM と検品が引く所の抜け）。"""
    d = json.loads(表の置き場.read_text(encoding="utf-8"))
    out = {k: dict(v) for k, v in d["書き方"].items() if not k.startswith("_")}
    for k, v in out.items():
        if not (("書き方" in v and "見本" in v and "落ちる例" in v) or "やめる" in v):
            raise ValueError(f"芯/設定の表.json の 書き方 の「{k}」が 書き方・見本・落ちる例 か やめる を持たない")
    抜け = sorted({_書き方の形(e) for e in 表().values()} - set(out))
    if 抜け:
        raise ValueError(f"芯/設定の表.json の 書き方 に形 {抜け} の行が無い（項目の形ごとに書き方を 1 つ置く）")
    return out


def 曜日ごとに置ける項目() -> frozenset:
    """曜日ごとの値 {曜日: 値} を置ける項目の名（芯/設定の表.json の 書き方 の `_曜日ごとに置ける項目`・読み手は 芯/集計 の 決.曜日の値）。"""
    d = json.loads(表の置き場.read_text(encoding="utf-8"))
    return frozenset(d["書き方"].get("_曜日ごとに置ける項目", ()))


def _書き方の形(e: dict) -> str:
    """項目の行が書き方の表で引く形。範囲で読む行（形が 選ぶ・字 のまま数の線を持つ）は、範囲の書き方が先なので 数。"""
    形 = 照らす形の名(e)
    return "数" if 形 == "範囲" else 形


def 書き方(名: str) -> dict:
    """項目の名 → {形, 書き方, 見本, 落ちる例} か {形, やめる}（LLM が書く前に読み、検品が不合格の行に付けて返す 1 か所）。
    範囲 の 書き方 を持つ行は、それを 項目の書き方 として足す（倍か足す割合か・1 か月の時間か など項目ごとの事＝形の書き方より先に読む）。"""
    e = 名を確かめる(名)
    if e is None:   # 内の鍵（勤務の型・項目.人の額・項目.行）は段の解決が作る束＝LLM が 1 つのセルに書く項目でない
        raise ValueError(f"「{名}」は段の解決が作る内の鍵で、書き方を持たない（中の項目の名で引く）")
    形 = _書き方の形(e)
    out = {"形": 形, **書き方の表()[形]}
    r = e.get("範囲")
    if isinstance(r, dict) and r.get("書き方"):
        out["項目の書き方"] = r["書き方"]
    return out


def _丸めの語の登録か(e: dict) -> bool:
    """計算のやり方の語の行の 式の登録 が 芯/形.py の 丸めの語の並び（端数の丸め方）を指すか。"""
    from 芯 import 形 as 計の形
    return _登録を引く(e.get("名", ""), e.get("式の登録")) is 計の形.丸めの語の並び


def _並びを持つ(e: dict) -> bool:
    """表の行が選べる語の並びを芯に持つか（計算のやり方の語＝式の登録／形の決まりの閉じた語の組か 式の登録）。名の並び・範囲で読む行は持たない。"""
    k = 種(e)
    if k == "計算のやり方の語":
        return True
    return k == "形の決まり" and not _範囲で読む(e) and bool(e.get("選べる値") or e.get("式の登録"))


def _範囲で読む(e: dict) -> bool:
    """形の決まりで `範囲` を持ち、古い `形` が語の並び（選ぶ・字・字の選び）のまま残る行（数の並びから移した物）＝範囲が先。"""
    return 種(e) == "形の決まり" and bool(e.get("範囲")) and e.get("形") in ("選ぶ", "字", "字の選び")


def 選べる語(e: dict) -> tuple[str, ...]:
    """表の行（項目か 支給控除の列）の照らす語の並び。種ごと: 形の決まり＝`選べる値`（閉じた語の組だけ・無ければ空）／
    名の並び＝空（並びを持たない）／計算のやり方の語＝式の語（芯/計算 の登録から）。
    形の決まりで `選べる値` が無く `式の登録` を持つ行は式の語（表から `選べる値` を消して登録を正本にした名＝窓15 の 6 名）。"""
    k = 種(e)
    if k == "名の並び":
        return ()
    if k == "計算のやり方の語":
        return tuple(_式の語(e))
    if _範囲で読む(e):   # 範囲で読む行は古い並びを出さない（並びの外で止めない）
        return ()
    if not e.get("選べる値") and e.get("式の登録"):
        return tuple(_式の語(e))
    return tuple(e.get("選べる値") or ())


@dataclass(frozen=True)
class 外れ:
    名: str
    字: str
    置いた: object = None   # 照らす は値を替えない＝いつも None（値を外し、足りない値として数える）
    型: str | None = None
    訳: str = "選べる値の外"
    書き方: str = ""    # 人が書き直す時の言葉（空なら答え方は選べる値か形から作る）

    def 文(self) -> str:
        所 = f"勤務の型「{self.型}」の " if self.型 else ""
        置 = f"「{self.置いた}」で数えた" if self.置いた is not None else "値を外した＝足りない値"
        return f"{所}{self.名}「{self.字}」は{self.訳}（{置}）"


複数の区切り = "・"   # 行が `複数` の時に選べる値を並べる字（正本は 初期設定/型の口.py の 複数の区切り と同じ字。芯は初期設定を読まない＝試験が同じ字か照らす）


def _選ぶ(e: dict, v):
    """選べる値に当たれば表の字（括弧の説明つきならその括弧も残す）。外なら None。
    行が `複数` なら 複数の区切り で割った語を 1 つずつ照らし、全部当たれば表の字を同じ区切りで並べて返す（1 つでも外なら None）。"""
    if e.get("複数") and isinstance(v, str) and 複数の区切り in v:
        片 = [_選ぶ({**e, "複数": False}, x) for x in v.split(複数の区切り) if x.strip()]
        return 複数の区切り.join(片) if 片 and None not in 片 else None
    s = そろえる(v)
    値たち = {そろえる(x): x for x in 選べる語(e)}
    if s in 値たち:
        return 値たち[s]
    if e.get("括弧") and s.endswith(")") and "(" in s:   # そろえる の後の字（全角の（）は半角になっている）
        頭, 中 = s[:-1].split("(", 1)
        if 頭 in 値たち:
            return f"{値たち[頭]}（{中}）"
    return None


def _端数の語(e: dict, v):
    from 芯.形 import 丸めの語か   # 端数の語の正本は 芯/形.py（芯/計算 は 芯/設定 を import しても輪にならない）
    if 丸めの語か(v):
        return v
    return _選ぶ(e, v)


def _区分(e: dict, v):
    from 芯.形 import 区分を読む
    return v if 区分を読む(v) is not None else None


def _組(e: dict, v):
    if not isinstance(v, dict):
        return None
    out = {}
    for 欄, x in v.items():
        if 欄 not in e["欄"]:
            return None
        y = _選ぶ({"選べる値": e["欄"][欄]}, x)
        if y is None:
            return None
        out[欄] = y
    return out


def _休憩の表(e: dict, v):
    """1 つの表か、所定と同じ曜日ごとの書き方（{曜日: 表}・鍵は `月`〜`日`・空の曜日は表が無い日）。"""
    from 芯.集計.形 import 曜日
    if isinstance(v, str) and v.strip().startswith("{"):  # 表の欄に書いた曜日ごとの JSON（初期設定/段の解決 と同じ読み）
        try:
            v = json.loads(v)
        except ValueError:
            return None
    if isinstance(v, dict) and not set(v) <= set(曜日):
        return None
    try:
        for x in (v.values() if isinstance(v, dict) else (v,)):
            休憩の表を読む(x)
    except ValueError:
        return None
    return v


def _名(e: dict, v):
    """名の並び: 会社の表の名を指す自由な字。並びを持たない＝1 行の字なら通す（表に在るかは 照らす表 を持つ読む所が照らす）。"""
    t = str(v).strip() if isinstance(v, (str, int)) and not isinstance(v, bool) else ""
    return t if t and "\n" not in t and "\r" not in t else None


def _数の形の決まり(e: dict, v):
    """形の決まり（分・日の数）: 範囲の字（例 `正の整数`・`1 以上 28 以下・末`）の中の数か語。数は字にそろえて返す・外は None。"""
    線 = _範囲の線(e.get("範囲"))
    s = そろえる(v)
    if s in 線["語"]:
        return s
    if 範囲の外(e, v) or _範囲で比べる数(e, v) is None:
        return None
    n = _範囲で比べる数(e, v)
    if not n.is_finite():
        return None
    return str(int(n)) if n == n.to_integral_value() else format(n.normalize(), "f")


def _式の語を照らす(e: dict, v):
    """計算のやり方の語: 登録の語に当たれば登録の字。読み手（計算が読む関数）を持つ行は、登録の語の組合せ・数つきの語も読むので
    読み手が読めれば通す（計算が読むのと同じ 1 つで照らす）。どちらでも読めなければ None。"""
    if not e.get("読み手"):   # 読み手の無い行だけ 式の登録 の語で照らす（並びの外は止める側）
        return _選ぶ(e, v)
    try:   # 読み手が先（計算が実際に読む関数）
        ok = 読み手(e)(v) is not None
    except (ValueError, TypeError, ArithmeticError, KeyError):
        ok = False
    return v if ok else None


_照らし = {"選ぶ": _選ぶ, "端数の語": _端数の語, "区分": _区分, "組": _組, "休憩の表": _休憩の表,
         "式の語": _式の語を照らす, "名": _名, "分": _数の形の決まり, "日の数": _数の形の決まり, "範囲": _数の形の決まり}


def 有限でない数がある(x) -> bool:
    """x（字・数・dict・list）の中に有限でない数（NaN・sNaN・Infinity の字か Decimal・float）が 1 つでもあるか。"""
    if isinstance(x, dict):
        return any(有限でない数がある(v) for v in x.values())
    if isinstance(x, (list, tuple)):
        return any(有限でない数がある(v) for v in x)
    if isinstance(x, bool):
        return False
    if isinstance(x, float):
        return x != x or x in (float("inf"), float("-inf"))
    if isinstance(x, Decimal):
        return not x.is_finite()
    if isinstance(x, str):
        try:
            return not Decimal(x.strip().replace(",", "")).is_finite()
        except InvalidOperation:
            return False
    return False


_線の比べ = {"より大きい": (lambda x, b: x > b, "より大きく"), "以上": (lambda x, b: x >= b, "以上で"),
          "以下": (lambda x, b: x <= b, "以下"), "未満": (lambda x, b: x < b, "未満")}


_範囲の語の線 = re.compile(r"(-?\d+(?:\.\d+)?)\s*(より大きい|以上|以下|未満)")


def _範囲の線(r) -> dict:
    """`範囲` → {線の名: 数, 整数, 語, 書き方}。dict（{以上: 1.25, 書き方}）はそのまま。字（窓1 の形の決まり: `正の整数`・
    `1 以上 28 以下・末`・`1.25 以上`）は「・」で切り、数の線・`正の整数`／`整数` と、ほかの語（`末` など＝そのまま書ける語）に分ける。"""
    if not r:
        return {"語": ()}
    if isinstance(r, dict):
        return {**r, "語": tuple(r.get("語") or ())}
    out, 語 = {}, []
    for 片 in str(r).split("・"):
        片 = 片.strip()
        if not 片:
            continue
        線 = _範囲の語の線.findall(片)
        rest = _範囲の語の線.sub("", 片).strip()
        for n, k in 線:
            out[k] = n
        if rest in ("正の整数", "整数", "0 以上の整数", "0以上の整数"):
            out["整数"] = True
            if rest == "正の整数":
                out["より大きい"] = "0"
            elif rest != "整数":
                out["以上"] = "0"
        elif rest and not 線:
            語.append(そろえる(rest))
        elif rest:
            raise ValueError(f"範囲「{r}」の「{片}」が読めない（芯/設定の表.json）")
    out["語"] = tuple(語)
    out.setdefault("書き方", str(r))
    return out


def _範囲の訳(e: dict) -> str:
    r = _範囲の線(e["範囲"])
    線 = " ".join(f"{r[k]} {_線の比べ[k][1]}" for k in _線の比べ if k in r).rstrip("で")
    if r.get("整数"):
        線 = (線[:-1] + "い" if 線.endswith("大きく") else 線) + "整数" if 線 else "整数"
    return f"範囲の外（{線}。{r['書き方']}）" if r.get("書き方") else f"範囲の外（{線}）"


def _範囲で比べる数(e: dict, v) -> Decimal | None:
    """範囲と比べる数。形 時間 の値は時間の数で比べる（`161:36`・`45分` も読み方の正本 芯/時間の字.py で時間に直す＝範囲は時間で書く）。
    数として読めない字は None（照らさない）。"""
    if e.get("形") == "時間":
        from 芯 import 時間の字
        try:
            x = 時間の字.時間(v)
        except 時間の字.読めない時間の字:
            x = None   # 負の数（`-0.5`）は時間の字で読めない＝数として比べる（下の線の外にする）
        if x is not None:
            return Decimal(x.numerator) / Decimal(x.denominator)
    try:
        return Decimal(str(v).strip().replace(",", ""))
    except InvalidOperation:
        return None


def 範囲の外(e: dict, x) -> str:
    """表の行 e の `範囲`（芯/設定の表.json の 1 か所）の外の数が x（字・数・dict・list）の中に 1 つでもあれば外れの訳、無ければ ""。
    数として読めない字は照らさない（読む所が 形の誤り→その人を止める）。有限でない数は 照らす が先に 有限でない訳 で外す。"""
    if not e.get("範囲"):
        return ""
    r = _範囲の線(e["範囲"])
    if isinstance(x, dict):
        xs = list(x.values())
    elif isinstance(x, (list, tuple)):
        xs = list(x)
    else:
        xs = [x]
    for v in xs:
        if isinstance(v, (dict, list, tuple)):
            if 範囲の外(e, v):
                return _範囲の訳(e)
            continue
        if isinstance(v, bool):
            continue
        if r["語"] and そろえる(v) in r["語"]:   # 範囲の字の語（`末` など）はそのまま書ける
            continue
        n = _範囲で比べる数(e, v)
        if n is None:
            continue
        if not n.is_finite():
            continue
        if not all(_線の比べ[k][0](n, Decimal(str(r[k]))) for k in _線の比べ if k in r):
            return _範囲の訳(e)
        if r.get("整数") and n != n.to_integral_value():
            return _範囲の訳(e)
    return ""


_休憩の表の書き方 = ("休憩を 1 つずつ「、」で区切って、時間帯（例 12:00〜13:00）・働いた長さで決まる休憩（例 6:00超45分＝6 時間を超えたら 45 分）・"
                  "退勤の時刻で決まる休憩（例 退勤18:00超30分）のどれかで書く（長さの書き方と、時間帯・退勤の書き方は混ぜない。"
                  "曜日ごとに変えるなら 月〜日 を鍵にした {\"月\": \"12:00〜13:00\"} の形）")


def 照らしの外れの言葉(e: dict, v) -> tuple[str, str]:
    """照らす形の値 v が読めない時の (訳, 書き方)。選べる値の在る形は「選べる値の外」と選べる値を言い、
    選べる値の無い形（端数の語・休憩の表・組）は形ごとに、事務所の人が初めて読んで分かる言葉で言う（「選べる値の外」と言わない）。"""
    形 = 照らす形の名(e)
    if 形 == "組":
        欄たち = e["欄"]
        並び = "／".join(f"{k}: {'・'.join(c)} のどれか" for k, c in 欄たち.items())
        if not isinstance(v, dict):
            return "欄ごとの値として読めない", f"欄ごとに {{\"欄\": \"値\"}} の形で書く（{並び}）"
        訳, 書き = [], []
        for k, x in v.items():
            if k not in 欄たち:
                訳.append(f"欄「{k}」は無い欄")
                書き.append(f"欄は {'・'.join(欄たち)} だけ（{並び}）")
            elif _選ぶ({"選べる値": 欄たち[k]}, x) is None:
                訳.append(f"{k} の「{x}」はその欄で選べない")
                書き.append(f"{k} を {'・'.join(欄たち[k])} のどれかで書く")
        return "・".join(訳), "・".join(書き)
    if 形 == "名":
        return "名として読めない", "会社の表の名を改行の無い 1 行の字で書く"
    if 形 == "端数の語" and not e.get("選べる値"):   # 丸めの語（計算のやり方の語の登録も 丸めの語の並び）は丸め方の言葉で言う
        return _丸め方の訳()
    if 形 == "式の語" and e.get("読み手") and e.get("見本"):   # 語と数を受ける行（読み手が読む）は語の並びだけを言わず見本で言う
        return "選べる値の外", f"{e['見本']} のどれかで書く"
    if 形 in ("分", "日の数", "範囲"):
        return _範囲の訳(e) if e.get("範囲") else f"{形}の形で読めない", f"{_範囲の線(e.get('範囲'))['書き方']} で書く" if e.get("範囲") else ""
    if 語 := 選べる語(e):
        書き方 = f"選べる値（{'・'.join(語)}）の 1 つで書く"
        if e.get("複数"):
            書き方 = f"選べる値（{'・'.join(語)}）から選び、幾つも選ぶなら「{複数の区切り}」で並べて書く"
        return "選べる値の外", 書き方
    if 形 == "端数の語":
        return _丸め方の訳()
    if 形 == "休憩の表":
        return "休憩の時間の書き方として読めない", _休憩の表の書き方
    return "選べる値の外", ""


def _丸め方の訳() -> tuple[str, str]:
    """端数の語（丸めの語）が読めない時の訳と書き方（照らしの外れの言葉 の 2 つの枝が言う 1 か所）。"""
    from 芯.形 import 丸めの語の並び
    return "端数の丸め方として読めない", f"端数の丸め方を {'・'.join(丸めの語の並び)} のどれかで書く"


def _読む時も書く時も(e: dict, x) -> tuple[bool, object, str, str]:
    """読む時（`照らす`）と書く時（`形で読めない訳`）が同じに照らす 2 つの形 → (当たるか, 直した値 か None, 訳, 書き方)。
    日のそろえ（締め日・支給日）: 照らしの正本は 芯/暦.日の字を照らす（範囲で照らさない＝末日・31 を落とさない。有限でない数の訳は数の形と同じ 1 つ）。
    照らす形: `_照らし` と 照らしの外れの言葉。ほかの形は当たらない＝(False, x, "", "")（読む時と書く時で厳しさが違う＝呼ぶ側が照らす）。"""
    if e.get("段の直し") == "日のそろえ":
        from 芯 import 暦
        if 有限でない数がある(x):
            return True, None, 有限でない訳, ""
        y, 訳 = 暦.日の字を照らす(x)
        return True, y, 訳 or "", ""
    形 = 照らす形の名(e)
    if 形 in 照らす形:
        y = _照らし[形](e, x)
        訳, 書き方 = 照らしの外れの言葉(e, x) if y is None else ("", "")
        return True, y, 訳, 書き方
    return False, x, "", ""


def 照らす(値たち: dict, 読む所: str) -> tuple[dict, list[外れ]]:
    """値たち（`分野.名` → 値・`勤務の型` → {型: {…}}）の、読む所（`集計`／`計算`）が読む項目を全部照らす。

    返す物: (直した値たち, 外れの並び)。選べる値に当たる字は表の字にそろえ、外の字は値を外す（置いた=None。ほかの値に替えない）。
    数の形（額・数・率・時間・日数）の値は、中に有限でない数（NaN・Infinity）か表の `範囲` の外の数があれば同じく外す
    （黙って丸めない・読み替えない＝125 を 1.25 と読まない）。
    外れた名は足りない値＝呼ぶ側がその名を挙げてその人を止める（効く項目を絞らない＝絞った項目が行に無い時に止めが落ちて確認済に見える道を作らない）。"""
    書き方の表()   # 項目の形ごとの書き方がそろっているか（抜けは ValueError＝計算と試験の 1 回目で止まる）
    out = dict(値たち or {})
    外 = []

    def 照らす一つ(d: dict, 型):
        for 名, x in list(d.items()):
            e = 表().get(名)
            if e is None or 読む所 not in e["読む所"] or _空(x):
                continue
            無い訳 = 無いの答え(e, x)
            if 無い訳 is not None:
                d.pop(名)   # 値の無い道へ渡す（空と同じに読み手へ流れる。止めるかは外れの有無で決まる）
                if 無い訳:
                    書き = 照らしの外れの言葉(e, None)[1] if 照らす形の名(e) in 照らす形 else ""
                    外.append(外れ(名, x, None, 型, 無いの道が無い訳,
                                   書き方="その事実（値）を書く" + (f"（{書き}）" if 書き else "")))
                continue
            当たる, y, 訳, 書き方 = _読む時も書く時も(e, x)
            訳 = 訳 or None
            if not 当たる and 照らす形の名(e) not in 数の形:
                continue
            if not 当たる:
                訳 = 有限でない訳 if 有限でない数がある(x) else 範囲の外(e, x) or None
                y = None if 訳 else x
                if 訳 and 訳 != 有限でない訳 and isinstance(x, dict):
                    # 組の率（dict）は外の鍵だけ外す（外れた鍵は 要る値 が「名」の鍵として問う・内の鍵はそのまま数える）
                    悪い = [k for k, v in x.items() if 範囲の外(e, v)]
                    残り = {k: v for k, v in x.items() if k not in 悪い}
                    if 残り:
                        d[名] = 残り
                    else:
                        d.pop(名)
                    字 = json.dumps(x, ensure_ascii=False, default=str)
                    外.append(外れ(名, 字, None, 型, f"{'・'.join(悪い)} が{訳}"))
                    continue
            if y is not None:
                d[名] = y
                continue
            d.pop(名)
            字 = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)
            外.append(外れ(名, 字, None, 型, *((訳,) if 訳 else ()), **({"書き方": 書き方} if 書き方 else {})))

    照らす一つ(out, None)
    if isinstance(out.get("勤務の型"), dict):
        out["勤務の型"] = {k: dict(x) if isinstance(x, dict) else x for k, x in out["勤務の型"].items()}
        for 型, d in out["勤務の型"].items():
            if isinstance(d, dict):
                照らす一つ(d, 型)
    return out, 外


# 要る人だけが読む名（表の `要る人だけ`）。足りない名 は挙げない＝読む人の所（芯/集計・芯/計算）が空ならその名を挙げて止める。
要る人だけ = tuple(sorted(n for n, e in 表().items() if e.get("要る人だけ")))


def JSONの形(v):
    """{形, …} の JSON の値（dict か JSON の字）→ その 形 の語。ほかは v のまま（要る時 は JSON の値をその 形 で読む
    ＝例 割増.固定残業 の {形: 額で, 時間} を 額で と読む。芯の値たち（読んだ dict）と網の値（マスタの字）が同じ語になる）。"""
    x = v
    if isinstance(v, str) and v.strip().startswith("{"):
        try:
            x = json.loads(v)
        except ValueError:
            return v
    return x["形"] if isinstance(x, dict) and isinstance(x.get("形"), str) else v


def 条件の値(名: str, v) -> str:
    """要る時の語を読む。説明の括弧を許す項目と 区分 の形の項目（芯/形.区分を読む と同じく後ろの説明を除いて読む）だけ括弧を除く
    （数え方を分ける括弧は値の一部）。{形, …} の JSON の値は 形 で読む。"""
    v = JSONの形(v)
    if _空(v):
        return ""
    字 = "".join(str(v).split())
    e = 表().get(名) or {}
    return re.split(r"[（(]", 字, maxsplit=1)[0] if e.get("括弧") or e.get("形") == "区分" else 字


def 部品で満たすか(条件: dict, 区分) -> bool | None:
    """`{"項目": "人.区分", "部品": [給与の部品…]}` の条件 → その区分の給与の部品（芯/形.py の 給与の部品）が部品のどれかを持つか。
    区分の組を並べず部品で言う（新しい区分・併せ持つ組が足されても部品で決まる）。空の区分は 社員 と見当を付けず None
    （その人の区分は LLM がマスタへ書いて決まる＝決まるまで要るか決まらない）。読めない区分も None（止める側）。"""
    from 芯.形 import 給与の部品
    if 条件["項目"] != "人.区分":
        raise ValueError(f"要る時 の 部品 の条件は 人.区分 だけを読む（{条件['項目']} は読めない）")
    if 区分 is None or (isinstance(区分, str) and not 区分.strip()):
        return None
    品 = 給与の部品({"人.区分": 区分})
    return None if 品 is None else bool(品 & set(条件["部品"]))


def _条件を満たすか(条件: dict, v: dict, 見た: frozenset = frozenset()) -> bool | None:
    if "どれか" in 条件:   # {"どれか": [条件…]}＝1 つでも満たせば要る
        答え = [_条件を満たすか(c, v, 見た) for c in 条件["どれか"]]
        return True if True in 答え else (None if None in 答え else False)
    項目 = 条件["項目"]
    if "部品" in 条件:
        return 部品で満たすか(条件, v.get(項目))
    if "在る" in 条件:   # {"項目", "在る": true}＝値が在る（空は無い＝在るかを問う条件なので空も答え）
        return not _空(JSONの形(v.get(項目)))
    if "日をまたぐ" in 条件:   # {"項目": 始業, "日をまたぐ": 終業}＝終業が始業より前か同じ
        a, b = (_時刻の分(v.get(n)) for n in (項目, 条件["日をまたぐ"]))
        if a is None or b is None:   # 始業・終業の空・読めない＝決まらない（下の空と同じ線）
            return _空の条件(項目 if a is None else 条件["日をまたぐ"], v, 見た)
        return b <= a
    x = 条件の値(項目, v.get(項目))
    if not x:
        return _空の条件(項目, v, 見た)
    if "含む" in 条件:   # {"項目", "含む": 語}＝値の字がその語を含む
        return 条件["含む"] in x
    return x in {条件の値(項目, w) for w in 条件["値"]}


def _空の条件(項目: str, v: dict, 見た: frozenset) -> bool | None:
    """条件の項目が空・読めない時 → None（条件待ち）。ただしその項目がこの人に要らない（要るか False）なら、その値で決まる名も
    この人に要らない（False）（例 委託だけの人に 時間.月の所定時間の出し方 は要らない＝その 固定の値 で読む 時間.月の所定時間 も要らない）。
    要るかの正本は要る時の表 1 つ＝条件の項目の要る時も同じ表で辿る（道ごとに条件を書き写さない）。"""
    return False if 要るか(項目, v, 見た) is False else None


def _時刻の分(v) -> int | None:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", "".join(str(v or "").split()))
    return int(m[1]) * 60 + int(m[2]) if m else None


def 要る時(名: str) -> list[dict]:
    """表の `要る時`（[{項目, 値}]＝全部を満たす時に要る・値はどれか 1 つ。{"どれか": [条件…]} は 1 つでも満たせば。
    {"項目": "人.区分", "部品": [給与の部品…]} はその人の給与の部品がどれかを持てば＝部品で満たすか。{項目, 含む: 語}＝値の字が語を含めば・{項目, 在る: true}＝値が在れば・
    {項目: 始業, 日をまたぐ: 終業}＝終業が始業より前か同じなら＝勤務の型の当たり（初期設定/型ごとの網.json の 当たる と同じ線））→ その並び。無ければ []＝いつも要る。
    要るかの条件の正本はこの表 1 か所（芯の 足りない名 と 初期設定の網・人ごとの足りない物 が同じ条件で読む）。
    芯の表に無い名（初期設定/項目.json だけの名）は項目.json の行の 要る時 を読む（印を持つ所は項目.json 1 つ）。"""
    行 = 表().get(名) or next((it for it in _項目の辞書()["項目"] if it["項目"] == 名), None) or {}
    要る = 行.get("要る時")
    return [] if not 要る else [要る] if isinstance(要る, dict) else list(要る)


def 要るか(名: str, 値たち: dict, 見た: frozenset = frozenset()) -> bool | None:
    """会社の決まり（値たち）から 名 が要るか → True（要る）／False（当たらない＝聞かない・止めない）／
    None（条件の項目にまだ値が無い＝要るか決まらない。足りない名では止める側に倒す）。
    条件の項目が空で、その項目そのものが要らない（要るか False）時は、名も要らない（False）＝要る時を辿る。
    「その人にその名が要るか」の正本はここ 1 つ（芯の 足りない名・初期設定の網・入口の文脈 がここを読む）。"""
    if 名 in 見た:
        return None   # 要る時が輪になる（表の書き違い）＝決まらない側＝止める側
    見た = 見た | {名}
    答え = [_条件を満たすか(c, 値たち or {}, 見た) for c in 要る時(名)]
    if False in 答え:
        return False
    return None if None in 答え else True


def 待つ条件の項目(名: str, 値たち: dict) -> list[str]:
    """要るか が None の名の、まだ値の無い条件の項目（名の順）。要るか が None でなければ []。
    足りない名 は 名 の代わりにこの項目を挙げる＝要るかを決める条件の項目を先に問う（初期設定/決まりを集める の 条件待ち と同じ形）。"""
    v = 値たち or {}
    if 要るか(名, v) is not None:
        return []

    def 空の項目(条件: dict) -> list[str]:
        if "どれか" in 条件:
            return [x for c in 条件["どれか"] for x in 空の項目(c)]
        return [条件["項目"]] if _条件を満たすか(条件, v) is None else []

    return sorted({x for c in 要る時(名) for x in 空の項目(c)})


# その月に人が当たるかの事実の名（表の `当たる時` が読む語の正本）。事実は読む所が月の勤怠・人の値から作る:
# 芯/集計（日たち・数えた月の値）→ 芯/集計/月.当たる事実、芯/計算（月の数字・人の値）→ 芯/計算/要る値.当たる事実。
当たる事実の語 = {
    "半休の日": "午前半休・午後半休の日がある",
    "出勤簿が無いとみなす週": "期間の勤務の日が全部 定時扱いで、頭の週が前の期間にかかる（出勤簿が無い＝無い なら前の期間の日を受けない）",
    "深夜に休憩が入る日": "休憩を深夜から引くか引かないかで深夜の時間が変わる日がある",
    "遅刻早退": "遅刻早退の時間がある",
    "月の所定による頭打ち": "月の所定時間で頭打ちする遅刻早退、または月給の形で遅刻早退へ入れる欠勤がある",
    "看護などの日": "子の看護等休暇・介護休暇・生理休暇の日がある",
    "有給の日": "有給の時間に数えうる休み（年休・特別休暇（有給）・子の看護等休暇・介護休暇・生理休暇）の日がある",
    "法定内残業": "法定内残業の時間がある",
    "深夜": "深夜の時間がある",
    "所定休日": "所定休日の時間がある",
    "欠勤": "欠勤の日がある",
    "休業": "休業の日がある",
    "入退社の月": "入社日か退職日が支給月の近くにある（日割の月になりうる）",
    "月の数字が無い": "その月の月の数字（締まった勤怠の印の在る人の確定した勤怠から数えた物）が無い",
    "打刻のある日": "表 B に時刻のある労働の区間がある（打刻・手書き・申請で直した時刻を丸め・遅れ・退勤・休憩の決まりで数える日）",
    "休日勤務の日": "休日勤務の日、または法定休日・所定休日の時間がある",
    "入社日で切る日": "期間の頭の日に表 A の行が無い、または期間の頭の週が前の期間にかかり前の期間の日を受けていない（入社日より前の日は求めない）",
}


def 当たる時(名: str) -> list[str]:
    """表の `当たる時`（事実の語の並び＝1 つでも当たればその月その人に要る）。無ければ []＝いつも要る（当たるかで外さない）。"""
    out = list((表().get(名) or {}).get("当たる時") or [])
    for x in out:
        if x not in 当たる事実の語:
            raise ValueError(f"初期設定/項目.json の {名} の 当たる時「{x}」は 当たる事実の語 に無い")
    return out


def 当たるか(名: str, 事実: dict | None) -> bool | None:
    """その人のその月の事実（{語: True/False}）から 名 に当たるか → True／False（当たらない＝今月は要らない）／
    None（当たる時が無い・事実が渡されていない・語の事実が分からない＝止める側に倒す）。"""
    語たち = 当たる時(名)
    if not 語たち or 事実 is None:
        return None
    答え = [事実.get(x) for x in 語たち]
    if True in 答え:
        return True
    return None if None in 答え else False


def _空なら止める名の空か(名: str, e: dict, 読む所: str, v: dict) -> bool:
    """表の `空なら止める` の名で、読む所が読み、`要る人だけ` でなく、値が空か（当たらない空の名・足りない名 が同じ 1 つの線で選ぶ）。"""
    return bool(e.get("空なら止める")) and 読む所 in e["読む所"] and 名 not in 要る人だけ and _空(v.get(名))


def 当たらない空の名(値たち: dict, 読む所: str, 事実: dict | None) -> list[str]:
    """値が空でも、その人がその月に当たらないので止めない名（次の締めの問いへ回す）。"""
    v = 値たち or {}
    return [名 for 名, e in sorted(表().items())
            if _空なら止める名の空か(名, e, 読む所, v)
            and 要るか(名, v) is not False and 当たるか(名, 事実) is False]


def 給与の計算に使うか(名: str, 固定: bool | None) -> bool:
    """勤怠で額を決める設定の要否。既知の固定月給だけ外す（空・外の字・対象外の組は外さない）。
    固定: 固定月給の判定の結果（初期設定/段の解決.解く の `固定月給の判定`。ここで判定し直さない）。
    印の正本は 初期設定/項目.json（芯/設定.表 が足して読む）。芯の空判定と、月次のマスタの欠けの止めが同じ印を読む。"""
    return not (表().get(名, {}).get("勤怠を使う計算だけ") and 固定 is True)


_判定が無い = object()


# 読む所 `計算` で、空でも前もって止めず、その月の計算がその値を読んだ人だけ止める名か（要るかの正本＝計算が読むか）。
# 芯/計算/要る値.確かめる はこの名の空を崩れ（`崩れを持つ値` の耳）に入れ、読んだ所でその人だけ止める。皆勤の行が無ければ
# 手当.皆勤の条件 を、時給の行が無ければ 端数.時間給の丸め を、日割・欠勤の控除で読まなければ 日割.割る数 を読まない＝止めない・聞かない。
# 前は表の `要る時`（人.区分 の部品）で計算の前に全員へ求め、使わない会社まで止まり問いの種になった（2026-12-14）。
# 前もって止めるのは 人.*（その人の台帳の値＝表がその人に当たるかを選んだ物）と下の名だけ（式の途中の読む所が休業の道などで
# 分かれ、読む所だけでは当たる人を落とす）。初期設定/段の解決（前もっての止め）・決まりを集める.網（前もっての問い）も同じ線を読む。
計算の前に止める名 = ("欠勤.頭打ちの月の所定",)


def 計算が読んで止める名か(名: str) -> bool:
    """読む所 `計算` の空を、前もってでなく計算が読んだ所で止める名か（上の線の 1 か所）。"""
    return not (名.startswith("人.") or 名 in 計算の前に止める名)


def 前もって止める名か(名: str) -> bool:
    """名の空が、その月の勤怠・計算の読みを待たずに誰かを止めうるか（会社・人の値だけで決まる止め）。
    表の `空なら止める`（要る人だけ の名を除く）で、読む所のどれかが前もって止める（`集計` で `当たる時` を持たない、または `計算` で 計算が読んで止める名 でない）物・
    必ず埋める欄・要る人だけ の名（芯/計算/要る値 の 要る＝表の `要る人` の訳）。初期設定の網はこの名だけを前もって問う
    （ほかの名の空は、読んだ所で止まった人から 設問.まとめる が種を作る。空が答えの名〈支払.固定月給の勤怠 の空＝従来の払い方 など〉は問わない）。"""
    e = 表().get(名)
    if e is None:
        return False
    要る人 = e.get("要る人") or {}
    if 名 in 必ず埋める() or ("訳" in 要る人 and not 要る人.get("誰")):
        return True   # 要る人.誰 を持つ名（端数.行の額 など）は 芯/計算/要る値 がその行を持つ人だけを読んで止める＝前もって止めない
    if not e.get("空なら止める") or 名 in 要る人だけ:
        return False
    # 集計 は `当たる時` の名をその月の事実で止める（前もって止めない）。計算 は 計算が読んで止める名 でない名を前もって止める
    return any((r == "集計" and not 当たる時(名)) or (r == "計算" and not 計算が読んで止める名か(名)) for r in e["読む所"])


def _空の名(値たち: dict, 読む所: str, 事実: dict | None, 固定) -> list[str]:
    v = 値たち or {}
    out = set()
    for 名, e in 表().items():
        if not (_空なら止める名の空か(名, e, 読む所, v)
                and (読む所 != "計算" or 給与の計算に使うか(名, 固定)) and 当たるか(名, 事実) is not False):
            continue
        要る = 要るか(名, v)
        if 要る is True:
            out.add(名)
        elif 要る is None:
            out.update(待つ条件の項目(名, v) or [名])
    return sorted(out)


def 読んで止める空の名(値たち: dict, 事実: dict | None = None, *, 固定) -> list[str]:
    """読む所 `計算` の空の名のうち、前もって止めず計算が読んだ所で止める名（`計算が読んで止める名か`・名の順）。
    芯/計算/要る値.確かめる だけが読み、崩れに入れる。足りない名(…, "計算") はこの名を挙げない。"""
    return [名 for 名 in _空の名(値たち, "計算", 事実, 固定) if 計算が読んで止める名か(名)]


def 足りない名(値たち: dict, 読む所: str, 事実: dict | None = None, *, 固定=_判定が無い) -> list[str]:
    """読む所（`集計`／`計算`）が読む項目のうち、値が空の名の並び（名の順）を返す。何も埋めない（値たち も変えない）。
    呼ぶ側はその名を挙げてその人を止める（足りない値で計算しない。パックは既定を持たない）。
    空かは上の段（人＋その人の勤務の型を重ねた値）で決める。会社のほかの勤務の型に値が在っても空と見る。
    挙げるのは表の `空なら止める` の名だけ。`要る人だけ` の名は挙げない（その値を読む人の所が空ならその名を挙げて止める）。
    表の `要る時` が会社の決まりに当たらない名（例 法定休日の決め方 が 曜日を決める でない会社の 法定休日の曜日）は挙げない
    （要るかがまだ決まらない＝条件の項目が空の時は、名の代わりに空の条件の項目を挙げる＝止める側に倒し、条件の項目を先に問う。
    条件の項目が埋まると、次の締めで名そのものが要るかが決まる。初期設定/決まりを集める の 条件待ち と同じ形）。
    事実（その人のその月の {語: True/False}）を渡すと、表の `当たる時` に当たらない名は挙げない（今月使わない設定では止めない・
    オーナーの決定 2026-12-02）。当たらない名の条件の項目も挙げない。事実を渡さない・語の事実が分からない時は挙げる＝止める側に倒す。
    読む所 `計算` は前もって止める名だけを挙げる（`計算が読んで止める名か` の名は 読んで止める空の名 が返し、計算が読んだ人だけ止まる）。
    固定: 読む所 `計算` の時は要る＝固定月給の判定の結果（初期設定/段の解決.解く の `固定月給の判定`）。`集計` は読まない。"""
    if 読む所 == "計算" and 固定 is _判定が無い:
        raise TypeError("足りない名(…, \"計算\") は 固定= に固定月給の判定の結果を渡す（初期設定/段の解決.解く の 固定月給の判定）")
    空 = _空の名(値たち, 読む所, 事実, 固定)
    return 空 if 読む所 != "計算" else [名 for 名 in 空 if not 計算が読んで止める名か(名)]


# 足りない・読めない値の問いの様子（字の形の正本はここ 1 か所。初期設定/設問 が 足りない訳の名 で名へ戻し、その名の問いに寄せる）
足りない様子 = {"無い": "が無い", "意味が決まらない": "の意味が決まらない", "法の線と合わない": "が法の線と合わない"}
_足りない訳の形 = re.compile(r"「([^」]+)」(?:「[^」]*」)?(?:" + "|".join(足りない様子.values()) + ")")


def 足りない訳の字(名: str, 様子: str, 値=None, 訳: str = "") -> str:
    """決まりの名の値が足りない・読めない時の問いの字＝「名」[「値」]様子[（訳）]。様子は 足りない様子 の 3 つだけ
    （無い＝空・意味が決まらない＝読めない・選べる値の中でどれか決まらない・法の線と合わない）。
    表に無い名では止める（芯が表の外の名で止めると、会社を始める時に集める名から漏れる）。"""
    if 様子 not in 足りない様子:
        raise ValueError(f"足りない様子「{様子}」は {'・'.join(足りない様子)} の外")
    if 名 not in 表():
        raise 表に無い名(f"「{名}」は 芯/設定の表.json に無い（表に足してから問いにする）")
    値の字 = "" if 値 is None or 様子 == "無い" else f"「{値}」"
    return f"「{名}」{値の字}{足りない様子[様子]}" + (f"（{訳}）" if 訳 else "")


def 足りない訳の名(字: str) -> str | None:
    """足りない訳の字の頭から決まりの名を戻す（足りない訳の字 の形でなければ None）。"""
    m = _足りない訳の形.match(str(字))
    return m.group(1) if m else None


def 必ず埋める() -> tuple[str, ...]:
    """既定を持たず、空ならその人を計算しない項目（表の `必ず埋める`）の名。名の順。"""
    return tuple(sorted(n for n, e in 表().items() if e.get("必ず埋める")))


def 選べる値の一覧() -> list[dict]:
    """殻がシートの欄をプルダウンにする材料。[{名, 形, 選べる値, 既定, 括弧?, 複数?, 欄?}]（形が 選ぶ・区分・組・式の語 の項目・名の順。
    芯/設定の表.json の 項目 と 芯の外で読む名の形 の両方から）。
    式の語（計算のやり方の語）の並びは 芯/計算 の式の登録から出す。名の並び・形と範囲だけの形の決まりは並びを持たない＝載せない。
    W3（殻）の約束の形: 選ぶ・区分 は `選べる値` の字のどれか 1 つを書く（括弧＝True は後ろに（…）の説明を足してよい）。
    組 は `欄` の欄ごとに 1 つ選ぶ（dict で渡す）。この外の字と空は芯が足りない値としてその名を挙げて止める（プルダウンに初めの値を置かない）。"""
    out = []
    行たち = {**{n: {"名": n, **e} for n, e in 芯の外の形().items()}, **表()}
    for n, e in sorted(行たち.items()):
        if 照らす形の名(e) not in ("選ぶ", "区分", "組", "式の語"):
            continue
        x = {"名": n, "形": 照らす形の名(e)}
        if 照らす形の名(e) == "組":
            x["欄"] = e["欄"]
        else:
            x["選べる値"] = list(選べる語(e))
            if e.get("括弧"):
                x["括弧"] = True
            if e.get("複数"):
                x["複数"] = True
        out.append(x)
    return out


def 書ける列() -> list[str]:
    """答えをマスタ/社員 の列へ書いてよい名（正本は 初期設定/項目.json の 社員の列 の鍵 1 か所・名の順）。
    書く側はここから引く（列の名を写さない・型.json の列の意味から作らない）。"""
    return sorted(n for n in _項目の辞書().get("社員の列", {}) if not n.startswith("_"))


def 支給の月のずれ() -> dict[str, int]:
    """`支払.支給の月` の選べる値 → 締めた期間の終わりが支給月の何か月前か（表の行の `月のずれ` に字で持つ 1 か所）。
    ずれは選べる値の並びの位置から作らない（値を 1 つ足すと黙って「3 か月前」の意味になる＝台帳 2026-11-20）。
    `月のずれ` の鍵が選べる値とちょうど同じでない・ずれが 0〜11 の重ならない整数でない時は止める。"""
    e = 名を確かめる("支払.支給の月")
    ずれ = e.get("月のずれ")
    語 = 選べる語(e)
    if not isinstance(ずれ, dict) or set(ずれ) != set(語):
        raise ValueError(f"芯/設定の表.json の 支払.支給の月 の 月のずれ の鍵が選べる値（{'・'.join(語)}）と同じでない: {ずれ!r}")
    if any(type(v) is not int or not 0 <= v <= 11 for v in ずれ.values()) or len(set(ずれ.values())) != len(ずれ):
        raise ValueError(f"芯/設定の表.json の 支払.支給の月 の 月のずれ は 0〜11 の重ならない整数: {ずれ!r}")
    return {k: ずれ[k] for k in 語}


# 段の解決.解く がセルの字を芯の読む形へ直す変え方（表の行の `段の直し`）。語の正本はここ、どの名をどう直すかの正本は表 1 か所
#（段の解決・試験はここから引く）
段の直しの語 = ("時間の数", "時間の数（割り切れなくてよい）", "分の数", "字のそろえ", "日のそろえ")


def 段の直し(*語: str) -> tuple[str, ...]:
    """表の `段の直し` が 語 のどれかの名（表の並び）。表か 語 に 段の直しの語 の外の語が在れば止める（黙って直さずに渡さない）。"""
    外 = sorted(({e["段の直し"] for e in 表().values() if "段の直し" in e} | set(語)) - set(段の直しの語))
    if 外:
        raise ValueError(f"芯/設定の表.json の 段の直し の語は {'・'.join(段の直しの語)} のどれか: {外}")
    return tuple(n for n, e in 表().items() if e.get("段の直し") in 語)


# ---- 年度つきの額（表の `年度つき`。値は {年度（YYYY）: 額}。段の解決.解く が 5_人ごとの支給控除の額 の行の 年度・額 から作る）----

def 年度つき() -> tuple[str, ...]:
    """値が {年度: 額} の名（表の `年度つき`）。名の順。段の解決・芯/計算 はここから引く（名を写さない）。"""
    return tuple(sorted(n for n, e in 表().items() if e.get("年度つき")))


def 年度の額(名: str, v, 年度: int):
    """年度つきの名 名 の値 v から 年度 の額の字を引く（無い・年度の違う額だけなら None）。前の年度の額を流用しない。"""
    if not (名を確かめる(名) or {}).get("年度つき"):
        raise ValueError(f"「{名}」は 芯/設定の表.json の 年度つき でない")
    if not isinstance(v, dict):
        return None
    x = v.get(str(年度))
    return None if _空(x) else x


def 選べる値の字か(名: str, v) -> bool:
    """名の値 v が表の選べる値に当たるか（マスタへ書く前に照らす）。照らさない形・空は True。"""
    e = 名を確かめる(名)
    if e is None or 照らす形の名(e) not in 照らす形 or _空(v):
        return True
    return _照らし[照らす形の名(e)](e, v) is not None


# 芯が値の形を読める形（書き戻しが設定へ書いてよいのは、この形で読めた値だけ）。字・JSON は形を決めていない＝人が反映する。
# 字の選び・JSON は 読み手（計算が読むのと同じ関数）か 選べる値 を持つ項目だけ読める（持たなければ形を決めていない＝人が反映する）
読める形 = (*照らす形, "額", "数", "率", "時間", "日付", "時刻", "時間帯", "日数", "1行の字", "日の並び", "字の選び", "JSON")


空の時たち = ("前もって聞く", "読んだ人を止める", "答え")


def 芯の外の形() -> dict:
    """芯/計算・芯/集計 は読まないが、パックのほかの所（締めの LLM・殻・有給/・入口・出口・段の解決）が読む名の正本
    （`設定の表.json` の `芯の外で読む名の形`＝{名: {形, 読む所, 空の時, …}}）。書き戻しが同じ形で照らし、網が 空の時 で前もって問うかを決める。
    行ごとに 空の時（空の時たち のどれか・答え なら 空の意味 も）が無ければ止める（読み手の決まらない名を黙って網に掛けも外しもしない）。"""
    d = json.loads(表の置き場.read_text(encoding="utf-8")).get("芯の外で読む名の形", {})
    out = {n: e for n, e in d.items() if not n.startswith("_")}   # `_説明` は名でない
    for n, e in out.items():
        if e.get("空の時") not in 空の時たち or (e["空の時"] == "答え") != bool(e.get("空の意味")) or not e.get("読む所"):
            raise ValueError(f"芯/設定の表.json の 芯の外で読む名の形「{n}」は 読む所 と 空の時（{'・'.join(空の時たち)}。"
                             f"答え の時だけ 空の意味 も）を持つ（誰も読まない名は置かない）")
    return out


def 前もって聞く名か(名: str) -> bool:
    """名の空を、その月の勤怠・計算の読みを待たずに前もって問うか（初期設定の網の名を選ぶ 1 か所）。
    芯の表の名は 前もって止める名か・芯の外の名は 芯の外の形 の 空の時＝前もって聞く。どちらの表にも無い名は止める
    （誰がどう読むか決まっていない名を、網に掛けも外しもしない＝読み手の正本に足す）。"""
    if 名 in 表():
        return 前もって止める名か(名)
    e = 芯の外の形().get(名)
    if e is None:
        raise ValueError(f"「{名}」は 芯/設定の表.json の 項目 にも 芯の外で読む名の形 にも無い（読む所と空の時を足すか、誰も読まないなら項目を畳む）")
    return e["空の時"] == "前もって聞く"


def 読み手(e: dict):
    """表の行の `読み手`（`芯.<module>:<関数>`）→ その関数。値 → 読めた形か None。芯の中の関数だけ（計算が読むのと同じ 1 つを指す）。"""
    m, _, f = str(e["読み手"]).partition(":")
    if m not in _芯の置き場 or not callable(getattr(_芯の置き場[m](), f, None)):
        raise ValueError(f"{e['名']} の 読み手「{e['読み手']}」は 芯/設定.py の 読み手 が知る 芯.<module>:<関数> でない")
    return getattr(_芯の置き場[m](), f)


def _JSONの字を読む(v):
    if isinstance(v, str) and v.strip()[:1] in ("{", "["):
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def _形の項(名: str) -> tuple[dict | None, str]:
    """名の形の項 → (項, 形を決めていない訳)。項が無ければ (None, 訳)・項は在るが芯が形を決めていなければ (項, 訳)・
    決めていれば (項, "")。形で読めない訳 と 形の決まった名か が同じこの 1 か所で決める。"""
    try:
        e = 名を確かめる(名)
    except 表に無い名:
        e = None
    if e is None and 名 in 芯の外の形():
        e = {"名": 名, **芯の外の形()[名]}
    if e is None:
        return None, f"{名} は芯が形を決めていない項目（形を決めるなら 芯/設定の表.json にこの名の 形 を足す）"
    形 = 照らす形の名(e)
    if 形 in 照らす形 or e.get("読み手"):
        return e, ""
    if 形 not in 読める形:
        return e, f"{名} は芯が形を決めていない（形 {形}）"
    if 形 == "字の選び" and not 選べる語(e):
        return e, f"{名} は芯が形を決めていない（形 {形} に 読み手 も 選べる値 も無い）"
    if 形 == "JSON":
        return e, f"{名} は芯が形を決めていない（形 JSON に 読み手 が無い）"
    return e, ""


def 形の決まった名か(名: str) -> bool:
    """芯（か芯の外で読む名の形）がその名の値の形を決めているか。決まった名だけ 形で読めない訳 が値の形で照らす
    （書く手順を当てる がマスタへの字のままの書き込みのうち、形の決まった列だけを照らす）。"""
    return 名 == "勤務の型" or not _形の項(名)[1]


def 形で読めない訳(名: str, v) -> str:
    """名の値 v を、芯が決めているその項目の形で読めるか → 読めれば ""、読めなければ訳（人が反映する理由）。
    既定は止める側: 表に無い名・内の鍵・読み手の無い 字・JSON（形を決めていない）・空・形で読めない字は、どれも訳を返す。
    読み手のある名は形（字 でも）によらず計算が読むのと同じ関数で照らす
    （答えの文をそのまま設定へ書くと、芯が古い値か読めない値で計算する道になる）。"""
    if 名 == "勤務の型":   # 社員の列（内の鍵）: 値は型の名の字 1 行。その顧客の型の名に在るかは書く側（マスタの 勤務の型 のタブ）が照らす
        if _空(v):
            return "値が空"
        s = str(v)
        return "" if ("\n" not in s and "\r" not in s) else "型の名は 1 行の字（改行を含まない）"
    e, 決まっていない = _形の項(名)
    if e is None:
        return 決まっていない
    if _空(v):
        return "値が空"
    if 決まっていない:
        return 決まっていない
    無い訳 = 無いの答え(e, v)   # 「無い」の答えは 照らす と同じ 1 つで決める（表の `無い` を持つ名＝退職日・取得日など は書ける）
    if 無い訳 is not None:
        return 無い訳
    当たる, y, 訳, 書き方 = _読む時も書く時も(e, v)   # 日のそろえ・照らす形 は計算の 照らす と同じ 1 つ
    if 当たる:
        return "" if y is not None else f"{訳}（{書き方}）" if 書き方 else 訳
    形 = 照らす形の名(e)
    if e.get("読み手"):   # 計算が読むのと同じ関数で照らす（JSON の字は先に読む・形 字 でも読み手があれば読める）
        try:
            ok = 読み手(e)(_JSONの字を読む(v)) is not None
        except (ValueError, TypeError, ArithmeticError, KeyError):
            ok = False
        if not ok:
            return f"{名} の形（{e.get('見本') or _形の見本.get(形, 形)}）で読めない"
        return 範囲の外(e, _JSONの字を読む(v)) if 形 in 数の形 else ""   # 計算の 照らす と同じ範囲（読み手の在る時間の名も）
    if 形 == "字の選び":
        語 = 選べる語(e)
        return "" if そろえる(v) in [そろえる(x) for x in 語] else f"選べる値（{'・'.join(語)}）の外"
    if 形 == "日数":
        from 芯 import 形 as 計の形
        return "" if 計の形.日数にそろえる(v, bool(e.get("整数"))) is not None else (
            f"日数の形（{'0 以上の整数' if e.get('整数') else '0 以上の数'}・`日` は付けてよい）で読めない")
    v = _JSONの字を読む(v)
    if 形 == "時間" and "集計" in e.get("読む所", ()):   # 芯/集計 は時間を分の整数で読む（時間の分）＝分に割り切れない時間は読めない
        from 芯 import 時間の字
        try:
            for w in (v.values() if isinstance(v, dict) else (v,)):
                時間の字.整数の分(w)
        except 時間の字.読めない時間の字 as ex:
            return f"時間の形（{_形の見本[形]}・分に割り切れる時間）で読めない（{ex}）"
    if isinstance(v, dict) and 形 in 数の形:   # 曜日ごと（時間.日の所定）・組の率など: 値を 1 つずつ同じ形で照らす（計算も値ごとに読む）
        外 = next((t for w in v.values() if (t := 形の値で読めない訳(形, w, 名))), "")
        return 外 or 範囲の外(e, v)
    return 形の値で読めない訳(形, v, 名) or 範囲の外(e, v)


# ---- マスタの鍵・メタの列の形（顧客ID・社員ID・氏名・適用開始・効く月）----
# 読む側（段の解決・照らす）はこの列を字の一致と支給月の字で引く。書く口（振り分けを書く・書き戻し）はこの 1 か所で照らす
# （書く口ごとに照らすと、読めない効く月を支給月と読み替えるような違いが入る）。
鍵の列の形 = {"顧客ID": "1行の字", "社員ID": "1行の字", "氏名": "1行の字", "適用開始": "支給月", "効く月": "支給月"}


def 鍵の列で読めない訳(列: str, v, *, 空でよい: bool = False) -> str:
    """鍵・メタの列 列 の値 v が形で読めるか → 読めれば ""・読めなければ訳。空は 空でよい の時だけ読める
    （適用開始 の空＝一番古い行・効く月 の空＝支給月）。支給月の読みは正本の 芯/支給月の字.py。"""
    形 = 鍵の列の形.get(列)
    if 形 is None:
        return f"{列} は鍵の列の形を決めていない（芯/設定.py の 鍵の列の形 に足す）"
    if _空(v):
        return "" if 空でよい else f"{列} が空"
    if 形 == "支給月":
        from 芯 import 支給月の字
        return "" if 支給月の字.読む(v) is not None else f"{列}「{str(v).strip()}」は支給月の形（YYYY.MM支給・YYYY-MM など）で読めない"
    t = 形の値で読めない訳("1行の字", v, 列)
    return f"{列}「{v}」: {t}" if t else ""


def 選べる値(名: str) -> tuple[str, ...]:
    """名の選べる値（芯/設定の表.json か 芯の外で読む名の形）。読む側はここから引く（語を写さない）。
    種ごと（選べる語）: 計算のやり方の語は 芯/計算 の式の登録から・名の並びは空（並びを持たない）。"""
    e = 芯の外の形().get(名) or 名を確かめる(名) or {}
    return 選べる語({"名": 名, **e}) if e else ()


def 形の値で読めない訳(形: str, v, 名: str = "") -> str:
    """値 v が 形（額・数・率・時間・日付・時刻・時間帯）で読めるか → 読めれば ""・読めなければ訳。表の行を持たない名
    （人ごとの支給控除の 支給控除の項目 の名＝額）の形を照らす 1 か所。形で読めない訳 の形の読みもこれ（形を写さない）。"""
    from 芯 import 形 as 計の形   # 芯/集計/形.py が この file を読む＝循環を避けて呼ぶ時に読む
    from 芯.集計 import 形 as 集の形
    if _空(v):
        return "値が空"
    if 形 not in 読める形 or 形 in 照らす形:
        return f"{名} は芯が形を決めていない（形 {形}）"
    try:
        if 形 in ("額", "数", "率"):
            x = 計の形.数(v, 名)
            ok = x is not None and x.is_finite() and x >= 0
        elif 形 == "時間":
            x = 計の形.時間(v, 名)
            ok = x is not None and x >= 0
        elif 形 == "日付":
            ok = 計の形.日付(v, 名) is not None
        elif 形 == "時刻":
            ok = 集の形.分(v) is not None
        elif 形 == "1行の字":
            t = str(v)
            ok = bool(t.strip()) and "\n" not in t and "\r" not in t
        elif 形 == "日の並び":
            ok = 計の形.日の並び(_JSONの字を読む(v)) is not None
        elif 形 == "日数":
            ok = 計の形.日数にそろえる(v) is not None
        elif 形 in ("字の選び", "JSON"):
            return f"{名} は芯が形を決めていない（形 {形} は表の行の 読み手 か 選べる値 で読む）"
        else:   # 時間帯
            ok = 集の形.時間帯(v) is not None
    except (ValueError, TypeError, ArithmeticError):
        ok = False
    return "" if ok else f"{形}の形（{_形の見本[形]}）で読めない"


_形の見本 = {"額": "0 以上の数", "数": "0 以上の数", "率": "0 以上の数の倍（例 1.25）", "時間": "0 以上の時間の数か h:mm",
          "日付": "YYYY-MM-DD", "時刻": "h:mm", "時間帯": "h:mm〜h:mm", "日数": "0 以上の数（`日` は付けてよい）",
          "1行の字": "改行の無い 1 行の字", "日の並び": "YYYY-MM-DD を 、 で並べるか {\"YYYY-MM-DD\": true/false}",
          "字の選び": "選べる値の 1 つ", "JSON": "JSON"}


# ---- 時間.休憩の表 の 3 つの形 ----
# 字の中の h:mm の形は 芯/時間の字.時刻の形 の 1 か所（写しを持たない）
from 芯.時間の字 import 時刻の形 as _時刻の形
_境の形 = re.compile(r"^退勤(" + _時刻の形 + r")超(\d+)分((?:\([^()]+\))*)$")   # そろえる の後の字（全角の（）は半角になっている）
_境の始まり = re.compile(r"^(" + _時刻の形 + r")[〜～~]$")   # 境の（10:30〜）＝その休憩の時間帯の始まり（出勤がこれ以後の日は引かない）
_長さの形 = re.compile(r"^(\d+|" + _時刻の形 + r")超(\d+)分$")


@dataclass(frozen=True)
class 退勤の境:
    """退勤の時刻が境を越えた日（境ちょうどは越えない）に、長さの分の休憩を引く。
    区分が在ればその 人.区分 の人だけ。性別が在ればその 人.性別 の人だけ（性別の無い人は芯/集計 が止める＝黙ってどちらかの境で数えない）。
    始まりが在れば、出勤がその時刻以後の日は引かない（遅れて出勤した日の出勤前の休憩）。無ければ、遅れて出勤した日（出勤が所定の始業より後・始業の無い日も）は
    出勤前の休憩か決まらない＝芯/集計 が会社の表のとおり引く（法の線を下回る値で数えた＝法の線と違う知らせ）。"""
    境: int        # 0:00 からの分
    長さ: int      # 分
    区分: str | None = None
    性別: str | None = None
    始まり: int | None = None   # その休憩の時間帯の始まり（0:00 からの分）


def 性別の語() -> dict:
    """`人.性別` の選べる値（そろえた字 → 表の字）。境の（…）を読む時の正本＝芯/設定の表.json。"""
    return {そろえる(x): x for x in 選べる語(表()["人.性別"])}


def _分(s: str) -> int:
    from 芯 import 時間の字   # h:mm の読みの正本（写しを持たない・読めなければ ValueError）
    return 時間の字.時刻の分(s)


def 休憩の表を読む(v) -> dict:
    """`時間.休憩の表` の値（並びか 、で並べた字）→ {"時間帯": [(始め, 終わり)], "長さ": [(超える分, 休憩の分)], "境": [退勤の境]}。
    3 つの形のどれでもない字が 1 つでもあれば ValueError（黙って飛ばさない＝照らす が値を外してその値を読む人を止める）。
    時間帯と境は 1 つの表に混ぜてよい（昼の 12:00〜13:00 と 退勤18:00超30分）。長さは混ぜない（段の解決が 時間.休憩の長さ に分ける形）。"""
    from 芯.集計.形 import 時間帯, 形の誤り   # 時間帯の読みの正本（終わりが始め以下なら次の日）
    並び = v if isinstance(v, (list, tuple)) else [w for w in re.split(r"[、,]", str(v or ""))]
    out = {"時間帯": [], "長さ": [], "境": []}
    for x in 並び:
        s = そろえる(x)
        if not s:
            continue
        m = _境の形.match(s)
        if m:
            区分 = 性別 = 始まり = None
            from 芯.形 import 区分の語
            区分たち = {そろえる(x): x for x in 区分の語}
            for 括弧 in re.findall(r"\(([^()]+)\)", m.group(3)):
                t = _境の始まり.match(括弧)
                if t and 始まり is None:
                    始まり = _分(t.group(1))
                    if 始まり >= _分(m.group(1)):
                        raise ValueError(f"退勤の境の（{括弧}）は境より前の時刻（休憩の時間帯の始まり）")
                elif 括弧 in 区分たち and 区分 is None and 性別 is None:
                    区分 = 区分たち[括弧]
                elif 括弧 in 性別の語() and 区分 is None and 性別 is None:
                    性別 = 性別の語()[括弧]
                else:
                    raise ValueError(f"退勤の境の（{括弧}）は 人.区分 の語でも 人.性別 の語でも 休憩の始まり（10:30〜）でもない（区分か性別は 1 つ・始まりは 1 つ）")
            out["境"].append(退勤の境(_分(m.group(1)), int(m.group(2)), 区分, 性別, 始まり))
            continue
        m = _長さの形.match(s)
        if m:
            a = m.group(1)
            out["長さ"].append((_分(a) if ":" in a else int(a) * 60, int(m.group(2))))
            continue
        try:
            out["時間帯"].append(時間帯(s))
        except 形の誤り:
            raise ValueError(f"時間.休憩の表 の形でない: {x}（`12:00〜13:00`・`6:00超45分`・`退勤18:00超30分` のどれか）") from None
    if out["長さ"] and (out["時間帯"] or out["境"]):
        raise ValueError("時間.休憩の表 に長さの形と時間帯・境の形が混ざっている")
    return out


# ---- 支給控除の項目の列（項目.行）の選べる値 ----
部品の列の置き場 = Path(__file__).resolve().parent / "支給控除の列.json"


@lru_cache(maxsize=1)
def 部品の列() -> dict:
    """支給控除の項目の列のうち選べる値を持つ列 → {選べる値, 空, 芯が読む}（`芯/支給控除の列.json` が正本）。"""
    return json.loads(部品の列の置き場.read_text(encoding="utf-8"))["列"]


def 部品の行を照らす(行たち) -> tuple[list, list[外れ]]:
    """項目.行 の全部の行の、選べる値を持つ列を照らす。返す物: (直した行たち, 外れの並び)。
    当たる字は表の字にそろえる。外の字は列を外し（置いた値は無し）、空を許さない列の空とともに外れとして返す
    ＝足りない値（読む所が名を挙げて止める。照らす と同じ扱い）。外の字を `空` の値や既定の側へ替えない
    （例 欠勤で減る「減らないです」を 減らない とも 減る とも決めない）。"""
    out, 外 = [], []
    for r in 行たち or ():
        if not isinstance(r, dict):
            out.append(r)
            continue
        r = dict(r)
        for 列, e in 部品の列().items():
            x = r.get(列)
            if _空(x):
                if e["空"] is None:
                    外.append(外れ(f"支給控除の項目「{r.get('名')}」の {列}", "", None, 訳="空（必ず書く列）"))
                continue
            y = {そろえる(v): v for v in 選べる語(e)}.get(そろえる(x)) if 選べる語(e) else _名(e, x)
            if y is not None:
                r[列] = y
                continue
            r.pop(列, None)
            外.append(外れ(f"支給控除の項目「{r.get('名')}」の {列}", str(x), None))
        out.append(r)
    return out, 外


def 部品の列の値をそろえる(列: str, v) -> str:
    """支給控除の項目の列 <列> へ書く字を表の字にそろえる（語の並びを持つ列だけ・そろえられない字と他の列は前後の空白を外した字のまま）。"""
    t = "" if v is None else str(v).strip()
    e = 部品の列().get(列)
    語 = 選べる語(e) if e is not None else ()
    return {そろえる(x): x for x in 語}.get(そろえる(t), t)


def 部品の列で読めない訳(列: str, v) -> str:
    """支給控除の項目の列 <列> へ書く値が読めなければ訳・読めれば ""（部品の行を照らす と同じ種ごとの読み）。
    表に無い列は ""（芯/計算 が読む所で止める）。名の並びは 1 行の字なら通す（並びの外で止めない）。"""
    e = 部品の列().get(列)
    t = "" if v is None else str(v).strip()
    if e is None:
        return ""
    語 = 選べる語(e)
    if 語:
        return "" if 部品の列の値をそろえる(列, t) in 語 else f"{列} の値「{t}」は選べる値（{'・'.join(語)}）のどれでもない"
    return "" if _名(e, t) is not None else f"{列} の値「{t}」は 1 行の字でない"
