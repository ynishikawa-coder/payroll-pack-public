"""支払いの照らし（本筋の外の道具・読むだけ・何も書かない・止めない）: 給与ソフトが出した支払いの物を、
パックの結果（`月次.月を回す` の返す 関所を通った）とマスタの NO に照らし、合わない所と直す所の見当を並べる。

本筋（締め → 計算 → 給与ソフトが file を書く → 納品）には入らない。問い・締め・関所・月の状態・納品を止めない。
差が見つかったら、元（マスタ・確定した勤怠・その月だけの指示・給与ソフトの取り込み）を直して、そこから回し直す
（docs/毎月の流れ.md「この流れに入れない物」「回し直し」・docs/設計/確かめと仮.md §1）。
道具/答えとマスタの照らし.py と同じく、答え合わせは本筋の外に置く（CLAUDE.md「答え合わせは本筋に入れない」）。

読む物は 2 つの形だけ（製品の名と欄の名は置かない。欄の役・向き・鍵の欄は呼ぶ人が事務所の給与ソフトの形から渡す）:
- 全銀の振込の file（全国銀行協会の 120 字の固定長・1 頭 2 データ 8 合計 9 終わり）: `全銀を読む` → `全銀の行たち`。
  どの欄が社員の NO かは呼ぶ人が渡す（`NOの欄`＝顧客コード1 など。無ければ止める＝氏名で人を当てない）。
- 表（振込一覧・賃金台帳など）: `表を読む`。給与ソフトの出力の PDF をページごとにセルの字へ写した物は `つなぐ` で 1 つの CSV の字にしてから読む。
照らすのは `照らす`: 支払いの行たち × 関所を通った差引支給額 × マスタの NO。人に見せるのは `差の一覧`（差 1 つずつ・直す所の見当つき）。

使い方（呼ぶ人が回した月の戻り値を持っている時）:
  from 道具 import 支払いの照らし as 照
  行たち = 照.全銀の行たち(*照.全銀を読む(中身, "cp932")[:1], NOの欄="顧客コード1")   # または 照.表を読む(表, {"NO": …, "額": …})
  結果 = 照.照らす(行たち, 回した["関所を通った"], 会社, 支給月, マスタのNO)
  for 行 in 照.差の一覧(結果): print(行)
"""
from __future__ import annotations

import csv
import io
import itertools
import re
import unicodedata
from dataclasses import dataclass

from 出口.関所 import 関所を通った, 通ったかを確かめる
from 出口.形 import 字を数に
from 出口.行 import 支給月を確かめる
from 芯.字 import 同じ会社か as _同社, NOの照らし字 as _NO, そろえる

額の項目 = "差引支給額"

# 全銀のデータの行（区分 2）の欄: (名, 幅)。120 字。
_全銀のデータ = (("区分", 1), ("銀行番号", 4), ("銀行名", 15), ("支店番号", 3), ("支店名", 15), ("交換所", 4),
              ("預金種目", 1), ("口座番号", 7), ("受取人名", 30), ("振込金額", 10), ("新規コード", 1),
              ("顧客コード1", 10), ("顧客コード2", 10), ("指定区分", 1), ("識別", 1), ("ダミー", 7))


@dataclass(frozen=True)
class 額の差:
    NO: str
    支払い: int
    パック: int


@dataclass(frozen=True)
class 照らした結果:
    照らした人: int
    マスタに居ない: tuple[str, ...]     # 支払いの物に居てマスタに居ない NO
    パックに無い: tuple[str, ...]       # 支払いの物に居てパックの結果（関所を通った）に無い NO（外した人・別の月の人）
    載っていない: tuple[str, ...]       # パックで払う人が支払いの物に居ない NO
    重なり: tuple[str, ...]             # 支払いの物に 2 回以上居る NO（額は足して照らさない）
    額の差: tuple[額の差, ...]
    要確認: tuple[str, ...] = ()        # 読む時に見つけた合わない所（合計の行など）

    def 差の数(self) -> int:
        return (len(self.マスタに居ない) + len(self.パックに無い) + len(self.載っていない) + len(self.重なり)
                + len(self.額の差) + len(self.要確認))

    def 合う(self) -> bool:
        return self.差の数() == 0


def _NOの並び(n: str) -> tuple:
    """NO の並べ方（短い NO が先・同じ長さは字の順＝2 は 10 より先）。"""
    return (len(n), n)


def 全銀を読む(中身: bytes, 文字コード: str) -> tuple[list[dict], list[str]]:
    """全銀の振込の file → (データの行たち [{欄: 字}], 要確認)。120 字でない行・知らない区分は止める（黙って飛ばさない）。
    合計の行（区分 8）の件数・合計額がデータの行と合わなければ要確認に書く。"""
    if not 文字コード:
        raise ValueError("全銀: 文字コードが無い（殻が渡す）")
    字 = 中身.decode(文字コード)
    行たち = [x for x in 字.replace("\r\n", "\n").replace("\r", "\n").split("\n") if x != ""]
    if len(行たち) == 1 and len(行たち[0]) > 120 and len(行たち[0]) % 120 == 0:   # 改行の無い file
        s = 行たち[0]
        行たち = [s[i:i + 120] for i in range(0, len(s), 120)]
    データ, 要確認, 合計の行 = [], [], []
    for i, x in enumerate(行たち, 1):
        if len(x) != 120:
            raise ValueError(f"全銀: {i} 行目が 120 字でない（{len(x)} 字）")
        区分 = x[0]
        if 区分 == "2":
            r, p = {}, 0
            for 名, 幅 in _全銀のデータ:
                r[名] = x[p:p + 幅].strip()
                p += 幅
            データ.append(r)
        elif 区分 == "8":
            合計の行.append(x)
        elif 区分 not in ("1", "9"):
            raise ValueError(f"全銀: {i} 行目の区分「{区分}」は 1・2・8・9 の外")
    if len(合計の行) != 1:
        要確認.append(f"全銀: 合計の行（区分 8）が {len(合計の行)} 行（1 行のはず）")
    else:
        t = 合計の行[0]
        件数, 合計 = int(t[1:7]), int(t[7:19])
        if 件数 != len(データ):
            要確認.append(f"全銀: 合計の行の件数 {件数} とデータの行 {len(データ)} が合わない")
        実 = sum(int(r["振込金額"] or 0) for r in データ)
        if 合計 != 実:
            要確認.append(f"全銀: 合計の行の合計額 {合計} とデータの行の和 {実} が合わない")
    return データ, 要確認


def 全銀の行たち(データ, NOの欄: str) -> list[dict]:
    """全銀のデータの行 → 照らす行 [{NO, 額}]。NOの欄＝社員の NO を書いた欄（殻が渡す）。"""
    if not NOの欄:
        raise ValueError("全銀: NO の欄が無い（顧客コード1 など、社員の NO を書いた欄を殻が渡す。氏名で人を当てない）")
    名たち = {名 for 名, _ in _全銀のデータ}
    if NOの欄 not in 名たち:
        raise ValueError(f"全銀: NO の欄「{NOの欄}」はデータの行の欄の外")
    return [{"NO": r[NOの欄], "額": int(r["振込金額"] or 0)} for r in データ]


def 表を読む(表, 欄の役: dict, 向き: str = "横") -> list[dict]:
    """表（行の並び、または CSV の字）→ 照らす行 [{NO, 額}]。欄の役＝{"NO": 見出し, "額": 見出し}（氏名は見せるだけで照らさない）。

    向き＝横は 1 行目が見出し（人が行）、縦は 0 列目が欄の名（人が列）。`つなぐ`（写した給与の表）の CSV の字をそのまま受ける
    （その要確認は 照らす の 要確認 へ渡す）。人の行の額の空は 0（給与ソフトの 0）、数でない字と円未満の端数は止める。
    """
    if 向き not in ("横", "縦"):
        raise ValueError(f"表: 向き「{向き}」は 横・縦 の外（事務所の給与ソフトの形から殻が渡す）")
    for 役 in ("NO", "額"):
        if not (欄の役 or {}).get(役):
            raise ValueError(f"表: 欄の役「{役}」が無い（殻が見出しの字を渡す）")
    行たち = [list(r) for r in (csv.reader(io.StringIO(表)) if isinstance(表, str) else (表 or []))]
    if 向き == "縦":
        行たち = [list(r) for r in itertools.zip_longest(*行たち, fillvalue="")]
    if not 行たち:
        raise ValueError("表: 見出しの行が無い")
    頭 = [そろえる(x) for x in 行たち[0]]
    位置 = {}
    for 役 in ("NO", "額"):
        k = そろえる(欄の役[役])
        if 頭.count(k) != 1:
            raise ValueError(f"表: 見出し「{欄の役[役]}」が {頭.count(k)} 個（1 つのはず）")
        位置[役] = 頭.index(k)
    出た = []
    for i, r in enumerate(行たち[1:], 2):
        no = r[位置["NO"]] if 位置["NO"] < len(r) else ""
        if not そろえる(no):
            continue   # NO の空の行（小計・空の行）は人ではない
        字 = r[位置["額"]] if 位置["額"] < len(r) else ""
        try:
            v = 字を数に(字, "円", None)   # 空は None → 0
        except (ValueError, TypeError) as e:
            raise ValueError(f"表: {i} 行目（NO {no}）の額「{字}」が数でない") from e
        if v is not None and v != v.to_integral_value():
            raise ValueError(f"表: {i} 行目（NO {no}）の額「{字}」に円未満の端数がある（黙って切り捨てない）")
        出た.append({"NO": str(no).strip(), "額": int(v or 0)})
    return 出た


def 照らす(支払いの行たち, 通った: 関所を通った, 会社: str, 支給月: str, マスタのNO, 要確認=()) -> 照らした結果:
    """支払いの行 [{NO, 額}] を、関所を通ったその会社・月の差引支給額とマスタの NO に照らす（NO で照らす・氏名で当てない）。"""
    支給月を確かめる(支給月)
    見せる: dict = {}   # そろえた NO → 見せる字（パックの字・マスタの字・支払いの物の字の順）
    パック = {}
    for r in 通ったかを確かめる(通った).行たち:
        if r.支給月 == 支給月 and _同社(r.会社, 会社) and r.項目 == 額の項目:
            パック[_NO(r.NO)] = int(r.値)
            見せる.setdefault(_NO(r.NO), str(r.NO))
    マスタ = set()
    for n in (マスタのNO or ()):
        マスタ.add(_NO(n))
        見せる.setdefault(_NO(n), str(n))
    数: dict = {}
    額: dict = {}
    for r in 支払いの行たち:
        k = _NO(r["NO"])
        見せる.setdefault(k, str(r["NO"]))
        数[k] = 数.get(k, 0) + 1
        額.setdefault(k, r["額"])

    def 並べ(xs):   # NO だけの鍵（会社の鍵でない）を、短い NO から並べて見せる字にする
        return tuple([見せる[n] for n in sorted(xs, key=_NOの並び)])
    重なり = {n for n, c in 数.items() if c > 1}
    差 = tuple([額の差(見せる[n], 額[n], パック[n]) for n in sorted(額, key=_NOの並び)
               if n in パック and n not in 重なり and 額[n] != パック[n]])
    return 照らした結果(照らした人=len(数), マスタに居ない=並べ(n for n in 数 if n not in マスタ),
                  パックに無い=並べ(n for n in 数 if n not in パック), 載っていない=並べ(n for n in パック if n not in 数),
                  重なり=並べ(重なり), 額の差=差, 要確認=tuple(要確認))


# ── 写した給与の表（PDF をページごとにセルの字へ写した物）→ 表を読む が読む CSV の字 ──
向きたち = ("横", "縦")
_空の印 = {"-", "--", "―", "－", "ー", "‐", "−"}
_数 = r"[¥￥]?\d[\d,]*(?:\.\d+)?(?:円)?"


def セルを直す(字) -> str:
    s = " ".join(unicodedata.normalize("NFKC", str(字 or "")).split())
    if s in _空の印:
        return ""
    m = re.fullmatch(rf"[△▲]\s*({_数})", s) or re.fullmatch(rf"({_数})\s*[-−]", s)
    if m:
        return "-" + m.group(1)
    return s


def _直した表(ページ) -> list[list[str]]:
    return [[セルを直す(c) for c in r] for r in ページ or () if any(セルを直す(c) for c in r)]


def _横(ページたち, 鍵の欄) -> tuple[list[list[str]], list[str]]:
    見出し, out, 要確認 = None, [], []
    for p, ページ in enumerate(ページたち, start=1):
        表 = _直した表(ページ)
        i = next((n for n, r in enumerate(表) if 鍵の欄 in r), None)
        if i is None:
            if 表:
                raise ValueError(f"{p} ページ目に鍵の欄「{鍵の欄}」の見出しが無い（写した並びを確かめる）")
            要確認.append(f"{p} ページ目が空")
            continue
        頭 = 表[i]
        while 頭 and not 頭[-1]:
            頭 = 頭[:-1]
        if 見出し is None:
            見出し = 頭
            out.append(頭)
        elif 頭 != 見出し:
            raise ValueError(f"{p} ページ目の見出しが 1 ページ目と違う（{'・'.join(頭)} ／ {'・'.join(見出し)}）。並びの違う表はつながない")
        for r in 表[i + 1:]:
            r2 = r[:]
            while len(r2) > len(見出し) and not r2[-1]:
                r2.pop()
            if r2 == 見出し:
                continue   # ページの中で繰り返す見出しの行
            if len(r2) > len(見出し):
                raise ValueError(f"{p} ページ目の行「{'・'.join(r2)}」が見出しより長い（写した列がずれている）")
            out.append(r2)
    if 見出し is None:
        raise ValueError(f"どのページにも鍵の欄「{鍵の欄}」の見出しが無い")
    return out, 要確認


def _縦(ページたち, 鍵の欄) -> tuple[list[list[str]], list[str]]:
    名たち, out, 要確認 = None, [], []
    for p, ページ in enumerate(ページたち, start=1):
        表 = _直した表(ページ)
        if not 表:
            要確認.append(f"{p} ページ目が空")
            continue
        i = next((n for n, r in enumerate(表) if r[0] == 鍵の欄), None)
        if i is None:
            raise ValueError(f"{p} ページ目に鍵の欄「{鍵の欄}」の行が無い")
        表 = 表[i:]   # 鍵の欄の行より上（表題・会社名）は捨てる
        無名 = [r for r in 表 if not r[0]]
        if 無名:
            raise ValueError(f"{p} ページ目に欄の名（0 列目）の無い行がある（{'・'.join(無名[0])}）。写した並びを確かめる")
        名 = [r[0] for r in 表]
        if 名たち is None:
            名たち = 名
            out = [[n] for n in 名]
        elif 名 != 名たち:
            raise ValueError(f"{p} ページ目の欄の名の並びが 1 ページ目と違う。並びの違う表はつながない")
        幅 = max(len(r) for r in 表) - 1
        for o, r in zip(out, 表):
            o += (r[1:] + [""] * 幅)[:幅]
    if 名たち is None:
        raise ValueError("ページが 1 つも無い")
    return out, 要確認


def つなぐ(ページたち: list, 向き: str, 鍵の欄: str) -> tuple[str, list[str]]:
    """ページたち（ページ → 行 → セルの字）→ (`表を読む` が読む CSV の字, 要確認)。"""
    if 向き not in 向きたち:
        raise ValueError(f"向き「{向き}」は {'・'.join(向きたち)} の外（事務所の給与ソフトの形から殻が渡す）")
    鍵の欄 = セルを直す(鍵の欄)
    if not 鍵の欄:
        raise ValueError("鍵の欄が無い（事務所の給与ソフトの形から殻が渡す）")
    表, 要確認 = (_横 if 向き == "横" else _縦)(list(ページたち or ()), 鍵の欄)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(表)
    return buf.getvalue(), 要確認


# ── 差 → 人に見せる一覧（直す所の見当つき・問いにしない・止めない） ─────────────────
_回し直し = "直したら、その元から回し直す（docs/毎月の流れ.md「回し直し」）"


def 差の一覧(結果: 照らした結果) -> list[str]:
    """照らした結果の差 1 つずつを、人が読む 1 行（何が合わないか・直す所の見当）にする。合えば []。"""
    if not isinstance(結果, 照らした結果):
        raise ValueError("差の一覧: 結果は 照らす の返す 照らした結果 だけ")
    out = []
    for d in 結果.額の差:
        out.append(f"NO {d.NO} の額の差: 支払いの物 {d.支払い} 円・パックの差引支給額 {d.パック} 円（{abs(d.支払い - d.パック)} 円）。"
                   f"見る所: マスタ・確定した勤怠・その月だけの指示、または給与ソフトの取り込み。{_回し直し}")
    for NO in 結果.マスタに居ない:
        out.append(f"NO {NO} がマスタに居ない。見る所: マスタ「社員」にその NO を足すか、給与ソフトの NO を確かめる。{_回し直し}")
    for NO in 結果.パックに無い:
        out.append(f"NO {NO} がパックの結果に無い。見る所: その人がこの月に止まった・除いた人でないか（止まりは問いに答える）。{_回し直し}")
    for NO in 結果.載っていない:
        out.append(f"NO {NO} が支払いの物に無い（パックは払う額を出した）。見る所: 給与ソフトの振込の先・取り込みにその人が入ったか")
    for NO in 結果.重なり:
        out.append(f"NO {NO} が支払いの物に 2 行以上ある（額は照らしていない）。見る所: 給与ソフトのその人の行")
    for x in 結果.要確認:
        out.append(f"読みの合わない所: {x}。見る所: 給与ソフトから file を出し直す")
    return out
