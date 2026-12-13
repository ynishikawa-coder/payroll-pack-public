"""質問と回答（事務所の根の 1 冊・1_問い と式だけの 0_一覧）と 答えの原本 を読む・書く口の正本。

型 41（初期設定/型.json の シート「質問と回答」のタブ 問い と 木の名「答えの原本」）の形を、ほかの窓が
写さずにここから使う。人は表を 1 マスも書かない＝書くのはここが返す 書く手順（〔口: 書く手順を当てる〕で当てる）だけ。

- 読む: 見出しの名で列を引き、形の検査をしない（問いの鍵・日の字の形を照らさない）。空の行は飛ばす。聞いた支給月 だけは
  `YYYY-MM` の 1 つの形へそろえる（`YYYY.MM支給` など古い形も読み、読めない字は直し方を言って止める＝同じ問いの照らしが字の違いで外れない）。
- 列の名の正本は `問いの列`・`振り分けの列` の 1 か所。読む口（`読む`）も書く口（`_行の値`）も、ほかの窓が渡す行
  （`行で受ける`＝属性の名か列の名の dict）もここから引く。`振り分け` は問いの選択肢ごとの振り分け（候補）の形で、
  正本は 1_問い の前提の "振り分けの候補"（3_振り分け のタブは読まない・書かない＝畳んだタブ）。
- 答えの値は書く時に形で照らす（`答えを書く` の 1 本で＝日付・数・選択肢の列へ答えの文を書かない。正本は 芯/設定.形で読めない訳）。
- 問いの文に URL を入れない（確認ページへのリンクは列 確認ページへのリンク だけ）。
- 答えの原本: 返った答えを 1 回 1 ファイルで手を加えずに置く（確認ページの貼り戻しの 1 つの答え・チャットで直に返った文）。
- 選んだ選択肢が「その他」か「分からない」の時は値の振り分けを書かず、問いは 聞いている のまま（AI が その他 の文を読んで
  振り分ける時は 月次/口.py の `答えを書く` で書く）。開いたままの問いは確認ページの出し直しで同じ問いをもう一度聞く
  （次の問いを足す 2 つ目の道は持たない＝問いを書く道は 設問.まとめる → 確認ページ.新しい問いを書く の 1 本）。

なぜ在るか（根治・2026-11-28）: 前は人が自由に書く 1 枚の表（会社ごとの 3_確認ページ/質問と回答 の 1_質問）を機械が厳しく読み、
番号の形・反映する支給月・反映済みの字の揺れ・古い反映先の名・回答の文の「取り下げ→」などを読み分けて止めていた。
人に出せる状態を書かせず、パックが振る鍵と実物との照らしだけで決める形にした（止めるのは 月次 の網＝マスタ・確定した勤怠に要る値が空の人だけ）。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass, field, fields, is_dataclass, replace
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ここ = Path(__file__).resolve().parent
if str(ここ.parent) not in sys.path:
    sys.path.insert(0, str(ここ.parent))
from 芯.字 import 列の字  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)
from 初期設定 import 型の口 as 口  # noqa: E402
from 初期設定 import _書く口の証 as _証  # noqa: E402  (証を出す・照らすただ 1 か所)
from 初期設定 import 答えの表  # noqa: E402  (1_問い と 11_調べの記録 の答えの行の読みと計算で出す値の正本・docs/設計/答えの表.md)
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)
from 入口.口 import 読んだ時刻の確認の鍵  # noqa: E402  (読んだ時刻の確認の問いの見分けは入口の 1 か所・K19)

シート = "質問と回答"
原本の役 = "答えの原本"
タブたち = ("問い",)   # 今の本の表のタブ（0_一覧 は式だけのタブ）。畳んだタブ（2_答え・3_振り分け）は読まない（答えは 11_調べの記録 の 方法＝答え の行）

# 状態の値の正本は型（1_問い の 状態 の選べる値）＝ここで直書きしない。まだ聞いていない＝確認ページに載せる前（リンクが空）。
# 答えた は型の値に残るが `_状態を出す` は出さない（答えたかは 11 でなく網の空で決まる）
まだ聞いていない, 聞いている, 答えた, 取り下げ = 口.問いの状態たち()
開いた状態 = (まだ聞いていない, 聞いている)   # 取り下げていない問い（状態は この 2 つと 取り下げ だけ）
済 = 口.済の字()   # 済 の字の正本は型（振り分け の形の 反映済み の選べる値）＝ここで直書きしない
反映しない = "反映しない"
段の会社 = "会社"   # 段・対象の字「会社」（会社の名でない＝会社の名の比べは照らし字 _社字 を通す。名を分けて見張りが取り違えない）
開いたままの見出し = ("その他", "分からない")   # この選択肢の答えは振り分けを書かず、問いを 聞いている のまま残す
# 前の版の 聞き直す が書いた待ちの行の 反映先の字（今は読む道も書く道も無い＝知らない反映先として形の崩れで止まる）。
# 字は 月次 の止まりの 待ち の欄が読む


@dataclass
class 振り分け:
    鍵: str
    顧客ID: str
    対象: str            # "会社" か 社員ID の字
    反映先: str          # マスタ/<タブ>/<列>・台帳/<タブ>・反映しない
    何を: str
    値: str
    効く月: str = ""     # YYYY-MM か空
    反映済み: bool = False
    反映した日: str = ""
    選択肢: str = ""     # 空＝答えから書いた行。空でない＝答えが来る前の候補の行（その見出しを選んだ時の振り分け・反映しない）
    行: int | None = None   # 読んだ表の行の番号（1 始まり・見出しが 1）。書き足す前の物は None
    原本リンク: str = ""   # この行を決めた答えの行の原本（出所.資料）。同じ問いの送り直しを区別する
    適用する確認範囲: str = ""   # 当該原本から確定した subset。問いの必要範囲とは別
    回答日: str = ""   # この行を決めた答えの行の日付（原本リンク の答えの 回答日 を写す）。候補の行・待ちの行は空


@dataclass
class 問い:
    鍵: str
    顧客ID: str
    聞いた支給月: str
    聞いた日: str
    文: str
    リンク: str
    状態: str = 聞いている
    選択肢の振り分け: dict[str, list[振り分け]] = field(default_factory=dict)   # 選択肢の見出し → 候補（正本は 前提 の "振り分けの候補"）
    仕事: str = ""   # 締め・計算（型.json の選べる値）。振り分けの 反映先 がこの仕事の物かを照らす元
    月ごと: str = ""   # 毎月・一度（空は毎月と同じに読む＝`_月ごとの読み`）。問いを足す が設問の問いの行から書く
    行: int | None = None
    確認範囲: str = ""   # 型付き JSON 配列。空は旧記録（本文から意味を推さない）
    前提: str = ""   # 確認ページの前提（対象・理由・資料・場所・AIの読み・くわしく など）の正本＝`前提の字`。空は前の版の問い（出し直せない）
    取り下げ: str = ""   # 答えの表の列（docs/設計/答えの表.md §1）。空＝生きている問い


@dataclass
class 答え:
    鍵: str
    回答: str
    回答日: str
    原本リンク: str
    年度: str = ""   # 年度つきの名（住民税.6月分・住民税.7月以降）の答えだけ＝特別徴収税額の通知書の年度をそのまま写す（ほかは空）
    行: int | None = None
    訂正元: str = ""   # 旧問い・旧原本・訂正する確認範囲の JSON 配列。原文は変えない
    # 答えの表の列（docs/設計/答えの表.md §1・1 行 1 書き先）。答えを書く（月次/口.py）が書き、初期設定/答えの表.py が読む
    番号: str = ""
    顧客ID: str = ""
    対象: str = ""
    書き先: str = ""
    何を: str = ""
    値: str = ""
    効く月: str = ""
    原文: str = ""
    訂正する番号: str = ""


@dataclass
class 表:
    問いたち: list[問い] = field(default_factory=list)
    調べの記録: list[dict] = field(default_factory=list)   # 2_マスタ の 11_調べの記録 の芯の行（答えは 方法＝答え の行）


# 属性 → 型の列の名（列の並びは型.json の見出しが正本＝ここは名の対応だけ）
問いの列 = {"鍵": "問いの鍵", "顧客ID": "顧客ID", "聞いた支給月": "聞いた支給月", "聞いた日": "聞いた日", "文": "問いの文",
           "リンク": "確認ページへのリンク", "状態": "状態", "仕事": "仕事", "月ごと": "月ごと", "確認範囲": "確認範囲",
           "前提": "前提", "取り下げ": "取り下げ"}
振り分けの列 = {"鍵": "問いの鍵", "顧客ID": "顧客ID", "対象": "対象", "反映先": "反映先", "何を": "何を", "値": "値",
              "効く月": "効く月", "反映済み": "反映済み", "反映した日": "反映した日", "選択肢": "選択肢", "原本リンク": "答えの原本へのリンク",
              "適用する確認範囲": "適用する確認範囲", "回答日": "回答日"}
_列 = {"問い": 問いの列, "振り分け": 振り分けの列}
_形 = {"問い": 問い, "振り分け": 振り分け}


def 見出し(タブ: str) -> list[str]:
    """タブの役（問い・振り分け）→ 型の見出しの並び。"""
    return 口.見出し(シート, タブ)


def ファイル() -> str:
    """質問と回答 の Drive の本の名（事務所の根の直下）。"""
    return 口.Driveの名(シート)


def Driveのタブ(タブ: str) -> str:
    return 口.タブの名(シート, タブ)


def 原本の置き場() -> str:
    """答えの原本 のフォルダの道（事務所の根から）。"""
    return 口.道("事務所", 原本の役)


# --- 読む ---------------------------------------------------------------------------------------------------------

def _字(v) -> str:
    return "" if v is None else str(v)


def _タブの役(名: str) -> str | None:
    名 = _字(名).strip()
    return "問い" if 名 in ("問い", Driveのタブ("問い")) else None   # 畳んだタブ（3_振り分け など）は知らないタブ＝見ない


def _見出しの行(格子, 列たち) -> int:
    """見出しの行の位置: 型の列の名が 1 つでも在る最初の行（無ければ 0）。"""
    名たち = set(列たち.values())
    for i, r in enumerate(格子 or []):
        if any(_字(c).strip() in 名たち for c in (r or [])):
            return i
    return 0


def _列の位置(タブ: str, 格子) -> tuple[int, list[str], dict[str, int]]:
    """格子 → (見出しの行の位置, 見出しの並び, {列の名: 列の位置})。読む と 会社たちの行だけ が同じ位置で列を引く 1 か所。"""
    列たち = _列[タブ]
    h = _見出しの行(格子, 列たち)
    頭 = [_字(c).strip() for c in 格子[h]]
    while 頭 and not 頭[-1]:
        頭.pop()
    型 = 見出し(タブ)
    if len(頭) < len(型) and 頭 == 型[:len(頭)]:
        # 前の版の表（後ろに足した列 例 振り分け の 選択肢 の見出しがまだ無い）＝書く手順は型の並びの位置へ書く（_行の値）ので、
        # 読むも型の並びの位置で読む（見出しの無い列の値を落とすと、候補の行が答えから書いた行に化けて反映される）
        頭 = list(型)
    return h, 頭, {n: 頭.index(n) for n in 列たち.values() if n in 頭}


def _行の並び(r, 頭: list[str]) -> list:
    """格子の 1 行（list か {見出し: 値} の dict）→ 見出しの並びの list。"""
    return [r.get(c, "") for c in 頭] if isinstance(r, dict) else list(r or [])


def _タブを読む(タブ: str, 格子) -> list:
    列たち = _列[タブ]
    if not 格子:
        return []
    h, 頭, 位置 = _列の位置(タブ, 格子)
    out = []
    for i, r in enumerate(格子[h + 1:], start=h + 2):
        r = _行の並び(r, 頭)
        if not any(_字(c).strip() for c in r):
            continue
        値 = {}
        for 属, 列名 in 列たち.items():
            j = 位置.get(列名)
            v = _字(r[j]) if j is not None and j < len(r) else ""
            値[属] = v.strip()
        if タブ == "問い":
            値["聞いた支給月"] = _聞いた支給月を読む(値["聞いた支給月"], f"{Driveのタブ('問い')} の {i} 行目（問いの鍵 {値['鍵'] or '空'}）")
            値["確認範囲"] = 確認範囲の字(値["確認範囲"])
        out.append(_形[タブ](**値, 行=i))
    return out


def _聞いた支給月を読む(v: str, どこ: str) -> str:
    """聞いた支給月 の字 → `YYYY-MM`（読みは支給月の字の正本 1 か所＝`YYYY.MM支給`・`YYYY.MM`・`YYYY-MM`・`YYYYMM` は同じ月）。
    空は空のまま。読めない字は直し方を言って止める（字のまま残すと同じ月の照らしが外れる）。"""
    v = _字(v).strip()
    if not v:
        return ""
    m = 口.支給月の字.そろえる(v, "中")
    if m is None:
        raise ValueError(f"{どこ} の 聞いた支給月「{v}」が月と読めない。通すには、その行の 聞いた支給月 を問いを聞いた支給月の "
                         "YYYY-MM（例 2099-01）に直す（共通・空の月は書かない＝効く月は答えの行の 効く月）")
    return m


def 月の形(v) -> str:
    """支給月の字 → `YYYY-MM`（`YYYY.MM支給`・`YYYY.MM`・`YYYY-MM`・`YYYYMM` は同じ月）。読めない字・空はそのままの字
    （比べる所が使う 1 か所＝聞いた支給月を古い形も同じ月の字にそろえて比べる）。"""
    v = _字(v).strip()
    return (口.支給月の字.そろえる(v, "中") or v) if v else ""


def 読む(格子たち: dict[str, list[list[str]]]) -> 表:
    """タブの名（役 問い か Drive のタブの名 1_問い、と 11_調べの記録）→ 格子 から 表 を組む。
    形の検査をしない（鍵・月・日の字を照らさない）。見出しの名で列を引く（無い列は空の字）。空の行は飛ばす。
    知らないタブは見ない（畳んだ 2_答え・3_振り分け が残る会社の本も止めずに読む＝選択肢の振り分けの正本は 前提）。"""
    t = 表()
    for 名, 格子 in (格子たち or {}).items():
        if _タブの役(名) == "問い":
            t.問いたち.extend(_タブを読む("問い", 格子))
        elif _字(名).strip() in 答えの表.記録のタブ:
            t.調べの記録.extend(答えの表.記録の行を読む({_字(名).strip(): 格子}))
    _状態を出す(t)
    return t


def _状態を出す(t: 表) -> None:
    """2 タブの本（1_問い に 状態 の列が無い＝docs/設計/答えの表.md §2「計算で出す値」）の問いの 状態 を表から出す:
    取り下げ の列が空でない＝取り下げ／確認ページへのリンクが在る＝聞いている／無い＝まだ聞いていない。
    答えたかは状態に出さない（11_調べの記録 は証拠＝答え済みかはマスタ・確定した勤怠の空で決まる＝設問.まとめる の網）。"""
    for q in t.問いたち:
        q.状態 = (取り下げ if _字(q.取り下げ).strip() else 聞いている if _字(q.リンク).strip() else まだ聞いていない)


def 会社たちの行だけ(格子たち: dict, 顧客IDたち, *, ほかの問いは鍵だけ: bool = False) -> dict:
    """格子たち（`読む` が受ける {タブの名: 格子}）→ 顧客IDたち の会社の行だけを残した格子たち（1 つの組だけを受け持つ窓へ
    ほかの組の会社の問い・答えを渡さない・書かせない＝芯へ渡す前に物を絞る 1 か所）。

    - 問い は列 顧客ID が顧客IDたち の行だけを残す。ほかの行は空の行に替える
      （行を抜かない＝行の番号が Drive の在る表と同じまま・書く手順の行が在る表とずれない）。見出しより上の行はそのまま。
    - 調べの記録（11_調べの記録・答えの行）は列 会社 が顧客IDたち の行だけ。ほかの役の無いタブ（畳んだ 3_振り分け・前の 1 枚の表も）は渡さない。
    - ほかの問いは鍵だけ（新しい問いの鍵を振る・照らす口＝確認ページの 出し直す・新しい問いを書く）: ほかの会社の問いの行は
      列 鍵 だけを残した行にする（`ほかの組は鍵だけ` の格子の形）＝鍵を振る元の表がいつも事務所の全部の鍵を持つ
      （ほかの組の使った鍵をもう一度振れない）・ほかの組の会社の名と問いの文と答えは渡さない。"""
    ids = {_社字(x) for x in 顧客IDたち or ()} - {""}

    def 絞る(タブ, 格子, 残す, 鍵の列=None):
        if not 格子:
            return []
        h, 頭, 位置 = _列の位置(タブ, 格子)
        下 = [_行の並び(r, 頭) for r in 格子[h + 1:]]   # dict の行も読む と同じ見出しの並びで受ける
        k = 位置.get(鍵の列) if 鍵の列 else None

        def 外す(r):
            空 = [""] * len(r)
            if k is not None and k < len(r):
                空[k] = r[k]
            return 空
        return [list(r or []) for r in 格子[:h + 1]] + [r if 残す(r, 位置) else 外す(r) for r in 下]

    def 列(r, 位置, 名):
        j = 位置.get(名)
        return _字(r[j]).strip() if j is not None and j < len(r) else ""

    役たち = {}
    for 名, 格子 in (格子たち or {}).items():
        役 = _タブの役(名)
        if 役 is not None:
            役たち[名] = 役
    out, 鍵たち = {}, set()
    for 名, 役 in 役たち.items():
        if 役 == "問い":
            自分 = lambda r, 位置: _社字(列(r, 位置, 問いの列["顧客ID"])) in ids  # noqa: E731
            out[名] = 絞る(役, 格子たち[名], 自分, 問いの列["鍵"] if ほかの問いは鍵だけ else None)
            h, _, 位置 = _列の位置(役, out[名]) if out[名] else (0, [], {})
            鍵たち |= {列(r, 位置, 問いの列["鍵"]) for r in out[名][h + 1:] if 自分(r, 位置)} - {""}
    社の列 = 口.Driveの列の読み替え(口.名("マスタ")).get("会社", "会社")   # 調べの記録の会社の列の Drive の名（型の口の 1 か所）
    for 名, 格子 in (格子たち or {}).items():   # 調べの記録（答えの行）: 会社の列が 顧客IDたち の行だけ（ほかは空の行・行の番号は保つ）
        if _字(名).strip() in 答えの表.記録のタブ and 格子:
            頭 = [_字(x).strip() for x in 格子[0]]
            j = 頭.index(社の列) if 社の列 in 頭 else None
            out[名] = [list(格子[0])] + [list(r or []) if j is not None and j < len(r or []) and _社字(r[j]) in ids
                                         else [""] * len(r or []) for r in 格子[1:]]
    return out


def ほかの組は鍵だけ(今の表: 表, 顧客IDたち) -> 表:
    """今の表（`読む` の戻り）→ 顧客IDたち の会社の物と、ほかの会社の問いの鍵だけの表（1 つの組だけを受け持つ窓へ渡す既にある）。

    - 問い: 顧客IDたち の会社の問いはそのまま、ほかの会社の問いは鍵だけの空の行（顧客ID・文も空）にする＝鍵を振る所
      （`鍵たちを振る`）がほかの組の使った鍵と重ねない・ほかの組の会社の名と問いの文は渡さない。
    - 調べの記録（答えの行を含む）: 顧客IDたち の会社の物だけ。"""
    ids = {_社字(x) for x in 顧客IDたち or ()} - {""}
    自分の問い = [q for q in 今の表.問いたち if _社字(q.顧客ID) in ids]
    自分の鍵 = {q.鍵 for q in 自分の問い}
    ほかの鍵 = {q.鍵 for q in 今の表.問いたち if _社字(q.顧客ID) not in ids}
    return 表(
        問いたち=自分の問い + [問い(鍵=k, 顧客ID="", 聞いた支給月="", 聞いた日="", 文="", リンク="")
                            for k in sorted(ほかの鍵 - 自分の鍵)],
        調べの記録=[r for r in 今の表.調べの記録 if _社字(r.get("会社")) in ids])


_表の鍵 = {"問いたち": "問い"}
# 人の答えは 11_調べの記録 の 方法＝答え の行（入口.調べの記録 の芯の行の形）。2_答え は読まない
_記録の鍵 = "調べの記録"
# 既にある（今の 質問と回答）を受ける形の字の正本（表で受ける の止め字）
既にあるの形 = ("標準入力の JSON の dict {" + ", ".join(f'"{k}": [{Driveのタブ(v)} の行]' for k, v in _表の鍵.items())
            + f', "{_記録の鍵}": [{答えの表.記録のタブ[0]} の行（芯の行の形）]'
            + "}（行は列の名の dict）か、質問と回答.読む の戻りか、まだ問いが無ければ空の並び []")


def _記録を受ける(行たち) -> list[dict]:
    """既にある の 調べの記録 → 芯の行（芯の行はそのまま・タブの行は 入口.調べの記録 で読む＝形の外は ValueError）。"""
    if not isinstance(行たち, (list, tuple)) or not all(isinstance(r, dict) for r in 行たち):
        raise ValueError(f"既にある の {_記録の鍵} は {答えの表.記録のタブ[0]} の行の dict の並びで渡す")
    return 答えの表.記録の行を読む({答えの表.記録のタブ[0]: list(行たち)}) if 行たち else []


def 表で受ける(x) -> 表:
    """既にある（今の 質問と回答）を表で受ける。受ける形は 3 つ:
    - 空の並び []＝まだ問いが無い
    - 表（質問と回答.読む の戻り）
    - 標準入力の JSON の dict {"問いたち": [...], "調べの記録": [...]}＝各タブの行の dict の並び
      （行は 行で受ける＝属性の名でも列の名でもよい。読む の CLI の出力をそのまま戻せる）
    ほかの物（行だけの並び・知らない鍵の dict）は止める（前の 1 枚の表の行は読まない）。"""
    if isinstance(x, (list, tuple)) and not x:
        return 表()
    if all(hasattr(x, a) for a in _表の鍵):
        if isinstance(x, 表) and all(isinstance(r, _形[tab]) for key, tab in _表の鍵.items() for r in getattr(x, key)):
            return x
        t = 表(**{key: [行で受ける(tab, r) for r in getattr(x, key)] for key, tab in _表の鍵.items()})
        t.調べの記録 = _記録を受ける(getattr(x, _記録の鍵, None) or [])
        _状態を出す(t)
        return t
    if isinstance(x, dict):
        外 = [k for k in x if k not in _表の鍵 and k != _記録の鍵]
        if 外 or not x:
            raise ValueError(f"既にある の dict の鍵は {'・'.join((*_表の鍵, _記録の鍵))} だけ"
                             f"（受けた鍵 {list(x) or '無し'}）")
        t = 表()
        for 鍵, タブ in _表の鍵.items():
            行たち = x.get(鍵, [])
            if not isinstance(行たち, (list, tuple)) or not all(isinstance(r, dict) for r in 行たち):
                raise ValueError(f"既にある の {鍵} は {タブ} の行の dict の並びで渡す")
            for i, r in enumerate(行たち, start=1):
                行 = 行で受ける(タブ, r)
                t.問いたち.append(replace(行, 聞いた支給月=_聞いた支給月を読む(行.聞いた支給月, f"既にある の 問いたち の {i} 行目（問いの鍵 {行.鍵 or '空'}）")))
        t.調べの記録 = _記録を受ける(x.get(_記録の鍵, []))
        _状態を出す(t)
        return t
    raise ValueError(f"既にある は {既にあるの形} で渡す"
                     f"（受けたのは {type(x).__name__}＝行だけの並び・前の 1 枚の表の行は読まない）")


def 行で受ける(タブ: str, x):
    """ほかの窓が渡す 1 行 → そのタブの形（問い・答え・振り分け）。列の名の正本（`問いの列` など）から引く 1 か所＝読む口・書く口・
    書き戻しの口が同じ名で読む。そのタブの形はそのまま返す。dict は属性の名（鍵）でも列の名（問いの鍵）でもよい
    （知らない名・同じ物を 2 つの名で違う値は ValueError＝黙って落とさない）。ほかの物は属性で読む。無い所は空の字。
    反映済み は True か「済」の字だけが済。"""
    if タブ not in _形:
        raise ValueError(f"タブ {タブ!r} は 問い・答え・振り分け のどれでもない")
    形 = _形[タブ]
    if isinstance(x, 形):
        return x
    属たち = [f.name for f in fields(形)]
    名から = {**{a: a for a in 属たち}, **{列名: 属 for 属, 列名 in _列[タブ].items()}}
    if isinstance(x, dict):
        外 = [k for k in x if k not in 名から]
        if 外:
            raise ValueError(f"{タブ} の行に無い名: {外}（列の名は {'・'.join(見出し(タブ))}）")
        値: dict = {}
        for k, v in x.items():
            属 = 名から[k]
            if 属 in 値 and 値[属] != v:
                raise ValueError(f"{タブ} の行の {属} を 2 つの名で違う値で渡した（{値[属]!r} と {v!r}）")
            値[属] = v
    else:
        値 = {a: getattr(x, a) for a in 属たち if hasattr(x, a)}
    out = {}
    for a in 属たち:
        v = 値.get(a)
        if a == "反映済み":
            out[a] = _反映済みか(v)
        elif a == "行":
            out[a] = v
        elif a == "選択肢の振り分け":
            out[a] = {k: [行で受ける("振り分け", f) for f in fs] for k, fs in (v or {}).items()}
        elif a in ("確認範囲", "適用する確認範囲"):
            out[a] = 確認範囲の字(v)
        elif a == "訂正元":
            out[a] = 訂正元の字(v)
        else:
            out[a] = _字(v).strip()
    return 形(**out)


def _配列を読む(v, 名: str) -> list:
    if v is None or v == "":
        return []
    if isinstance(v, str):
        if not v.strip():
            return []
        try:
            v = json.loads(v)
        except (ValueError, TypeError) as e:
            raise ValueError(f"{名} は JSON 配列で渡す（{e}）") from e
    if not isinstance(v, (list, tuple)):
        raise ValueError(f"{名} は JSON 配列で渡す")
    return list(v)


def _範囲の日の字(v, 単位: str, 名: str) -> str:
    s = _字(v).strip()
    if not s:
        return ""
    if 単位 in ("継続", "支給月"):
        s = 月の形(s)
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", s):
            raise ValueError(f"{名} は支給月 YYYY-MM で渡す")
    elif 単位 == "日付":
        try:
            if date.fromisoformat(s).isoformat() != s:
                raise ValueError(s)
        except ValueError as e:
            raise ValueError(f"{名} は日付 YYYY-MM-DD で渡す") from e
    elif 単位 == "年度" and not re.fullmatch(r"\d{4}", s):
        raise ValueError(f"{名} は年度 YYYY で渡す（支給月と読み替えない）")
    return s


def 確認範囲を読む(v) -> list[dict]:
    """対象×項目×適用範囲の配列を読む。本文・番号・受領順から範囲を作らない。旧空は []。"""
    out = []
    for i, r in enumerate(_配列を読む(v, "確認範囲"), 1):
        if not isinstance(r, dict) or set(r) - {"段", "対象", "項目", "適用", "場面", "原本参照", "対象箇所", "効く月"}:
            raise ValueError(f"確認範囲の {i} 個目は 段・対象・項目・適用 と任意の 場面・原本参照・対象箇所・効く月 で渡す")
        段, 対, 項 = (_字(r.get(k)).strip() for k in ("段", "対象", "項目"))
        if 段 not in ("会社", "勤務の型", "人") or not 項 or (段 != "会社" and not 対):
            raise ValueError(f"確認範囲の {i} 個目に 段・対象・項目 が足りないか、段が読めない")
        if 段 == "会社":
            if 対 not in ("", "会社"):
                raise ValueError("会社段の確認範囲の対象は 会社（型・人の範囲へ広げない）")
            対 = "会社"
        適用 = r.get("適用")
        if not isinstance(適用, dict) or set(適用) - {"単位", "開始", "終了"}:
            raise ValueError("確認範囲の 適用 は 単位・開始・終了 で渡す")
        単位 = _字(適用.get("単位")).strip()
        if 単位 not in ("継続", "支給月", "日付", "年度"):
            raise ValueError("確認範囲の 適用の単位 は 継続・支給月・日付・年度 のどれか")
        始 = _範囲の日の字(適用.get("開始"), 単位, "確認範囲の開始")
        終 = _範囲の日の字(適用.get("終了"), 単位, "確認範囲の終了")
        if 単位 != "継続" and not 始:
            raise ValueError("継続でない確認範囲には適用の開始が要る")
        if 単位 != "継続" and not 終:
            終 = 始
        if 始 and 終 and 始 > 終:
            raise ValueError("確認範囲の終了が開始より前")
        x = {"段": 段, "対象": 対, "項目": 項, "適用": {"単位": 単位}}
        x["適用"].update({k: w for k, w in (("開始", 始), ("終了", 終)) if w})
        x.update({k: _字(r[k]).strip() for k in ("場面", "原本参照", "対象箇所") if _字(r.get(k)).strip()})
        if 月 := _範囲の日の字(r.get("効く月"), "支給月", "確認範囲の効く月"):
            if 単位 in ("継続", "支給月") and 終 and 月 > 終:
                raise ValueError("確認範囲の効く月が適用の終了より後")
            x["効く月"] = 月
        if x not in out:
            out.append(x)
    return out


def 確認範囲の字(v) -> str:
    xs = 確認範囲を読む(v)
    return json.dumps(xs, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if xs else ""


def 訂正元を読む(v) -> list[dict]:
    """受領原本に明示された訂正関係。旧原本が未特定でも範囲は保持する。"""
    out = []
    for r in _配列を読む(v, "訂正元"):
        if not isinstance(r, dict) or set(r) - {"問いの鍵", "原本リンク", "範囲"}:
            raise ValueError("訂正元は 問いの鍵・原本リンク・範囲 の配列で渡す")
        範囲 = 確認範囲を読む(r.get("範囲"))
        if not 範囲:
            raise ValueError("訂正元には訂正する対象・項目・適用範囲が要る")
        x = {"問いの鍵": _字(r.get("問いの鍵")).strip(), "原本リンク": _字(r.get("原本リンク")).strip(), "範囲": 範囲}
        if x not in out:
            out.append(x)
    return out


def 訂正元の字(v) -> str:
    xs = 訂正元を読む(v)
    return json.dumps(xs, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if xs else ""


def 原本の参照(v) -> str:
    """原本の同一性。Drive の同じ file id の URL 表記だけそろえ、名・回答日から同一視しない。"""
    s = _字(v).strip()
    p = urlparse(s)
    if p.hostname in ("drive.google.com", "docs.google.com"):
        m = re.search(r"/(?:d|folders)/([^/]+)", p.path)
        k = m.group(1) if m else (parse_qs(p.query).get("id") or [""])[0]
        if k:
            return "drive:" + k
    return s


def _範囲の軸(s: dict) -> tuple:
    return s["段"], s["対象"], s["項目"]


def _範囲の期間(s: dict) -> tuple[str, str, str]:
    p = s["適用"]
    単位 = "支給月" if p["単位"] == "継続" else p["単位"]
    始 = max(p.get("開始", ""), s.get("効く月", "")) if 単位 == "支給月" else p.get("開始", "")
    return 単位, 始, p.get("終了", "9999-99-99")


def 確認範囲が重なる(a: dict, b: dict, *, 支給月: str = "") -> bool:
    """同じ段・対象・項目で期間が重なるか。原本が変わっても影響の重なりは消さない。"""
    a, b = 確認範囲を読む([a])[0], 確認範囲を読む([b])[0]
    if 支給月 and (not _範囲の月に当たる(a, 月の形(支給月)) or not _範囲の月に当たる(b, 月の形(支給月))):
        return False
    if _範囲の軸(a) != _範囲の軸(b) or (a.get("場面") and b.get("場面") and a["場面"] != b["場面"]):
        return False
    au, ab, ae = _範囲の期間(a)
    bu, bb, be = _範囲の期間(b)
    return au == bu and max(ab, bb) <= min(ae, be)


def 確認範囲が覆う(a: dict, b: dict, *, 支給月: str = "") -> bool:
    """a が b の全範囲を満たすか。限定した場面・別の原本読取りを全体へ広げない。"""
    a, b = 確認範囲を読む([a])[0], 確認範囲を読む([b])[0]
    if not 確認範囲が重なる(a, b, 支給月=支給月) or (a.get("場面") and a.get("場面") != b.get("場面")):
        return False
    if b.get("原本参照") and 原本の参照(a.get("原本参照")) != 原本の参照(b["原本参照"]):
        return False
    if b.get("対象箇所") and a.get("対象箇所") != b["対象箇所"]:
        return False
    if not 支給月 and a["適用"]["単位"] not in ("継続", "支給月") and a.get("効く月", "") > b.get("効く月", ""):
        return False
    _, ab, ae = _範囲の期間(a)
    _, bb, be = _範囲の期間(b)
    return ab <= bb and ae >= be


def _範囲の月に当たる(s: dict, 支給月: str) -> bool:
    if 支給月 and s.get("効く月", "") > 支給月:
        return False
    if not 支給月 or s["適用"]["単位"] not in ("継続", "支給月"):
        return True   # 日付と年度を支給月へ推し替えない。日→月は締めの口が渡す範囲で絞る
    _, 始, 終 = _範囲の期間(s)
    return 始 <= 支給月 <= 終


def _期間の数(s: dict) -> tuple[int, int]:
    単位, 始, 終 = _範囲の期間(s)

    def 数(v, 空):
        if not v or v == "9999-99-99":
            return 空
        if 単位 == "日付":
            return date.fromisoformat(v).toordinal()
        if 単位 == "年度":
            return int(v)
        年, 月 = (int(x) for x in v.split("-"))
        return 年 * 12 + 月 - 1

    return 数(始, -10**9), 数(終, 10**9)


def _期間を替える(s: dict, 始: int, 終: int) -> dict:
    単位 = s["適用"]["単位"]

    def 字(v):
        if 単位 == "日付":
            return date.fromordinal(v).isoformat()
        if 単位 == "年度":
            return f"{v:04d}"
        年, 月 = divmod(v, 12)
        return 口.支給月の字.字にする(年, 月 + 1, "中")   # 継続・支給月 の単位＝支給月の字

    p = {"単位": 単位}
    if 始 > -10**9:
        p["開始"] = 字(始)
    if 終 < 10**9:
        p["終了"] = 字(終)
    return {**s, "適用": p}


def 確認範囲の重なり(必要な範囲, 満たす範囲, *, 支給月: str = "") -> list[dict]:
    """必要範囲へ確定範囲を交差する。原本・場面を失わず、支給月と勤務日/年度を混ぜない。"""
    月 = 月の形(支給月)
    out = []
    for s in 確認範囲を読む(必要な範囲):
        for c in 確認範囲を読む(満たす範囲):
            if not 確認範囲が重なる(s, c) or not _範囲の月に当たる(s, 月) or not _範囲の月に当たる(c, 月):
                continue
            if c.get("場面") and c.get("場面") != s.get("場面"):
                continue
            if s.get("原本参照") and 原本の参照(c.get("原本参照")) != 原本の参照(s["原本参照"]):
                continue
            if s.get("対象箇所") and c.get("対象箇所") != s["対象箇所"]:
                continue
            ab, ae = _期間の数(s)
            bb, be = _期間の数(c)
            x = _期間を替える(s, max(ab, bb), min(ae, be))
            if 効く := max(s.get("効く月", ""), c.get("効く月", "")):
                x["効く月"] = 効く
            if x not in out:
                out.append(x)
    return out


def 確認範囲から引く(範囲, 済んだ範囲, *, 支給月: str = "") -> list[dict]:
    """対象×項目ごとに満たした期間だけを引く。問い全体の取り下げ・最新日時で消さない。"""
    out = 確認範囲を読む(範囲)
    月 = 月の形(支給月)
    for cut in 確認範囲を読む(済んだ範囲):
        残り = []
        for s in out:
            if not 確認範囲が重なる(s, cut) or not _範囲の月に当たる(cut, 月):
                残り.append(s)
                continue
            if cut.get("場面") and cut.get("場面") != s.get("場面"):
                残り.append(s)   # 条件つきの回答で無条件の問いを閉じない
                continue
            if s.get("原本参照") and 原本の参照(cut.get("原本参照")) != 原本の参照(s["原本参照"]):
                残り.append(s)
                continue
            if s.get("対象箇所") and cut.get("対象箇所") != s["対象箇所"]:
                残り.append(s)
                continue
            if s["適用"]["単位"] not in ("継続", "支給月") and not 月 and cut.get("効く月", "") > s.get("効く月", ""):
                残り.append(s)   # 下限だけの 2 軸で「効く月より前」を失わない。月を持つ呼出し側で限定する
                continue
            始, 終 = _期間の数(s)
            切始, 切終 = _期間の数(cut)
            if 始 < 切始:
                残り.append(_期間を替える(s, 始, min(終, 切始 - 1)))
            if 終 > 切終:
                残り.append(_期間を替える(s, max(始, 切終 + 1), 終))
        out = 残り
    return out


起きた時に確かめる = "起きた時に確かめる"
その月だけの物 = "その月だけの物"   # その月だけの物の問いの 何が無いか（字の頭）。月ごとに聞き直す原本の事実
# 問いの 2 種類（オーナーの決定 2026-11-16）。確認ページは 1 枚の中で前半＝会社の決まり・後半＝原本の 2 部に並べる。
# 会社の決まりの反映先は 型の口.会社の決まりの先か・段 → タブは 型の口.段のタブ が決める（写さない）
種類たち = ("会社の決まり", "原本")


def _何の項目(何: str) -> str | None:
    """何が無いか の字 → 項目の名（`法の線: X（…）`・足りない訳の字・項目の名そのもの）。項目でなければ None。"""
    from 芯 import 設定 as _設定の表   # 足りない訳の字から名を戻す形は 芯/設定 の 1 か所
    m = re.match(r"法の線: ([^\s（「]+)", 何)
    名 = m.group(1) if m else (_設定の表.足りない訳の名(何) or 何)
    try:
        口.項目(名)
        return 名
    except (KeyError, ValueError):
        return None


def 種類(行: dict) -> str:
    """問いの種類（会社の決まり／原本）。問いの行の列だけから決まる（設問 と 確認ページ が呼ぶ 1 か所）。

    行の `種類` が勝つ（種が自分の種類を持つ）。無ければ反映先: 全部 会社の決まりの先なら会社の決まり・ほかの先があれば原本。
    反映先も無ければ 何が無いか: 空＝会社の決まり・項目でない（原本の名）＝原本・項目ならその段（会社・勤務の型・事務所＝会社の決まり）。"""
    if 行.get("種類") in 種類たち:
        return 行["種類"]
    先たち = 口.反映先を読む(行.get("反映先"))
    if 先たち:
        return "会社の決まり" if all(口.会社の決まりの先か(w) for w in 先たち) else "原本"
    何 = str(行.get("何が無いか", "")).strip()
    if not 何:
        return "会社の決まり"
    名 = _何の項目(何)
    if 名 is None:
        return "原本"
    return "会社の決まり" if 口.決まりの段か(口.項目(名).get("段")) else "原本"


def その月だけの物か(行: dict) -> bool:
    何 = str(行.get("何が無いか", "")).strip()
    return 何 == その月だけの物 or 何.startswith(その月だけの物 + ":")


def 問いの人(行: dict) -> list[str]:
    """問いの人＝確認範囲の 段＝人 の 対象（並びの順・重ねない）。問いの欄 対象 は札だけで、人をそこから読まない。"""
    try:
        範囲 = 確認範囲を読む(行.get("確認範囲"))
    except ValueError:
        範囲 = []
    return list(dict.fromkeys(str(r["対象"]) for r in 範囲 if r["段"] == "人"))


def まとまり(行: dict) -> str:
    """確認ページの並びのまとまり（rule／person／once／later）。問いの行の列だけから決める（LLM も種も書かない）。

    later＝答え方の例に 起きた時に確かめる がある（まだ起きていない事）・rule＝会社の決まり・person＝問いの人が 1 人で
    その月だけの物でない（その人の事実）・once＝ほか（その月だけの事・何人かに 1 つの答えで効く事）。前の版の行も同じ列から
    同じまとまりになる。"""
    例 = 行.get("答え方の例") or ()
    if isinstance(例, str):
        例 = 例.split("／")
    if any(str(x).strip().removesuffix("（推奨）") == 起きた時に確かめる for x in 例):
        return "later"
    if 種類(行) == "会社の決まり":
        return "rule"
    if not その月だけの物か(行) and len(問いの人(行)) == 1:
        return "person"
    return "once"


# --- 鍵 ---------------------------------------------------------------------------------------------------------

def 鍵を振る(今の表: 表 | None = None, 頭: str = "Q") -> str:
    """まだ使っていない問いの鍵を 1 つ返す（`鍵たちを振る` の 1 個＝振り方は 1 か所）。"""
    return 鍵たちを振る(今の表, 1, 頭)[0]


def 鍵たちを振る(今の表: 表 | None, 数: int, 頭: str = "Q", 使った: set[str] | None = None) -> list[str]:
    """まだ使っていない問いの鍵を 数 個返す（今の表の鍵と 使った（この回で既に振った鍵）のどちらとも重ならない）。"""
    済 = {x.鍵 for x in (今の表.問いたち if 今の表 else [])} | set(使った or ())
    out: list[str] = []
    n = len(済) + 1
    while len(out) < 数:
        k = f"{頭}{n}"
        if k not in 済:
            out.append(k)
            済.add(k)
        n += 1
    return out


# --- 書く手順 ------------------------------------------------------------------------------------------------------

def _行の値(タブ: str, x, 頭: list[str] | None = None) -> list[str]:
    逆 = {v: k for k, v in _列[タブ].items()}
    out = []
    for 列名 in 頭 or 見出し(タブ):   # 頭＝型と違う並びで組む時だけ渡す
        v = getattr(x, 逆[列名]) if 列名 in 逆 else ""
        if 列名 in ("確認範囲", "適用する確認範囲"):
            v = 確認範囲の字(v)
        elif 列名 == "訂正元":
            v = 訂正元の字(v)
        if isinstance(v, bool):
            v = 済 if v else ""
        out.append(_字(v))
    return out


def _行を足す(タブ: str, 行たち: list[list[str]]) -> dict:
    """足す行は名で持つ（{列の名: 値}＝型の見出しの名）。書く手順を当てる が在る表の見出しの位置へ名で置く（位置で書かない）。"""
    頭 = 見出し(タブ)
    return {"する": "行を足す", "ファイル": ファイル(), "タブ": Driveのタブ(タブ),
            "値": [dict(zip(頭, r)) for r in 行たち], "書き方": 口.字のまま}


def _値を書く(タブ: str, 行: int, 値たち: dict[str, str], 頭: list[str] | None = None) -> list[dict]:
    """1 行の中の列（列の名 → 値）を書く手順。並んだ列は 1 つの範囲にまとめる（頭＝型と違う並びで書く時だけ渡す）。"""
    頭 = 頭 or 見出し(タブ)
    位置 = sorted((頭.index(k) + 1, _字(v)) for k, v in 値たち.items())
    手順 = []
    i = 0
    while i < len(位置):
        j = i
        while j + 1 < len(位置) and 位置[j + 1][0] == 位置[j][0] + 1:
            j += 1
        始, 終 = 列の字(位置[i][0]), 列の字(位置[j][0])
        範囲 = f"{始}{行}" if i == j else f"{始}{行}:{終}{行}"
        手順.append({"する": "値を書く", "ファイル": ファイル(), "タブ": Driveのタブ(タブ), "範囲": 範囲,
                   "値": [[v for _, v in 位置[i:j + 1]]], "書き方": 口.字のまま})
        i = j + 1
    return 手順


_URL = re.compile(r"(?i)\b(?:https?|ftp|file)://|\bwww\.[^\s]+\.[a-z]{2,}")


def URLの無い文(文, 名: str = "問いの文") -> str:
    """問いの文に URL を入れない（確認ページへのリンクは 1_問い の列 確認ページへのリンク だけが持つ）。在れば ValueError。"""
    m = _URL.search(_字(文))
    if m:
        raise ValueError(f"{名} に URL（{m.group(0)}…）を入れない。リンクは列 確認ページへのリンク に書き、文は問いだけにする")
    return _字(文)


def 質問の字(x) -> str:
    """問いの文を比べる形（改行を空白へ・前後の空白を外す）。"""
    return _字(x).replace("\n", " ").strip()


def 同じ文か(文, 質問) -> bool:
    """問いの文と質問の字が同じ問いか（選択肢が 3 つ以上で「どちら」を「どれ」に替えた形も同じ）。
    読んだ時刻の確認は（欄, 出所, 印）の鍵で照らす（2026-12-04 より前の文で聞いた問いも今の文と同じ問い）。"""
    a, b = 質問の字(文), 質問の字(質問)
    ka, kb = 読んだ時刻の確認の鍵(a), 読んだ時刻の確認の鍵(b)
    if ka or kb:
        return ka == kb
    return bool(b) and (a == b or a == b.replace("どちら", "どれ"))


def 同じ問いたち(今の表: 表 | None, 顧客ID: str | None, 文: str, 月: str, 月ごと: bool, *,
            確認範囲=None, 仕事: str = "") -> list[問い]:
    """「同じ問いか」の決まりの 1 か所（設問の照らし `設問._同じ問いたち` と 問いを足す の両方がこれを使う）。
    取り下げていない・同じ顧客（顧客ID が空の問いも含む・顧客ID が None なら全部）・同じ文の問いを聞いた順に。
    月ごと（毎月同じ文で聞く問い＝原本の事実・その月だけの物）は同じ支給月に聞いた問いだけを同じと見る。
    仕事 の違う問いは同じと見ない。1_問い の 仕事 は畳んだ列＝読んだ問いの 仕事 は空＝空は分けない。"""
    if 今の表 is None:
        return []
    月 = 月の形(月) if 月ごと else ""
    範囲 = 確認範囲を読む(確認範囲)
    if 範囲:
        return [q for q in 今の表.問いたち if q.状態 != 取り下げ
                and (顧客ID is None or _社字(q.顧客ID) == _社字(顧客ID)) and (not 仕事 or not q.仕事 or q.仕事 == 仕事)
                and any(確認範囲が重なる(a, b) for a in 確認範囲を読む(q.確認範囲) for b in 範囲)
                and (not 月ごと or 月の形(q.聞いた支給月) == 月)]
    return [q for q in 今の表.問いたち if q.状態 != 取り下げ
            and (顧客ID is None or _社字(q.顧客ID) in (_社字(顧客ID), ""))
            and 同じ文か(q.文, 文)
            and (not 月ごと or 月の形(q.聞いた支給月) == 月)]


def 答えの行たち(t) -> list[dict]:
    """表の 11_調べの記録 の 方法＝答え の行（芯の行）。人の答えを読む 1 か所（表は 表 か 読んだ表の dict）。"""
    行たち = t.get("調べの記録") if isinstance(t, dict) else getattr(t, "調べの記録", None)
    return [r for r in 行たち or () if isinstance(r, dict) and r.get("方法") == 答えの表.答えの方法]


def 取り下げか(q) -> bool:
    """1_問い の 取り下げ（空か「YYYY-MM-DD 訳」）が在る問いか。前の形の 状態=取り下げ も同じに読む。取り下げを決める 1 か所。"""
    return bool(_字(getattr(q, "取り下げ", "")).strip()) or getattr(q, "状態", None) == 取り下げ


def _問いを書く(問いたち: list[問い]) -> list[dict]:
    """新しい問いを 1_問い のタブへ足す手順。選択肢ごとの候補は 前提 の "振り分けの候補" に入れて行と一緒に書く
    （候補の置き場は前提の 1 か所・ほかのタブへ候補の行を書かない）。"""
    行たち = [_行の値("問い", q) for q in 問いたち]
    return [dict(_行を足す("問い", 行たち), 証=[_行の証("問い", r) for r in 行たち])] if 行たち else []


def _行の証(タブ: str, 値たち) -> str:
    """この口の書く口（_問いを書く）が組んだ書く手順に付ける証（タブの役と、書いた後の行の
    値の証＝`_書く口の証`・手元の鍵で組む＝値から式で組み直せない）。書く手順を当てる が書いた後の表を照らす時
    （`書いた後の表の外の訳`）、在る行の書き換え（状態・反映済み・反映した日）と 月ごと の付いた問いの行は、この証が手順に
    在る時だけ通す＝手で組んだ 値を書く・自分で組んだ証が書く口を飛ばして済・状態を書く道を作らない。"""
    return _証.出す("質問と回答の書く口:" + タブ, [_字(v).strip() for v in 値たち])


def _行の証が在る(証たち, タブ: str, 値たち) -> bool:
    return _証.合う(証たち, "質問と回答の書く口:" + タブ, [_字(v).strip() for v in 値たち])


_証の列 = ("会社", "支給月", "質問", "月ごと", "確認範囲")   # 配送番号は意味と別。範囲の差し替えを証で照らす


def _月ごとの値(問いの行: dict) -> list[str]:
    return [確認範囲の字(問いの行.get(k)) if k == "確認範囲" else
            (_字(問いの行.get(k)) if k != "月ごと" else repr(問いの行.get(k))) for k in _証の列]


def _月ごとの証(問いの行: dict) -> str:
    """設問が返した問いの行の 月ごと の証（行を決める列と 月ごと の証＝`_書く口の証`）。付けるのは `設問.まとめる` だけ、照らすのは
    `問いを足す` だけ＝手で組んだ行・月ごと を書き換えた行・別の問いの行の 月ごと を持ってきた行・自分で組んだ証は合わず止まる。"""
    return _証.出す("設問の月ごと", _月ごとの値(問いの行))


def _行の月ごと(問いの行: dict | None, 文: str) -> bool:
    """設問が返した問いの行（`設問.まとめる` の 問い の 1 行）が持つ 月ごと（毎月同じ文で聞く問いか）。
    月ごと は設問だけが決める＝行に無い・真偽でない・行の 質問 がこの問いの文と違う（分からない の添え書きは外して照らす）・
    設問の付けた 月ごとの証 が合わないなら ValueError（呼ぶ側が値を選ぶ道を作らない）。"""
    if not isinstance(問いの行, dict) or not isinstance(問いの行.get("月ごと"), bool):
        raise ValueError("問いの行 は設問が返した問いの行をそのまま渡す（列 月ごと が true か false の行＝設問.まとめる の 問い）")
    文 = 質問の字(文).removesuffix(先方に確かめる)
    if not 同じ文か(文, 質問の字(問いの行.get("質問")).removesuffix(先方に確かめる)):
        raise ValueError(f"問いの行の 質問 {質問の字(問いの行.get('質問'))!r} が問いの文 {文!r} と違う（その問いの行を渡す）")
    if not _証.合う([問いの行.get("月ごとの証")], "設問の月ごと", _月ごとの値(問いの行)):
        raise ValueError(_証.合わない時の文("問いの行 の 月ごとの証"))
    return 問いの行["月ごと"]


def 問いを足す(今の表: 表, 顧客ID: str, 聞いた支給月: str, 聞いた日: str, 文: str, リンク: str,
            選択肢の振り分け: dict[str, list[振り分け]] | None = None, 鍵: str | None = None,
            問いの行: dict | None = None) -> tuple[問い, list[dict]]:
    """鍵を振った新しい問い（状態はリンクが在れば 聞いている・空なら まだ聞いていない）と、それを足す手順。選択肢の振り分けの鍵はこの問いの鍵にそろえる。
    毎月聞く問いか（月ごと）は 問いの行（設問が返した行）の列 月ごと だけが決める（呼ぶ側は値を選べない）。答え済みかでは
    止めない（答え済みかは網の空で 設問 が決める）。どちらの仕事（締め・計算）の問いかも
    問いの行の列 仕事 だけが決める＝問いの行 を渡さなければ ValueError（1_問い の 仕事 を空で書かない）。
    聞いた支給月 は YYYY-MM だけ書ける（記録の月＝「共通」や空などほかの形は ValueError。効く月は答えの行の 効く月）。
    鍵 を渡せばその鍵で足す（確認ページに出した問いの鍵＝設問が `鍵たちを振る` で振った鍵。空・今の表に在る鍵は ValueError）。
    問いはいつも事務所の担当者が答える（誰の答え待ちかの列は持たない）。"""
    if 問いの行 is not None and 鍵 is not None and _字(問いの行.get("問いの鍵")).strip() not in ("", _字(鍵).strip()):
        raise ValueError(f"問いの行の 問いの鍵 {問いの行.get('問いの鍵')!r} と 鍵 {鍵!r} が違う（その問いの行を渡す）")
    return _問いを足す(今の表, 顧客ID, 聞いた支給月, 聞いた日, 文, リンク, 選択肢の振り分け, 鍵, _行の月ごと(問いの行, 文),
                     _行の仕事(問いの行), 確認範囲=(問いの行 or {}).get("確認範囲"), 前提=前提の字(問いの行))


def 問いたちを足す(今の表: 表, 顧客ID: str, 聞いた支給月: str, 聞いた日: str, リンク: str,
              足すたち: list[dict]) -> tuple[list[問い], list[dict]]:
    """まとめた問いを 1_問い へ 1 回で書く 1 本の口の中身（問いを書く道はこれだけ）。
    足すたち＝{文, 問いの行, 鍵, 選択肢の振り分け} の並び（`設問.まとめる` の 問い の行ごと・選択肢の振り分けは確認ページが組む）。
    1 問ごとに `問いを足す` と同じ決まりで照らし、先に足した問いも今の表に在る物として照らす（同じ鍵・同じ文を 2 つ足さない）。
    1 問でも決まりの外なら ValueError（問いの鍵を名指し・1 つも書かない）。手順は `_問いを書く` の 1 回。"""
    qs: list[問い] = []
    for x in 足すたち:
        t = replace(今の表 or 表(), 問いたち=[*(今の表.問いたち if 今の表 else []), *qs])
        try:
            q, _ = 問いを足す(t, 顧客ID, 聞いた支給月, 聞いた日, x["文"], リンク, x.get("選択肢の振り分け"), x.get("鍵"),
                          x.get("問いの行"))
        except ValueError as e:
            raise ValueError(f"問い {_字(x.get('鍵')).strip() or x.get('文')!r}: {e}（1 つも書かない）") from e
        qs.append(q)
    return qs, (_問いを書く(qs) if qs else [])


def 仕事たち() -> tuple[str, ...]:
    """1_問い の 仕事 の選べる値（正本は 型.json＝`型の口.仕事たち` の 1 か所から引く。空は入っていない）。"""
    return 口.仕事たち()


def _仕事の字(v, 訳: str) -> str:
    """1_問い の列 仕事 へ書く字。選べる値（締め・計算）のどれでもなければ ValueError（空も推さずに止める）。"""
    字 = _字(v).strip()
    if 字 not in 仕事たち():
        raise ValueError(f"{訳} の 仕事 {v!r} は {'・'.join(仕事たち())} のどれでもない")
    return 字


def _行の仕事(問いの行: dict | None) -> str:
    """設問が返した問いの行の 仕事（締め／計算＝設問が項目.json の 仕事 から決めた値）。仕事を決めるのは設問だけ＝
    行を渡さない・行の 仕事 が選べる値でなければ ValueError（空で書かない・ここで推さない）。"""
    if 問いの行 is None:
        raise ValueError("問いの行 が無い＝仕事（締め・計算）が読めない（設問.まとめる が返したその問いの行を 問いの行 に渡す）")
    return _仕事の字(問いの行.get("仕事"), "問いの行（設問.まとめる が返した行をそのまま渡す）")


def _問いを足す(今の表: 表, 顧客ID: str, 聞いた支給月: str, 聞いた日: str, 文: str, リンク: str,
            選択肢の振り分け: dict[str, list[振り分け]] | None, 鍵: str | None,
            月ごと: bool, 仕事: str, *, 確認範囲=None, 前提: str = "") -> tuple[問い, list[dict]]:
    """問いを足す の中身（月ごと は `_行の月ごと` が問いの行から読んだ値だけを受ける。前提 は `前提の字` の字）。"""
    範囲 = 確認範囲の字(確認範囲)
    外 = _問いの決まりの外(今の表, 顧客ID, 聞いた支給月, 文, 鍵, 月ごと, 確認範囲=範囲, 仕事=仕事)
    if 外:
        raise ValueError(外[0])
    鍵 = 鍵を振る(今の表) if 鍵 is None else _字(鍵).strip()
    振 = {k: [replace(f, 鍵=鍵, 顧客ID=f.顧客ID or 顧客ID, 反映済み=False, 反映した日="", 選択肢=k, 行=None, 回答日="") for f in v]
         for k, v in (選択肢の振り分け or {}).items()}
    if 外 := 前提と振り分けの外(鍵, 前提, 振):   # 前提の選択肢と候補がそろわない問いを書かない
        raise ValueError("／".join(外) + "＝設問から問いの行を組み直し、選択肢と振り分けをそろえて足す")
    外 = _候補の振り分けの外([f for v in 振.values() for f in v])
    if 外:   # 選んだ時に 振り分けを書く が拒む候補を先に止める（答えが届いてから行き止まりにしない）
        raise ValueError(外[0])
    if 外 := 仕事と反映先の外(仕事, [f for v in 振.values() for f in v], 鍵):   # 候補の反映先は問いの行の 仕事 とそろう
        raise ValueError(外[0])
    if 外 := 前提の空の外(鍵, 前提):   # 何を読んで・なぜ足りないかの無い問いは書かない
        raise ValueError(外[0])
    前提 = _前提に候補を入れる(鍵, 前提, 振)
    q = 問い(鍵, 顧客ID, 聞いた支給月, 聞いた日, 文, リンク, 聞いている if _字(リンク).strip() else まだ聞いていない, 振, 仕事=仕事, 月ごと=_月ごとの字[月ごと], 確認範囲=範囲,
           前提=_字(前提))
    return q, _問いを書く([q])


セルの字の上限 = 50000   # 表の 1 つのセルに入る字の上限（表の側の決まり＝緩めない。超える前提は切り抜きを小さくして出し直す）
# 前提に持たない列: 1_問い のほかの列が正本の物（鍵・文・確認範囲・聞いた日・支給月・月ごと・仕事）と、設問だけが付ける証
_前提に持たない = ("問いの鍵", "質問", "確認範囲", "聞いた日", "支給月", "月ごと", "仕事", "月ごとの証")
振り分けあり = "振り分けあり"   # 前提の選択肢の印＝問いの行でこの選択肢が振り分けを持っていた（候補が前提の 振り分けの候補 に要る）


def 前提の字(問いの行: dict | None) -> str:
    """設問が返した問いの行 → 1_問い の列 前提 へ書く字（確認ページの前提の正本＝出し直す時はここから組み直す）。
    1_問い のほかの列が持つ物（`_前提に持たない`）は持たない（写しを作らない）。選択肢は 振り分け だけ外して持つ（見出し・
    変わる事 は前提・候補は `_前提に候補を入れる` が前提の 振り分けの候補 へ入れる）。字が `セルの字の上限` を超えれば ValueError＝問いの鍵を名指しし、切り抜きを小さくして組み直させる
    （黙って切り詰めない・上限を緩めない）。問いの行 None は空（問いを足す は 仕事 が読めず先に止まる）。"""
    if 問いの行 is None:
        return ""
    d = {k: v for k, v in 問いの行.items() if k not in _前提に持たない}
    if isinstance(d.get("選択肢"), list):   # 選択肢は見出し・変わる事 などを持ち、振り分けだけ外す（候補は前提の 振り分けの候補）
        d["選択肢"] = [{**{k: v for k, v in o.items() if k not in ("振り分け", 振り分けあり)},
                       **({振り分けあり: True} if o.get("振り分け") else {})} if isinstance(o, dict) else o
                      for o in d["選択肢"]]   # 振り分けを持つ選択肢には印だけ残す＝候補が要る選択肢を前提が覚える
    字 = json.dumps(d, ensure_ascii=False, sort_keys=True)
    if len(字) > セルの字の上限:
        raise ValueError(f"問い {_字(問いの行.get('問いの鍵')).strip() or '鍵なし'} の前提が {len(字)} 字＝表の 1 つのセルの上限 "
                         f"{セルの字の上限} 字を超える（切り抜きの画像を小さくするか枚数を減らして問いの行を組み直す）")
    return 字


def _前提に候補を入れる(鍵: str, 前提: str, 振: dict[str, list[振り分け]]) -> str:
    """前提の JSON に 振り分けの候補（見出し → [{対象, 書き先, 何を, 値, 効く月}]）を入れた字（答えの表.md・答えの行を組む が
    `_前提の候補` で引く正本）。候補が無ければ前提をそのまま返す。上限を超えれば ValueError（`前提の字` と同じ決まり）。"""
    if not 振:
        return 前提
    d = json.loads(前提) if _字(前提).strip() else {}
    d["振り分けの候補"] = {見: [{"対象": f.対象, "書き先": f.反映先, "何を": f.何を, "値": f.値, "効く月": f.効く月} for f in fs]
                        for 見, fs in 振.items()}
    字 = json.dumps(d, ensure_ascii=False, sort_keys=True)
    if len(字) > セルの字の上限:
        raise ValueError(f"問い {鍵} の前提が 振り分けの候補 を入れて {len(字)} 字＝表の 1 つのセルの上限 {セルの字の上限} 字を超える")
    return 字


def 選択肢の見出し(o) -> str:
    """選択肢（見出しの字か {"見出し": …} の dict）→ 振り分けを引く見出し（「（補足に…）」を落とす）。
    前提の選択肢と 振り分けの候補 の見出しを照らす 1 か所の読み（確認ページもこれを使う）。"""
    見 = _字(o.get("見出し", "") if isinstance(o, dict) else o).strip()
    if m := re.fullmatch(r"(.+?)（(補足に[^）]*)）", 見):
        見 = m.group(1)
    return 見


def 前提と振り分けの外(鍵: str, 前提: str, 選択肢の振り分け: dict | None) -> list[str]:
    """1_問い の列 前提 の選択肢と 振り分けの候補 の見出しが合わない訳たち（合えば空）。両方向を照らす:
    - 候補の見出しが前提の選択肢に無い＝ページに出ない候補が残る。
    - 前提の選択肢のうち印 `振り分けあり`（問いの行で振り分けを持っていた）の物に候補が無い＝選んでも `答えを書く` が
      答えの行だけ書いて問いが閉じない（答えが効かない選択肢をお客さんに見せ、同じ問いが出し直され続ける）。印の無い選択肢
      （字だけの事実の選択肢・ほかの答え など＝もとから振り分けの無い選択肢）は候補が無くてよい。
    前提が空（前の版で足した問い）は照らさない（出し直す時は `前提を読む` が止める）。"""
    字 = _字(前提).strip()
    if not 字:
        return []
    try:
        d = json.loads(字)
    except ValueError:
        d = None
    if not isinstance(d, dict):
        return [f"問い {鍵} の前提が読めない（前提の字 の形でない）"]
    選 = d.get("選択肢")
    if 選 is None:
        選 = []
    if not isinstance(選, list) or not all(isinstance(o, (str, dict)) for o in 選):
        return [f"問い {鍵} の前提の 選択肢 が選択肢の並びでない（前提の字 の形でない）"]
    見たち = [h for h in dict.fromkeys(選択肢の見出し(o) for o in 選) if h not in 開いたままの見出し]
    振 = 選択肢の振り分け or {}
    訳 = []
    if 外 := [k for k in 振 if k not in 見たち]:
        訳.append(f"問い {鍵} の 振り分けの候補 の見出し（{'・'.join(外)}）が前提の選択肢に無い（前提と振り分けが合わない）")
    要る = [h for h in dict.fromkeys(選択肢の見出し(o) for o in 選 if isinstance(o, dict) and o.get(振り分けあり))
          if h not in 開いたままの見出し]
    if 無 := [h for h in 要る if h not in 振]:
        訳.append(f"問い {鍵} の前提の選択肢（{'・'.join(無)}）に 振り分けの候補 が無い＝選んでも答えが効かない"
                  "（前提と振り分けが合わない）")
    return 訳


def 前提を読む(q: 問い) -> dict:
    """1_問い の列 前提 → 確認ページの前提の dict（`前提の字` の逆）。空（前の版で足した問い）・読めない字は ValueError
    （前提を推さない・ほかの所から写さない）。"""
    字 = _字(q.前提).strip()
    if not 字:
        raise ValueError(f"問い {q.鍵} は 1_問い の列 前提 が空（前提の正本が無い＝出し直せない。設問から問いの行を組み直して新しく聞く）")
    try:
        d = json.loads(字)
    except ValueError:
        d = None
    if not isinstance(d, dict):
        raise ValueError(f"問い {q.鍵} の 1_問い の列 前提 が読めない（{字[:40]!r}…＝前提の字 の形でない）")
    return d


# 前提に要る列＝何を読んで（場所＝資料とページ・欄かタブ・セル）・なぜ足りないか（AIの読み）。設問.まとめる はどちらかが空の
# 種を 差し戻し にする＝ここは書く口の最後の関所（手で組んだ行も止める）
前提の要る列 = ("場所", "AIの読み")


def 前提の空の外(鍵, 前提) -> list[str]:
    """問いの前提に 何を読んで・なぜ足りないか が無い訳たち（在れば空）。前提が空・読めない・`前提の要る列` のどれかが空なら訳を返す。
    `_問いを足す` が書く前に拒む 1 か所の決まり。"""
    字 = _字(前提).strip()
    if not 字:
        return [f"問い {鍵 or '鍵なし'} の前提が空＝何を読んで・なぜ足りないかの無い問いは出さない"
                "（設問.まとめる が返した問いの行を 問いの行 に渡す。前の版の問いは設問から組み直して新しく聞く）"]
    try:
        d = json.loads(字)
    except ValueError:
        d = None
    if not isinstance(d, dict):
        return [f"問い {鍵 or '鍵なし'} の前提が読めない（前提の字 の形でない）＝何を読んで・なぜ足りないかが分からない問いは出さない"]
    if 無 := [k for k in 前提の要る列 if not _字(d.get(k)).strip()]:
        return [f"問い {鍵 or '鍵なし'} の前提に {'・'.join(無)} が無い＝何を読んで・なぜ足りないかの無い問いは出さない"
                "（設問.まとめる が差し戻す種＝根拠の場所と AI の読みを足してから聞く）"]
    return []


_月ごとの字 = {True: "毎月", False: "一度"}   # 1_問い の列 月ごと の字（型.json の選べる値）
# 読み: 空（前の版で足した問い・本番の 1_問い の列 月ごと は空が多い）は 毎月 と同じ＝聞いた月だけに効く（読みの道を 1 つにする）
_月ごとの読み = {**{v: k for k, v in _月ごとの字.items()}, "": True}


def _問いの決まりの外(今の表: 表 | None, 顧客ID: str, 聞いた支給月, 文, 鍵, 月ごと: bool, *, 確認範囲=None, 仕事="") -> list[str]:
    """1_問い へ新しい問いを足してよいかの決まりの正本 → 足せない訳の並び（空なら足せる・先に当たる訳が頭）。
    `_問いを足す` と、書く手順を当てる が書いた後の 1_問い の新しい行を照らす `書いた後の表の外の訳` が同じこれで拒む
    （手で組んだ 行を足す も同じ決まり＝道によって照らしが割れない）。鍵 None は振る前（照らさない）。"""
    外 = []
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(聞いた支給月 or "")):
        外.append(f"聞いた支給月 は YYYY-MM の形だけ書ける（受けたのは {聞いた支給月!r}＝止め方の月は振り分けの 効く月 に書く）")
    try:
        URLの無い文(文, "問いの文")
    except ValueError as e:
        外.append(str(e))
    if 鍵 is not None:
        k = _字(鍵).strip()
        if not k:
            外.append("問いの鍵が空（渡すなら確認ページに出した問いの鍵を渡す）")
        elif any(x.鍵 == k for x in (今の表.問いたち if 今の表 else [])):
            外.append(f"問いの鍵 {k} は既に 問い のタブに在る（同じ鍵で 2 つ足さない）")
    return 外


def _問いの月ごと(q: 問い) -> bool:
    """1_問い の列 月ごと（問いを足す が設問の問いの行から書いた字）を読む（空は 毎月＝`_月ごとの読み`）。知らない字は ValueError。"""
    字 = _字(q.月ごと).strip()
    if 字 in _月ごとの読み:
        return _月ごとの読み[字]
    raise ValueError(f"問い {q.鍵} の 月ごと {q.月ごと!r} は {'・'.join(repr(v) for v in _月ごとの読み)} のどれか"
                     "（書くのはパックだけ＝人が書き換えた字は読まない）")


# --- 確認ページへ渡す問いの行（型.json の 問いの行＝シートのタブではない） ---------------------------------------------

def 問いの行の列名() -> list[str]:
    """問いの行の列の名の並び（正本は 型.json の 問いの行）。"""
    return [c["名"] for c in 口.型()["問いの行"]["列"]]


def 問いの行(**値) -> dict:
    """確認ページへ渡す問いの 1 行（型.json の 問いの行 の列）を組む 1 か所（設問・始める・有給が呼ぶ）。列の外の鍵は拒む。
    渡さない・空の列は空（見当・見当の拠り所 の列は無い＝値が足りなければ計算せず問いで止める）。問いの鍵 は空を拒む（1_問い の鍵＝`鍵たちを振る` で振る）。
    支給月 は読める月だけ（共通・空は ValueError＝効く月は答えの行の 効く月）。"""
    見 = 問いの行の列名()
    外 = [k for k in 値 if k not in 見]
    if 外:
        raise ValueError(f"問いの行に無い列: {外}（問いの記録は 1_問い・答えは 11_調べの記録 の 方法＝答え の行が持つ）")
    行 = {k: ("" if 値.get(k) is None else 値[k]) for k in 見}
    if not _字(行["問いの鍵"]).strip():
        raise ValueError("問いの鍵 が空（質問と回答.鍵たちを振る で 1_問い の鍵を振って渡す）")
    URLの無い文(行.get("質問", ""), "問いの行の 質問")
    if 口.支給月の字.そろえる(行["支給月"], "中") is None:
        raise ValueError(f"支給月 {行['支給月']!r} から年月が読めない（共通 などは書かない＝効く月は答えの行の 効く月）")
    return 行


def _取り下げを書く(q: 問い, 印: str) -> list[dict]:
    """1_問い の 取り下げ の列へ 印（「YYYY-MM-DD 訳」か空＝戻す）を書く手順。読んだ行のままかを `前の行` で照らす。"""
    前の行 = _読んだ問いの行のままか(q)
    証 = [_行の証("問い", [q.鍵, q.顧客ID, _字(印).strip()])]
    return [dict(x, 前の行=前の行, 証=証) for x in _値を書く("問い", q.行, {"取り下げ": _字(印).strip()})]


# 状態を書く前に今も読んだ問いの行かを照らす列（問いを決める列と、書き換える前の 状態）
_問いを決める列 = ("鍵", "顧客ID", "取り下げ")


def _読んだ問いの行のままか(q: 問い, 列たち=_問いを決める列) -> dict:
    """q.行 が今も読んだ問いの行かを照らす `前の行`。照らさない列は None。"""
    頭 = 見出し("問い")
    位置 = {頭.index(問いの列[k]): _字(getattr(q, k)) for k in 列たち}
    始, 終 = min(位置), max(位置)
    return {"範囲": f"{列の字(始 + 1)}{q.行}:{列の字(終 + 1)}{q.行}",
            "値": [[位置.get(c) for c in range(始, 終 + 1)]]}


_リンクを張り替える印 = "リンクを張り替える"   # リンクを張り替える の _行の証 の終わり（ほかの手順の証と混ざらない）


def リンクを張り替える(q: 問い, 新しいリンク: str) -> list[dict]:
    """確認ページを差し替えた時、新しいページへ持ち越す開いた問い（`開いた状態`）の 確認ページへのリンク を新しいページへ張り替え、
    状態を 聞いている にする手順（載せた＝聞いている）。取り下げ の問いは張り替えない（ValueError）。
    書く前に行が読んだまま（問いの鍵・顧客ID・状態・リンク）かを `前の行` で照らし、この手順の証を付ける＝書いた後の照らし
    （`_在る行の書き換えの外`）はこの証の在る時だけ リンク の書き換えを通す。"""
    if q.行 is None:
        raise ValueError(f"問い {q.鍵} の行が分からない（表から読んだ問いを渡す）")
    if q.状態 not in 開いた状態:
        raise ValueError(f"問い {q.鍵} は {q.状態}＝持ち越さない（張り替えるのは {'・'.join(開いた状態)} の問いだけ）")
    リンク = _字(新しいリンク).strip()
    if not リンク:
        raise ValueError(f"問い {q.鍵} の新しい確認ページへのリンクが空")
    前の行 = _読んだ問いの行のままか(q, ("鍵", "顧客ID", "リンク"))
    証 = [_行の証("問い", [q.鍵, q.顧客ID, リンク, 聞いている, _リンクを張り替える印])]
    書く = {問いの列["リンク"]: リンク}   # 状態 は表から出す（リンクが在る開いた問い＝聞いている）
    return [dict(x, 前の行=前の行, 証=証) for x in _値を書く("問い", q.行, 書く)]


def _リンクを張り替えた書き換えか(前: dict, 後: dict, 証たち: set) -> bool:
    """在る問いの行の 確認ページへのリンク（と 状態 を 開いた状態→聞いている）だけを書き換え、`リンクを張り替える` の証が在る時だけ True。"""
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    if 変わった != [問いの列["リンク"]] or _字(前.get(問いの列["取り下げ"])).strip():
        return False
    q = {k: _字(後.get(問いの列[k])).strip() for k in ("鍵", "顧客ID", "リンク")}
    return bool(q["リンク"]) and _行の証が在る(
        証たち, "問い", [q["鍵"], q["顧客ID"], q["リンク"], 聞いている, _リンクを張り替える印])


def 取り下げる(q: 問い, 印: str = "") -> list[dict]:
    """問いを取り下げる手順＝1_問い の 取り下げ の列へ「YYYY-MM-DD 訳」を書く（答えの文に印を書かない）。"""
    if q.行 is None:
        raise ValueError(f"問い {q.鍵} の行が分からない（表から読んだ問いを渡す）")
    return _取り下げを書く(q, _字(印).strip() or 取り下げ)


def 取り下げを戻す(q: 問い) -> list[dict]:
    """取り下げた問いを開いた問いへ戻す手順（2026-12-04・取り下げた版の答えが戻らない事故の口）。状態が 取り下げ の問いだけを
    受け、確認ページへのリンクが在れば 聞いている・無ければ まだ聞いていない に戻す（`問いを足す` の決め方と同じ）。
    戻した後は貼り戻しがその問いへの答えを入れる。戻してよいか（二重に聞かないか・訳）は `月次/問いの取り下げ.py` の口 戻す が照らす。"""
    if q.状態 != 取り下げ:
        raise ValueError(f"問い {q.鍵} の状態は {q.状態}＝取り下げ の問いだけを戻す")
    if q.行 is None:
        raise ValueError(f"問い {q.鍵} の行が分からない（表から読んだ問いを渡す）")
    return _取り下げを書く(q, "")   # 取り下げ の列を空へ＝リンクが在れば 聞いている・無ければ まだ聞いていない と出る


def 設定の形の訳(名: str, v) -> str:
    """マスタの列（Drive の列の名でも内の名でもよい）の値 v が芯の決めた形で読めるか → 読めれば ""・読めなければ訳。
    名の読み替えは型の口（会社→顧客ID などの逆）と段の解決（社員の列 → 芯の項目＝退職日 → 人.退職日）の正本から引き、
    照らしは 段の解決.セルの誤り の 1 か所＝計算と同じ セルを読む（段の直し）を通してから 芯/設定.形で読めない訳
    （書く口 `振り分けを書く` と書き戻しの口が同じこれで拒む。前は段の直しを飛ばし、締め日「30」・日の所定「7:20」を通した）。"""
    return _設問().段.セルの誤り(_設定の内の名(名), v, 形の決まらない名も止める=True)


def _設定の内の名(名: str) -> str:
    """マスタの列の名（Drive の列の名でも内の名でもよい）→ 芯の項目の名（型の口の Drive の列の名の逆・段の解決の 社員の列の名）。"""
    内 = {v2: k for k, v2 in 口.Driveの列の読み替え(口.名("マスタ")).items()}
    名 = _字(名).strip()
    名 = 内.get(名, 名)
    return _設問().段.社員の列の名.get(名, 名)


def マスタの列の外の訳(反映先: str, 何を: str = "") -> str:
    """反映先 `マスタ/<タブ>[/<列>]`（と 何を）が今のマスタの型に無いタブか、段の表（社員・勤務の型）の型に無い列を指せば訳・在れば ""。
    列は型.json の見出し（内の名と Drive の列の名）の 1 つの正本で照らす（前の列名が残った振り分けを書かない・読む時は形の崩れで止める）。
    会社のタブは会社の事実（支払.締め日・支払.支給日）と製品の行だけ＝ほかの項目.json の項目を指せば訳（ルールのタブの行へ）。
    マスタの外の先（反映しない・台帳）は ""。"""
    片 = [p.strip() for p in _字(反映先).split("/")]
    if len(片) < 2 or 片[0] != 口.Driveの名("マスタ"):
        return ""
    型の, _ = _マスタのタブ({}, 片[1])
    if 型の is None:
        return f"{片[0]} にタブ「{片[1]}」が無い（型.json のタブ: {'・'.join(口.マスタのタブたち())}）"
    タブ = 型の["タブ"]
    if 口.項目の行のタブか(タブ):
        return _項目の行の外の訳(片[0], タブ, 反映先, 何を)
    if タブ == 段の会社:   # 会社のタブは会社の事実（段の解決.会社の事実）と製品の行だけ＝決まりの値は置かない（解く は前の置き場として読まない）
        項目の名 = {x["項目"] for x in 口.項目たち()}
        非事実 = [n for n in dict.fromkeys((_字(何を).strip(), "/".join(片[2:]).strip()))
                if n in 項目の名 and n not in _設問().段.会社の事実 and n not in 口.製品の項目たち().values()]
        if 非事実:
            return (f"{片[0]}/{タブ} の項目「{'」「'.join(非事実)}」は値の置き場でない（{タブ} のタブは事実だけ＝"
                    f"{_ルールのタブの先(片[0], 非事実)} の行〔段=会社・対象・項目・値・適用開始〕へ書く）")
        return ""
    if 口.段の行の鍵(タブ) is None:
        return ""
    内の = 口.見出し(口.名("マスタ"), タブ)
    在る = set(内の) | set(口.Driveの見出し(口.名("マスタ"), タブ))
    候補 = (_字(何を).strip(), "/".join(片[2:]).strip())
    if 口.段の行の鍵(タブ) == 口.段の鍵["勤務の型"]:   # 勤務の型 は `<型の名>/<項目>` で指す（列は 項目＝最後の片）
        候補 = tuple(n.split("/")[-1].strip() for n in 候補)
    段 = "勤務の型" if 口.段の行の鍵(タブ) == 口.段の鍵["勤務の型"] else "人"
    # 段の表（社員・勤務の型）は事実の列だけ＝型の決まった列の外は受けない（解く は値を 締めのルール・計算のルール の行から読み、
    # 段の表の項目の列〔例 委託.報酬〕は前の置き場として読まない＝`段の解決._前の置き場の訳`）
    外 = [n for n in dict.fromkeys(候補) if n and n not in 在る]
    年度つき = [n for n in 外 if 段 == "人" and n in _設問().段.年度つきの名]
    if 年度つき:   # 前の型の社員の列（解く は読まずその人を仮にする）＝年度つきの行の置き場を言う
        return (f"{片[0]}/{タブ} の列「{'」「'.join(年度つき)}」は外した（{片[0]}/{_設問().段.住民税のタブ} の行〔種・額・年度〕へ、"
                "特別徴収税額の通知書の年度 YYYY を確かめて書く）")
    項目の名 = {x["項目"] for x in 口.項目たち()}
    ルール = [n for n in 外 if n in 項目の名]
    if ルール:   # 決まりの値は段の表の列に置かない＝ルールのタブの行（段・対象・項目・値・適用開始）へ
        return (f"{片[0]}/{タブ} の列「{'」「'.join(ルール)}」は値の置き場でない（{タブ} のタブは事実だけ＝"
                f"{_ルールのタブの先(片[0], ルール)} の行〔段={段}・対象・項目・値・適用開始〕へ書く）")
    if 外:
        return f"{片[0]}/{タブ} の今の見出しに列「{'」「'.join(外)}」が無い（前の列の名なら今の名に直す）"
    return ""


def _ルールのタブの先(頭: str, 名たち: list[str]) -> str:
    """決まりの値の置き場は項目.json の 仕事 で 1 つに決まる（締め→締めのルール・計算→計算のルール）＝並べて選ばせない。"""
    仕事 = {x["項目"]: x.get("仕事") for x in 口.項目たち()}
    return "・".join(dict.fromkeys(f"{頭}/{仕事[n]}のルール" for n in 名たち))


def _項目の行の外の訳(頭: str, タブ: str, 反映先: str, 何を: str) -> str:
    """項目の行のタブ（支給控除の項目）の反映先 `マスタ/<タブ>/<項目>/<列>`（列は 何を でもよい）が 1 つのセルを指さなければ訳。
    項目と列の分け方の正本は `型の口.項目の行を読む`。列は今の型の見出しの列（内の名と Drive の列の名）で、行を決める列
    （`型の口.項目の行の鍵の列`）は答えから書かない。"""
    _, 項目, 列 = 口.項目の行を読む(反映先, 何を)
    形 = f"{頭}/{タブ}/<項目>/<列>"
    if not 項目:
        return f"{頭}/{タブ} の反映先に項目が無い（{形} と書く）"
    if not 列:
        return (f"{頭}/{タブ}/{項目} の列が決まらない（{形} と書く・何を は空か <列> と同じ字。"
                f"前の形 {頭}/{タブ} ＋何を＝項目 は書くセルが決まらない）")
    在る = set(口.見出し(口.名("マスタ"), タブ)) | set(口.Driveの見出し(口.名("マスタ"), タブ))
    if 列 not in 在る:
        return f"{頭}/{タブ} の今の見出しに列「{列}」が無い（前の列の名なら今の名に直す）"
    鍵の列 = set(口.項目の行の鍵の列) | {口.Driveの列の読み替え(口.名("マスタ")).get(c, c) for c in 口.項目の行の鍵の列}
    if 列 in 鍵の列:
        return f"{頭}/{タブ} の列「{列}」は行を決める列（{'・'.join(口.項目の行の鍵の列)}）＝答えから書かない"
    return ""


def 振り分けの形の訳(f: 振り分け) -> str:
    """振り分けの行が マスタ/会社 か段の表（マスタ/社員・マスタ/勤務の型＝型の口.段の行の鍵）の列か、マスタ/人ごとの支給控除 の
    項目（何を）の額へ値を書く時、その値が設定の形で読めなければ訳（書き戻しが拒む行を書かない）。
    ほかの先（反映しない・台帳）と値の空の行は ""。"""
    片 = [p.strip() for p in _字(f.反映先).split("/")]
    if len(片) < 2 or 片[0] != 口.Driveの名("マスタ"):
        return ""
    型の, _ = _マスタのタブ({}, 片[1])
    if not _字(f.値).strip():   # 値の空（候補の行）も対象の照らしは通す（値は選んだ時に補足から決まる）
        タブ_ = (型の or {}).get("タブ", 片[1])
        if (タブ_ == "会社" or 口.項目の行のタブか(タブ_)) and _字(f.対象).strip() not in ("", 段の会社):
            return f"{片[0]}/{タブ_} は会社の値＝対象は 会社（社員ID「{_字(f.対象).strip()}」を対象にしない）"
        return ""
    タブ = (型の or {}).get("タブ", 片[1])
    名 = _字(f.何を).strip() or "/".join(片[2:]).strip()
    if t := _選べる値の外の訳(名, f.値):   # 項目.json の 選べる値 の並びに無い値は どのタブへも書かない（書く前に止める）
        return t
    if タブ == "人ごとの支給控除":
        # 何を は 項目 の名（列でない）。値の形は書き戻しと 解く が読む 1 か所（段の解決.人ごとの支給控除の形の訳）。
        # その会社の 支給控除の項目 に在る名かは マスタを持つ書き戻しが照らす（ここは形だけ＝会社の行を渡さない時の名の訳は除く）
        from 芯 import 設定 as 芯の設定
        段 = _設問().段
        # 年度つきの名の年度は振り分けの行でなく答えの行が持つ＝ここは 額 の形だけ（年度は書き戻しが答えの 年度 で照らし、無ければ止める）
        return (段.人ごとの支給控除の形の訳(名, f.値, {}) if 名 in 段.人の行の束 and 名 not in 段.年度つきの名
                else 芯の設定.形の値で読めない訳("額", f.値, 名))
    if (タブ == "会社" or 口.項目の行のタブか(タブ)) and _字(f.対象).strip() not in ("", 段の会社):
        # 会社の値（マスタ/会社・支給控除の項目の行）を社員の対象で指す＝会社の全員に効く値なのにその人だけ止まり、書き戻しも拒む
        return f"{片[0]}/{タブ} は会社の値＝対象は 会社（社員ID「{_字(f.対象).strip()}」を対象にしない）"
    if 口.項目の行のタブか(タブ):   # 支給控除の項目の 1 つのセル（列の値の形の正本は `項目の行の値の訳`）
        読 = 口.項目の行を読む(f.反映先, f.何を)
        return 項目の行の値の訳(読[2], f.値) if 読 and 読[2] else ""   # 指す先の崩れは `マスタの列の外の訳` が止める
    if タブ != "会社" and 口.段の行の鍵(タブ) is None:
        return ""
    if 口.列の指す段の表(タブ, 名):   # 別の段の行の名（社員の 勤務の型）＝形でなく指す先の表に在るかで照らす（書き戻しがマスタで照らす）
        return ""
    return 設定の形の訳(名, f.値)


def _選べる値の外の訳(名: str, 値) -> str:
    """名（何を か列の名）が 項目.json の項目なら、選べる値の並びに無い値の返り（型の口.選べる値の外 が正本）。
    項目でない名・並びを持たない項目・空の値は ""。選べる値の外は止めの訳でなく返りの形（段の解決.選べる値の外の返り）＝LLM へ返す。並びは 型の口.項目の選択肢（芯.設定 が正本）。"""
    if not _字(値).strip():
        return ""
    from 芯 import 設定 as 芯の設定
    名たち = {it["項目"] for it in 口.項目たち()}
    for n in dict.fromkeys((_字(名).strip(), _設定の内の名(名))):
        if n in 名たち:
            # 芯の読み手が JSON で読む項目は芯の形が正本。芯の表に無い項目（割増.基礎に入る など）は 型の口.項目の選択肢 が
            # 芯/支給控除の列.json の並びで照らす（`名を確かめる` は芯が読む名の門＝表に無い名で投げ、書き戻しごと止める）
            if (芯の設定.表().get(n) or {}).get("形") == "JSON":
                return ""   # 芯の読み手が選べる値で読むまでは選べる値で止めない（止めると今の道の値が書けない）
            return 口.選べる値の外(n, 値)
    return ""


def _候補の振り分けの外(振り分けたち: list[振り分け]) -> list[str]:
    """答えが来る前の候補の行（選択肢の空でない行）を書いてよいかの照らしの正本 → 書けない訳の並び（空なら書ける）。
    値の形だけを照らす（選んだ候補は 答えを書く が全部照らす）。
    `問いを足す` と 書く手順を当てる の照らし（`書いた後の表の外の訳`）が同じこれで拒む。"""
    形の外 = [(f, t) for f in 振り分けたち if (t := 振り分けの形の訳(f))]
    if not 形の外:
        return []
    return ["選択肢の振り分けに設定の形で読めない値が在る: "
            + "、".join(f"「{f.選択肢}」{f.反映先}/{f.何を}「{f.値}」: {t}" for f, t in 形の外)]


# --- 書いた後の表の照らし（書く手順を当てる が全部の手順を手元の写しへ当てた後に呼ぶ） ------------------------------------------
# _問いを書く を通らずに組んだ 行を足す・値を書く も、手順ごとでなく
# 書いた後の表の姿で、書く口と同じ照らしの正本（_問いの決まりの外・_候補の振り分けの外・
# マスタへ書く行の外の訳）に通す＝手順の分け方・並べ方・空の表によって形の外の値が入らない。

_問いの書き換えてよい列 = ("取り下げ",)                # 在る問いの行で書いてよいのは 取り下げる・取り下げを戻す の 1 列だけ
# （仕事 は書き換えない＝空でも値でも）


def _反映済みか(v) -> bool:
    """反映済み の値が済か: True か「済」の 1 字だけが済（ほかの字は全部まだ）。読む口・行で受ける がこの 1 つで決める
    （真偽で受けても表の字で受けても同じ答え＝「まだ」「未」の字を、選ぶ側はまだ・照らす側は済と読み分けない）。"""
    return v is True or _字(v).strip() == 済


def _格子の字(格子) -> list[list[str]]:
    out = [[_字(v) for v in (r or [])] for r in (格子 or [])]
    for r in out:
        while r and not r[-1].strip():
            r.pop()
    while out and not out[-1]:
        out.pop()
    return out


def _要る列の外(名: str, 頭, 要る: tuple[str, str] | None) -> list[str]:
    欠け = 口.要る列の欠け(*要る, 口.内の見出し(要る[0], 頭)) if 要る else []
    欠け = [口.Driveの列の読み替え(要る[0]).get(c, c) for c in 欠け]   # 人が Drive で見る名
    return [f"{名}に要る列 {'・'.join(欠け)} が無い（書かない・読まない＝パックの書く手順で見出しに列を起こしてから打ち直す）"] \
        if 欠け else []


def _頭の外(名: str, 頭: list[str], 型たち: list[list[str]], 要る: tuple[str, str] | None, *, 空: bool) -> list[str]:
    """表の見出しの並び 頭 を型で照らす（書く口 `足す行を置く` と照らす口 `_見出しの外` の 1 つの正本）。在る表＝型に無い列・
    2 度在る列が無いこと、空の表へ書く見出し＝型の見出しの頭の並び。どちらも型の「要る列」が全部在ること。"""
    if 空:
        if not any(頭 == 型[:len(頭)] for 型 in 型たち):
            return [f"{名} の空の表へ書く見出し {頭} が型の見出し（{'・'.join(型たち[0])}）でない"]
        return _要る列の外(f"{名} の空の表へ書く見出し", 頭, 要る)
    名たち = {c for 型 in 型たち for c in 型}
    外の名 = [c for c in 頭 if c and c not in 名たち]
    二つ = sorted({c for c in 頭 if c and 頭.count(c) > 1})
    if 外の名 or 二つ:
        return [f"{名} の在る表の見出し {頭} が型の見出し（{'・'.join(型たち[0])}）でない"
                + (f"＝型に無い列 {'・'.join(外の名)}" if 外の名 else "") + (f"＝2 度在る列 {'・'.join(二つ)}" if 二つ else "")
                + "（パックの書く手順で見出しを型の名に直してから打ち直す。型に無い列は見出しを空にする）"]
    return _要る列の外(f"{名} の在る表の見出し", 頭, 要る)


def _見出しの外(名: str, 前, 後, h: int, 型たち: list[list[str]] | None, 要る: tuple[str, str] | None = None) -> list[str]:
    """書いた後の見出しの並び（h 行目）を `_頭の外` で照らす（書く口と同じ正本）。見出しの足し・直しはパックの書く手順で書く
    ＝書いた後の見出しが型で通れば通す。"""
    if 型たち is None:
        return []
    if any(any(c.strip() for c in r) for r in 前):
        return _頭の外(名, _詰めた頭(後[h] if h < len(後) else []), 型たち, 要る, 空=False)
    if not 後:
        return []
    return _頭の外(名, [c.strip() for c in 後[h]], 型たち, 要る, 空=True)


def _詰めた頭(r) -> list[str]:
    頭 = [_字(c).strip() for c in r]
    while 頭 and not 頭[-1]:
        頭.pop()
    return 頭


def _同じ鍵の行の外(どこ: str, 前, 後, h: int, 鍵=None, 鍵の名=None) -> list[str]:
    """書いた後の表で、同じ鍵の行が 2 つ以上になり、書く前よりその数が増えたら止める（黙って 1 つにしない・読む口が
    どちらが正か決められない行を作らない）。照らしの正本はこの 1 か所: 行を足す（同じ行を 2 度足す・2 つの手順が同じ行を足す・
    既に在る行をもう一度足す＝前の打ちが Drive に届いた後の打ち直しも）と 値を書く（在る行の値を書き換えてほかの行と同じ鍵にする・
    古い行番号へ書く）のどれも、鍵ごとの数で照らす。前から在る同じ鍵の行（数が増えない）は止めない。書く前の数は、書いた後の
    その鍵の行の数（書く前の表で）と、同じ行たちが書く前に同じ鍵で何行そろっていたかの多い方＝前から同じだった行たちを
    同じに書き換えても（写しの id の書き換え・同じ 2 行の同じ直し）数は増えない。
    鍵＝行（字の並び）→ 鍵（None は数えない）。渡さなければ行の全部の列（前後の空白を落とし、終わりの空の列を除く）。
    鍵の名＝行 → その行で鍵に数えた列の名（見出しの字）の並び。渡さなければ「行の全部の列」。
    止める文: 中身の違う行は、違う列ごとに「どちらが正か」を事務所に聞く問いにする（片方を黙って外して進む道を勧めない）。
    中身が同じ行（同じ行の 2 度書き）だけ、手順から片方を除く直しを添える（どちらが正かの問いが無い）。"""
    if 鍵 is None:
        def 鍵(r):
            return tuple(_詰めた行(r)) or None
    def 数え(格子):
        行たち: dict = {}
        for i in range(h + 1, len(格子)):
            k = 鍵(格子[i])
            if k is not None:
                行たち.setdefault(k, []).append(i + 1)
        return 行たち
    def 前の数(k, ns):
        同じ行の前: dict = {}
        for n in ns:
            if n <= len(前) and (b := 鍵(前[n - 1])) is not None:
                同じ行の前[b] = 同じ行の前.get(b, 0) + 1
        return max([len(前の.get(k, ())), *同じ行の前.values()])
    頭 = [c.strip() for c in 後[h]] if h < len(後) else []
    前の, 後の = 数え(前), 数え(後)
    外 = []
    for k, ns in 後の.items():
        if len(ns) <= 1 or len(ns) <= (前n := 前の数(k, ns)):
            continue
        行たち = [後[n - 1] for n in ns]
        列たち = list(鍵の名(行たち[0])) if 鍵の名 else []
        名 = "・".join(列たち) if 列たち else "行の全部の列"
        頭字 = f"{どこ} の {'・'.join(map(str, ns))} 行目: 同じ鍵（{名}）の行が {len(ns)} 行になる（書く前は {前n} 行）"
        違い = _違う列(頭, 行たち)
        if not 違い:
            外.append(f"{頭字}＝同じ行の 2 度書き（同じ行を 2 度書かない＝手順から片方を除く。前の打ちで足した行なら、"
                      "残りの手順だけで打ち直す）")
            continue
        どの = "・".join(f"{c}＝{v}" for c, v in zip(列たち, _鍵の列の字(頭, 行たち[0], 列たち)) if v) or "この鍵"
        問い = "／".join(f"{どの} の {c} は {'か'.join(f'「{v}」' for v in vs)} のどれが正か" for c, vs in 違い)
        外.append(f"{頭字}＝読む口は 1 つしか採れない。どちらが正かを事務所に聞く: {問い}"
                  "（答えの前に片方を黙って外して進めない。答えが来たら、答えに合わせて 値を書く で直す）")
    return 外


def _詰めた行(r) -> list[str]:
    r = [c.strip() for c in r]
    while r and not r[-1]:
        r.pop()
    return r


def _違う列(頭: list[str], 行たち) -> list[tuple[str, list[str]]]:
    """同じ鍵の行たちで字の違う列 → [(列の見出し, [行ごとの字（重ねない）])]。見出しの無い列は n 列目と呼ぶ。"""
    行たち = [_詰めた行(r) for r in 行たち]
    幅 = max(len(r) for r in 行たち)
    out = []
    for i in range(幅):
        vs = [r[i] if i < len(r) else "" for r in 行たち]
        if len(set(vs)) > 1:
            out.append((頭[i] if i < len(頭) and 頭[i] else f"{i + 1} 列目",
                        [v for n, v in enumerate(vs) if v not in vs[:n]]))
    return out


def _鍵の列の字(頭: list[str], r, 列たち) -> list[str]:
    r = _詰めた行(r)
    return [r[頭.index(c)] if c in 頭 and 頭.index(c) < len(r) else "" for c in 列たち]


def _マスタの行の鍵(タブ: str, 頭: list[str]):
    """マスタのタブ（型.json の「タブ」）と Drive の見出し → 行（字の並び）の鍵の関数と、行 → その行で鍵に数えた列の
    見出しの並び。鍵の列の正本は 段の解決.マスタの鍵の列、行ごとに数える列は 段の解決.数える鍵の列（読む口＝段の解決.解く も
    同じ マスタの行の鍵 で束ねる）。鍵を持たないタブは (None, None)＝行の全部の列。名の列が空の行は鍵が None
    （読む口が読まない行＝同じ鍵に数えない）。"""
    段 = _設問().段
    if not 段.マスタの鍵の列.get(タブ):
        return None, None
    外へ = 口.Driveの列の読み替え(口.名("マスタ"))
    内の頭 = 口.内の見出し(口.名("マスタ"), 頭)
    return ((lambda r: 段.マスタの行の鍵(タブ, dict(zip(内の頭, r)))),
            (lambda r: [外へ.get(c, c) for c in 段.数える鍵の列(タブ, dict(zip(内の頭, r)))]))


def _同じ行(a, b) -> bool:
    a = [_字(c).strip() for c in a]
    b = [_字(c).strip() for c in b]
    while a and not a[-1]:
        a.pop()
    while b and not b[-1]:
        b.pop()
    return a == b


def _変わった行(前, 後, h: int):
    """見出しの後の行のうち、前と違う物 → (行の番号 1 始まり, 前の行（空の行なら None）, 後の行)。"""
    for i in range(h + 1, max(len(前), len(後))):
        p = 前[i] if i < len(前) else []
        r = 後[i] if i < len(後) else []
        if _同じ行(p, r):
            continue
        yield i + 1, (p if any(c.strip() for c in p) else None), r


def _書く表の型(名: str, タブ: str):
    """書く file の名とタブ → 表の型 (照らす名, 型.json のシート, 型のタブ, 内の列の名の並び, 見出しの型たち)。型.json に表の列が
    在るタブだけ（質問と回答・マスタ〔別の本の 変更の記録 も〕。台帳は 1 つのタブに 2 つの表が在る＝タブの名で型が決まらない・ほかは None）。
    書く口（`足す行を置く`）も照らす口（`書いた後の表の外の訳`）もここで表の型を引く（表の形の正本は型.json 1 か所）。
    見出しの型たち＝見出しとして受ける並び（Drive の見出し 1 つ＝空の表へ書く見出し）。"""
    if 名 == ファイル():
        役 = _タブの役(タブ)
        return None if 役 is None else (Driveのタブ(役), シート, 役, 見出し(役), [口.Driveの見出し(シート, 役)])
    別の本: dict[str, set] = {}   # マスタのタブで別の本に在る物（本 → タブたち。変更の記録の本には 調べの記録 も在る）
    for t in 口.シートの型("マスタ")["タブ"]:
        if t.get("本"):
            別の本.setdefault(t["本"], set()).add(t["タブ"])
    if 名 in (口.Driveの名("マスタ"), 口.名("マスタ")) or 名 in 別の本:   # Drive の名でも内の名でも同じマスタ
        型の, _ = _マスタのタブ({}, タブ)
        if 型の is None or (名 in 別の本) != bool(型の.get("本")) or (名 in 別の本 and 型の["タブ"] not in 別の本[名]):
            return None
        内 = [c["名"] for c in 口.タブの列(型の)]
        return (f"{名}「{タブ}」", 口.名("マスタ"), 型の["タブ"], 内, [口.Driveの見出し(口.名("マスタ"), 型の["タブ"])])
    for s in 口.型()["シート"]:
        役 = s.get("役")
        if 役 in ("質問と回答", "マスタ", "台帳") or 名 not in (口.Driveの名(役), 口.名(役)):
            continue
        t = next((t for t in s["タブ"] if t.get("形") == "表" and タブ in (t["タブ"], t.get("名"))), None)
        if t is None:
            return None
        シ = s["シート"]
        内 = 口.見出し(シ, t["タブ"])
        return (f"{名}「{タブ}」", シ, t["タブ"], 内, [口.Driveの見出し(シ, t["タブ"])])
    return None


def 足す行を置く(名: str, タブ: str, 後, 行たち: list) -> list[list[str]]:
    """行を足す の行たち → 表 後（今の姿）の終わりへ足す行（字の格子）。書く行は名の行 {列の名: 値}（Drive の見出しの名）
    だけ＝位置の並び（list）の行は訳を言って ValueError（並びの違う見出しへ位置で入るのを入口で塞ぐ）。
    型の在る表（`_書く表の型`）: 在る表は見出しを型で照らし（`_頭の外`＝照らす口と同じ正本: 型に無い列・2 度在る列・要る列の欠け）、
    空の表は型の Drive の見出しを先に書く。型の無い表（台帳など）: 在る見出しの名の位置へ置く・空の表は型が無く照らせないので止める。
    どちらも見出しの位置へ名で置く（見出しの並びが型と違っても値は名の列へ入る）。型に無い列・見出しに無い列へ値を書く時は
    ValueError（どの列かを言う）。"""
    def 字(v):
        return "" if v is None else str(v)
    行たち = list(行たち)
    for i, r in enumerate(行たち):
        if not isinstance(r, dict):
            raise ValueError(f"{名}「{タブ}」へ足す {i + 1} 行目が名の行（{{列の名: 値}}）でない（位置の並びの行は受けない＝"
                             "見出しの並びが違う表へ別の列の値が入る。行を {列の名: 値} で組み直す）")
    在る = any(any(字(c).strip() for c in r) for r in 後)
    型 = _書く表の型(名, タブ)
    out: list[list[str]] = []
    if 型 is None:
        if not 在る:
            raise ValueError(f"{名}「{タブ}」は型の無い表で、空の表へは足さない（見出しを照らす型が無い＝パックの書く手順で"
                             "見出しを起こしてから打ち直す）")
        頭 = _詰めた頭(後[0])
        for r in 行たち:
            行 = [""] * len(頭)
            for k, v in r.items():
                k = 字(k).strip()
                if k in 頭:
                    行[頭.index(k)] = 字(v)
                elif 字(v).strip():
                    raise ValueError(f"{名}「{タブ}」の在る表の見出しに列「{k}」が無い（値「{字(v).strip()}」を置く列が無い）")
            out.append(行)
        return out
    どこ, シ, 役, 内, 型たち = 型
    別名 = {c: c for c in 型たち[0]}   # 書く行の鍵も見出しも Drive の名（型.json の Drive の見出し）1 つ
    if 在る:
        h = _見出しの行(後, _列[役]) if 名 == ファイル() and 役 in _列 else 0
        頭 = _詰めた頭(後[h])
    else:
        頭 = list(型たち[0])
        out.append(list(頭))
    外 = _頭の外(どこ, 頭, 型たち, (シ, 役), 空=not 在る)
    if 外:
        raise ValueError(外[0])
    if 名 == ファイル():
        # 前の版の頭の並びの見出し（型の頭だけ）は、型の続きの列までを見出しとして読む（照らす口と同じ）
        頭 = next((list(t) for t in 型たち if len(頭) < len(t) and 頭 == t[:len(頭)]), 頭)
    位置: dict[str, int] = {}
    for j, c in enumerate(頭):
        if c in 別名:
            位置.setdefault(c, j)
    for r in 行たち:
        d: dict = {}
        for k, v in r.items():
            k = 字(k).strip()
            if k not in 別名:
                if 字(v).strip():
                    raise ValueError(f"型に無い列「{k}」へ書く")
                continue
            if 字(v).strip() and 字(d.get(別名[k], "")).strip() and 字(d[別名[k]]).strip() != 字(v).strip():
                raise ValueError(f"列「{別名[k]}」へ 2 つの値を書く")
            if 字(v).strip() or 別名[k] not in d:
                d[別名[k]] = v
        行 = [""] * len(頭)
        for c, v in d.items():
            if c not in 位置:
                if 字(v).strip():
                    raise ValueError(f"在る表の見出しに列「{c}」が無い（値「{字(v).strip()}」を置く列が無い＝"
                                     "パックの書く手順で見出しに型の列を起こしてから打ち直す）")
                continue
            行[位置[c]] = 字(v)
        out.append(行)
    return out


def 足す行の鍵(名: str, タブ: str, 格子) -> tuple | None:
    """共有の表へ行を足す時、2 つの窓が同時に足した行を揃える鍵（drive口.鍵で足す へ渡す）→ (鍵の関数, 見出しの行の数)。
    鍵の正本は 書いた後の表の外の訳 の 同じ鍵の行の外 と同じ: 管理表＝管理表.行の鍵・マスタ＝_マスタの行の鍵・
    質問と回答の 1_問い とほかの file（台帳など）＝行の全部の列（鍵の関数 None）。
    質問と回答のほかのタブは None＝揃えずにそのまま足す。"""
    g = _格子の字(格子)
    if 名 == ファイル():
        役 = _タブの役(タブ)
        if 役 != "問い":
            return None
        h = _見出しの行(g, _列[役]) if any(any(c.strip() for c in r) for r in g) else 0
        return None, h + 1
    if not g:
        return None, 1
    if 名 == 口.Driveの名("マスタ"):
        型の, _ = _マスタのタブ({}, タブ)
        if 型の is None:
            return None, 1
        _, _, 型のタブ, _, _ = _書く表の型(名, タブ)
        return _マスタの行の鍵(型のタブ, g[0])[0], 1
    if 名 in (口.Driveの名("管理表"), 口.名("管理表")):
        from 管理表 import 管理表 as _管理表
        return _管理表.行の鍵(タブ, g[0])[0], 1
    return None, 1


def 書いた後の表の外の訳(名: str, タブ: str, 前, 後, 証たち=(), 知らせ: list | None = None,
                    知らせの問い: list | None = None) -> list[str]:
    """質問と回答（1_問い）かマスタのタブを、書く前の姿 前 と全部の手順を当てた後の姿 後（どちらも格子）で照らす
    → 形の外の訳の並び（空なら書いてよい）。質問と回答のほかのタブは []。ほかの file（管理表・台帳など）は
    同じ鍵の行が増えたかだけ照らす（管理表は型.json の鍵＝管理表.行の鍵・型の鍵の無い表は行の全部の列）。空の表・この命令で足したタブも
    前 を空の格子にして同じ道を通す。照らしの正本は書く口と同じ 1 か所:
    - 1_問い の新しい行＝`_問いの決まりの外`（問いを足す と同じ・書く前の行と同じ命令で先に足した行の両方に照らす）。状態は
      聞いている・月ごと の付いた行は _問いを書く の証（`_行の証`）が要る。在る行は 状態
      だけ・証つきで書き換えてよい。
    - マスタ＝後の姿の全部の行を `マスタへ書く行の外の訳`（行の全部の列＝会社は 項目 と 今の値 の組で照らす）。止めるのは
      この命令で変わった行（足した・書き換えた行）の外だけ。変わっていない行（ほかの会社の行・前から在る行）の外は止めずに
      `知らせ`（渡された並び）へ足す＝ほかの会社の 1 行の外れで、関係の無い会社の行が 1 行も書けなくならない（K5）。
      `知らせの問い` を渡せば、その外れをその行の会社への問いの元（設問.知らせの問いの種 が読む形・列ごとに 1 つ）にも足す
      （顧客ID の読めない行＝事務所の行は 顧客ID 空＝事務所の既定の問い・窓 13）。
      同じ鍵の行が増える・見出しの外は表の全部で止める（行の鍵は表の全部で 1 つ）。
    見出しは書いた後の並びを型で照らす（空の表へ書く見出しは型の見出しの頭の並び）。見出しより広い列へは書かない。"""
    前, 後 = _格子の字(前), _格子の字(後)
    証たち = set(証たち or ())
    if 名 == ファイル():
        役 = _タブの役(タブ)
        if 役 != "問い":
            return []
        列たち = _列[役]
        h = _見出しの行(前 if any(any(c.strip() for c in r) for r in 前) else 後, 列たち)
        どこ, シ, _, _, 型たち = _書く表の型(名, タブ)
        外 = _見出しの外(どこ, 前, 後, h, 型たち, (シ, 役))
        if 外 or not 後:
            return 外
        外 += _同じ鍵の行の外(Driveのタブ(役), 前, 後, h)
        if 外:
            return 外
        頭 = [c.strip() for c in 後[h]]
        型 = 見出し(役)
        if len(頭) < len(型) and 頭 == 型[:len(頭)]:
            頭 = list(型)
        try:
            今の表 = 読む({Driveのタブ("問い"): 前})
        except ValueError as e:
            return [str(e)]
        for n, p, r in _変わった行(前, 後, h):
            どこ = f"{Driveのタブ(役)} の {n} 行目"
            if len(r) > len(頭):
                外.append(f"{どこ}: 見出し {len(頭)} 列より広い行（{len(r)} 列）")
                continue
            d = dict(zip(頭, r + [""] * (len(頭) - len(r))))
            if not any(c.strip() for c in r):
                外.append(f"{どこ}: 在る行を空にしない（行を消すのは〔口: 書く手順を当てる〕の 行を消す）")
            elif p is None:
                外 += [f"{どこ}: {t}" for t in _新しい問いの行の外(今の表, d, 証たち)]
            else:
                q = dict(zip(頭, p + [""] * (len(頭) - len(p))))
                外 += [f"{どこ}: {t}" for t in _在る行の書き換えの外(q, d, 証たち)]
        return 外
    if 名 == 口.Driveの名("マスタ"):
        型の, _ = _マスタのタブ({}, タブ)
        if 型の is None:
            return []
        どこ, シ, 型のタブ, _, 型たち = _書く表の型(名, タブ)
        外 = _見出しの外(どこ, 前, 後, 0, 型たち, (シ, 型のタブ))
        if 外 or not 後:
            return 外
        鍵, 鍵の名 = _マスタの行の鍵(型のタブ, 後[0])
        外 += _同じ鍵の行の外(f"{名}「{タブ}」", 前, 後, 0, 鍵, 鍵の名)
        if 外:
            return 外
        頭 = [c.strip() for c in 後[0]]
        変わった = {n for n, _, _ in _変わった行(前, 後, 0)}
        for n in range(2, len(後) + 1):
            r = 後[n - 1]
            if not any(c.strip() for c in r):
                continue
            訳 = []
            if len(r) > len(頭) and any(c.strip() for c in r[len(頭):]):
                訳.append(f"{名}「{タブ}」の {n} 行目: 見出しの外の列へ書く")
            行 = {k: v for k, v in zip(頭, r) if k}
            訳 += [f"{名}「{タブ}」の {n} 行目: {t}" for t in マスタへ書く行の外の訳(タブ, {k: v for k, v in 行.items() if v.strip()}, 行)]
            if n in 変わった:
                外 += 訳
            elif 知らせ is not None:
                知らせ += [f"{t}（この命令で書かない行・前から在る外れ＝止めない。人が Drive で直すか問いで直す）" for t in 訳]
                if 知らせの問い is not None and 訳:
                    知らせの問い += _外れの問い(型のタブ, 行)
        return 外
    # ほかの file（管理表・台帳など）: 書いた後に同じ鍵の行が増えたら止める。管理表は型.json の鍵（管理表.行の鍵）、
    # 型の鍵が無い表（台帳など）は行の全部の列（同じ中身の行が 2 つ＝二重）。前から在る同じ鍵の行は止めない
    if not any(any(c.strip() for c in r) for r in 後):
        return []
    鍵 = 鍵の名 = None
    if 名 in (口.Driveの名("管理表"), 口.名("管理表")):
        from 管理表 import 管理表 as _管理表   # 管理表の鍵の正本（型.json の「鍵」）
        鍵, 鍵の名 = _管理表.行の鍵(タブ, 後[0])
    return _同じ鍵の行の外(f"{名}「{タブ}」", 前, 後, 0, 鍵, 鍵の名)


def _外れの問い(内タブ: str, 行: dict) -> list[dict]:
    """マスタの前から在る行の形の外れ → 列ごとの 知らせの問い（設問.知らせの問いの種 が種にする・K5 を会社への問いへ＝窓 13）。
    行＝項目（会社・支給控除の項目）か段の行の鍵（社員の NO・勤務の型の名）。顧客ID の読めない行は 顧客ID 空（事務所の既定の問い）。"""
    顧 = _字(行.get(口.顧客IDの列()) or "").strip()
    鍵 = 口.段の行の鍵(内タブ)
    行の名 = _字(行.get("項目") if 内タブ in ("会社", "支給控除の項目", "人ごとの支給控除") else 行.get(鍵 or "") or "").strip()
    out = []
    for 列, v in 行.items():
        if not _字(v).strip():
            continue
        訳 = マスタへ書く行の外の訳(内タブ, {列: v}, 行)
        if not 訳:
            continue
        # 会社の表は 今の値 の列の外れ＝その項目の値（列は項目の名）
        out.append({"会社": 顧, "顧客ID": 顧, "タブ": 内タブ, "行": 行の名, "列": 行の名 if 内タブ == "会社" else 列,
                    "前": _字(v), "訳": "", "出所": "書く手順", "人": [行の名] if 内タブ == "社員" else [],
                    "くわしく": "前から書いてある字の意味が決まりません。答えをいただくまで、この値を使う人は確定しません。"})
    return out


def _新しい問いの行の外(今の表: 表, d: dict, 証たち: set) -> list[str]:
    try:
        q = 行で受ける("問い", d)
    except ValueError as e:
        return [str(e)]
    外 = []
    if _字(q.取り下げ).strip():   # 状態は列に持たず読む時に出す（docs/設計/答えの表.md §2）＝足す行は開いた問いだけ
        外.append(f"足す問いの 取り下げ「{q.取り下げ}」は空だけ（{取り下げ} は 取り下げる で書く）")
    if q.月ごと not in _月ごとの読み:
        外.append(f"月ごと「{q.月ごと}」は 毎月・一度・空 のどれでもない")
    elif q.月ごと and not _行の証が在る(証たち, "問い", _行の値("問い", q)):
        外.append(_証.合わない時の文("月ごと の付いた問いの行の証"))
    外 += _問いの決まりの外(今の表, q.顧客ID, q.聞いた支給月, q.文, q.鍵, _月ごとの読み[q.月ごと], 確認範囲=q.確認範囲, 仕事=q.仕事)
    今の表.問いたち.append(q)   # 同じ命令で続けて足す行も、先に足した行と照らす（同じ鍵・同じ問い）
    return 外


def _在る行の書き換えの外(前: dict, 後: dict, 証たち: set) -> list[str]:
    """1_問い の在る行の書き換えの照らし。書いてよいのは 取り下げ の 1 列だけ（証つき）・リンクの張り替えは張り替えの証つき。"""
    if _リンクを張り替えた書き換えか(前, 後, 証たち):
        return []
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    よい = [_列["問い"][k] for k in _問いの書き換えてよい列]
    外 = [f"列「{k}」は書き換えない（答えから決めた値は 確認ページ の 新しい問いを書く で新しい問いとして足す）"
          for k in 変わった if k not in よい]
    if 外:
        return 外
    q = 行で受ける("問い", 後)
    if not _行の証が在る(証たち, "問い", [q.鍵, q.顧客ID, _字(q.取り下げ).strip()]):
        return [_証.合わない時の文(f"問い {q.鍵} の 取り下げ を書き換える手順の証")]
    return []


def マスタへ書く行の外の訳(タブ: str, 書く: dict[str, str], 行: dict[str, str] | None = None) -> list[str]:
    """マスタのタブ（Drive の名でも内の名でもよい）の 1 行へ 書く（列の名 → 値）を書くなら、形の外の値の訳の並び・書けるなら []。
    行＝書いた後のその行の全部の列（会社 と 人ごとの支給控除 の値の形はその行の 項目 で決まる）。照らしは振り分けと同じ正本
    （鍵の列＝芯/設定.鍵の列で読めない訳・値の列＝振り分けの形の訳）。照らすのは芯が形を決めた列だけ（形の決まっていない列・
    名・別の段の表を指す列は照らさない＝今までどおり書く）。空の値は照らさない（空で消すのは在る道のまま）。"""
    from 芯 import 設定 as 芯の設定
    型の, _ = _マスタのタブ({}, タブ)
    if 型の is None:
        return []
    内タブ = 型の["タブ"]
    行 = {**(行 or {}), **書く}
    本 = 口.Driveの名("マスタ")
    内 = {v: k for k, v in 口.Driveの列の読み替え(口.名("マスタ")).items()}
    段の鍵 = 口.段の行の鍵(内タブ)
    外 = []
    for 列, v in 書く.items():
        列 = _字(列).strip()
        if not _字(v).strip() or not 列:
            continue
        if t := _選べる値の外の訳(_字(行.get("項目")) if 内タブ == "会社" and 列 == "今の値" else 列, v):
            pass   # 選べる値の並びに無い値（項目.json）は形の照らしより先に止める
        elif 列 in 芯の設定.鍵の列の形:
            t = 芯の設定.鍵の列で読めない訳(列, v, 空でよい=True)
        elif 内タブ == "人ごとの支給控除":
            if 列 != "額":
                continue
            t = 振り分けの形の訳(振り分け("", "", "", f"{本}/{内タブ}", _字(行.get("項目")), _字(v)))
        elif 内タブ == "会社":
            項目 = _字(行.get("項目")).strip()
            if 列 != "今の値" or not 項目 or not 芯の設定.形の決まった名か(_設定の内の名(項目)):
                continue
            t = 設定の形の訳(項目, v)
        elif 段の鍵 is not None:
            内名 = 内.get(列, 列)
            if 内名 == 段の鍵 or 口.列の指す段の表(内タブ, 内名) or not 芯の設定.形の決まった名か(_設定の内の名(列)):
                continue
            t = 設定の形の訳(列, v)
        else:
            continue
        if t:
            外.append(f"列「{列}」「{_字(v)}」: {t}")
    return 外


先方に確かめる = "（先方に確かめてから答える）"   # 前の版の 聞き直す が文に添えた字（照らす時に外して読む）


def 原本の名(回答日: str, 本文: str, 受付: str = "") -> str:
    """答えの原本の 1 ファイルの名。送信の印（受付）があれば `答え_<受付>.txt`＝送信そのものが名の正本（回答日も中身も
    名に入れない＝同じ送信を別の日・別の貼り方で貼っても同じ名）。受付の無いチャットの答えは
    `答え_<回答日>_チャット_<中身の印 8 字>.txt`。"""
    元 = "".join(c if c.isalnum() or c in "-_" else "_" for c in _字(受付).strip())
    if 元:
        return f"答え_{元}.txt"
    印 = hashlib.sha1(_字(本文).encode("utf-8")).hexdigest()[:8]
    return f"答え_{_字(回答日).strip()}_チャット_{印}.txt"


def 原本の名の送信(名: str) -> str:
    """答えの原本の名（リンクの末尾でもよい）→ 送信の印。今の形 `答え_<受付>.txt` と前の形 `答え_<日>_<受付>_<8 字>.txt`
    のどちらも読む。チャットの答え・読めない名は空。"""
    n = _字(名).strip().rsplit("/", 1)[-1]
    m = re.fullmatch(r"答え_\d{4}-\d{2}-\d{2}_(.+)_[0-9a-f]{8}\.txt", n)
    if m:
        return "" if m.group(1) == "チャット" else m.group(1)
    m = re.fullmatch(r"答え_(.+)\.txt", n)
    return m.group(1) if m else ""


def _原本を作る(本文: str, 回答日: str, 受付: str = "") -> tuple[str, dict]:
    名 = 原本の名(回答日, 本文, 受付)
    return f"{原本の置き場()}/{名}", {"する": "ファイルを作る", "先": 原本の置き場(), "名": 名, "本文": 本文}


def _格子を行へ(格子) -> list[dict]:
    if not 格子:
        return []
    頭 = [_字(c).strip() for c in 格子[0]]
    return [{k: _字(r[i]).strip() if i < len(r) else "" for i, k in enumerate(頭)} for r in 格子[1:]
            if any(_字(c).strip() for c in (r or []))]


def _鍵の列(シート: str, 頭: list[str]) -> tuple[str | None, str | None]:
    """格子の見出し → (会社の列, 人の列)。名の正本は型.json のシートの「Drive の列の名」（2_マスタ: 会社→顧客ID・NO→社員ID・
    旧NO→NO＝Drive の NO は旧い番号）。見出しが道具の内の名（会社）か Drive の名（顧客ID）かで形を 1 つに決め、その形の列だけを使う
    （Drive の格子の NO で人を選ばない）。両方の形が混じる・どちらでもない見出しは (None, None)＝行を選ばない（合わない）。
    人の列はその形の列が見出しに無ければ None。"""
    換 = 口.Driveの列の読み替え(口.名(シート)) if シート == "マスタ" else {}
    形たち = {(k, n) for k, n in (("会社", "NO"), (換.get("会社", "会社"), 換.get("NO", "NO"))) if k in 頭}
    if len(形たち) != 1:
        return None, None
    ((会社の列, 人の列),) = 形たち
    return 会社の列, (人の列 if 人の列 in 頭 else None)


def _表の頭(格子) -> list[str]:
    return [_字(c).strip() for c in (格子[0] if 格子 else [])]


def _設問():
    """設問（段の解決などの口を持つ）。設問はこの file を import する＝循環を避けて使う時に引く。"""
    from 初期設定 import 設問
    return 設問


def _マスタのタブ(マスタ: dict, 名: str) -> tuple[dict | None, list]:
    """反映先の <タブ> を型.json のマスタのタブ（「タブ」か Drive の名）で引き、その型と実物の格子を返す（型に無い名は型 None で名のまま引く）。"""
    型の = next((t for t in 口.シートの型("マスタ")["タブ"] if 名 in (t["タブ"], t.get("名"))), None)
    if 型の is None:
        return None, マスタ.get(名)
    return 型の, next((マスタ[k] for k in (型の["タブ"], 型の.get("名")) if k and k in マスタ), None)


def _この会社の行か(r: dict, 列: str | None, 顧客ID) -> bool:
    """行の会社の列（列が無い時は空）が 顧客ID と会社の照らし字で同じか。"""
    return _社字(r.get(列, "") if 列 else "") == _社字(顧客ID)


def 項目の行の値の訳(列: str, 値) -> str:
    """項目の行のタブの <列> へ書く値が読めなければ訳・読めれば ""。選べる値を持つ列（芯/支給控除の列.json＝芯が計算の最初に
    照らす字の正本）はその値の 1 つ・率 は数。ほかの列（給与ソフトの欄・足す行・式の形の列）は字のまま（芯/計算 が読む所で止める）。"""
    from 芯 import 設定 as 芯の設定
    v = _字(値).strip()
    if t := 芯の設定.部品の列で読めない訳(列, v):   # 種ごとの読み（名の並びは並びの外で止めない）は 芯/設定.py の 1 か所
        return t
    if 列 == "率":
        try:
            float(v.replace(",", ""))
        except ValueError:
            return f"率 の値「{v}」が数でない"
    return ""


事務所の既定 = "管理表/既定"   # マスタの辞書に足してよい鍵: 管理表「既定」の格子（項目・今の値・適用開始）


def _効く今の値(行たち: list[dict], 月: str) -> str | None:
    """項目の 1 つの行たち（項目・今の値・適用開始）→ 月（支給月・空なら月で絞らない）に効く 今の値。効く行が無ければ ""。
    適用開始 か月が読めない・一番新しい 適用開始 の行の値が割れる時は None（決まらない）。"""
    始め = [("" if not _字(r.get("適用開始")).strip() else _設問().段.月にそろえる(r["適用開始"])) for r in 行たち]
    if None in 始め:
        return None
    if 月:
        比べる = _設問().段.月にそろえる(月)
        if 比べる is None:
            return None
        行たち, 始め = [r for r, m in zip(行たち, 始め) if m <= 比べる], [m for m in 始め if m <= 比べる]
    if not 行たち:
        return ""
    一番 = max(始め)
    値たち = {_字(r["今の値"]).strip() for r, m in zip(行たち, 始め) if m == 一番}
    return 値たち.pop() if len(値たち) == 1 else None


def _中の在る表(格子) -> bool:
    return any(any(_字(c).strip() for c in (r or [])) for r in (格子 or []))


def 徴収の月(f: 振り分け, マスタ: dict, *, 月: str = "") -> str:
    """その人の 社保.徴収の月 を、芯と同じ縦のルール（マスタ 計算のルール）と同じ段の引き方（段の解決.解く・段で引く＝
    人→勤務の型→会社→事務所 の細かい順）で読む。事務所の段＝マスタの辞書の 事務所の既定（管理表「既定」の格子）。会社のタブは読まない（徴収の月は会社の事実でない＝会社のタブに置く値でない）。
    行: 計算のルール のこの顧客ID の 項目＝社保.徴収の月 の行。段＝会社（対象 空）・勤務の型（対象＝その人の型＝社員 の 勤務の型）・
    人（対象＝その人）。月（支給月）を渡せば 適用開始 がその月以前の行だけで、段ごとに一番新しい 適用開始 の 値。
    決まらない（表が無い・要る列が無い・段が読めない・型が読めない・
    適用開始 や月が読めない・値が割れる・どの段にも値が無い）時は ""＝比べられない＝合わない（問いで止める・既定で埋めない）。
    照らすと書き戻しの読みはここ 1 か所。"""
    名 = "社保.徴収の月"
    段 = _設問().段
    辞書 = {it["項目"]: it for it in 口.項目たち()}
    _, 格子 = _マスタのタブ(マスタ, "計算のルール")
    頭 = _表の頭(格子)
    if not _中の在る表(格子) or 口.要る列の欠け(口.名("マスタ"), "計算のルール", 口.内の見出し(口.名("マスタ"), 頭)):
        return ""   # 縦のルールが無い・読めない＝決まらない（会社のタブへ落ちない）
    社, _ = _鍵の列("マスタ", 頭)
    行たち = [r for r in _格子を行へ(格子) if _この会社の行か(r, 社, f.顧客ID) and _字(r.get("項目")).strip() == 名
            and _字(r.get("値")).strip()]
    人 = "" if f.対象 in ("", 段の会社) else _字(f.対象).strip()
    型 = None   # その人の 勤務の型（勤務の型の段の行が在る時だけ要る）
    if 人 and any(_字(r.get("段")).strip() == "勤務の型" for r in 行たち):
        _, 社員 = _マスタのタブ(マスタ, "社員")
        社員の頭 = _表の頭(社員)
        社員の社, 社員の人 = _鍵の列("マスタ", 社員の頭)
        型たち = {_字(r.get("勤務の型")).strip() for r in _格子を行へ(社員) if 社員の人
                and _この会社の行か(r, 社員の社, f.顧客ID) and _字(r.get(社員の人)).strip() == 人}
        if len(型たち) != 1:
            return ""   # その人の型が読めない＝勤務の型の段の行が効くか決まらない
        _, 型のタブ = _マスタのタブ(マスタ, "勤務の型")
        型のタブの社, _ = _鍵の列("マスタ", _表の頭(型のタブ))
        型 = 段.人の型(型たち.pop(), [_字(r.get("型の名")).strip() for r in _格子を行へ(型のタブ)
                             if _この会社の行か(r, 型のタブの社, f.顧客ID) and _字(r.get("型の名")).strip()])
        if 型 is None:
            return ""   # 勤務の型が空で会社に型が 2 つ以上＝どの型の行が効くか決まらない（解く も止めて問う）
    効く: dict[str, list[dict]] = {}
    for r in 行たち:
        d, 対 = _字(r.get("段")).strip(), _字(r.get("対象")).strip()
        当たる = 段.効く段か(d, "" if d == "会社" and 対 == 段の会社 else 対, 人, 型)   # 段の判定の正本は 段の解決
        if 当たる is None:
            return ""   # 読めない段（解く はその会社を仮にする）
        if not 当たる or (d == "会社" and 対 not in ("", 段の会社)):
            continue
        効く.setdefault(d, []).append({"今の値": r.get("値"), "適用開始": r.get("適用開始", "")})
    既定の格子 = マスタ.get(事務所の既定)
    if _中の在る表(既定の格子):
        効く["事務所"] = [{"今の値": r.get("今の値"), "適用開始": r.get("適用開始", "")} for r in _格子を行へ(既定の格子)
                       if _字(r.get("項目")).strip() == 名 and _字(r.get("今の値")).strip()]
    段の値: dict[str, dict] = {d: {} for d in 段.段の狭い順}
    for d, rs in 効く.items():
        v = _効く今の値(rs, 月)
        if v is None:
            return ""
        if v:
            段の値[d] = {名: v}
    try:
        v = 段.段で引く(名, 段の値, 辞書)
    except ValueError:
        return ""
    return _字(v).strip() if v is not None else ""


ルールのタブたち = tuple(口.ルールのタブ.values())   # 反映先の値＝マスタの同じ名のタブ（正本は 型の口.ルールのタブ・書き戻しと同じ）
反映先の台帳 = {"確定した勤怠の日": "台帳/確定した勤怠", "その月だけの指示": "台帳/その月だけの指示"}


反映先の仕事 = {"締めのルール": "締め", "確定した勤怠の日": "締め", "計算のルール": "計算", "その月だけの指示": "計算"}
# 反映先 → 仕事 の正本（docs/設計/締めと計算.md）。書き戻しのルールのタブの仕事もここから引く


def 反映先の仕事を引く(反映先) -> str:
    """反映先の字 → 仕事（締め・計算・仕事を持たない先は ''）。4 つの名（反映先の仕事）のほか、前の形の `台帳/<タブ>`
    （書き戻しがまだ受ける・Drive の番号つきの名も型.json の台帳のタブから引く）と `マスタ/<ルールのタブ>/…` も同じ仕事にする
    ＝字の形を変えて問いの仕事の照らしを抜けない。"""
    s = _字(反映先).strip()
    if s in 反映先の仕事:
        return 反映先の仕事[s]
    片 = [p.strip() for p in s.split("/")]
    if len(片) < 2 or not 片[1] or 片[0] not in ("台帳", "マスタ"):
        return ""
    タブ = next((t["タブ"] for t in 口.シートの型(片[0])["タブ"] if 片[1] in (t["タブ"], t.get("名"))), None)
    if 片[0] == "マスタ":
        return 反映先の仕事.get(口.振り分けのルールのタブ(s), "")
    return next((反映先の仕事[k] for k, v in 反映先の台帳.items() if v == f"台帳/{タブ}"), "")


def 仕事と反映先の外(仕事: str, 振り分けたち: list[振り分け], 鍵: str = "") -> list[str]:
    """問いの 仕事 と振り分けの行を照らす唯一の関数 → 書かない訳（空なら合う）。仕事 は問いの 1_問い の 仕事（既定値は無い）。
    仕事を持つ先（`反映先の仕事を引く` が空でない 4 つ・前の形の `台帳/…`・`マスタ/<ルールのタブ>` も同じ）の行は、
    反映先の仕事が 仕事 と合い、ルールのタブなら 何を の項目（項目.json）の仕事も 仕事 と合う物だけ通す。
    仕事を持つ先の行が在るのに 仕事 が `仕事たち`（型.json の選べる値）のどれでもなければ、足りない（1_問い の 仕事）で止める
    ＝照らせない行を通さない。反映しない・仕事を持たない先だけの行は照らす物が無い（空）。"""
    仕事 = _字(仕事).strip()
    名 = f"問い {鍵}" if 鍵 else "問い"
    引いた = [(f, w) for f in 振り分けたち if (w := 反映先の仕事を引く(f.反映先))]
    if not 引いた:
        return []
    if 仕事 not in (選べる := 仕事たち()):   # 選べる値は `仕事たち`（型.json）の 1 つ＝`_仕事の字` と同じ道
        return [f"{名} の 仕事 が足りない（{'空' if not 仕事 else f'「{仕事}」は {"・".join(選べる)} のどれでもない'}）＝反映先"
                f"「{引いた[0][0].反映先}」へ書かない（1_問い の 仕事 を {'・'.join(選べる)} で埋めてから）"]
    外 = []
    for f, w in 引いた:
        if w != 仕事:
            外.append(f"{名} は 仕事 {仕事} の問い＝反映先「{f.反映先}」（仕事 {w}）へ振り分けない")
        elif _ルールの先か(f.反映先) and (iw := _項目の仕事(f.何を)) is not None and iw != 仕事:
            外.append(f"{名} は 仕事 {仕事} の問い＝何を「{f.何を}」（項目の仕事 {iw or '空'}）を反映先「{f.反映先}」へ書かない"
                     f"（{'・'.join(t for t in ルールのタブたち if 反映先の仕事を引く(t) == iw) or '項目の仕事'} の問いで聞き直す）")
    return 外


def _ルールの先か(反映先) -> bool:
    return bool(口.振り分けのルールのタブ(反映先))


def _項目の仕事(何を) -> str | None:
    """何を の項目の 仕事＝正本 型の口.項目の仕事 を呼ぶだけ（無い名は None＝項目の名の照らしは呼ぶ側が止める・
    仕事 が選べる値の外なら ''）。"""
    return 口.項目の仕事(_字(何を).strip())


# ── 答えの表の 2 つの口（docs/設計/答えの表.md §3）──────────────────────────────────────────────────────────
# 原本を受ける＝答えの原本へ 1 ファイルを置く手順だけ（タブへは書かない）。答えの行を組む＝照らしてから 原本（チャットの時）の
# 書く手順と 方法＝答え の行たちを組む（書かない）。照らしが 1 つでも外れたら訳を全部返す。行たちは 月次/台帳へ書く.答えを書く手順 の 1 本が
# マスタ・確定した勤怠と 11 の証拠の行へ書く手順にする（口は 月次/口.py の 答えを書く）。

def 原本を受ける(本文: str, 日: str, 受付: str = "") -> dict:
    """届いた答え（確認ページ・メール・チャット）→ {"リンク": 原本へのリンク, "書く手順": [ファイルを作る]}。表のタブへは書かない。"""
    if not _字(本文).strip():
        raise ValueError("原本を受ける: 本文 が空")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", _字(日).strip()):
        raise ValueError(f"原本を受ける: 日 {日!r} は YYYY-MM-DD で渡す")
    リンク, 作る = _原本を作る(_字(本文), _字(日).strip(), _字(受付))
    return {"リンク": リンク, "書く手順": [作る]}


def _候補の行(行: dict) -> dict:
    """入力の 1 行（行たち か 前提の 振り分けの候補）→ {項目, 段, 対象, 値, 効く月}（年度 を渡した時だけ 年度 も）。段 が無ければ
    対象 が空か 会社 なら 会社・ほかは 人。段＝会社 の 対象 は None（芯の行の形）。年度＝年度つきの名（住民税.6月分・住民税.7月以降）の
    答えの通知書の年度の字（書く先＝人ごとの行の 年度 の列・効く月から推さない＝台帳へ書く.答えを書く手順 が照らす）。"""
    対象 = _字(行.get("対象")).strip()
    段 = _字(行.get("段")).strip() or ("会社" if 対象 in ("", 答えの表.全体) else "人")
    return {"項目": _字(行.get("項目", 行.get("何を"))).strip(), "段": 段,
            "対象": None if 段 == "会社" else (対象 or None), "値": _字(行.get("値")),
            "効く月": _字(行.get("効く月")).strip(),
            **({"年度": 年度} if (年度 := _字(行.get("年度")).strip()) else {})}


def _前提の候補(q: dict) -> dict:
    v = _字(q.get("前提")).strip()
    if not v:
        return {}
    try:
        x = json.loads(v)
    except ValueError:
        raise ValueError(f"問い {q.get('問いの鍵')} の 前提 が JSON と読めない") from None
    c = x.get("振り分けの候補") if isinstance(x, dict) else None
    return c if isinstance(c, dict) else {}


def 社員の列の訳(対象, 何を, 値) -> str:
    """書き先 マスタ/社員 の 1 行を書けるか → 書ければ ""・書けなければ訳。対象は社員（会社でない）・何を は 芯.設定.書ける列 の列・
    値の形は書き込みの確かめの正本（段の解決.セルの誤り＝芯がその名を読む形）で照らす。"""
    from 芯 import 設定 as 芯の設定
    対, 何, 値 = (_字(x).strip() for x in (対象, 何を, 値))
    if 対 in ("", 答えの表.全体):
        return f"書き先 {答えの表.社員の書き先} の対象は社員（{対 or '空'} は書けない）"
    列たち = list(芯の設定.書ける列())
    if 何 not in 列たち:
        return f"書き先 {答えの表.社員の書き先} の 何を {何!r} は書ける列（{'・'.join(列たち)}）に無い"
    if not 値:
        return f"{何} の値が空"
    return _設問().段.セルの誤り(_設定の内の名(何), 値, 形の決まらない名も止める=True)


def _値の訳(i: int, 行: dict) -> list[str]:
    """答えの行を組む の 1 行の値の照らし（§3）→ 訳の並び（空なら書ける）。マスタ/社員 の書ける列は 社員の列の訳、
    ほかは項目.json の項目で、値の門は書き戻しと同じ 1 つ（答えの書き戻し._照らしの外の訳）。行の形は 入口/調べの記録.タブへ が照らす。"""
    頭 = f"行 {i + 1}"
    項目, 値 = 行["項目"], 行["値"]
    if not 項目:
        return [f"{頭}: 項目 が空"]
    from 芯 import 設定 as 芯の設定
    if 項目 in 芯の設定.書ける列():   # 書ける列の正本は芯（ここに写さない・親4 のつなぎ目 1）
        t = 社員の列の訳(行["対象"] if 行["段"] == "人" else "", 項目, 値)
        return [f"{頭}: {t}"] if t else []
    try:
        口.項目(項目)
    except KeyError:
        return [f"{頭}: 項目 {項目!r} は項目.json に無い"]
    if not 値.strip():
        return [f"{頭}: 値 が空（{項目}）"]
    from 月次 import 答えの書き戻し as _書き戻し   # 照らしの一覧は書き戻しと同じ 1 つ（月次は初期設定を読む＝ここは呼ぶ時に読む）
    t = _書き戻し._照らしの外の訳(項目, 値, 行["対象"] if 行["段"] == "勤務の型" else "")
    return [f"{頭}: {t}"] if t else []


def 答えの行を組む(本: dict, 入力: dict) -> dict:
    """§3 答えの行を組む（確認ページの答え → 方法＝答え の証拠つきの行。書くのは `月次/口.py 答えを書く`＝台帳へ書く.答えを書く手順
    の 1 本で、マスタ・確定した勤怠へ値を書き、書いた行は（日の答えも）11_調べの記録 へ証拠の行を足す）。照らしが全部通れば
    {"書く手順": [原本（チャットの時）], "行たち": [芯の調べの記録の行の形（会社＝顧客ID）], "顧客ID"}。1 つでも外れれば ValueError（訳を全部
    「／」で並べる）＝何も組まない。
    入力: 問いの鍵・顧客ID・原本（{"リンク"} か {"チャット": {"文", "日"}}）・回答日・答えの原文・受付番号・
    行たち（{項目, 段, 対象, 値, 効く月}・年度つきの名は 年度 も）か 選んだ見出し。「分からない」の答えは行を組まない（呼ぶ側が呼ばない）。"""
    訳: list[str] = []
    問いたち = 答えの表.問いの行を読む(本)
    鍵 = _字(入力.get("問いの鍵")).strip()
    q = None
    if not 鍵:
        訳.append("問いの鍵 が空（答えの行の 場所 に書く）")
    else:
        xs = [x for x in 問いたち if x["問いの鍵"] == 鍵]
        if len(xs) != 1:
            訳.append(f"問いの鍵 {鍵!r} の問いが 1_問い に {len(xs)} 行")
        else:
            q = xs[0]
            if q.get("取り下げ", "").strip():
                訳.append(f"問い {鍵} は取り下げてある（{q['取り下げ']}）")
    顧客ID = _字(入力.get("顧客ID", q.get("顧客ID") if q else "")).strip()
    if q and _社字(顧客ID) != _社字(q.get("顧客ID")):
        訳.append(f"顧客ID {顧客ID!r} が問い {鍵} の顧客ID と違う")
    if not 顧客ID:
        訳.append("顧客ID が空（問いの鍵 か 顧客ID を渡す）")
    # 原本
    原本 = 入力.get("原本") or {}
    手順: list[dict] = []
    リンク, 原文, 回答日 = "", _字(入力.get("答えの原文")), _字(入力.get("回答日")).strip()
    受付 = _字(入力.get("受付番号")).strip()
    if not isinstance(原本, dict) or (("リンク" in 原本) == ("チャット" in 原本)):
        訳.append("原本 は {\"リンク\": …} か {\"チャット\": {\"文\", \"日\"}} のどちらか 1 つ")
    elif "チャット" in 原本:
        c = 原本["チャット"] or {}
        try:
            r = 原本を受ける(c.get("文"), c.get("日"), 受付)
        except ValueError as e:
            訳.append(str(e))
        else:
            リンク, 手順 = r["リンク"], r["書く手順"]
            原文, 回答日 = 原文 or _字(c.get("文")), _字(c.get("日")).strip()
            受付 = 受付 or 手順[0].get("名", "")
    else:
        リンク = _字(原本["リンク"]).strip()
        if not リンク:
            訳.append("原本 の リンク が空")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", 回答日):
            訳.append(f"回答日 {回答日!r} は YYYY-MM-DD で渡す（原本がリンクの時）")
    if not 原文.strip():
        訳.append("答えの原文 が空（答えの行の 原文 に書く）")
    # 行たち か 選んだ見出し
    has行, has見出し = "行たち" in 入力, bool(_字(入力.get("選んだ見出し")).strip())
    行たち: list[dict] = []
    if has行 == has見出し:
        訳.append("行たち か 選んだ見出し のどちらか 1 つを渡す")
    elif has行:
        行たち = [_候補の行(x) for x in (入力["行たち"] or [])]
    elif q is not None:
        見 = _字(入力["選んだ見出し"]).strip()
        try:
            候補 = _前提の候補(q)
        except ValueError as e:
            訳.append(str(e))
            候補 = {}
        if 見 not in 候補:
            訳.append(f"選んだ見出し {見!r} は問い {鍵} の前提の 振り分けの候補 に無い")
        else:
            行たち = [_候補の行(x) for x in 候補[見] or []]
    if (has行 or has見出し) and not 行たち and not 訳:
        訳.append("書く行が 0")
    記録の行たち: list[dict] = []
    for i, 行 in enumerate(行たち):
        訳 += _値の訳(i, 行)
        記録の行たち.append({"会社": 顧客ID, **行,
                        "効く月": 答えの表.月の形(行["効く月"]) if len(行["効く月"]) != 10 else 行["効く月"],
                        "方法": 答えの表.答えの方法, "出所": {"資料": リンク, "場所": 鍵, "原文": 原文},
                        "日付": 回答日, "資料の版": 受付 or リンク})
    if 訳:
        raise ValueError("答えの行を組む: " + "／".join(dict.fromkeys(訳)))
    return {"書く手順": 手順, "行たち": 記録の行たち, "顧客ID": 顧客ID}


def _行の印(r: dict) -> tuple:
    出所 = r.get("出所") or {}
    return (_字(r.get("会社")), _字(r.get("項目")), _字(r.get("段")), _字(r.get("対象")), _字(r.get("値")),
            _字(r.get("効く月")), _字(出所.get("場所")), _字(r.get("日付")), _字(r.get("資料の版")))


def 読み返す(本: dict, 行たち) -> list[dict]:
    """書いた後に読んだ 本（11_調べの記録 を含む）→ 書いたはずで見つからない行の並び（空なら全部書けた）。"""
    在る = {_行の印(r) for r in 答えの表.答えの行を読む(本)}
    return [r for r in 行たち if _行の印(r) not in 在る]


# ── 呼び口（python3 -m 初期設定.質問と回答 <口> < 入力.json）──────────────
# 入力の "表" は タブの名 → 格子（読む と同じ）。"問いの鍵"（と "顧客ID"）でその表の問いを選ぶ。行は 行で受ける の形
# （属性の名でも列の名でもよい）。file の path で読み込まず、普通の import（`from 初期設定 import 質問と回答`）で使う 1 つの口。
口たち = ("読む", "原本を受ける")   # 答えを書くのは 月次/口.py 答えを書く の 1 本（docs/設計/答えの表.md §3）


def 呼ぶ(名: str, 入力: dict):
    """CLI の 1 か所（試験もここを呼ぶ）。知らない口は ValueError。"""
    if "月ごと" in 入力:
        raise ValueError("月ごと は渡さない（毎月聞く問いかは 問いの行＝設問が返した行 の列 月ごと だけが決める）")
    if 名 == "原本を受ける":
        return 原本を受ける(入力.get("本文"), 入力.get("日"), 入力.get("受付", ""))
    if 名 == "読む":
        return 読む(入力.get("表") or {})
    raise 口の引数.知らない口(f"知らない口: {名!r}（{'・'.join(口たち)} のどれか）")


def _JSONへ(x):
    if is_dataclass(x) and not isinstance(x, type):
        return {f.name: _JSONへ(getattr(x, f.name)) for f in fields(x)}
    if isinstance(x, dict):
        return {k: _JSONへ(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_JSONへ(v) for v in x]
    return x


def main(argv=None, 入=None, 出=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(f"使い方: python3 -m 初期設定.質問と回答 <{'|'.join(口たち)}> < 入力.json", file=sys.stderr)
        return 口の引数.使い方の誤り
    if argv[0] not in 口たち:   # stdin を読む前に名を照らす（打ち間違いの名に空・崩れた stdin が来ても 2 でなく 64）
        print(json.dumps({"赤": f"知らない口: {argv[0]}（{'・'.join(口たち)}）"}, ensure_ascii=False), file=出 or sys.stdout)
        return 口の引数.使い方の誤り
    try:
        out = 呼ぶ(argv[0], json.load(入 or sys.stdin))
    except 口の引数.知らない口 as e:   # 使い方の誤り＝64（判断の赤の 2 と混ぜない）
        print(json.dumps({"赤": str(e)}, ensure_ascii=False), file=出 or sys.stdout)
        return 口の引数.使い方の誤り
    except (ValueError, KeyError) as e:
        print(json.dumps({"赤": str(e)}, ensure_ascii=False), file=出 or sys.stdout)
        return 2
    json.dump(_JSONへ(out), 出 or sys.stdout, ensure_ascii=False, indent=1, default=str)
    print(file=出 or sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
