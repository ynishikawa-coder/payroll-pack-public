"""給与ソフトが出した支払いの物を、マスタとパックの結果に照らす（読むだけ・書かない・答えを直さない）。

なぜ在るか（根治・2026-11-30・穴の台帳 0A-2）: 出口は取り込みを渡す道と人×項目の突き合わせしか持たず、給与ソフトが最後に
払う物（誰にいくら振り込むか）を照らさなかった。マスタに居ない人・載っていない人・パックの差引支給額と違う額・合計の行と
合わない file が、人の目だけで通った。

読む物は 2 つの形だけ（製品の名と欄の名は置かない）:
- 全銀の振込の file（全国銀行協会の 120 字の固定長・1 頭 2 データ 8 合計 9 終わり）: `全銀を読む` → `全銀の行たち`。
  どの欄が社員の NO かは殻が渡す（`NOの欄`＝顧客コード1 など。無ければ止める＝氏名で人を当てない）。
- 表（振込一覧・賃金台帳など）: `表を読む`。欄の役（NO・額・氏名）→ 見出しの字は殻が渡す。
照らすのは `照らす`: 支払いの行たち × 関所を通った差引支給額 × マスタの NO。
"""
from __future__ import annotations

import csv
import io
import itertools
from dataclasses import dataclass
from decimal import Decimal

from .関所 import 関所を通った, 通ったかを確かめる
from .形 import 字を数に
from .行 import 支給月を確かめる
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

    向き＝横は 1 行目が見出し（人が行）、縦は 0 列目が欄の名（人が列）。入口/写した給与の表.つなぐ の CSV の字をそのまま受ける
    （その要確認は 照らす の 要確認 へ渡す）。人の行の額の空は 0（給与ソフトの 0・出口/読み口 と同じ）、数でない字と円未満の端数は止める。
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
