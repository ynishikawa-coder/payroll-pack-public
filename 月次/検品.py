"""検品の命令（マスタ）: 流し込んだ後のマスタのセルを全部見て、不合格を全部返す（1 つ目で止めない・書かない・計算しない）。

順番（docs/設計/流し込みと検品.md §2）: LLM が並びを作る → 流し込み → この検品 → 不合格を LLM が直して流し込みへ戻る。
1 つのセルは 字の段（芯/検品.字の訳＝書き方の表の 1 つか）→ 中身の段（段の解決.セルの誤り＝計算が読むのと同じ形・範囲・読み手）
の順に見る。行は ID の段も見る（項目が置けるタブ・段・対象の ID・同じ ID の行の重なり・会社の表に無い名）。
行の ID の列（適用開始・段・対象）の字は書き方の表（芯/設定の表.json の 書き方 の `_行の ID の列`）で字の段が見る。

見るタブ: 会社（今の値）・締めのルール と 計算のルール（値）・事務所の既定（今の値）・休憩・会社の休み・曜日の所定（§8.1）。
外した の列に字が在る行は見ない（流し込みと検品 §4.1＝字が外した訳。計算も読まない）。
§8.1 で分けた項目は組でも見る（固定残業・清算期間・変形の期間・暦。人 → 型 → 会社 → 事務所 の段で引いた値を、
適用開始の版ごとに）。空の値は数えない（その値が要る人が居るかは計算の手前の止めが人ごとに見る）。

不合格の 1 行: {人, タブ, 行の ID, 列, 値, 段, 訳, 書き方}。人は 人の段の行の NO（ほかは空＝会社の全員に効く行）。
"""
from __future__ import annotations

import re
from datetime import date

from 初期設定 import 型の口 as 口
from 初期設定 import 段の解決 as 段
from 芯 import 検品 as 芯の検品
from 芯 import 暦 as 芯の暦
from 芯 import 設定
from 芯.字 import 会社の照らし字

ID段 = "ID"   # 行の ID の不合格の段の名


def _空(v) -> bool:
    return v is None or not str(v).strip()


def _行(人, タブ, 行のID, 列, 値, 段名, 訳, 書き方="") -> dict:
    return {"人": 人, "タブ": タブ, "行の ID": 行のID, "列": 列, "値": 芯の検品.字(値),
            "段": 段名, "訳": 訳, "書き方": 書き方}


def _表に在る名か(名: str) -> bool:
    try:
        return 設定.名を確かめる(名) is not None
    except 設定.表に無い名:
        return False


def _中身の訳(名: str, v) -> str:
    """表に在る名は 段の解決.セルの誤り（書き込みの確かめの正本）・表に無く 項目.json に在る名は選べる値だけを見る。
    落ちた（例外）時は受けない＝芯/検品.中身を見る が段 `作り`（コードの誤り・書き直させない）の不合格にする。"""
    if _表に在る名か(名):
        return 段.セルの誤り(名, v, 形の決まらない名も止める=True)
    外 = 口.選べる値の外(名, v)
    return str(外) if 外 else ""


def セルの検品(名: str, v) -> tuple[str, str, str] | None:
    """1 つのセル → 合格なら None・不合格なら (段, 訳, 書き方)。空は None。"""
    if _空(v):
        return None
    if _表に在る名か(名):
        r = 芯の検品.一つを検品(名, v, _中身の訳)
        return (*r, 芯の検品.書き方の字(名)) if r else None
    s = 芯の検品.字(v)   # 表に無い名（会社の製品の項目・項目.json だけの名）は 1 行の字
    if s != s.strip() or "\n" in s or "\r" in s:
        return 芯の検品.字の段, "前か後ろの空白か改行がある", "改行の無い 1 行の字"
    r = 芯の検品.中身を見る(名, v, _中身の訳)
    return (*r, "") if r else None


_支給月の字 = re.compile(r"\d{4}\.(0[1-9]|1[0-2])支給")


def _IDの字の訳(列: str, v) -> str:
    """行の ID の列（適用開始・段・対象）の字 → 書き方の外なら訳・合えば ""（全角の数字・前後の空白も外）。"""
    s = "" if v is None else str(v)
    if 列 == "適用開始":
        return "" if 段.空(s) or _支給月の字.fullmatch(s) else "支給月の字 YYYY.MM支給 でない"
    if 列 == "段":
        return "" if s in 段.ルールの段 else f"段は {'・'.join(段.ルールの段)} のどれか"
    if 列 == "対象":
        return "" if 段.空(s) or (s == s.strip() and "\n" not in s and "\r" not in s) else "前か後ろの空白か改行がある"
    raise KeyError(列)


def _IDの字(人, タブ, 行のID, 列, v) -> list[dict]:
    訳 = _IDの字の訳(列, v)
    return [_行(人, タブ, 行のID, 列, v, 芯の検品.字の段, 訳, 設定.行のIDの書き方(列)["書き方"])] if 訳 else []


def _ID(*xs) -> str:
    return "/".join(str(x or "").strip() for x in xs)


def _重なり(タブ: str, 行たち: list[dict], 行のID) -> list[dict]:
    数: dict[tuple, list[dict]] = {}
    for r in 行たち:
        k = 段.マスタの行の鍵(タブ, r)
        if k is not None:
            数.setdefault(k, []).append(r)
    return [_行("", タブ, 行のID(rs[0]), "", "", ID段, f"同じ ID の行が {len(rs)} つある（1 つにする）")
            for rs in 数.values() if len(rs) > 1]


def _会社のタブ(行たち: list[dict]) -> list[dict]:
    out = []
    置ける = set(口.会社のタブの項目())

    def ID(r):
        return _ID(r.get("項目"), r.get("適用開始"))
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名:
            continue
        if 名 not in 置ける:
            out.append(_行("", "会社", ID(r), "項目", 名, ID段,
                           f"会社のタブに置かない項目（置けるのは {'・'.join(sorted(置ける))}。決まりは 締めのルール・計算のルール へ）"))
            continue
        out += _IDの字("", "会社", ID(r), "適用開始", r.get("適用開始"))
        if x := セルの検品(名, r.get("今の値")):
            out.append(_行("", "会社", ID(r), "今の値", r.get("今の値"), *x))
    return out + _重なり("会社", 行たち, ID)


def _ルールのタブ(タブ: str, 行たち: list[dict], 型の名: set, NOたち: set, 項目の名: set) -> list[dict]:
    out = []

    def ID(r):
        return _ID(r.get("段"), r.get("対象"), r.get("項目"), r.get("適用開始"))
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名:
            continue
        d, t = 段.段の鍵(r.get("段"), r.get("対象"))
        人 = t if d == "人" else ""
        id_ = ID(r)
        try:
            仕事のタブ = 口.ルールのタブ[口.仕事(名)]
        except (KeyError, ValueError):
            out.append(_行(人, タブ, id_, "項目", 名, ID段, "項目.json に無い項目（名を項目.json の名に直す）"))
            continue
        if 仕事のタブ != タブ:
            out.append(_行(人, タブ, id_, "項目", 名, ID段, f"{名} は {仕事のタブ} に置く項目"))
            continue
        if x := _IDの字(人, タブ, id_, "段", r.get("段")):
            out += x
            continue
        if x := _IDの字(人, タブ, id_, "対象", r.get("対象")):
            out += x
            continue
        if 訳 := 口.ルールの行の段の外(d, 名):
            out.append(_行(人, タブ, id_, "段", d, ID段, 訳))
        if d == "会社" and str(r.get("対象") or "").strip():
            out.append(_行(人, タブ, id_, "対象", r.get("対象"), ID段, "会社の段の行は対象を空にする"))
        if d == "勤務の型" and t not in 型の名:
            out.append(_行(人, タブ, id_, "対象", t, ID段, f"勤務の型のタブに無い型の名（在るのは {'・'.join(sorted(型の名)) or '無し'}）"))
        if d == "人" and t not in NOたち:
            out.append(_行(人, タブ, id_, "対象", t, ID段, "社員のタブに無い NO"))
        out += _IDの字(人, タブ, id_, "適用開始", r.get("適用開始"))
        if x := セルの検品(名, r.get("値")):
            out.append(_行(人, タブ, id_, "値", r.get("値"), *x))
        elif x := _名の訳(名, r.get("値"), 項目の名):
            out.append(_行(人, タブ, id_, "値", r.get("値"), ID段, x))
    return out + _重なり(タブ, 行たち, ID)


def _名の訳(名: str, v, 項目の名: set) -> str:
    """照らす表（支給控除の項目）を持つ項目の値が、その会社の 支給控除の項目 の 項目 の名に在るか（書き方の表の落ちる例
    「会社の表に無い名」＝他のタブの行との突き合わせは ID の段）。在れば ""。"""
    e = 設定.表().get(名) or {}
    if e.get("照らす表") != "支給控除の項目" or 段.空(v):
        return ""
    s = str(v).strip()
    return "" if s in 項目の名 else f"会社の表に無い名（支給控除の項目 の 項目 に「{s}」が無い。その名の字そのままに直す）"


def _事務所(行たち: list[dict]) -> list[dict]:
    """事務所の既定だけ。畳んだ名（項目.json の 畳んだ名）は段の解決と同じ＝読まず止めない
    （Drive に行が残る前提。知らせは計算側。打ち間違いは下で落とす）。"""
    out = []
    畳んだ = 口.畳んだ名()
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名 or 口.Driveの版の行か(r) or 名 in 畳んだ:
            continue
        id_ = _ID(名, r.get("適用開始"))
        if not _表に在る名か(名):
            try:
                口.項目(名)
            except KeyError:
                out.append(_行("", "事務所", id_, "項目", 名, ID段, "項目.json にも 芯/設定の表.json にも無い項目"))
                continue
        if x := セルの検品(名, r.get("今の値")):
            out.append(_行("", "事務所", id_, "今の値", r.get("今の値"), *x))
    return out


# ---- §8.1 で分けたタブ（休憩・会社の休み・曜日の所定）----
def _開(r: dict) -> str | None:
    """行の適用開始 → 比べる字（空は "" ＝一番前）。読めない字は None（字の段が落とす・版には数えない）。"""
    v = r.get("適用開始")
    return "" if 段.空(v) else 段.月にそろえる(v)


def _版の点(行たち) -> list[str]:
    return sorted({_開(r) for r in 行たち} - {None}) or [""]


def _その版(行たち, 点: str, 鍵) -> list[dict]:
    """点 の支給月に効く行＝鍵ごとに 開 ≦ 点 の最も新しい 開 の行だけ（段の解決が休憩・曜日の所定を読むのと同じ選び方）。"""
    rs = [r for r in 行たち if _開(r) is not None and _開(r) <= 点]
    新 = {}
    for r in rs:
        新[鍵(r)] = max(新.get(鍵(r), ""), _開(r))
    return [r for r in rs if _開(r) == 新[鍵(r)]]


def _表の型(タブ, r, ID, 型の名: set) -> list[dict]:
    型 = str(r.get("勤務の型") or "").strip()
    if 型 and 型 not in 型の名:
        return [_行("", タブ, ID(r), "勤務の型", r.get("勤務の型"), ID段,
                    f"勤務の型のタブに無い型の名（在るのは {'・'.join(sorted(型の名)) or '無し'}）")]
    return []


def _曜日の訳(v) -> str:
    s = "" if v is None else str(v)
    return "" if s in 芯の暦.曜日 and len(s) == 1 else f"曜日は {''.join(芯の暦.曜日)} の 1 字"


def _休憩のタブ(行たち: list[dict], 型の名: set) -> list[dict]:
    out = []

    def ID(r):
        return _ID(r.get("勤務の型"), r.get("曜日"), r.get("種類"), r.get("始め"), r.get("超える時間"), r.get("適用開始"))
    for r in 行たち:
        out += _表の型("休憩", r, ID, 型の名)
        if not 段.空(r.get("曜日")) and (訳 := _曜日の訳(r.get("曜日"))):
            out.append(_行("", "休憩", ID(r), "曜日", r.get("曜日"), 芯の検品.字の段, 訳))
        out += _IDの字("", "休憩", ID(r), "適用開始", r.get("適用開始"))
        try:
            設定.休憩の行を読む([{**r, "曜日": ""}])
        except ValueError as e:
            out.append(_行("", "休憩", ID(r), "", "", 芯の検品.中身の段, str(e)))
    # 同じ 会社・型・曜日 に 長さ と他の種類を混ぜない（効く版ごと。毎日の行と曜日の行は 設定.その日の休憩の行 が選ぶのと同じに）
    def 鍵(r):
        return (段._鍵の字("会社", r), 段._鍵の字("勤務の型", r), 段._鍵の字("曜日", r))
    見た = set()
    for 点 in _版の点(行たち):
        rs = _その版(行たち, 点, 鍵)
        束: dict[tuple, list[dict]] = {}
        for r in rs:
            束.setdefault(鍵(r)[:2], []).append(r)
        for (c, 型), xs in 束.items():
            書いた曜日 = {段._鍵の字("曜日", r) for r in xs} - {""}
            for 曜 in [None, *(x for x in 芯の暦.曜日 if x in 書いた曜日)]:   # 書いていない曜日は毎日の行＝None で見た
                日 = 設定.その日の休憩の行(xs, 曜)
                種類 = {str(r.get("種類") or "").strip() for r in 日}
                if "長さ" in 種類 and 種類 - {"長さ"} and (c, 型, 曜) not in 見た:
                    見た.add((c, 型, 曜))
                    out.append(_行("", "休憩", _ID(型, 曜 or "毎日", 点), "種類", "", 芯の検品.中身の段,
                                   "同じ曜日に 長さ の行と 時間帯・退勤の境 の行が混ざっている（どちらかの形にそろえる）"))
    # 休憩の鍵は 時間帯 の行を名の列（超える時間）で拾わない＝全部の鍵の列で同じ行を数える
    数: dict[tuple, list[dict]] = {}
    for r in 行たち:
        数.setdefault(tuple(段._鍵の字(c, r, "休憩") for c in 口.行の鍵の列("休憩")), []).append(r)
    return out + [_行("", "休憩", ID(rs[0]), "", "", ID段, f"同じ ID の行が {len(rs)} つある（1 つにする）")
                  for rs in 数.values() if len(rs) > 1]


def _会社の休みのタブ(行たち: list[dict], 型の名: set, シフトの所: set) -> list[dict]:
    out = []

    def ID(r):
        return _ID(r.get("勤務の型"), r.get("日付"))
    for r in 行たち:
        out += _表の型("会社の休み", r, ID, 型の名)
        s = "" if r.get("日付") is None else str(r.get("日付"))
        try:
            ok = re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) is not None and date.fromisoformat(s) is not None
        except ValueError:
            ok = False
        if not ok:
            out.append(_行("", "会社の休み", ID(r), "日付", r.get("日付"), 芯の検品.字の段, "日付の字 YYYY-MM-DD でない",
                           "YYYY-MM-DD（例 2026-04-29）"))
        型 = str(r.get("勤務の型") or "").strip()
        if (型 or "") in シフトの所:
            out.append(_行("", "会社の休み", ID(r), "", "", 芯の検品.中身の段,
                           f"{'勤務の型 ' + 型 if 型 else '会社'} の 時間.暦の形 が シフト（会社の休み の行は読まれない。暦の形か行を直す）"))
    return out + _重なり("会社の休み", 行たち, ID)


_曜日の所定の列 = ("日の所定", "所定の始業", "所定の終業")


def _曜日の所定のタブ(行たち: list[dict], 型の名: set, 一つの値: dict) -> list[dict]:
    """一つの値: {(型 か "", 点): {項目の名}}＝その段・版に 時間.日の所定 などの 1 つの値が在る所（曜日の行と両方は置かない）。"""
    out = []

    def ID(r):
        return _ID(r.get("勤務の型"), r.get("曜日"), r.get("適用開始"))
    for r in 行たち:
        out += _表の型("曜日の所定", r, ID, 型の名)
        if 訳 := _曜日の訳(r.get("曜日")):
            out.append(_行("", "曜日の所定", ID(r), "曜日", r.get("曜日"), 芯の検品.字の段, 訳))
        out += _IDの字("", "曜日の所定", ID(r), "適用開始", r.get("適用開始"))
        for 列 in _曜日の所定の列:
            if x := セルの検品("時間." + 列, r.get(列)):
                out.append(_行("", "曜日の所定", ID(r), 列, r.get(列), *x))

    def 鍵(r):
        return (段._鍵の字("勤務の型", r), 段._鍵の字("曜日", r))
    見た = set()
    for 点 in _版の点(list(行たち) + [{"適用開始": p} for (_, p) in 一つの値]):
        for r in _その版(行たち, 点, 鍵):
            型 = 鍵(r)[0]
            置いた = {n for (t, p), ns in 一つの値.items() if t == 型 and p <= 点 for n in ns}
            for 列 in _曜日の所定の列:
                名 = "時間." + 列
                if 名 in 置いた and not 段.空(r.get(列)) and (型, 名) not in 見た:
                    見た.add((型, 名))
                    out.append(_行("", "曜日の所定", ID(r), 列, r.get(列), 芯の検品.中身の段,
                                   f"{名} の 1 つの値（{'勤務の型 ' + 型 if 型 else '会社'} の段）と タブ 曜日の所定 の行の両方がある（どちらか 1 つ）"))
    return out + _重なり("曜日の所定", 行たち, ID)


# ---- §8.1 で分けた項目の組（人 → 型 → 会社 → 事務所 の段で引いた値を版ごとに見る）----
_組 = {
    "固定残業": ("割増.固定残業の形", "割増.固定残業の時間"),
    "清算期間": ("時間.清算期間の起算日", "時間.清算期間の終わりの日", "時間.清算期間の総労働時間"),
    "変形の期間": ("時間.変形の期間の起算日", "時間.変形の期間の終わりの日"),
    "暦": ("時間.暦の形", "時間.休みの曜日", "時間.祝日の扱い"),
}
_日付の字 = re.compile(r"\d{4}-\d{2}-\d{2}")


def _組の訳(組: str, v: dict, 自分: dict) -> list[str]:
    """v＝段で引いた値・自分＝その段の行の値（空であるべき値は自分の段だけで見る＝下の段の既定で落とさない）。"""
    n = _組[組]
    if 組 == "固定残業":
        形 = v.get(n[0])
        if 形 in ("額で", "時間で") and 段.空(v.get(n[1])):
            return [f"{n[0]} が {形} なのに {n[1]} が無い"]
        if 形 == "払わない" and not 段.空(自分.get(n[1])):
            return [f"{n[0]} が 払わない なのに {n[1]} がある（空にする）"]
        return []
    if 組 in ("清算期間", "変形の期間"):
        有る = [x for x in n if not 段.空(v.get(x))]
        if 有る and len(有る) != len(n):
            return [f"{'・'.join(x for x in n if x not in 有る)} が無い（{'・'.join(n)} は全部そろえるか全部空）"]
        a, b = (str(v.get(n[0]) or "").strip(), str(v.get(n[1]) or "").strip())
        if _日付の字.fullmatch(a) and _日付の字.fullmatch(b) and a > b:
            return [f"{n[0]}（{a}）が {n[1]}（{b}）より後"]
        return []
    形 = v.get(n[0])
    if 形 == "シフト":
        x = [y for y in n[1:] if not 段.空(自分.get(y))]
        return [f"{n[0]} が シフト なのに {'・'.join(x)} がある（空にする）"] if x else []
    if 形 == "曜日で決める":
        x = [y for y in n[1:] if 段.空(v.get(y))]
        return [f"{n[0]} が 曜日で決める なのに {'・'.join(x)} が無い"] if x else []
    return []


def _分けた項目の組(ルールの行: list[dict], 事務所の行: list[dict], 人の型: dict) -> tuple[list[dict], set]:
    """→ (不合格, 暦の形が最も新しい版で シフト の所 {型 か ""})。人の型: {NO: 型の名 か "" か None}。"""
    名たち = {x for ns in _組.values() for x in ns}
    行: dict[tuple, list] = {}   # (段, 対象) → [(名, 値, 開)]
    for r in ルールの行:
        名 = str(r.get("項目") or "").strip()
        d, t = 段.段の鍵(r.get("段"), r.get("対象"))
        if 名 in 名たち and d in 段.ルールの段 and _開(r) is not None:
            行.setdefault((d, t), []).append((名, r.get("値"), _開(r)))
    for r in 事務所の行:
        名 = str(r.get("項目") or "").strip()
        if 名 in 名たち and _開(r) is not None:
            行.setdefault(("事務所", ""), []).append((名, r.get("今の値"), _開(r)))

    def 段たち(d, t):
        if d == "人":
            型 = 人の型.get(t)
            return [("人", t)] + ([("勤務の型", 型)] if 型 else []) + [("会社", ""), ("事務所", "")]
        return {"勤務の型": [("勤務の型", t), ("会社", ""), ("事務所", "")], "会社": [("会社", ""), ("事務所", "")]}.get(
            d, [("事務所", "")])

    def 値(所, 点):
        out = {}
        for 名, v, 開 in 行.get(所, []):
            if 開 <= 点 and not 段.空(v) and (名 not in out or 開 >= out[名][1]):
                out[名] = (v, 開)
        return {k: (str(x[0]).strip() if isinstance(x[0], str) else x[0]) for k, x in out.items()}

    out, シフト = [], set()
    所たち = sorted(行) if ("会社", "") in 行 or not 行 else sorted(行) + [("会社", "")]
    for (d, t) in 所たち:
        鎖 = 段たち(d, t)
        点たち = sorted({開 for 所 in 鎖 for _, _, 開 in 行.get(所, [])}) or [""]
        for 組, ns in _組.items():
            if (d, t) != ("会社", "") and not any(名 in ns for 名, _, _ in 行.get((d, t), [])):
                continue
            見た = set()
            for 点 in 点たち:
                v = {}
                for 所 in reversed(鎖):
                    v.update(値(所, 点))
                自分 = 値((d, t), 点)
                if not any(名 in ns for 名 in 自分) and (d, t) != ("会社", ""):
                    continue
                for 訳 in _組の訳(組, v, 自分):
                    if 訳 not in 見た:
                        見た.add(訳)
                        out.append(_行(t if d == "人" else "", "計算のルール", _ID(d, t, 組, 点), "値", "",
                                       芯の検品.中身の段, 訳))
            if 組 == "暦" and d in ("会社", "勤務の型") and 点たち:
                v = {}
                for 所 in reversed(鎖):
                    v.update(値(所, 点たち[-1]))
                if v.get("時間.暦の形") == "シフト":
                    シフト.add(t if d == "勤務の型" else "")
    return out, シフト


def _会社の行(行たち, 会社: str | None) -> list[dict]:
    行たち = 段.効く行たち(行たち or [])
    if not 会社:
        return 行たち
    c = 会社の照らし字(会社)
    return [r for r in 行たち if 会社の照らし字(r.get("会社")) == c]


def マスタの検品(マスタ: dict, 会社: str | None = None) -> list[dict]:
    """{タブ: 行} → 不合格の行の並び（全部・1 つ目で止めない）。会社 を渡せばその会社の行だけ見る（事務所の既定は全部）。
    Drive の読み（出口/出す.py の マスタのタブを読む）は会社で絞った後の行を渡す。"""
    m = {t: _会社の行(マスタ.get(t), 会社) for t in ("会社", "勤務の型", "社員", "締めのルール", "計算のルール",
                                                   "支給控除の項目", "休憩", "会社の休み", "曜日の所定")}
    型の名 = {str(r.get("型の名") or "").strip() for r in m["勤務の型"]} - {""}
    NOたち = {str(r.get("NO") or "").strip() for r in m["社員"]} - {""}
    項目の名 = {str(r.get("項目") or "").strip() for r in m["支給控除の項目"]} - {""}
    事務所の行 = 段.効く行たち(マスタ.get("事務所") or [])
    out = _会社のタブ(m["会社"])
    for タブ in ("締めのルール", "計算のルール"):
        out += _ルールのタブ(タブ, m[タブ], 型の名, NOたち, 項目の名)
    out += _事務所(事務所の行)
    for c in sorted({段._鍵の字("会社", r) for t in ("締めのルール", "計算のルール", "社員", "休憩", "会社の休み", "曜日の所定")
                     for r in m[t]} | ({段._鍵の字("会社", {"会社": 会社})} if 会社 else set())):
        その = {t: [r for r in m[t] if 段._鍵の字("会社", r) == c] for t in m}
        型たち = {str(r.get("型の名") or "").strip() for r in その["勤務の型"]} - {""}
        人の型 = {str(r.get("NO") or "").strip(): 段.人の型(r.get("勤務の型"), 型たち) for r in その["社員"]}
        組, シフト = _分けた項目の組(その["締めのルール"] + その["計算のルール"], 事務所の行, 人の型)
        out += 組
        out += _休憩のタブ(その["休憩"], 型たち)
        out += _会社の休みのタブ(その["会社の休み"], 型たち, シフト)
        一つの値: dict[tuple, set] = {}
        for r in その["締めのルール"] + その["計算のルール"]:
            名 = str(r.get("項目") or "").strip()
            d, t = 段.段の鍵(r.get("段"), r.get("対象"))
            if 名 in {"時間." + x for x in _曜日の所定の列} and d in ("会社", "勤務の型") and not 段.空(r.get("値")) \
                    and _開(r) is not None:
                一つの値.setdefault((t, _開(r)), set()).add(名)
        out += _曜日の所定のタブ(その["曜日の所定"], 型たち, 一つの値)
    return out


# --- 年の台帳と答え・調べた値の検品（docs/設計/流し込みと検品.md §5・§5.1）---------------------------------------------
年の段 = "年の台帳"     # 年の台帳の引き継ぎの不合格の段の名
外した段 = "外した"     # 外した の訳の不合格の段の名
記録の段 = "調べの記録"   # 11_調べの記録 の不合格の段の名
_印だけ = {"○", "◯", "〇", "×", "✓", "✔", "x", "X", "1", "0", "true", "TRUE", "True", "済", "外", "外した", "y", "yes", "-", "ー"}


def _台帳の口():
    import 月次   # 台帳の形 は 月次/__init__.py が読んだ 1 つを使う（file で読み直すと循環する）
    from 月次 import 年の台帳を起こす as 年
    return 月次.台帳の形, 年


def 外した訳の訳(v) -> str:
    """外した の字が行を外した訳か（印だけ・1 字だけは訳でない）。訳なら ""、でなければ不合格の訳。"""
    s = str(v or "").strip()
    if not s:
        return ""
    if s in _印だけ or len(s) <= 1:
        return f"外した の字「{s}」は印だけ。外した訳（何が・なぜ）を書く"
    return ""


def _台帳の行たち(形, 役, 表) -> list[dict]:
    return [r for r in 形.行たち(表 or []) if any(形.値の字(v).strip() for v in r.values())]


def _台帳の行のID(形, 役, r: dict) -> str:
    列 = 形.行の鍵の列.get(役) or ("会社", "支給月", "NO")
    return _ID(*(形.値の字(r.get(c)) for c in 列))


def 外した訳の検品(台帳: dict) -> list[dict]:
    """年の台帳 {役: 表} の 外した の列を持つタブの 外した の字が訳か（中身は読まない＝外した行は計算も検品も読まない）。"""
    形, _ = _台帳の口()
    out = []
    for 役, 表 in (台帳 or {}).items():
        if 役 not in 形.タブたち or 形.外した列 not in 形.見出し(役):
            continue
        for r in _台帳の行たち(形, 役, 表):
            if 訳 := 外した訳の訳(r.get(形.外した列)):
                out.append(_行(形.値の字(r.get("NO")), 形.Driveのタブの名(役), _台帳の行のID(形, 役, r), 形.外した列,
                              r.get(形.外した列), 外した段, 訳))
    return out


def 年の台帳の検品(支給年, 前の年の台帳: dict | None, 新しい台帳: dict) -> list[dict]:
    """年の台帳の引き継ぎ（LLM の流し込み）を 3 つ照らす（§5.1）。台帳は {役: 表（get_values の形か dict の並び）}。
    (a) 前の年の台帳の 支給月 が新しい年の行は、新しい年の台帳に同じ字（型の列・外した の外）で在る
    (b) 新しい年の台帳に前の年の支給月の行が無い
    (c) どちらの年でもない・読めない支給月の行は不合格（前の年の台帳も新しい年の台帳も）
    外した の行は照らさない（訳が在るかは 外した訳の検品）。全部を返す（1 つ目で止めない）。"""
    形, 年の口 = _台帳の口()
    年 = 年の口._年(支給年)
    前の年 = 年 - 1
    名 = {役: 形.Driveのタブの名(役) for 役 in 年の口.台帳のタブ}
    out: list[dict] = []

    def 年を読む(役, r, どの台帳):
        v = 形.値の字(r.get("支給月")).strip()
        if not 年の口.支給月の字.その形か(v, "殻"):
            out.append(_行(形.値の字(r.get("NO")), 名[役], _台帳の行のID(形, 役, r), "支給月", v, 年の段,
                          f"{どの台帳}の行の 支給月 が読めない（YYYY.MM支給）"))
            return None
        return 年の口.支給月の字.読む(v)[0]

    def 字の組(役, r):
        return tuple(形.値の字(r.get(c)).strip() for c in 形.見出し(役) if c != 形.外した列)

    for 役 in 年の口.台帳のタブ:
        新 = [r for r in _台帳の行たち(形, 役, (新しい台帳 or {}).get(役)) if not 形.外したか(r)]
        前 = [r for r in _台帳の行たち(形, 役, (前の年の台帳 or {}).get(役)) if not 形.外したか(r)]
        在る: dict[tuple, int] = {}
        for r in 新:
            y = 年を読む(役, r, f"{年} 年の台帳")
            if y is None:
                continue
            if y == 前の年:
                out.append(_行(形.値の字(r.get("NO")), 名[役], _台帳の行のID(形, 役, r), "支給月", r.get("支給月"), 年の段,
                              f"{年} 年の台帳に前の年（{前の年}）の支給月の行が在る（前の年の台帳に残す）"))
            elif y != 年:
                out.append(_行(形.値の字(r.get("NO")), 名[役], _台帳の行のID(形, 役, r), "支給月", r.get("支給月"), 年の段,
                              f"{年} 年の台帳に {年} 年でも {前の年} 年でもない支給月の行が在る"))
            else:
                k = 字の組(役, r)
                在る[k] = 在る.get(k, 0) + 1
        for r in 前:
            y = 年を読む(役, r, f"{前の年} 年の台帳")
            if y is None or y == 前の年:
                continue
            if y != 年:
                out.append(_行(形.値の字(r.get("NO")), 名[役], _台帳の行のID(形, 役, r), "支給月", r.get("支給月"), 年の段,
                              f"{前の年} 年の台帳に {年} 年でも {前の年} 年でもない支給月の行が在る"))
                continue
            k = 字の組(役, r)
            if 在る.get(k, 0) > 0:
                在る[k] -= 1
            else:
                out.append(_行(形.値の字(r.get("NO")), 名[役], _台帳の行のID(形, 役, r), "支給月", r.get("支給月"), 年の段,
                              f"{前の年} 年の台帳の {年} 年の支給月の行が {年} 年の台帳に同じ字で無い（流し込みで写す）"))
    return out


def 調べの記録の検品(行たち) -> list[dict]:
    """11_調べの記録（Drive の見出しの名の dict の並び・全社の行）を照らす: 行の形（入口/調べの記録.タブを読む＝方法・出所・照らした月・重なり）。
    答えと調べた値の証拠は LLM が値のセルと 1 つの並びで流し込み、ここで照らす（§5）。1 行でも形の外ならタブ全体が読めない
    （月次の関所の照らしが止まる）＝ほかの会社の行の訳も返す。"""
    from 入口 import 調べの記録 as 記録
    from 初期設定 import 型の口
    タブ = 型の口.タブの名(型の口.名("マスタ"), "調べの記録")
    out = []
    頭 = "調べの記録のタブが読めない: "   # 入口/調べの記録._読む の訳の頭（全部の訳を ／ でつなぐ）
    try:
        記録.タブを読む(行たち)
    except ValueError as e:
        字 = str(e)
        どこ = ""
        for 訳 in (字[len(頭):] if 字.startswith(頭) else 字).split("／"):   # 1 行の訳も ／ でつなぐ＝行目は前の訳から受ける
            訳 = 訳.strip()
            if m := re.match(r"(\d+ 行目): ?(.*)", 訳):
                どこ, 訳 = m.group(1), m.group(2)
            out.append(_行("", タブ, どこ, "", "", 記録の段, 訳))
    return out
