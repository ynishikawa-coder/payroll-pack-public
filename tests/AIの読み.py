"""試験の中だけの「AI の読み」: 作り物の原本の字（見出しと行の表・連絡）を、AI が直すのと同じ **決まった形** に直して
入口の 1 本（入口/決まった形.py）へ渡す。本筋には置かない（原本を読むのは本番では AI。ここは作り物の原本を形にする手の代わり）。

印の読み方は AI への頼み（入口/README.md「決まった形」）と同じ: `(手)`＝出所 手書き・`*`＝申請で直した＋印 手で直した・
`!` と `#…`＝要確認・黒塗り／取消＝時刻を入れず備考・1 欄に 2 つの時刻＝出は早い方・退は遅い方＋印 二重打刻。
"""
from __future__ import annotations

import re

from 入口 import 口, 決まった形

_時刻の役 = {"出", "退", "外出", "戻"}
_見出し = {
    "日付": "日", "日": "日", "出勤": "出", "退勤": "退", "出勤時刻": "出", "退勤時刻": "退", "始業": "出", "終業": "退",
    "出": "出", "退": "退", "IN": "出", "OUT": "退", "残業イン": "出", "残業アウト": "退",
    "外出": "外出", "戻り": "戻", "戻": "戻", "休憩": "休憩", "休憩時間": "休憩", "休憩（分）": "休憩",
    "区分": "区分", "勤怠区分": "区分", "勤怠コード": "区分", "勤務区分": "区分", "休暇": "区分",
    "備考": "備考", "摘要": "備考", "氏名": "表記", "名前": "表記", "時間数": "時間数", "合計時間": "時間数",
    "書き足した残業": "書き足した残業", "手書きの残業": "書き足した残業", "残業（手書き）": "書き足した残業", "余白の残業": "書き足した残業",
}
_原本の時間の語 = {"実働": "総労働", "労働時間": "総労働", "実働時間": "総労働", "総労働": "総労働",
               "所定内": "所定内", "深夜": "深夜", "法定休日": "法定休日"}
_手書き = re.compile(r"\(手\)|（手）|手書き")
_合計の語 = ("合計", "小計", "計", "総計")


def _字(v) -> str:
    return str(v if v is not None else "").strip()


def _長さの分(t, 書き方: str = "分") -> int | None:
    """原本の表の時間の長さの字 → 分（原本ごとの書き方を読むのは LLM の役＝この読みの代わりの中だけ。入口・芯は H:MM と 芯/時間の字 だけを読む）。
    `1:30`＝90 はどの書き方でも同じ。数だけの字は `分`＝分／`10進`＝時間（`1.5`＝90 分）／`60進`＝時間と分（`160.30`＝160 時間 30 分）。"""
    s = _字(t).replace("：", ":")
    if not s:
        return None
    m = re.fullmatch(r"(\d+):(\d{2})(?::00)?", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2)) if int(m.group(2)) < 60 else None
    if 書き方 == "60進":
        m = re.fullmatch(r"(\d+)(?:\.(\d{1,2}))?", s)
        if not m or (m.group(2) and int(m.group(2).ljust(2, "0")) >= 60):
            return None
        return int(m.group(1)) * 60 + int((m.group(2) or "0").ljust(2, "0"))
    try:
        v = float(s)
    except ValueError:
        return None
    return round(v * 60) if 書き方 == "10進" else (round(v) if v == int(v) else None)


def _時刻(s: str, 役: str) -> tuple[str, str, list, list, list]:
    """1 つの時刻の欄 → (時刻の字, 出所, 印, 備考, 要確認)。"""
    出所, 印, 備考, 要 = "打刻", [], [], []
    if not s:
        return "", 出所, 印, 備考, 要
    if any(w in s for w in ("黒塗り", "■", "取消")):
        return "", 出所, 印, [f"{役} 黒塗り"], 要
    if s.startswith("#"):
        return "", 出所, 印, [f"{役} {s}"], [f"{役}の欄が式のエラー（{s}）"]
    if "!" in s or "！" in s:
        要.append(f"{役}の欄に打刻エラーの印")
        備考.append(f"{役} !打刻エラー")
        s = s.replace("!", "").replace("！", "").strip()
        if not s:
            return "", 出所, 印, 備考, 要
    if "*" in s or "＊" in s:
        出所 = "申請で直した"
        印.append("手で直した")
        s = s.replace("*", "").replace("＊", "").strip()
    if _手書き.search(s):
        出所 = "手書き"
        備考.append("手書き")
        s = _手書き.sub("", s).strip()
    parts = [p for p in re.split(r"[\s/／,、]+", s) if p]
    if len(parts) > 1 and all(口.分(p) is not None for p in parts):
        ms = [口.分(p) for p in parts]
        印.append("二重打刻")
        備考.append(f"{役} {s}")
        return 口.時刻(min(ms) if 役 in ("出", "外出") else max(ms)), 出所, 印, 備考, 要
    if 口.分(s) is None:
        return "", 出所, 印, [f"{役} {s}"], [f"{役}の時刻「{s}」が読めない"]
    return 口.時刻(口.分(s)), 出所, 印, 備考, 要


def _日の行(見出し: list, 行: list, 読み替え: dict, 時間数の語: str, 書き方: str) -> dict | None:
    """表の 1 行 → 決まった形の日の行（合計の行は None）。"""
    if not 口.行の字(行):
        return {}   # 字の無い行（空白だけ・値の無い欄だけ）は日の行にしない
    d: dict = {}
    出退, 外出, 印, 備考, 要 = [], [], [], [], []
    数 = {"出": 0, "退": 0, "外出": 0, "戻": 0}
    for h, v in zip(見出し, list(行) + [""] * (len(見出し) - len(行))):
        h = _字(h)
        役 = 読み替え.get(h) or _見出し.get(h)
        s = _字(v)
        if 役 == "表記":
            continue   # 名の欄は人を分ける字（表の人 が使う）＝日の行の備考にしない
        if 役 == "日":
            d["日付"] = s
        elif 役 in _時刻の役:
            t, 出所, 印1, 備1, 要1 = _時刻(s, 役)
            印 += 印1
            備考 += 備1
            要 += 要1
            組, 始め, 終わり = (出退, "出", "退") if 役 in ("出", "退") else (外出, "外出", "戻")
            i = 数[役]
            数[役] += 1
            while len(組) <= i:
                組.append({始め: "", 終わり: ""})
            組[i][役] = t
            if 出所 != "打刻":
                組[i][f"{役}の出所"] = 出所
        elif 役 in ("休憩", "区分"):
            if s:
                w = None if 役 == "区分" or ":" in s or not re.fullmatch(r"[\d.]+", s) else _長さの分(s, 書き方)
                d[役] = 口.時刻(w) if w is not None else s   # 表の書き方で長さが決まる時だけ H:MM に直す（決まらない字はそのまま＝入口が要確認）
        elif 役 == "書き足した残業":
            if s:
                t = re.sub(r"^残業", "", _手書き.sub("", s)).strip()
                w = _長さの分(t, "60進") if ":" in t.replace("：", ":") else None
                if w:
                    d["書き足した残業"] = 口.時刻(w)
                else:
                    備考.append(f"書き足した残業 {s}")
                    要.append(f"書き足した残業「{s}」が時間に読めない")
        elif 役 == "備考":
            if s:
                備考.append(s)
        elif 役 == "時間数":
            d["_時間数"] = s
        elif h in _原本の時間の語 and s:
            w = _長さの分(s, "60進")
            w = w if w is not None else 口.分(s)
            if w is None:
                備考.append(f"{h} {s}")
            else:
                d.setdefault("原本の時間", {})[_原本の時間の語[h]] = w
        elif s:
            備考.append(f"{h} {s}")
    if d.get("日付") in _合計の語:
        return None
    if not d.get("日付") and not (出退 or 外出 or 備考 or len(d)):
        return {}
    時の欄 = "_時間数" in d
    時 = d.pop("_時間数", "")
    出退 = [z for z in 出退 if any(z.values())]
    外出 = [z for z in 外出 if any(z.values())]
    if 時の欄 and not 時 and 出退 and not any(k.endswith("出所") for z in 出退 for k in z):   # 手書きの日は印字が無い
        要.append("印字の時間数が無い（退−出 を照らせない）")   # 照らす材料が欠けた日を確認済にしない
    if 時:
        v = _長さの分(時, "60進")
        和 = 0
        for z in 出退:
            a, b = 口.分(z.get("出", "")), 口.分(z.get("退", ""))
            和 = None if a is None or b is None or 和 is None else 和 + (b - a if b > a else b + 1440 - a)
        if v is None or 和 != v:
            要.append(f"印字の時間数「{時}」と 退−出 が合わない")
            備考.append(f"印字 {時}")
        elif 時間数の語:
            d.setdefault("原本の時間", {})[時間数の語] = v
    if 出退:
        d["出退"] = 出退
    if 外出:
        d["外出"] = 外出
    if 印:
        d["印"] = 印
    if 備考:
        d["備考"] = " ".join(備考)
    if 要:
        d["要確認"] = 要
    return d


def 表の人(表: dict, 時間数の語: str = "", 書き方: str = "分") -> list[dict]:
    """見出しと行の表（1 人 1 枚、または 氏名 の欄で何人も）→ 決まった形の 人 の list。"""
    rw = dict(表.get("読み替え") or {})
    見出し = list(表.get("見出し") or [])

    時の欄 = [i for i, h in enumerate(見出し) if (rw.get(_字(h)) or _見出し.get(_字(h))) == "時間数"]

    def 日たち(行たち):
        out, 合計が空 = [], False
        for r in 行たち or []:
            x = _日の行(見出し, r, rw, 時間数の語, 書き方)
            if x is None and 時の欄 and not any(_字(r[i] if i < len(r) else "") for i in 時の欄):
                合計が空 = True   # 合計の行の時間数が無い＝月の和を照らせない
            if x:
                out.append(x)
        if 合計が空:
            for x in out:
                x["要確認"] = [*x.get("要確認", []), "合計の行の時間数が無い（月の和を照らせない）"]
        return out

    名の欄 = next((i for i, h in enumerate(見出し) if (rw.get(_字(h)) or _見出し.get(_字(h))) == "表記"), None)
    if 名の欄 is None:
        p = {"勤怠の表記": 表.get("勤怠の表記", ""), "原本の名前": 表.get("原本の名前", ""), "日": 日たち(表.get("行"))}
        if 表.get("読み2") is not None:
            p["読み2"] = 日たち(表["読み2"])
        for k in ("メモ", "月のメモ"):
            if 表.get(k):
                p[k] = 表[k]
        return [p]
    人, 順, メモ = {}, [], [str(x) for x in 表.get("メモ") or [] if str(x).strip()]
    for r in 表.get("行") or []:
        n = _字(r[名の欄] if 名の欄 < len(r) else "")
        if not n:
            字 = 口.行の字(r)
            if 字:
                メモ.append(字)
            continue
        if n not in 人:
            人[n], 順 = [], 順 + [n]
        人[n].append(r)
    # 誰の事かを決めるのは AI（論点 G）。この作り物の手は、字に表記が出る人・出なければ表の全員のメモとして渡す
    誰の = {k: [n for n in 順 if n and n in k] or list(順) for k in メモ}
    out = []
    for n in 順:
        p = {"勤怠の表記": n, "原本の名前": 表.get("原本の名前", ""), "日": 日たち(人[n])}
        if 表.get("読み2") is not None:
            p["読み2"] = 日たち([r for r in 表["読み2"] if _字(r[名の欄] if 名の欄 < len(r) else "") == n])
        if [k for k in メモ if n in 誰の[k]]:
            p["メモ"] = [k for k in メモ if n in 誰の[k]]
        out.append(p)
    return out


def 連絡の形(連絡たち: list[dict]) -> dict:
    """メール・メモの連絡（1 件 1 つ）→ 決まった形。"""
    人たち, 手当 = [], []
    for c in 連絡たち:
        if c.get("種類") == "手当控除":
            手当.append({k: v for k, v in c.items() if k != "種類"})
            continue
        if c.get("種類") != "勤怠":
            raise ValueError(f"連絡の種類「{c.get('種類')}」はこの口で読まない")
        行 = {"日付": _字(c.get("日付"))}
        if _字(c.get("出")) or _字(c.get("退")):
            行["出退"] = [{"出": _字(c.get("出")), "退": _字(c.get("退"))}]
        for k in ("休憩", "区分", "振替の相手の日", "代休の相手の日", "曖昧", "備考"):
            if c.get(k):
                行[k] = c[k]
        人たち.append({"勤怠の表記": _字(c.get("勤怠の表記")), "原本の名前": c.get("原本の名前", ""), "日": [行]})
    return {"人": 人たち, **({"手当控除": 手当} if 手当 else {})}


# ---- 前の読み口と同じ呼び方（試験を同じ作り物で回すため）----

def Excel出勤簿(表: dict, 文脈) -> 口.結果:
    return 決まった形.読む({"人": 表の人(表)}, 文脈, "Excel出勤簿")


def PDFタイムカード(カードたち: list[dict], 文脈) -> 口.結果:
    return 決まった形.読む({"人": [p for t in カードたち for p in 表の人(t, "出勤から退勤まで")]}, 文脈, "PDFタイムカード")


def 勤怠システムの月報(月報たち: list[dict], 文脈) -> 口.結果:
    return 決まった形.読む({"人": [p for t in 月報たち for p in 表の人(t)]}, 文脈, "勤怠システムの月報")


def メールとメモ(連絡たち: list[dict], 文脈, 項目の辞書: dict | None = None, 単価: dict | None = None) -> 口.結果:
    return 決まった形.読む(連絡の形(連絡たち), 文脈, "メールとメモ", 項目の辞書=項目の辞書, 単価=単価)


def 手当控除の一覧(行たち: list[dict], 文脈, 原本の名前: str, 項目の辞書: dict, 単価: dict | None = None) -> 口.結果:
    return 決まった形.読む({"手当控除": 行たち}, 文脈, "メールとメモ", 原本の名前, 項目の辞書, 単価)


_形にする = {
    "Excel出勤簿": lambda v: {"人": 表の人(v)},
    "PDFタイムカード": lambda v: {"人": [p for t in v for p in 表の人(t, "出勤から退勤まで")]},
    "勤怠システムの月報": lambda v: {"人": [p for t in v for p in 表の人(t)]},
    "メールとメモ": 連絡の形,
}


def 原本(種別: str, 値, **引数) -> dict:
    """月次の 入口を読む に渡す 1 つの原本（AI が決まった形に直した後の物）。"""
    if 種別 == "手当控除の一覧":
        return {"値": {"手当控除": 値}, "原本の種別": "メールとメモ", "引数": 引数}
    return {"値": _形にする[種別](値), "原本の種別": 種別, **({"引数": 引数} if 引数 else {})}
