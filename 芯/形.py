"""芯の根の形（計算と集計が共有する）: 端数の語・足りない物・人×項目の帳。

- 数は Decimal（円は整数にして返す）。float は受けない。
- 端数の語は会社の決まり（`docs/設計/会社の決まり.md` §2）の選べる値。語ごとの丸め方だけをここに持つ（法の値は持たない）。
- 足りない物（項目・日・訳）が 1 つでも残る人は止める（埋めて計算しない・項目の行を出さない。締めと計算.md §11.8）。
  問いは訳 1 つにつき 1 つ。同じ訳で何人も止まる時は 1 問に人を並べる。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation

確定 = "確定"
確認済 = "確認済"
止まった = "止まった"   # 足りない物が残る人（項目の行を出さない・出口へ出ない。§11.8）


class 式が無い(Exception):
    """式・決まりが読めない時に止める例外（止まる道は 軸.式が無い〔＝この例外を 芯/軸 が読み込んだ物〕の 1 本。黙って別の式で計算しない）。"""


class 形の誤り(ValueError):
    """渡された値が形に合わない（呼ぶ側を直す）。読めなかった値の名が分かる時は 名 に持つ（止めた人の足りない物の項目に出す）。"""

    def __init__(self, *a, 名: str | None = None):
        super().__init__(*a)
        if 名 is not None:
            self.名 = str(名)


class 空の値(形の誤り):
    """計算が読んだ値が空（無い・None・空の字）。既定・見当へ黙って倒さず、読んだ所でその人を止める（除いた人へ 名 を出す）。"""

    def __init__(self, 名: str):
        self.名 = str(名)
        super().__init__(f"{名} が空（読んだ所で止めた・既定で埋めない）")


class 空白だけの字(空の値):
    """空白だけの字（全角の空白・改行だけを含む）。書き忘れか崩れか決まらない＝空と同じに止め、名で分けて問う。"""

    def __init__(self, 名: str, 字: str):
        形の誤り.__init__(self, f"{名} が空白だけの字（{字!r}）")
        self.名 = str(名)


from 芯.字 import 空 as 空の字か   # 空の判定の正本（在れば と 要る が同じ 1 つの決まりで見る）


def 在れば(v, 名: str, 既=None):
    """空が意味を持つ値（退職日が無い＝退職していない・その行に条件が無い など）だけの読み。空なら 既 を返し止めない。
    空に意味の無い値は 要る で読む（既定で黙って進む道は、この関数の呼ぶ所に意味が書いてある所だけ）。"""
    f = getattr(v, "在れば", None)
    if callable(f):
        return f(名, 既)
    x = v.get(名) if isinstance(v, dict) else None
    return 既 if 空の字か(x) else x


# 初期設定/項目.json の `当たる時` の事実のうち、月の数字の語が 0 より大きいかで分かる物（事実の名＝月の数字の語）と、
# 休日勤務の日の事実を見る月の数字の語。芯/計算/要る値.当たる事実 と 芯/集計/月._当たる事実 が同じ語をここから読む
# （読めない値の扱いはそれぞれのまま: 計算は入れない＝当たる側・集計は数えた値を読む）。
月の数字で当たる事実 = ("遅刻早退", "欠勤", "特別休暇（無給）", "休業")
休日勤務の数の語 = ("法定休日", "所定休日", "休日勤務日数（法定）", "休日勤務日数（所定）")


def 月の数字(勤怠: dict, 語: str, 既=None):
    """月の数字（勤怠の語 → (値, 状態, 問い)）の値だけの読み。語が無い・値が空なら 既。
    行を出すか・知らせるか の分かれ道だけが読む（額に使う所は 支給控除.勤怠の数 が確定かを照らし、空・無い語で人を止める）。"""
    x = 勤怠.get(語)
    return 既 if not x or 空の字か(x[0]) else x[0]


def 要る(v, 名: str):
    """計算が値を読む口: 空なら 空の値、空白だけの字なら 空白だけの字 で止める（一人.計算 の口がその人を止め、名を除いた人へ）。"""
    x = v.get(名) if isinstance(v, dict) else None
    if isinstance(x, str) and x and not x.strip():
        raise 空白だけの字(名, x)
    if 空の字か(x):
        raise 空の値(名)
    return x


def 数(v, 名: str = "値") -> Decimal | None:
    """Decimal・int・数の字を Decimal に。空は None。float と有限でない数（Infinity・NaN）は受けない。"""
    if 空の字か(v):
        return None
    if isinstance(v, bool) or isinstance(v, float):
        raise 形の誤り(f"{名} は Decimal・int・字で渡す（{type(v).__name__} は受けない）: {v!r}")
    if isinstance(v, int):
        return Decimal(v)
    try:
        d = v if isinstance(v, Decimal) else Decimal(str(v).strip().replace(",", ""))
    except InvalidOperation:
        raise 形の誤り(f"{名} が数でない: {v!r}") from None
    if not d.is_finite():   # Infinity・NaN は Decimal で読めるが金額・日数でない（割り算や比べで落ちる・黙って通さない）
        raise 形の誤り(f"{名} が有限の数でない: {v!r}")
    return d


def 名の数(d, 名: str) -> tuple[Decimal | None, str]:
    """d（dict）の 名 の数を、名が無い と 名は在るのに値が足りない に分けて読む（空と無しを分ける 1 か所）。

    - 名が無い（d が dict でない時も）＝(None, "")＝足りない値ではない（呼ぶ側の既定＝例 0 で確定してよい）。
    - 名は在るのに 空・数でない・負＝(None, 訳)＝足りない値。呼ぶ側は足りない物にしてその人を止める
      （`数(..) or 0` で空を黙って 0 に読まない）。
    - 読めた＝(数, "")。
    殻（段の解決）は空のセルを渡さないので、名が在って空なのは渡し方が崩れた時だけ。"""
    if not isinstance(d, dict) or 名 not in d:
        return None, ""
    x = d[名]
    try:
        n = 数(x, 名)
    except 形の誤り:
        return None, f"数でない（{x!r}）"
    if n is None:
        return None, f"空（{x!r}）"
    if n < 0:
        return None, f"負（{x!r}）"
    return n, ""


def 日付(v, 名: str = "値") -> date | None:
    """date か YYYY-MM-DD の字を date に。None と "" だけ None。読めない字は 形の誤り（素の ValueError で月を止めず、
    計算する の口でその人を止めて問いにする 1 か所）。芯/計算 で日付の字を読む所はここを通す。
    空白だけの字も 形の誤り（真の字なのに None を返すと、`if 字 and 日付(字) < x` の呼ぶ側が None と比べて素の例外で月を止める）。
    偽の値（None・""）だけを「無し」とするので、呼ぶ側の `if 字` と食い違わない。"""
    if v is None or v == "":
        return None
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip())
    except ValueError:
        raise 形の誤り(f"{名}「{v}」が日付（YYYY-MM-DD）でない") from None


def 日付にそろえる(v) -> str | None:
    """日付（date か書き方の表の 1 つ `YYYY-MM-DD`〔半角〕の字）→ `YYYY-MM-DD`。ほかの書き方（`2025/8/1`・全角）・無い日は None
    （芯/設定 の形 日付 の字の読み方の正本。段 7 で別の書き方の解きを外した＝検品の字の段に合格した 1 つだけを読む）。"""
    if isinstance(v, date):
        return v.isoformat()
    s = "" if v is None else str(v)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s, re.ASCII):
        return None
    try:
        return date.fromisoformat(s).isoformat()
    except ValueError:
        return None


def 日数にそろえる(v, 整数: bool = False) -> str | None:
    """日数（書き方の表の 1 つ＝半角の数の字 `8`・`8.5`・`3.0`。Decimal・int も）→ 数の字（`8`・`8.5`・`3`）。`8日`・全角・負・
    整数が要る所の端数は None（形 日数 の正本。段 7 で `日` と全角の解きを外した）。"""
    if isinstance(v, bool):
        return None
    s = "" if v is None else str(v)
    if not re.fullmatch(r"\d+(\.\d+)?", s, re.ASCII):
        return None
    x = Decimal(s)
    if 整数 and x != x.to_integral_value():
        return None
    return str(int(x)) if x == x.to_integral_value() else format(x.normalize(), "f")


_日の字 = re.compile(r"\d{4}-\d{2}-\d{2}")


def 日の並び(v):
    """日付の並び（`YYYY-MM-DD` を 、 で並べた字・日付の並び・{日付: bool}）→ 日付の set か {日付: bool}。読めなければ None（形 日の並び の正本）。"""
    if isinstance(v, dict):
        return {str(k): bool(x) for k, x in v.items()} if all(_日の字.fullmatch(str(k)) for k in v) else None
    if isinstance(v, (list, set, tuple)):
        return {str(k) for k in v} if all(_日の字.fullmatch(str(k)) for k in v) else None
    片 = [w for w in re.split(r"[、,\s]+", str(v)) if w]
    return set(片) if 片 and all(_日の字.fullmatch(w) for w in 片) else None


def 時間(v, 名: str = "値") -> Fraction | None:
    """時間の値（書き方の表の 1 つ `時:分` の字・コードの中の時間の数〔Decimal・int〕）→ 時間の Fraction。空は None。float は受けない。
    `時:分` は分数のまま持つ（`161:20`→161⅓ 時間。10 進に直すと循環小数で、割った単価が丸めで 1 円ずれうる）。
    読み方の正本は 芯/時間の字.py（`7.5`・`45分` の字は読まない）。`時間.月の所定時間` だけは `月の所定の時間`
    （半角の正の小数 `161.36` を時間の数のまま。分に丸めない。読み手と同じ 1 つ）。"""
    from 芯 import 時間の字
    if isinstance(v, float):   # 芯/計算 は float を受けない（数 と同じ）
        raise 形の誤り(f"{名} は Decimal・int・字で渡す（float は受けない）: {v!r}")
    try:
        if 名 == "時間.月の所定時間":
            return 時間の字.月の所定の時間(v)
        return 時間の字.時間(v)
    except 時間の字.読めない時間の字 as e:
        raise 形の誤り(f"{名}: {e}") from None


def 分数を小数に(f: Fraction) -> Decimal:
    """分数 → Decimal（割り切れる時は丸めの前の値がちょうど整数のまま。分の時間を 10 進に直す誤差で 1 円ずれないため）。
    割り切れない分数も、丸めの境（整数・0.5）にちょうど当たる値は 10 進で表せるので、丸めた後の円は分数で丸めたのと同じ。"""
    return Decimal(f.numerator) / Decimal(f.denominator)


# ---- 端数の語（会社の決まり §2 の選べる値）→ Decimal の丸め ----
_丸めの語 = {
    "切捨て": ROUND_FLOOR,
    "切上げ": ROUND_CEILING,
    "四捨五入": ROUND_HALF_UP,
    "50銭未満切捨て以上切上げ": ROUND_HALF_UP,
    "50銭以下切捨て50銭超切上げ": ROUND_HALF_DOWN,
    "50銭以下切捨て": ROUND_HALF_DOWN,
}


# 丸めの語の送り仮名をそろえる対（語をそろえる と 初期設定/設問 の照らしが同じ 1 つの表を読む）
送り仮名の対 = (("切り捨て", "切捨て"), ("切り上げ", "切上げ"))


def 語をそろえる(語) -> str:
    s = str(語 or "").strip()
    for a, b in (*送り仮名の対, (" ", ""), ("　", ""), ("・", ""), ("、", "")):
        s = s.replace(a, b)
    if s.startswith("特約"):
        s = s[2:].lstrip(":：（(").rstrip("）)")
    return s


# ---- 人.区分（語の正本は 芯/設定の表.json の 人.区分 の選べる値＝ここで写さない）----
def _区分の表() -> tuple[tuple[str, ...], tuple[frozenset, ...]]:
    from 芯 import 設定   # 設定 は計算を引く時に読む（ここは import の時に 設定 の表だけを読む）
    値 = 設定.選べる値("人.区分")
    if not 値:
        raise RuntimeError("芯/設定の表.json の 人.区分 に選べる値が無い（区分の語が決まらない）")
    return (tuple(v for v in 値 if "＋" not in v),
            tuple(frozenset(v.split("＋")) for v in 値 if "＋" in v))


区分の語, 併せ持てる区分 = _区分の表()   # 1 語の区分・併せ持てる組（今は `役員＋委託の併用`＝役員報酬と委託分を 1 枚に）


def 区分を読む(v) -> frozenset | None:
    """`人.区分` → 区分の語の組。書き方の表の 1 つ＝選べる値の字そのまま（`＋` でつなぐ）だけを読む（段 7 で括弧の説明・
    空白・全角半角・`+` の解きを外した＝検品の字の段に合格した字だけが来る）。`＋` で並べた語は併せ持つ（今は `役員＋委託の併用` だけ）。
    空は空の組（区分は既定を持たない＝空は 給与の部品 が None にし、要る値 が足りない物にして止める）。知らない語・併せ持てない組は None（検品に合格しない字＝要る値 が足りない物にして止める・
    入口の文脈 が `区分が不合格の人` にして勤怠を取るか決めずに名指しで止める）。"""
    s = "" if v is None else str(v)
    if not s.strip():
        return frozenset()
    片 = s.split("＋")
    部 = frozenset(片)
    if not 部 <= set(区分の語) or len(片) != len(部):
        return None
    if len(部) > 1 and 部 not in 併せ持てる区分:
        return None
    return 部


def 区分か(v, *語) -> bool:
    """値たち v の `人.区分` が 語 のどれかを含むか（`役員＋委託の併用` は 役員 でも 委託の併用 でもある）。読めない区分は偽。"""
    return bool((区分を読む(v.get("人.区分")) or frozenset()) & set(語))


def 区分だけか(v, 語) -> bool:
    """値たち v の `人.区分` がちょうど 語 1 つか（例 委託だけ・役員だけ）。"""
    return 区分を読む(v.get("人.区分")) == frozenset({語})


# ---- 区分 → 給与の部品（勤怠が要るか・役員の扱いかの正本＝ここ 1 つ。呼ぶ所で区分の語を並べない）----
def 給与の部品(v) -> frozenset | None:
    """値たち v の `人.区分` → 給与の部品の組（`雇用`・`役員報酬`・`委託`）。空・読めない区分は None（既定の 社員 で埋めない＝その人を止めて聞く）。
    役員＝{役員報酬}・兼務役員＝{役員報酬, 雇用}（使用人分は雇用）・社員/パート＝{雇用}・委託＝{委託}・
    委託の併用＝{雇用, 委託}・役員＋委託の併用＝{役員報酬, 委託}（雇用の分は役員報酬に置き換わる）。"""
    部 = 区分を読む(v.get("人.区分"))
    if not 部:   # None（読めない）も空（書いていない）も同じく決めない
        return None
    品 = set()
    for 語 in 部:
        if 語 in ("役員", "兼務役員"):
            品.add("役員報酬")
        if 語 in ("兼務役員", "社員", "パート"):
            品.add("雇用")
        if 語 in ("委託", "委託の併用"):
            品.add("委託")
        if 語 == "委託の併用" and "役員" not in 部:
            品.add("雇用")
    return frozenset(品)


# ---- 委託の払い方（勤怠が要るかを区分の字でなく払い方で決める正本＝ここ 1 つ。芯/計算/委託.py も締めの照らしもここを読む）----
委託の式たち = ("決まった額", "月額", "日ごとに時給か日当", "時給", "日給", "みなし残業")
決まった額 = "決まった額"


def 式の語(v) -> str | None:
    """委託.式 → 芯の式の語（頭で見る）。前の道具の名「月給から雇用分を引く」は 月額 と同じ。空は ''・式の外は None。"""
    s = str(v or "").strip()
    if not s:
        return ""
    if s.startswith("月給から雇用分を引く"):
        return "月額"
    return next((w for w in 委託の式たち if s.startswith(w)), None)


def 委託の払い方(v) -> str | None:
    """値たち v の委託分の払い方 → `決まった額`（勤怠を読まない）・`時間`（勤怠を読む式）・None（決まらない＝勤怠を読む側）。
    `決まった額` は 委託.式＝決まった額 の人と、委託.式 が空で 支払.賃金の形＝月給・委託.月給 が在り、役員報酬の部品があって
    雇用の部品の無い人（役員＋委託の併用で 委託分＝月給−役員報酬 の人。月給は役員報酬と委託分の和で、時間で数える所が無い）。
    委託だけの人の空の式は決めない（月額＝残業を読むかもしれない＝止めて問う）。月額 は月給でも残業・深夜・休日・欠勤を読む＝時間。"""
    語 = 式の語(v.get("委託.式"))
    if 語 == 決まった額:
        return 決まった額
    if 語:
        return "時間"
    if 語 is None:
        return None
    品 = 給与の部品(v)
    月給 = v.get("委託.月給")
    if (品 is not None and "役員報酬" in 品 and "雇用" not in 品 and 語をそろえる(v.get("支払.賃金の形")) == "月給"
            and 月給 is not None and str(月給).strip() != ""):
        return 決まった額
    return None


固定月給の勤怠の名 = "支払.固定月給の勤怠"


def 固定月給で勤怠を使わないか(v) -> bool | None:
    """呼ぶのは 初期設定/段の解決.解く の 1 か所だけ（結果 `固定月給の判定` {(会社, NO): True|False|None} をほかの全部が読む）。
    人に明示した固定月給の払い方。真＝使わない で 使わない時 を満たす、偽＝空か使う、None＝読めない組。
    使わない が効く人の条件の正本は 初期設定/項目.json の 支払.固定月給の勤怠 の印 `使わない時`（今は 部品だけ 雇用・賃金の形 月給）＝
    ここは条件を写さずその印だけを読む。空は従来の払い方を続ける（勤怠なしへ倒さない）。区分が空の時の雇用の既定は、この選択には使わない。
    管理用の勤怠の有無とは別の印。社員の区分・契約の所定・税保険の扱いを変えない。"""
    値 = v.get(固定月給の勤怠の名)
    if 値 is None:   # 空＝従来の払い方（勤怠を読む）。使わない は人ごとに明示した時だけ効く特別の道で、空をそちらへ倒すと勤怠を黙って捨てる
        return False
    if not isinstance(値, str):
        return None  # 0・偽・空の容器も未知の選択。語をそろえる の空への補完を当てない。
    語 = 語をそろえる(値)
    if not 語 or 語 == "使う":
        return False
    if 語 != "使わない":
        return None
    from 芯 import 設定   # 印の正本は 初期設定/項目.json（設定.表 が足して読む）
    for 条件 in 設定.表()[固定月給の勤怠の名]["使わない時"]:
        if "部品だけ" in 条件:
            if 条件["項目"] != "人.区分":
                raise ValueError(f"使わない時 の 部品だけ は 人.区分 だけを読む（{条件['項目']} は読めない）")
            if not 区分を読む(v.get("人.区分")) or 給与の部品(v) != frozenset(条件["部品だけ"]):
                return None
        elif 語をそろえる(v.get(条件["項目"])) not in {語をそろえる(w) for w in 条件["値"]}:
            return None
    return True


def 固定月給の判定を引く(判定: dict, 鍵, 値たち: dict) -> bool | None:
    """`固定月給の判定`（段の解決.解く が 1 人 1 回出した {(会社, NO): True|False|None}）からその人の答えを引く（判定し直さない）。
    判定に載らない人は、値たち に 支払.固定月給の勤怠 が無い時だけ False（空＝従来の払い方＝判定の答えと同じ）。値が在るのに判定が
    無いのは渡し漏れ＝KeyError で止める（黙って使う側へ倒さない）。"""
    if 鍵 in 判定:
        return 判定[鍵]
    if 値たち.get(固定月給の勤怠の名) is None:
        return False
    raise KeyError(f"{鍵}: 固定月給の判定 が渡されていない（{固定月給の勤怠の名} の値が在る人）")


def 固定月給の勤怠の誤り(v, 固定: bool | None) -> str:
    """選択と区分・賃金の形がそろわない訳（入口と芯が同じ線で止める）。
    固定: 固定月給の判定の結果（初期設定/段の解決.解く が 1 人 1 回出す `固定月給の判定`。ここで判定し直さない）。v は訳の字だけに読む。"""
    if 固定 is not None:
        return ""
    from 芯 import 設定
    return (f"{固定月給の勤怠の名}「{v.get(固定月給の勤怠の名)}」は、使う・使わない のどちらかで、"
            "使わない は " + "・".join(
                f"人.区分の給与の部品が{'と'.join(c['部品だけ'])}だけ" if "部品だけ" in c else f"{c['項目']}が{'か'.join(c['値'])}"
                for c in 設定.表()[固定月給の勤怠の名]["使わない時"]) + "の人だけ（その項目の空・ほかの値・部品の併用は当てない）")


def 固定月給と0日の理由の誤り(固定: bool | None, 答え) -> str:
    """勤怠を読まない月給と、その月の無給・対象外などの明示指示は自動でどちらかへ倒さない。固定: 固定月給の判定の結果。"""
    if 固定 is not True:
        return ""
    if 答え is None or (isinstance(答え, str) and 答え.strip() in ("", "欠勤")):
        return ""   # 欠勤量は給与に使わない。空から勤務が無かったとは判断しない。
    return (f"{固定月給の勤怠の名}「使わない」と0日の理由「{答え}」では支給の扱いが決まらない"
            "（無給・対象外・休業手当・未知の理由を固定額へ読み替えない）。その月の給与の扱いを確かめる")


def 勤怠が要るか(v, 固定: bool | None) -> bool | None:
    """その人に当たる式が勤怠（時間・日数）を読むか。雇用の部品（時間・日数で払う）は読む＝真。委託の部品は払い方で決まる
    （委託の払い方 が 決まった額 なら読まない・時間で数える式か払い方が決まらない人は読む）。役員報酬だけの人は読まない＝偽
    （勤怠が無くても額が決まる＝止めない）。読めない区分は None（止める側）。
    固定: 固定月給の判定の結果（初期設定/段の解決.解く の `固定月給の判定`。ここで判定し直さない）。"""
    if 固定 is not False:
        return False if 固定 is True else None
    品 = 給与の部品(v)
    if 品 is None:
        return None
    if "雇用" in 品:
        return True
    return "委託" in 品 and 委託の払い方(v) != 決まった額


def 所定が無いか(v) -> bool:
    """所定（労働日・労働時間）を持たない人＝雇用の部品が無い人（委託だけ・役員だけ・役員＋委託の併用）。空の日は働いていない日。
    固定月給で勤怠を使わない社員も所定を持つ。読めない区分は偽（所定のある側＝空の日を要確認にする）。"""
    品 = 給与の部品(v)
    return 品 is not None and "雇用" not in 品


def 役員の扱いか(v) -> bool:
    """雇用の部品が無く役員報酬がある人（役員だけ・役員＋委託の併用）。兼務役員は使用人分が雇用＝偽。読めない区分は偽。"""
    品 = 給与の部品(v)
    return bool(品) and "役員報酬" in 品 and "雇用" not in 品


丸めの語の並び = (*_丸めの語, "しない")   # 端数の語として読める語（人に書き方を言う時もこの並び＝写さない）


def 丸めの語か(語) -> bool:
    s = 語をそろえる(語)
    return s in _丸めの語 or s == "しない"


def 丸める(x: Decimal, 語, 単位: Decimal = Decimal(1)) -> Decimal:
    """語の丸めで 単位（既定 1 円）に丸める。`しない` はそのまま。語の外は 形の誤り（呼ぶ側がその人を止める）。"""
    s = 語をそろえる(語)
    if s == "しない":
        return x
    if s not in _丸めの語:
        raise 形の誤り(f"端数の語「{語}」は選べる値の外")
    return (x / 単位).quantize(Decimal(1), rounding=_丸めの語[s]) * 単位


def 行の丸めを読む(v) -> tuple[Decimal, str] | None:
    """端数.行の額（会社の 1 組の行の丸め・部品の行の `丸め`・委託の額の既定）→ (単位, 端数の語)。書き方は 端数の語 か `<n>円<語>`（n 円の単位で丸める）。読めなければ None。
    支給控除._行を丸める・書き戻し・委託の額が同じこれで読む。委託の残業・深夜・休日・欠勤は 委託.丸め に種類があればそちら（芯/計算/委託.py）。"""
    if not isinstance(v, str):
        return None
    丸め, 単位 = v.strip(), Decimal(1)
    if "円" in 丸め:
        a, b = 丸め.split("円", 1)
        if not a.strip().isdigit() or int(a) <= 0:
            return None
        単位, 丸め = Decimal(int(a)), b
    return (単位, 丸め) if 丸めの語か(丸め) else None


def 円(x: Decimal) -> int:
    if x != x.to_integral_value():
        raise 形の誤り(f"円に端数が残っている: {x}")
    return int(x)


def 足りない物(項目: str, 訳: str, 日: str | None = None) -> dict:
    """足りない物 1 つ（§11.8）: 項目＝足りない値の名（`分野.名` か芯の項目）・日＝その日（YYYY-MM-DD）か None・訳＝何が足りないか。
    1 つでもある人は止める（項目の行を出さない・出口へ出ない）。埋めない。"""
    return {"項目": str(項目), "日": 日, "訳": str(訳)}


@dataclass(frozen=True)
class 理由:
    """止める理由 1 つ（式の中の運び手）。人の 計算で足りない物 の訳は 何が無いか。
    2 つ目の欄は前の形との継ぎ（読まない・値を埋めない）。"""
    何が無いか: str
    継ぎ: str = ""
    拠り所: str = ""
    答え方の例: str = "値を書く・原本を送る"


@dataclass
class 値:
    """帳の 1 項目。止める理由を持ち、足した値の理由を引き継ぐ。"""
    値: Decimal | None
    出所: str = ""
    理由たち: tuple = ()

    @property
    def 止まる(self) -> bool:
        """止める理由が 1 つでもあるか値が無い＝その人を止める（埋めて出さない）。"""
        return bool(self.理由たち) or self.値 is None



@dataclass
class 帳:
    """1 人の支給控除（項目 → 値）。項目の並びは足した順。"""
    項目: dict = field(default_factory=dict)

    def 置く(self, 名: str, v: Decimal | None, 出所: str = "", 理由たち=()):
        一つずつ = []   # 理由は足りない物（dict＝hash できない）も持つので並びのまま重ねずに
        for r in 理由たち:
            if r not in 一つずつ:
                一つずつ.append(r)
        self.項目[名] = 値(v, 出所, tuple(一つずつ))
        return self.項目[名]

    def 足し合わせ(self, 名: str, 元たち, 符号=None, 出所: str = ""):
        """元たちの和（符号 {名: -1} で引く）。値の無い元は和に入れず、元の理由を引き継ぐ（その人は止まる）。"""
        符号 = 符号 or {}
        和, 理由たち = Decimal(0), []
        for n in 元たち:
            x = self.項目.get(n)
            if x is None:
                continue
            和 += (x.値 or 0) * 符号.get(n, 1)
            理由たち += list(x.理由たち)
            if x.値 is None and not x.理由たち:
                理由たち.append(理由(f"{n} の値が出ない"))
        return self.置く(名, 和, 出所, 理由たち)
