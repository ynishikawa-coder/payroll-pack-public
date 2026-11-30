"""型の正本（型.json・項目.json・雛形/）を読む口。始める道具・殻はここから今の型を引く。

  python3 初期設定/型の口.py 見出し      # 全部のシート×タブの見出しの並び（JSON）
  python3 初期設定/型の口.py md          # md の雛形の見出しの並び（JSON）
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:   # 支給月の字の正本（芯/支給月の字.py）を読む
    sys.path.insert(0, str(ここ.parent))
from 芯 import 支給月の字  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)


def 型() -> dict:
    return json.loads((ここ / "型.json").read_text(encoding="utf-8"))


def 版() -> int:
    return 型()["版"]


def 項目たち() -> list[dict]:
    """項目.json の項目。芯/設定の表.json に字の見当を持つ名の `既定` は表の見当から引く（既定と見当の正本は表の 1 か所＝計算
    〔芯/設定.py〕が読む側。問い〔設問・未決の仕分け〕はここから引く）。"""
    from 芯 import 設定   # 層: 初期設定 → 芯 の向き
    return 既定を表から入れる(json.loads((ここ / "項目.json").read_text(encoding="utf-8"))["項目"], 設定.表())


def 既定を表から入れる(並び: list[dict], 表: dict) -> list[dict]:
    """表の見当が字の名は `既定` をその字にする。見当が無い・字でない（組の dict）名は項目.json の既定のまま。
    表に字の見当がある名に項目.json が既定を書いていたら止まる（写しを 2 か所に持たない）。"""
    out = []
    for it in 並び:
        見 = (表.get(it["項目"]) or {}).get("見当")
        if isinstance(見, str):
            if it.get("既定") is not None:
                raise ValueError(f"項目.json の「{it['項目']}」に既定 {it['既定']!r} がある"
                                 "（既定の正本は 芯/設定の表.json の 見当。項目.json の既定を null にする）")
            it = {**it, "既定": 見}
        out.append(it)
    return out


def 項目(名: str) -> dict:
    for it in 項目たち():
        if it["項目"] == 名:
            return it
    raise KeyError(名)


def 列になる項目(段: str, 辞書: list[dict] | None = None) -> list[dict]:
    """その段に置ける 1 つの値の項目（仕組みだけの項目・行の束・優先 B を除く）を辞書の順に。
    辞書を渡せばその辞書から、無ければ 初期設定/項目.json から。"""
    return [it for it in (項目たち() if 辞書 is None else 辞書)
            if 段 in it["段"] and "置く所" not in it and not it.get("優先B")]


def タブの列(t: dict, 辞書: list[dict] | None = None) -> list[dict]:
    """型.json のタブ 1 つ → 列の名と意味の並び（「列」の後ろに「項目の列」を広げる）。列を広げる決まりはここ 1 か所。"""
    out = [dict(c) for c in t.get("列", [])]
    if t.get("項目の列"):
        out += [{"名": it["項目"], "意味": it.get("意味", "")} for it in 列になる項目(t["項目の列"], 辞書)]
    return out


def タブ(シート: str, タブ名: str) -> dict:
    for s in 型()["シート"]:
        if s["シート"] == シート:
            for t in s["タブ"]:
                if t["タブ"] == タブ名:
                    return t
    raise KeyError(f"{シート}/{タブ名}")


def 列(シート: str, タブ名: str) -> list[dict]:
    """列の名と意味の並び（項目の列を広げた後）。"""
    return タブの列(タブ(シート, タブ名))


def 見出し(シート: str, タブ名: str) -> list[str]:
    return [c["名"] for c in 列(シート, タブ名)]


def 要る列(シート: str, タブ名: str, *, 絞った後: bool = False) -> list[str]:
    """タブの「要る列」（道具の内の名）＝在る表の見出しに無ければ書かず読まずに止める列。正本は型.json のタブの「要る列」1 か所
    （書く口の照らし・読む口〔社保.徴収の月・段の解決.解く〕はここから引く）。絞った後＝顧客IDで絞った後の行（殻が 1 社の行だけ
    渡す・会社の列を持たない）を読む口のため、シートの会社の列（顧客IDで絞る シートの「会社」）を除く。"""
    out = list(タブ(シート, タブ名).get("要る列") or [])
    if 絞った後 and next(s for s in 型()["シート"] if s["シート"] == シート).get("顧客IDで絞る"):
        out = [c for c in out if c != "会社"]
    return out


def 列の名たち(シート: str, 内の名: str) -> tuple[str, ...]:
    """道具の内の列の名 → 表の見出しに来てよい名（内の名と、シートが読み替えるなら Drive の名）。"""
    d = Driveの列の読み替え(シート).get(内の名)
    return (内の名,) if not d or d == 内の名 else (内の名, d)


def 要る列の欠け(シート: str, タブ名: str, 頭, *, 絞った後: bool = False) -> list[str]:
    """表の見出し 頭 に無い要る列（内の名・Drive の名のどちらで在ってもよい）の並び。空なら形は足りる。"""
    在る = {_字(c) for c in (頭 or [])}
    return [c for c in 要る列(シート, タブ名, 絞った後=絞った後) if not any(n in 在る for n in 列の名たち(シート, c))]


def 全部の見出し() -> dict[str, list[str]]:
    return {f'{s["シート"]}/{t["タブ"]}': 見出し(s["シート"], t["タブ"]) for s in 型()["シート"] for t in s["タブ"]}


def 雛形(名: str) -> str:
    for m in 型()["md の雛形"]:
        if m["名"] == 名:
            return (ここ / m["雛形"]).read_text(encoding="utf-8")
    raise KeyError(名)


def md_の見出し(名: str) -> list[str]:
    return [l for l in 雛形(名).splitlines() if l.startswith("#")]


def 全部の_md_の見出し() -> dict[str, list[str]]:
    return {m["名"]: md_の見出し(m["名"]) for m in 型()["md の雛形"]}


def 見出しの違い(シート: str, タブ名: str, 今の見出し: list[str]) -> list[str]:
    """Drive のシートの 1 行目と型の見出しを照らし、違いを 1 行ずつ返す（無ければ []）。"""
    型の = 見出し(シート, タブ名)
    if 今の見出し == 型の:
        return []
    out = [f"無い列: {c}" for c in 型の if c not in 今の見出し]
    out += [f"型に無い列: {c}" for c in 今の見出し if c not in 型の]
    if not out:
        out.append("列の並びが型と違う")
    return out


# ── 勤怠の行の 原本の種別（正本は 型.json の「原本の種別」） ─────────
# 入口（入口/口.py）・台帳の形（月次/台帳の形.py の _原本の在り処）・殻の照らし（月次/台帳へ書く.py）はここから読み、種別の値を写さない。

def 原本の種別たち() -> dict[str, str]:
    """{原本の種別: 種類}。種類は ファイル（1_届いた物 の file＝原本の名前と在り処が要る）か 所定どおり（file が無い＝出所はマスタの所定）。"""
    return dict(型()["原本の種別"]["種類"])


def 原本の種類(種別: str) -> str:
    """原本の種別 → 種類（ファイル／所定どおり）。型に無い種別は KeyError（黙って通さない）。"""
    種類たち = 原本の種別たち()
    if 種別 not in 種類たち:
        raise KeyError(f"原本の種別「{種別}」は型に無い（{'・'.join(種類たち)} のどれか）")
    return 種類たち[種別]


# ── Drive の木と名の形（正本は 型.json の「木」「名の形」・シートの「役」・md の雛形の「役」） ─────────
# 道具はフォルダ・シート・md の名を直に書かず、役の名でここから引く（直に書いた名は試験が拒む）。

def 木() -> dict:
    return 型()["木"]


def シートの型(役: str) -> dict:
    """役（マスタ・台帳・質問と回答・事務所の設定）→ 型.json のシート 1 つ。"""
    for s in 型()["シート"]:
        if s.get("役") == 役:
            return s
    raise KeyError(f"型.json に役 {役} のシートが無い")


def 名(役: str) -> str:
    """役 → Drive の名（木の名・シートの名・md の名。木の道（例 会社の根）は / でつなぐ）。無い役は KeyError。"""
    t = 型()
    if 役 in t["木"]["名"]:
        return t["木"]["名"][役]
    if isinstance(t["木"].get(役), list) and all(isinstance(x, str) for x in t["木"][役]) and 役 == "会社の根":
        return "/".join(名(x) for x in t["木"][役])
    for s in t["シート"]:
        if s.get("役") == 役:
            return s["シート"]
    for m in t["md の雛形"]:
        if m.get("役") == 役:
            return m["名"]
    raise KeyError(f"型.json の木に役 {役} が無い")


def 道(*役たち: str) -> str:
    """役の並び → / でつないだ道（例 道("会社の根", "確認事項") → 10_会社/<組>/8_確認事項）。
    空の名（事務所＝事務所の根そのもの）は飛ばす（道("事務所", "事務所の設定") → 事務所の設定）。"""
    return "/".join(n for n in (名(x) for x in 役たち) if n)


def Driveの名(役: str) -> str:
    """役 → Drive に在る本・フォルダの名。シートは「名」（無ければ「シート」）、ほかは 名() と同じ。
    名() が返すシートの名（例 2_マスタ）は道具の内の名と反映先の字で、Drive の本の名（例 マスタ）と違う事がある。"""
    for s in 型()["シート"]:
        if s.get("役") == 役:
            return s.get("名") or s["シート"]
    return 名(役)


def タブの名(シート: str, タブ名: str) -> str:
    """シートの名とタブの役の名 → Drive のタブの名（型.json のタブの「名」・無ければ「タブ」）。"""
    t = タブ(シート, タブ名)
    return t.get("名") or t["タブ"]


def タブの本(シート: str, タブ名: str) -> str:
    """そのタブが在る Drive の本の名（タブの「本」・無ければシートの Drive の名）。"""
    t = タブ(シート, タブ名)
    if t.get("本"):
        return t["本"]
    for s in 型()["シート"]:
        if s["シート"] == シート:
            return s.get("名") or s["シート"]
    raise KeyError(シート)


def Driveの列の読み替え(シート: str) -> dict[str, str]:
    """シートの 道具の内の列の名 → Drive の列の名（例 マスタ: 会社→顧客ID・NO→社員ID）。無いシートは空。"""
    for s in 型()["シート"]:
        if s["シート"] == シート:
            return dict(s.get("Drive の列の名") or {})
    raise KeyError(シート)


def Driveの見出し(シート: str, タブ名: str) -> list[str]:
    """Drive のタブの見出しの並び（道具の内の見出しを Drive の列の名へ読み替えた物）。"""
    換 = Driveの列の読み替え(シート)
    return [換.get(c, c) for c in 見出し(シート, タブ名)]


# --- 反映先（質問と回答の型の列 `反映先`）の字の組み方と読み方の正本。問いを作る側（月次の例の問い）も、答えの行を照らす側
#   （月次/例の確かめ.py の 出所の行・初期設定/設問.py の 閉じる の md の節）もここから引く（字を写さない・自前で割らない）。
#   `2_マスタ/<タブ>/<項目>`（マスタの項目）／`<md の名>#<見出し>`（md の節）。1 つの列に 、 で並べてよい
反映先の区切り = re.compile(r"[、,]")
段のタブ = {"会社": "会社", "勤務の型": "勤務の型", "人": "社員"}   # 項目.json の 段 → 2_マスタ のタブ（事務所は 2_マスタ に無い）
# 会社の決まりの先のタブ（確認ページの前半＝会社の決まり。人の事実は 社員・人ごとの支給控除）。名は型.json のタブ（試験が照らす）
決まりのタブ = ("会社", "勤務の型", "支給控除の項目")
# 段の 1 行を決める列（会社の段は 1 行に 1 項目の表＝列で行を決めない）。段の表を読む側・答えを書き戻す側・照らす側はここから引く
段の鍵 = {"勤務の型": "型の名", "人": "NO"}


def 段の行の鍵(タブ: str) -> str | None:
    """2_マスタ のタブ → その段の 1 行を決める列の内の名（勤務の型 → 型の名・社員 → NO）。段の表でない（会社・ほか）は None。"""
    return next((段の鍵[d] for d, t in 段のタブ.items() if t == タブ and d in 段の鍵), None)


def 列の指す段の表(タブ: str, 列: str) -> tuple[str, str] | None:
    """段の表の列が別の段の行の名を持つ列か（社員/勤務の型 → (勤務の型, 型の名)）→ (指す先のタブ, その行の鍵) か None。
    この列の値は芯の形でなく、指す先の表（この会社の行）に在る名かで照らす。"""
    if 段の行の鍵(タブ) is None or 列 not in 段の鍵 or 段のタブ.get(列) in (None, タブ):
        return None
    return 段のタブ[列], 段の鍵[列]


def マスタのタブたち() -> tuple[str, ...]:
    """反映先に書いてよい 2_マスタ のタブの名（型.json の役 マスタ のシートのタブ）。ほかのタブ・空のタブは指す先にしない。"""
    return tuple(t["タブ"] for t in シートの型("マスタ")["タブ"])


def マスタの反映先(タブ: str, 項目: str = "") -> str:
    """→ `2_マスタ/<タブ>/<項目>`（項目が空ならタブまで `2_マスタ/<タブ>`）。型に無いタブは組まない。"""
    if タブ not in マスタのタブたち():
        raise ValueError(f"{名('マスタ')} にタブ {タブ!r} は無い（型.json のタブ: {'・'.join(マスタのタブたち())}）")
    return f"{名('マスタ')}/{タブ}/{項目}" if 項目 else f"{名('マスタ')}/{タブ}"


def 段の反映先(段: str, 項目: str = "") -> str:
    """項目.json の 段（会社・勤務の型・人）→ その段のタブの `2_マスタ/<タブ>/<項目>`。2_マスタ に無い段（事務所）は KeyError。"""
    return マスタの反映先(段のタブ[段], 項目)


def 置く所のタブ(it: dict) -> str | None:
    """項目.json の 1 項目の 置く所 が 2_マスタ のタブ（`2_マスタ「<タブ>」…`）を指せばそのタブ、指さなければ None。
    置く所を持つ項目は段のタブ（社員・会社・勤務の型）の列でなく、そこに書いたタブ（人ごとの支給控除・支給控除の項目）に置く
    ＝答えの先を組む口（設問・項目の反映先たち）はどれもこれで引く（段から組んで別のタブを指さない）。"""
    m = re.match(rf"{re.escape(名('マスタ'))}「([^」]+)」", str(it.get("置く所") or ""))
    return m.group(1) if m and m.group(1) in マスタのタブたち() else None


def 項目の反映先たち(項目名: str) -> list[str]:
    """マスタの項目の名 → その項目を置けるタブごとの `2_マスタ/<タブ>/<項目>`（項目.json の 段 の順・2_マスタ に無い段は除く）。
    置く所が 2_マスタ のタブを指す項目はそのタブ 1 つ（`置く所のタブ`）。項目.json に無い名は []（指す先を作らない）。"""
    try:
        it = 項目(項目名)
    except KeyError:
        return []
    if タブ := 置く所のタブ(it):
        return [マスタの反映先(タブ, 項目名)]
    return [マスタの反映先(段のタブ[d], 項目名) for d in it["段"] if d in 段のタブ]


def 見出しの字(字) -> str:
    """md の見出しを比べる字のそろえの正本: NFKC（全角の括弧・英数・空白を半角へ）・空白の並びを 1 つ・前後の空白を外す。
    反映先を組む口（md_の節の反映先）・読む口（反映先を読む の md の片の 乙）・節を引く口（設問.md_の節）・例の鍵（月次/例の確かめ）は
    どれもこれを通す（同じ見出しを片方だけそろえて取り違えない）。"""
    import unicodedata
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", _字(字))).strip()


def 見出しの区切りの訳(見出し) -> str:
    """見出しが反映先の区切り（、 か ,。そろえた後の字で見る＝全角の ， も）を含めば訳、含まなければ ""。
    区切りを含む見出しは反映先に書くと読む口が 2 片に割る＝その節を指せない。組む口は組まず、例の確かめは例を止めてこの訳を出す。"""
    見 = 見出しの字(見出し)
    if 反映先の区切り.search(見):
        return (f"見出し「{見}」に反映先の区切りの字（、 か ,）がある＝反映先 `<md の名>#<見出し>` が 2 つに割れてその節を指せない"
                "（見出しの 、 , を空白に替える。・ は答えの字を割る所があるので勧めない）")
    return ""


def md_の節の反映先(mdの名: str, 見出し: str) -> str:
    """md の名（例 給与のルール.md）と見出し → `<md の名>#<そろえた見出し>`（そろえは `見出しの字`）。見出しの空は組まない
    （`#` の無い反映先は、どの節を指すかを照らす側が読めない）。区切りを含む見出しも組まない（`見出しの区切りの訳`）。"""
    見出し = 見出しの字(見出し)
    if not 見出し:
        raise ValueError(f"{mdの名} の反映先に見出しが無い（`#<見出し>` の無い反映先は組まない）")
    if 訳 := 見出しの区切りの訳(見出し):
        raise ValueError(f"{mdの名} の反映先を組まない: {訳}")
    return f"{mdの名}#{見出し}"


def md_の反映先(mdの役: str, 見出し: str) -> str:
    """mdの役（例 給与のルール）と見出し → `<md の名>#<見出し>`（例 `給与のルール.md#<見出し>`＝設問.閉じる が md の本文を
    引く名と同じ）。"""
    return md_の節の反映先(名(mdの役), 見出し)


class 反映先の片(NamedTuple):
    """反映先の字を区切りで分けた 1 片。
    種: "md"（`#` を含むか `.md` で終わる）／"マスタ"（`2_マスタ/<型に在るタブ>[/<項目>]`）／"知らないタブ"（`2_マスタ` で始まるが
    タブが型に無い・空＝指す先にしない）／"外"（どれでもない＝台帳・原本などは呼ぶ側が字で見る）。
    md: 甲＝書いたままの md の名（置き場の道つきもそのまま）・乙＝`見出しの字` でそろえた見出し（`#` が無ければ None）。
    マスタ・知らないタブ: 甲＝タブ・乙＝項目（無ければ ""）。"""
    字: str
    種: str
    甲: str
    乙: str | None

    @property
    def md_の名(self) -> str:
        """md の名の置き場の道を外した物（例 `1_決まり/給与のルール.md` → `給与のルール.md`）。"""
        return self.甲.rsplit("/", 1)[-1]


def 反映先を読む(字, *, 揃える: bool = False) -> list[反映先の片]:
    """反映先の字（、 か , で並べた物）→ 片の並び（空の片は返さない）。揃える＝NFKC でそろえてから読む。"""
    import unicodedata
    w0 = _字(字)
    if 揃える:
        w0 = unicodedata.normalize("NFKC", w0)
    out = []
    for w in 反映先の区切り.split(w0):
        w = w.strip()
        if not w:
            continue
        if "#" in w or w.endswith(".md"):
            md, 印, 見 = w.partition("#")
            out.append(反映先の片(w, "md", md.strip(), 見出しの字(見) if 印 else None))   # 見出しのそろえの正本
            continue
        道 = w.split("/")
        if 道[0].strip() != 名("マスタ"):
            out.append(反映先の片(w, "外", "", None))
            continue
        タブ = 道[1].strip() if len(道) > 1 else ""
        項目名 = "/".join(道[2:]).strip()
        out.append(反映先の片(w, "マスタ" if タブ in マスタのタブたち() else "知らないタブ", タブ, 項目名))
    return out


def 振り分けの先たち(字) -> list[dict]:
    """反映先の字（`2_マスタ/<タブ>/<項目>`・`給与のルール.md#<見出し>` を 、 で並べた物）→ 質問と回答 の振り分け（答えの書き戻しが
    読む 5 種の形）の {反映先, 何を}（`マスタ/<タブ>`＋列・`給与のルール.md`／`作業のルール.md`＋見出し）。問いの行の 反映先 と
    振り分けの 反映先 は形が違う（`2_マスタ/…` は振り分けに書かない＝書き戻しは 知らない で止める）ので、問いを作る側が振り分けを
    組む時はどれもここを通す（月次の例の問い・有給の始めの日の問い）。5 種に直せない片は返さない（指す先を作らない）。"""
    out = []
    for x in 反映先を読む(字):
        if x.種 == "マスタ" and x.乙:
            out.append({"反映先": f"{Driveの名('マスタ')}/{x.甲}", "何を": x.乙})
        elif x.種 == "md" and x.乙:
            md = x.甲.rsplit("/", 1)[-1]
            if md in ("給与のルール.md", "作業のルール.md"):
                out.append({"反映先": md, "何を": x.乙})
    return list({(d["反映先"], d["何を"]): d for d in out}.values())


def 反映先の字たち(字, *, 揃える: bool = False) -> list[str]:
    """反映先の字 → 片の字の並び（区切りで分け、空白を外し、空の片を除く）。"""
    return [片.字 for 片 in 反映先を読む(字, 揃える=揃える)]


def 反映先をつなぐ(*字たち) -> str:
    """反映先の字（1 つでも並べた物でもよい）を区切り 、 で 1 つにつなぐ（同じ片は 1 つ・空は除く・順は最初に出た順）。"""
    return "、".join(dict.fromkeys(w for x in 字たち for w in 反映先の字たち(x)))


def 会社の決まりの先か(片: 反映先の片) -> bool:
    """片が会社の決まりの先か（`決まりのタブ` のマスタのタブか 給与のルール.md）。人の事実の先・台帳・原本は False。"""
    if 片.種 == "マスタ":
        return 片.甲 in 決まりのタブ
    return 片.種 == "md" and 片.甲 == 名("給与のルール")


def 物たち(鍵: str) -> tuple[str, ...]:
    """木の物の並び（事務所の物・会社の根の物・決まりの物・確認事項の物・月の物）→ 名の並び。"""
    return tuple(Driveの名(x) for x in 木()[鍵])


def 置き場の物() -> tuple[str, ...]:
    """事務所の設定「置き場」タブの列「物」に書ける字（会社の根 は字のまま・ほかは木の名）。"""
    return tuple(x if x == "会社の根" else 名(x) for x in 木()["置き場の物"])


def 置き場の物の名か(x: str) -> bool:
    """事務所の設定「置き場」タブの列「物」に書ける字か。台帳だけは年ごとの名（`台帳_<YYYY>`）で、型の字 `台帳_<支給年>` は書けない
    （1 つの (顧客ID, 物) に 1 行＝年ごとに行を持つ）。前の形の字（組の根 など）は型に無い＝False。"""
    台帳の型 = 台帳の名()
    return 台帳の名か(x) or (x != 台帳の型 and x in 置き場の物())


def 顧客IDの列() -> str:
    """会社を引く鍵の列の名（事務所の設定「会社の一覧」「置き場」の頭の列）。正本は 型.json の両タブの列＝ここで照らして返す。"""
    名 = "顧客ID"
    for タブ名 in ("会社の一覧", "置き場"):
        if 見出し("事務所の設定", タブ名)[:1] != [名]:
            raise ValueError(f"型.json の 事務所の設定/{タブ名} の頭の列が {名} でない")
    return 名


def _字(v) -> str:
    return str(v if v is not None else "").strip()


def 登録の表を読む(格子, タブ名: str) -> tuple[list[dict], list[str]]:
    """事務所の設定のタブの格子 → ([{列: 値, "_行": 行目}], 型の列で見出しに無い物)。空の行は外す。"""
    格子 = list(格子 or [])
    if not 格子:
        return [], []
    h = [_字(x) for x in 格子[0]]
    欠け = [c for c in 見出し("事務所の設定", タブ名) if c not in h]
    行たち = []
    for n, r in enumerate(格子[1:], 2):
        if not any(_字(v) for v in r):
            continue
        行たち.append({**{c: _字(r[i]) if i < len(r) else "" for i, c in enumerate(h) if c}, "_行": n})
    return 行たち, 欠け


def 置き場の登録の赤(置き場, 会社の一覧=None) -> list[tuple[str, str]]:
    """事務所の設定「置き場」（と「会社の一覧」）の格子を登録の決まり（Drive の型 §1・§8）で照らす → [(タブ, 訳)]（空＝緑）。
    赤: 物の名が型に無い（台帳は 台帳_<YYYY>・前の形の 組の根 も型に無い）／顧客ID・組・ID が空／(顧客ID, 物) の重なり（同じ ID でも）／
    会社の一覧に無い顧客ID／会社の一覧と組・呼び名が違う／会社の一覧の顧客ID・組 の空・顧客ID の重なり・同じ呼び名が 2 行。
    会社の一覧（格子）を渡さない時は一覧との照らしだけを飛ばす。見出しに型の列が無いタブは、その列の照らしをせず見出しの赤だけを返す
    管理表.置き場の登録を移す（移した表を書く前）がこの 1 か所で照らす。"""
    鍵 = 顧客IDの列()
    out = []
    行たち, 欠け = 登録の表を読む(置き場, "置き場")
    if 欠け:
        return [("置き場", f"見出しに {'・'.join(欠け)} が無い")]
    一覧 = None
    if 会社の一覧 is not None:
        一覧の行, 一覧の欠け = 登録の表を読む(会社の一覧, "会社の一覧")
        if 一覧の欠け:
            out.append(("会社の一覧", f"見出しに {'・'.join(一覧の欠け)} が無い"))
        else:
            一覧 = {}
            呼び名 = {}
            for r in 一覧の行:
                if not r["組"]:
                    out.append(("会社の一覧", f"{r['_行']} 行目（会社「{r['会社']}」）: 組 が空"))
                if not r[鍵]:
                    out.append(("会社の一覧", f"{r['_行']} 行目（会社「{r['会社']}」）: {鍵} が空"))
                    continue
                if _社字(r[鍵]) in 一覧:   # 照らし字で同じ顧客ID＝読む所では同じ会社になる
                    out.append(("会社の一覧", f"{r['_行']} 行目: {鍵}「{r[鍵]}」が {一覧[_社字(r[鍵])]['_行']} 行目と重なる（1 つの{鍵}に 1 行）"))
                    continue
                一覧[_社字(r[鍵])] = r
                if _社字(r["会社"]) in 呼び名:   # 照らし字で同じ呼び名＝絞る所では同じ会社になる
                    out.append(("会社の一覧", f"{r['_行']} 行目: 会社の呼び名「{r['会社']}」が {呼び名[_社字(r['会社'])]} 行目と重なる（呼び名から{鍵}が 1 つに決まらない）"))
                呼び名.setdefault(_社字(r["会社"]), r["_行"])
    見た = {}
    for r in 行たち:
        n = r["_行"]
        if not 置き場の物の名か(r["物"]):
            out.append(("置き場", f"{n} 行目: 物「{r['物']}」は型に無い名（木.置き場の物・台帳は 台帳_<YYYY> の年ごとの行）"))
        if not r[鍵]:
            out.append(("置き場", f"{n} 行目（会社「{r['会社']}」・物「{r['物']}」）: {鍵} が空"))
        if not r["組"]:
            out.append(("置き場", f"{n} 行目（{鍵}「{r[鍵]}」・物「{r['物']}」）: 組 が空"))
        if not r["ID"]:
            out.append(("置き場", f"{n} 行目（{鍵}「{r[鍵]}」・物「{r['物']}」）: ID が空"))
        if r[鍵]:
            k = (_社字(r[鍵]), r["物"])   # 照らし字で同じ顧客ID＝読む所では同じ会社の置き場になる
            if k in 見た:
                out.append(("置き場", f"{n} 行目: ({鍵}「{r[鍵]}」, 物「{r['物']}」) が {見た[k]['_行']} 行目と重なる"
                                    f"（{'同じ ID でも' if 見た[k]['ID'] == r['ID'] else '違う ID'}・1 つの ({鍵}, 物) に 1 行）"))
            else:
                見た[k] = r
            if 一覧 is not None:
                c = 一覧.get(_社字(r[鍵]))
                if c is None:
                    out.append(("置き場", f"{n} 行目: {鍵}「{r[鍵]}」は会社の一覧に無い"))
                else:
                    if c["組"] != r["組"]:
                        out.append(("置き場", f"{n} 行目（{鍵}「{r[鍵]}」）: 組「{r['組']}」が会社の一覧の組「{c['組']}」と違う"))
                    if _社字(c["会社"]) != _社字(r["会社"]):
                        out.append(("置き場", f"{n} 行目（{鍵}「{r[鍵]}」）: 会社「{r['会社']}」が会社の一覧の呼び名「{c['会社']}」と違う"))
    return out


def 組の印() -> str:
    return 名("組")


def 台帳の名(年: int | str | None = None) -> str:
    """年の台帳の名（型の名は `台帳_<支給年>`・年を渡せばその年の名）。"""
    n = 名("台帳")
    return n if 年 is None else n.replace("<支給年>", str(年))


def 台帳の名か(x: str) -> bool:
    頭, _, 尾 = 名("台帳").partition("<支給年>")
    return re.fullmatch(re.escape(頭) + r"\d{4}" + re.escape(尾), x) is not None


def 名の形(鍵: str) -> dict:
    """名の形（月・台帳・出す物・確認事項）→ {形, 支給月の字?, …}。"""
    return 型()["名の形"][鍵]


def 出す物たち() -> tuple[str, ...]:
    return tuple(名の形("出す物")["物"])


def 確認事項の置き場の表() -> dict[str, tuple[str, str]]:
    """確認事項のページの置き場と前の版の置き場 → {"<組>": (置き場/, 前の版/), "事務所": (…)}（フォルダは / で終わる）。"""
    return {k: (道(*v["置き場"]) + "/", 道(*v["前の版"]) + "/") for k, v in 木()["確認事項の置き場"].items()}


# ── 問いの元の表（窓が設問へ渡す問いの JSON）の列と 見当の拠り所 の頭 ─────────────────
def 問いの元の列(列名: str) -> dict:
    """問いの元の表（窓が設問へ渡す問いの JSON）の列の型。正本は 型.json の 問いの元の表（質問と回答の表には持たない）。"""
    for c in 型()["問いの元の表"]["列"]:
        if c["名"] == 列名:
            return c
    raise KeyError(f"問いの元の表 の {列名}")


def 拠り所の頭たち() -> dict[str, bool]:
    """見当の拠り所 の頭 → 見込みか（担当者へ見込みとして見せてよいか）。正本は 型.json の 問いの元の表 の 頭。"""
    return {h["頭"]: bool(h["見込み"]) for h in 問いの元の列("見当の拠り所")["頭"]}


def 拠り所の頭(字) -> str | None:
    """見当の拠り所 の字（頭 か 頭（中身））→ 頭。空は 既定 の頭。型に無い頭は None。"""
    w = str(字 if 字 is not None else "").strip()
    if not w:
        return 問いの元の列("見当の拠り所")["既定"]
    頭 = w.split("（", 1)[0] if w.endswith("）") and "（" in w else w
    return 頭 if 頭 in 拠り所の頭たち() else None


def 見込みの拠り所か(字) -> bool:
    """見込みを担当者へ見せてよい拠り所か。型に無い頭は見せない（見込みと読まない）。"""
    頭 = 拠り所の頭(字)
    return 頭 is not None and 拠り所の頭たち()[頭]


def 拠り所に直す(字, 頭: str = "既定") -> str:
    """型の頭で始まらない拠り所の字（芯・入口の理由の文）→ 頭（字）。型の頭で始まる字と空はそのまま。
    頭は型の頭のどれか（既定は 既定＝見込みでない＝見せない）。"""
    if 頭 not in 拠り所の頭たち():
        raise ValueError(f"見当の拠り所 の頭 {頭!r} は型に無い（{'・'.join(拠り所の頭たち())}）")
    w = str(字 if 字 is not None else "").strip()
    return w if not w or 拠り所の頭(w) is not None else f"{頭}（{w}）"


def 反映済みを読む(v) -> bool:
    """反映済み の欄の字 → 済 なら True・ほかは False（済 のほかの書き方は読まない＝済と読まず開いたまま）。
    済 の字の正本は 3_振り分け の 反映済み の選べる値（空でない 1 つ）。"""
    済 = next(x for c in タブ(名("質問と回答"), "振り分け")["列"] if c["名"] == "反映済み" for x in c["選べる値"] if x)
    return str(v if v is not None else "").strip() == 済


def 格子を行へ(表) -> list[dict]:
    """列名の dict の並びか、get_values の形（1 行目が見出しの格子）を dict の並びに（読み方の正本・段の解決.行たち もこれを呼ぶ）。"""
    表 = list(表 or [])
    if 表 and isinstance(表[0], (list, tuple)):
        見出し = [str(c) for c in 表[0]]
        return [{c: (r[i] if i < len(r) else "") for i, c in enumerate(見出し)} for r in 表[1:]]
    return [dict(r) for r in 表]


# ── 書き方（台帳・マスタ・出力・管理表へ値を書く時の 1 か所） ─────────────
# 書く手順の 書き方: 字のまま＝Sheets の valueInputOption=RAW（字を数・日付・時刻・式に読ませない）。
# 殻の書く口に RAW を選ぶ所が無く、いつも入力扱い（USER_ENTERED）になる時は、`入力扱いでも字のまま` で字の頭に ' を付けて渡す
# （入力扱いの ' は「字として入れる」の印で、セルの値に残らない＝RAW で書いた時と同じ値になる）。
字のまま = "RAW"
入力扱い = "USER_ENTERED"


def 入力扱いでも字のまま(格子) -> list:
    """値の格子（行の並び）→ 入力扱いの書く口で書いても RAW と同じ値になる格子。空でない字の頭に ' を付ける（数〔int・Decimal〕は数のまま）。
    行は並び（値を書く の格子）か名の行（行を足す の {列の名: 値}＝名はそのまま・値に印を付ける）。"""
    def 印(v):
        return ("'" + v) if isinstance(v, str) and v != "" else v
    return [{k: 印(v) for k, v in 行.items()} if isinstance(行, dict) else [印(v) for v in 行] for 行 in 格子 or ()]


def 入力扱いの手順(手順たち) -> list[dict]:
    """書く手順（`値を書く`・`行を足す` の 書き方＝RAW）→ 入力扱いの書く口へ当てる手順（値の字の頭に '・書き方＝USER_ENTERED）。
    ほかの手順（file を移す・タブを足す など）はそのまま。"""
    out = []
    for x in 手順たち or ():
        if isinstance(x, dict) and x.get("書き方") == 字のまま and isinstance(x.get("値"), list):
            x = {**x, "値": 入力扱いでも字のまま(x["値"]), "書き方": 入力扱い}
        out.append(x)
    return out


def 名つきの木() -> dict:
    """人が読む木（文書が写さず指す物）: 事務所の根・会社の根・月の置き場の名の並びと、名の形・確認事項の置き場。どれも 型.json から組む。"""
    月 = 名の形("月")["形"]
    return {
        "事務所の根": {"（根の直下）": [Driveの名(x) for x in 木()["事務所の物"]], 道("会社の根"): "会社の根"},
        "会社の根": {道("会社の根"): [台帳の名() if x == "台帳" else 名(x) for x in 木()["会社の根の物"]]},
        "月の置き場": {f"{道('会社の根', '月ごと')}/{月}": list(物たち("月の物"))},
        "決まりの置き場": {道("会社の根", "決まり"): list(物たち("決まりの物"))},
        "確認事項の物": {道("会社の根", "確認事項"): list(物たち("確認事項の物"))},
        "確認事項の置き場": {k: {"置き場": v[0], "前の版": v[1]} for k, v in 確認事項の置き場の表().items()},
        "名の形": {k: v.get("形") for k, v in 型()["名の形"].items() if isinstance(v, dict) and v.get("形")},
        "シートのタブ": {s["シート"]: [t["タブ"] for t in s["タブ"]] for s in 型()["シート"]},
    }


def 原本の箱の道(組: str) -> str:
    """受け取った原本の箱（先方から届いた原本・書類を置くフォルダ）の道の形 `10_会社/<組>/3_月ごと/<月>/1_届いた物`
    （名は 型.json の木）。<月> は月のフォルダの名（支給月の字の 置き場 の形）。"""
    return "/".join([道("会社の根", "月ごと").replace(組の印(), 組), "<月>", 名("届いた物")])


def 原本の箱か(置き場, 組: str) -> bool:
    """置き場（file の入ったフォルダの道）が、この組の受け取った原本の箱（どれかの月の 1_届いた物）か。
    こちらで作った物の置き場（2_出す物・台帳・マスタ・確認事項・決まり）・ほかの組・月の名の形でない物は False。"""
    頭, 尻 = 原本の箱の道(組).split("<月>")
    v = str(置き場 or "").strip().strip("/")
    if not (組 and v.startswith(頭) and v.endswith(尻)):
        return False
    return 支給月の字.置き場の字を読む(v[len(頭):len(v) - len(尻)]) is not None


if __name__ == "__main__":
    何 = sys.argv[1] if len(sys.argv) > 1 else "見出し"
    out = 全部の見出し() if 何 == "見出し" else 名つきの木() if 何 == "木" else 全部の_md_の見出し()
    json.dump({"版": 版(), 何: out}, sys.stdout, ensure_ascii=False, indent=1)
    print()
