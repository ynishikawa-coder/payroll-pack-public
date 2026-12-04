"""質問と回答（事務所の根の 1 冊・3 タブ）と 答えの原本 を読む・書く口の正本。

型 41（初期設定/型.json の シート「質問と回答」のタブ 問い・答え・振り分け と 木の名「答えの原本」）の形を、ほかの窓が
写さずにここから使う。人は表を 1 マスも書かない＝書くのはここが返す 書く手順（〔口: 書く手順を当てる〕で当てる）だけ。

- 読む: 見出しの名で列を引き、形の検査をしない（問いの鍵・日の字の形を照らさない）。空の行は飛ばす。聞いた支給月 だけは
  `YYYY-MM` の 1 つの形へそろえる（`YYYY.MM支給` など古い形も読み、読めない字は直し方を言って止める＝同じ問いの照らしが字の違いで外れない）。
- 列の名の正本は `問いの列`・`答えの列`・`振り分けの列` の 1 か所。読む口（`読む`）も書く口（`_行の値`）も、ほかの窓が渡す行
  （`行で受ける`＝属性の名か列の名の dict）もここから引く（3_振り分け の列 問いの鍵 と行の 鍵 を 2 つの名で写さない）。
- 振り分けの値は書く時に形で照らす（`振り分けを書く`＝日付・数・選択肢の列へ答えの文を書かない。正本は 芯/設定.形で読めない訳）。
- 問いの文に URL を入れない（確認ページへのリンクは列 確認ページへのリンク だけ）。前の版で文に資料の URL を入れた問いは、
  聞き直す が次の問いの文を `文のURLを外す` の形で組み、在る行は 道具/古い問いの文を直す.py が同じ形へ直す（`問いの文を直す手順`）。
- 反映済み は「済」の 1 字だけが済（ほかの字は全部まだ）。済 と書くのは `反映済みを照らして書く` だけ（Drive から読んだ道が読んだ証を付けた実物と照らして合った時）。
- 答えの原本: 返った答えを 1 回 1 ファイルで手を加えずに置く（確認ページの貼り戻しの 1 つの答え・チャットで直に返った文）。
- 選んだ選択肢が「その他」か「分からない」の時は値の振り分けを書かず、問いは 聞いている のまま（AI が その他 の文を読んで
  振り分ける時は `振り分けを書く` で書く）。振り分けが 1 つに決まらない時は `聞き直す` が次の問いを足し、その問いの振り分けの行を
  待ちの行（反映先 事務所待ち・値＝次の問いの鍵）に書き換える＝値を置かず止まったまま、止まりの訳は「待ち」。
  次の問いが 答えた になると `反映済みを照らして書く` が待ちの行を 済 にする。

なぜ在るか（根治・2026-11-28）: 前は人が自由に書く 1 枚の表（会社ごとの 3_確認ページ/質問と回答 の 1_質問）を機械が厳しく読み、
番号の形・反映する支給月・反映済みの字の揺れ・古い反映先の名・回答の文の「取り下げ→」などを読み分けて止めていた。
人に出せる状態を書かせず、パックが振る鍵と実物との照らしだけで決める形にした（止め方は 月次 の 止まりを集める）。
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
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)
from 入口.口 import 読んだ時刻の確認の鍵  # noqa: E402  (読んだ時刻の確認の問いの見分けは入口の 1 か所・K19)

シート = "質問と回答"
原本の役 = "答えの原本"
タブたち = ("問い", "答え", "振り分け")

# 状態の値の正本は型（1_問い の 状態 の選べる値）＝ここで直書きしない。まだ聞いていない＝確認ページに載せる前（リンクが空）
まだ聞いていない, 聞いている, 答えた, 取り下げ = 口.問いの状態たち()
開いた状態 = (まだ聞いていない, 聞いている)   # 答えの無い問い＝次の確認ページに載せる・止まりのもとになる
済 = 口.済の字()   # 済 の字の正本は型（3_振り分け の 反映済み の選べる値）＝ここで直書きしない
反映しない = "反映しない"
段の会社 = "会社"   # 段・対象の字「会社」（会社の名でない＝会社の名の比べは照らし字 _社字 を通す。名を分けて見張りが取り違えない）
前のタブ = ("質問", "1_質問")   # 型 45 で畳んだ前の 1 枚の表のタブ＝中身が在れば 読む が止める
開いたままの見出し = ("その他", "分からない")   # この選択肢の答えは振り分けを書かず、問いを 聞いている のまま残す
# 見出しの無い答え（開いたままの見出し）で決まらなかった振り分けの行の 反映先（`聞き直す` だけが書く）。値＝待つ次の問いの鍵。
# 値を置かない＝その人は止まったまま（仮で通さない）。待つ問いが 答えた になったら `反映済みを照らして書く` が 済 にする
# 問いはいつも事務所の担当者が答える（お客さんに確かめるのも担当者）＝待ちは 事務所待ち の 1 つ（前の 聞き直し（お客さん待ち）は
# 型 の 1_問い の 宛先 の列と一緒に畳んだ＝在る行は 道具/移し/質問と回答.py が 事務所待ち へ直す）
事務所待ち = "事務所待ち"
待ちの反映先たち = (事務所待ち,)


def 待ちか(f) -> str:
    """振り分けの行（属性か列の名の dict）が待ちの行ならその 反映先（事務所待ち）・そうでなければ ""。"""
    先 = getattr(f, "反映先", None)
    if 先 is None and isinstance(f, dict):
        先 = f.get("反映先")
    先 = str(先 if 先 is not None else "").strip()
    return 先 if 先 in 待ちの反映先たち else ""


@dataclass
class 振り分け:
    鍵: str
    顧客ID: str
    対象: str            # "会社" か 社員ID の字
    反映先: str          # マスタ/<タブ>/<列>・作業のルール.md・台帳/<タブ>・反映しない
    何を: str
    値: str
    効く月: str = ""     # YYYY-MM か空
    反映済み: bool = False
    反映した日: str = ""
    選択肢: str = ""     # 空＝答えから書いた行。空でない＝答えが来る前の候補の行（その見出しを選んだ時の振り分け・反映しない）
    行: int | None = None   # 読んだ表の行の番号（1 始まり・見出しが 1）。書き足す前の物は None
    原本リンク: str = ""   # この行を決めた 2_答え の原本。同じ問いの送り直しを区別する
    適用する確認範囲: str = ""   # 当該原本から確定した subset。問いの必要範囲とは別
    前の行: str = ""   # 空＝前の行を指さない。空でない＝在る行を書き換えず、前の行を取り消す・書き直す新しい行（`前の行を指す` の JSON）
    回答日: str = ""   # この行を決めた 2_答え の回答日（原本リンク の答えの 回答日 を写す）。候補の行・待ちの行は空


@dataclass
class 問い:
    鍵: str
    顧客ID: str
    聞いた支給月: str
    聞いた日: str
    文: str
    リンク: str
    状態: str = 聞いている
    選択肢の振り分け: dict[str, list[振り分け]] = field(default_factory=dict)   # 3_振り分け の候補の行（列 選択肢 が空でない行）から読む
    仕事: str = ""   # 締め・計算（型.json の選べる値）。振り分けの 反映先 がこの仕事の物かを照らす元
    月ごと: str = ""   # 毎月・一度・空（前の版で足した問い）。問いを足す が設問の問いの行から書き、聞き直す がここから読む
    行: int | None = None
    確認範囲: str = ""   # 型付き JSON 配列。空は旧記録（本文から意味を推さない）
    前提: str = ""   # 確認ページの前提（対象・理由・資料・場所・AIの読み・くわしく など）の正本＝`前提の字`。空は前の版の問い（出し直せない）


@dataclass
class 答え:
    鍵: str
    回答: str
    回答日: str
    原本リンク: str
    年度: str = ""   # 年度つきの名（住民税.6月分・住民税.7月以降）の答えだけ＝特別徴収税額の通知書の年度をそのまま写す（ほかは空）
    行: int | None = None
    訂正元: str = ""   # 旧問い・旧原本・訂正する確認範囲の JSON 配列。原文は変えない


@dataclass
class 表:
    問いたち: list[問い] = field(default_factory=list)
    答えたち: list[答え] = field(default_factory=list)
    振り分けたち: list[振り分け] = field(default_factory=list)
    効かない振り分けたち: list[振り分け] = field(default_factory=list)   # 後の行に取り消された・書き直された行と取り消しの行（`_効く振り分けへ絞る`）


# 属性 → 型の列の名（列の並びは型.json の見出しが正本＝ここは名の対応だけ）
問いの列 = {"鍵": "問いの鍵", "顧客ID": "顧客ID", "聞いた支給月": "聞いた支給月", "聞いた日": "聞いた日", "文": "問いの文",
           "リンク": "確認ページへのリンク", "状態": "状態", "仕事": "仕事", "月ごと": "月ごと", "確認範囲": "確認範囲",
           "前提": "前提"}
答えの列 = {"鍵": "問いの鍵", "回答": "回答", "回答日": "回答日", "原本リンク": "答えの原本へのリンク", "年度": "年度", "訂正元": "訂正元"}
振り分けの列 = {"鍵": "問いの鍵", "顧客ID": "顧客ID", "対象": "対象", "反映先": "反映先", "何を": "何を", "値": "値",
              "効く月": "効く月", "反映済み": "反映済み", "反映した日": "反映した日", "選択肢": "選択肢", "原本リンク": "答えの原本へのリンク",
              "適用する確認範囲": "適用する確認範囲", "前の行": "前の行", "回答日": "回答日"}
_列 = {"問い": 問いの列, "答え": 答えの列, "振り分け": 振り分けの列}
_形 = {"問い": 問い, "答え": 答え, "振り分け": 振り分け}
_そのまま = {("答え", "回答")}   # 原文のまま読む（前後の空白も外さない）


def 見出し(タブ: str) -> list[str]:
    """タブの役（問い・答え・振り分け）→ 型の見出しの並び。"""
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
    for t in タブたち:
        if 名 in (t, Driveのタブ(t)):
            return t
    return None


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
            値[属] = v if (タブ, 属) in _そのまま else v.strip()
        if タブ == "振り分け":
            値["反映済み"] = _反映済みか(値["反映済み"])
            値["適用する確認範囲"] = 確認範囲の字(値["適用する確認範囲"])
        if タブ == "問い":
            値["聞いた支給月"] = _聞いた支給月を読む(値["聞いた支給月"], f"{Driveのタブ('問い')} の {i} 行目（問いの鍵 {値['鍵'] or '空'}）")
            値["確認範囲"] = 確認範囲の字(値["確認範囲"])
        elif タブ == "答え":
            値["訂正元"] = 訂正元の字(値["訂正元"])
        out.append(_形[タブ](**値, 行=i))
    return out


def _聞いた支給月を読む(v: str, どこ: str) -> str:
    """聞いた支給月 の字 → `YYYY-MM`（読みは支給月の字の正本 1 か所＝`YYYY.MM支給`・`YYYY年M月` など古い形も同じ月）。
    空は空のまま。読めない字は直し方を言って止める（字のまま残すと同じ問いの照らしが外れ、答え済みの問いをまた聞く）。"""
    v = _字(v).strip()
    if not v:
        return ""
    m = 口.支給月の字.そろえる(v, "中")
    if m is None:
        raise ValueError(f"{どこ} の 聞いた支給月「{v}」が月と読めない。通すには、その行の 聞いた支給月 を問いを聞いた支給月の "
                         "YYYY-MM（例 2099-01）に直す（共通・空の月は書かない＝効く月は 3_振り分け の 効く月）")
    return m


def 月の形(v) -> str:
    """支給月の字 → `YYYY-MM`（`YYYY.MM支給`・`YYYY年M月` など古い形も同じ月）。読めない字・空はそのままの字
    （比べる所が使う 1 か所＝聞いた支給月を字のまま比べて、同じ月の答え済みの問いをまた聞かない）。"""
    v = _字(v).strip()
    return (口.支給月の字.そろえる(v, "中") or v) if v else ""


def 読む(格子たち: dict[str, list[list[str]]]) -> 表:
    """タブの名（役 問い・答え・振り分け か Drive のタブの名 1_問い など）→ 格子 から 表 を組む。
    形の検査をしない（鍵・月・日の字を照らさない）。見出しの名で列を引く（無い列は空の字）。空の行は飛ばす。知らないタブは見ない。
    振り分け の候補の行（列 選択肢 が空でない行）は 表.振り分けたち に置かず、鍵と顧客ID の合う問いの 選択肢の振り分け
    へ付ける（問いの無い候補の行は捨てる＝止めも反映もしない）。表.振り分けたち は答えから書いた行だけ。"""
    t = 表()
    候補たち = []
    for 名, 格子 in (格子たち or {}).items():
        if _字(名).strip() in 前のタブ and any(_字(c).strip() for r in (格子 or []) for c in (r or [])):
            raise ValueError(f"質問と回答 に前の形のタブ {_字(名).strip()!r}（型 45 で畳んだ 1 枚の表）が在る。黙って飛ばさず止める"
                             "＝問いは 1_問い・答えは 2_答え・振り分けは 3_振り分け だけから読む（前のタブの行は人が別に仕分けて外す）")
        役 = _タブの役(名)
        if 役 == "問い":
            t.問いたち.extend(_タブを読む(役, 格子))
        elif 役 == "答え":
            t.答えたち.extend(_タブを読む(役, 格子))
        elif 役 == "振り分け":
            for f in _タブを読む(役, 格子):
                (候補たち if f.選択肢 else t.振り分けたち).append(f)
    _候補を問いへ付ける(t, 候補たち)
    _効く振り分けへ絞る(t)
    return t


# V08: 済でない振り分けの行を取り消す・書き直す道。在る行は書き換えない（`_在る行の書き換えの外` はそのまま）。
# 新しい行が列 前の行 で前の行を指し、読む側は指された行を効かない物にする（表.効かない振り分けたち へ移す）。
前の行のする = ("取り消す", "書き直す")
_前の行の指紋の列 = ("鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月", "原本リンク", "適用する確認範囲", "前の行")
_書き直しで同じ列 = ("鍵", "顧客ID", "対象", "反映先", "何を")


def 振り分けの指紋(f: 振り分け) -> str:
    """振り分けの行 1 つを指す印（行を決める列と 前の行 の sha256）。行の番号は使わない（行が動いても同じ行を指す）。"""
    字 = json.dumps([_字(getattr(f, k)).strip() for k in _前の行の指紋の列], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(字.encode("utf-8")).hexdigest()


def 前の行を指す(前: 振り分け, する: str) -> str:
    """列 前の行 へ書く字（JSON {"する": 取り消す|書き直す, "指す": 前の行の指紋}）。"""
    if する not in 前の行のする:
        raise ValueError(f"前の行の する は {'・'.join(前の行のする)} のどれか（受けた {する!r}）")
    return json.dumps({"する": する, "指す": 振り分けの指紋(前)}, ensure_ascii=False, separators=(",", ":"))


def 振り分けを取り消す(前: 振り分け) -> 振り分け:
    """済でない振り分けの行 前 を取り消す新しい行（前の行の写しに 前の行＝取り消す を付けた物）。書くのは 振り分けを書く の道。"""
    return replace(前, 行=None, 反映済み=False, 反映した日="", 選択肢="", 前の行=前の行を指す(前, "取り消す"))


def 振り分けを書き直す(前: 振り分け, *, 値: str, 効く月: str | None = None) -> 振り分け:
    """済でない振り分けの行 前 の値（と効く月）を書き直す新しい行。問い・会社・対象・反映先・何を は前の行のまま。"""
    return replace(前, 行=None, 反映済み=False, 反映した日="", 選択肢="", 値=_字(値).strip(),
                   効く月=前.効く月 if 効く月 is None else _字(効く月).strip(), 前の行=前の行を指す(前, "書き直す"))


def _前の行を読む(f: 振り分け) -> tuple[str, str]:
    try:
        x = json.loads(f.前の行)
    except ValueError:
        x = None
    if not isinstance(x, dict) or set(x) != {"する", "指す"} or x.get("する") not in 前の行のする or \
            not isinstance(x.get("指す"), str) or not re.fullmatch(r"[0-9a-f]{64}", x["指す"]):
        raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}の 前の行 {f.前の行!r} が読めない"
                         f"（{{\"する\": {'|'.join(前の行のする)}, \"指す\": 前の行の指紋}} の JSON だけ＝推さず止める）")
    return x["する"], x["指す"]


def _どの行(f: 振り分け) -> str:
    return f" {f.行} 行目（問いの鍵 {f.鍵 or '空'}）" if f.行 else f"行（問いの鍵 {f.鍵 or '空'}）"


def _効く振り分けへ絞る(t: 表) -> None:
    """表.振り分けたち（と前に分けた 効かない振り分けたち）を、効く行と効かない行に分け直す（何度当てても同じ）。
    効かない＝取り消しの行・後の行に指された行。指す行が無い・2 つ在る・2 度指された・済の行を指す・候補の行を指す・
    書き直しで問い／会社／対象／反映先／何を が変わる・取り消しの行を指す 時は推さず止める。"""
    全 = [*t.振り分けたち, *t.効かない振り分けたち]
    if not any(f.前の行 for f in 全):
        return
    指紋 = {}
    for f in 全:
        指紋.setdefault(振り分けの指紋(f), []).append(f)
    指された: dict[str, 振り分け] = {}
    取り消し = []
    for f in 全:
        if not f.前の行:
            continue
        if f.選択肢:
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}は候補の行（選択肢 が空でない）で、前の行を指さない")
        する, 指す = _前の行を読む(f)
        先 = 指紋.get(指す, [])
        if len(先) != 1:
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}の 前の行 が指す行が"
                             + ("無い" if not 先 else f" {len(先)} 行在る（同じ中身の行）") + "（推さず止める）")
        前 = 先[0]
        if 指す in 指された:
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(前)}を 2 つの行が取り消す・書き直す（{_どの行(指された[指す]).strip()}・"
                             f"{_どの行(f).strip()}）。どちらが効くか決めず止める")
        if 前.反映済み:
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}が 済 の行（{_どの行(前).strip()}）を指す。済の行は反映先へ書いた後で、"
                             "取り消し・書き直しの行では戻らない（反映先の値を直す問いを新しく聞く）")
        if 前.前の行 and _前の行を読む(前)[0] == "取り消す":
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}が取り消しの行を指す（取り消しの行は取り消せない）")
        if f.鍵 != 前.鍵 or _社字(f.顧客ID) != _社字(前.顧客ID):
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}が別の問い・会社の行を指す")
        if する == "書き直す" and any(_字(getattr(f, k)).strip() != _字(getattr(前, k)).strip() for k in _書き直しで同じ列):
            raise ValueError(f"{Driveのタブ('振り分け')} の{_どの行(f)}の書き直しが 対象・反映先・何を を変える"
                             "（書き直せるのは値と効く月だけ＝別の先へは取り消してから新しい答えで振り分ける）")
        指された[指す] = f
        if する == "取り消す":
            取り消し.append(f)
    効かない = {id(指紋[k][0]) for k in 指された} | {id(f) for f in 取り消し}
    t.振り分けたち = [f for f in 全 if id(f) not in 効かない]
    t.効かない振り分けたち = [f for f in 全 if id(f) in 効かない]


def _前の行の外(振り分けたち) -> list[str]:
    """振り分けの行の並び（候補の行を除く・在る行と足す行の全部）を、読む側と同じ `_効く振り分けへ絞る` で照らす
    → 止まる訳（空なら読める）。書く口（`振り分けを書く`）と書いた後の照らし（`書いた後の表の外の訳`）がこれを通す
    ＝書けた行で 読む が表ごと止まる事が無い（決まりの正本は `_効く振り分けへ絞る` の 1 つ）。"""
    try:
        _効く振り分けへ絞る(表(振り分けたち=list(振り分けたち)))
    except ValueError as e:
        return [str(e)]
    return []


def 会社たちの行だけ(格子たち: dict, 顧客IDたち) -> dict:
    """格子たち（`読む` が受ける {タブの名: 格子}）→ 顧客IDたち の会社の行だけを残した格子たち（1 つの組だけを受け持つ窓へ
    ほかの組の会社の問い・答え・振り分けを渡さない・書かせない＝芯へ渡す前に物を絞る 1 か所）。

    - 問い・振り分け は列 顧客ID が顧客IDたち の行だけ、答え は残した問いの鍵の行だけを残す。ほかの行は空の行に替える
      （行を抜かない＝行の番号が Drive の在る表と同じまま・書く手順の行が在る表とずれない）。見出しより上の行はそのまま。
    - 役の無いタブは渡さない（`読む` も見ない）。ただし前の形のタブ（型 45 で畳んだ 1 枚の表）に中身が在れば `読む` と同じく止める
      （ValueError・訳に中身を入れない）。"""
    ids = {_社字(x) for x in 顧客IDたち or ()} - {""}

    def 絞る(タブ, 格子, 残す):
        if not 格子:
            return []
        h, 頭, 位置 = _列の位置(タブ, 格子)
        下 = [_行の並び(r, 頭) for r in 格子[h + 1:]]   # dict の行も読む と同じ見出しの並びで受ける
        return [list(r or []) for r in 格子[:h + 1]] + [r if 残す(r, 位置) else [""] * len(r) for r in 下]

    def 列(r, 位置, 名):
        j = 位置.get(名)
        return _字(r[j]).strip() if j is not None and j < len(r) else ""

    役たち = {}
    for 名, 格子 in (格子たち or {}).items():
        役 = _タブの役(名)
        if 役 is not None:
            役たち[名] = 役
        elif _字(名).strip() in 前のタブ and any(_字(c).strip() for r in (格子 or []) for c in (r or [])):
            raise ValueError(f"質問と回答 に前の形のタブ {_字(名).strip()!r}（型 45 で畳んだ 1 枚の表）が在る。黙って飛ばさず止める")
    out, 鍵たち = {}, set()
    for 名, 役 in 役たち.items():
        if 役 == "問い":
            out[名] = 絞る(役, 格子たち[名], lambda r, 位置: _社字(列(r, 位置, 問いの列["顧客ID"])) in ids)
            h, _, 位置 = _列の位置(役, out[名]) if out[名] else (0, [], {})
            鍵たち |= {列(r, 位置, 問いの列["鍵"]) for r in out[名][h + 1:]} - {""}
    for 名, 役 in 役たち.items():
        if 役 == "振り分け":
            out[名] = 絞る(役, 格子たち[名], lambda r, 位置: _社字(列(r, 位置, 振り分けの列["顧客ID"])) in ids)
        elif 役 == "答え":
            out[名] = 絞る(役, 格子たち[名], lambda r, 位置: 列(r, 位置, 答えの列["鍵"]) in 鍵たち)
    return out


def _候補を問いへ付ける(t: 表, 候補たち) -> None:
    """振り分け の候補の行を、鍵と顧客ID の合う問いの 選択肢の振り分け へ付ける（問いの無い候補は捨てる）。読む と 表で受ける の 1 か所。"""
    問いの位置 = {(q.鍵, _社字(q.顧客ID)): q for q in t.問いたち}
    for f in 候補たち:
        q = 問いの位置.get((f.鍵, _社字(f.顧客ID)))
        if q is not None:
            q.選択肢の振り分け.setdefault(f.選択肢, []).append(f)


_表の鍵 = {"問いたち": "問い", "答えたち": "答え", "振り分けたち": "振り分け"}
# 既にある（今の 質問と回答）を受ける形の字の正本。表で受ける の止め字・始める._既にある の止め字・決まりを集める.入力たち が皆これを引く
既にあるの形 = ("標準入力の JSON の dict {" + ", ".join(f'"{k}": [{Driveのタブ(v)} の行]' for k, v in _表の鍵.items())
            + "}（行は列の名の dict）か、質問と回答.読む の戻りか、まだ問いが無ければ空の並び []")


def 表で受ける(x) -> 表:
    """既にある（今の 質問と回答）を表で受ける。受ける形は 3 つ:
    - 空の並び []＝まだ問いが無い
    - 表（質問と回答.読む の戻り）
    - 標準入力の JSON の dict {"問いたち": [...], "答えたち": [...], "振り分けたち": [...]}＝各タブの行の dict の並び
      （行は 行で受ける＝属性の名でも列の名でもよい。振り分け の候補の行は 読む と同じく問いへ付ける。読む の CLI の出力を
      そのまま戻せるよう 効かない振り分けたち の鍵も受け、`_効く振り分けへ絞る` で分け直す）
    ほかの物（行だけの並び・知らない鍵の dict）は止める（前の 1 枚の表の行は読まない）。"""
    if isinstance(x, (list, tuple)) and not x:
        return 表()
    if all(hasattr(x, a) for a in _表の鍵):
        if isinstance(x, 表) and all(isinstance(r, _形[tab]) for key, tab in _表の鍵.items() for r in getattr(x, key)):
            return x
        t = 表(**{key: [行で受ける(tab, r) for r in getattr(x, key)] for key, tab in _表の鍵.items()})
        t.効かない振り分けたち = [行で受ける("振り分け", r) for r in getattr(x, "効かない振り分けたち", [])]
        候補 = [f for f in t.振り分けたち if f.選択肢]
        t.振り分けたち = [f for f in t.振り分けたち if not f.選択肢]
        _候補を問いへ付ける(t, 候補)
        _効く振り分けへ絞る(t)
        return t
    if isinstance(x, dict):
        外 = [k for k in x if k not in _表の鍵 and k != "効かない振り分けたち"]
        if 外 or not x:
            raise ValueError(f"既にある の dict の鍵は {'・'.join(_表の鍵)}（と 読む の出力の 効かない振り分けたち）だけ"
                             f"（受けた鍵 {list(x) or '無し'}）")
        t, 候補たち = 表(), []
        効かない = x.get("効かない振り分けたち", [])   # 読む の出力を戻した時の、指された行と取り消しの行（絞る が分け直す）
        if not isinstance(効かない, (list, tuple)) or not all(isinstance(r, dict) for r in 効かない):
            raise ValueError("既にある の 効かない振り分けたち は 振り分け の行の dict の並びで渡す")
        t.効かない振り分けたち = [行で受ける("振り分け", r) for r in 効かない]
        for 鍵, タブ in _表の鍵.items():
            行たち = x.get(鍵, [])
            if not isinstance(行たち, (list, tuple)) or not all(isinstance(r, dict) for r in 行たち):
                raise ValueError(f"既にある の {鍵} は {タブ} の行の dict の並びで渡す")
            for i, r in enumerate(行たち, start=1):
                行 = 行で受ける(タブ, r)
                if タブ == "問い":
                    行 = replace(行, 聞いた支給月=_聞いた支給月を読む(行.聞いた支給月, f"既にある の 問いたち の {i} 行目（問いの鍵 {行.鍵 or '空'}）"))
                    t.問いたち.append(行)
                elif タブ == "答え":
                    t.答えたち.append(行)
                else:
                    (候補たち if 行.選択肢 else t.振り分けたち).append(行)
        _候補を問いへ付ける(t, 候補たち)
        _効く振り分けへ絞る(t)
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
            out[a] = _字(v) if (タブ, a) in _そのまま else _字(v).strip()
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
    """受領原本に明示された訂正関係。旧原本が未特定でも範囲は保持し、採用を解く が止める。"""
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


def _受領の訂正元(v, 効く月: str = "") -> str:
    """原本に明記した訂正の影響開始を受領時に凍結する。年度・勤務日から支給月は推さない。"""
    月 = _範囲の日の字(効く月, "支給月", "受領の効く月")
    out = 訂正元を読む(v)
    if 月:
        for c in out:
            if any(s.get("効く月") and s["効く月"] != 月 for s in c["範囲"]):
                raise ValueError("訂正元の影響開始と受領の効く月が違う")
            c["範囲"] = [{**s, "効く月": 月} for s in c["範囲"]]
    return 訂正元の字(out)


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


def 振り分けの確認範囲(f, q, *, 年度: str | None = None) -> list[dict]:
    """実振分の対象×項目へ問いの範囲を絞る。旧行は構造化した反映先からだけ導出する。"""
    f, q = 行で受ける("振り分け", f), 行で受ける("問い", q)
    要る = 確認範囲を読む(q.確認範囲)
    明示 = 確認範囲を読む(f.適用する確認範囲)
    if 明示 and 要る and 確認範囲から引く(明示, 要る):
        return []   # 明示した確定範囲を質問の必要範囲の外へ広げない
    tier, target, name = ("会社" if f.対象 in ("", "会社") else "人"), f.対象 or "会社", f.何を
    parts = _字(f.反映先).strip().split("/")
    shape = _マスタのタブ({}, parts[1])[0] if len(parts) >= 2 and parts[0] == 口.Driveの名("マスタ") else None
    if shape is not None and _マスタの枝(shape) == "勤務の型":
        target, name, bad = 型の名と項目を読む("/".join(parts[2:]), f.何を)
        if bad or f.対象 not in ("", "会社"):
            return []
        tier = "勤務の型"
    elif shape is not None or 口.振り分けのルールのタブ(f.反映先):
        embedded = "/".join(parts[2:]).strip()
        if embedded:
            if name and name != embedded:
                return []
            name = embedded  # 書き戻しが使う埋込項目を、何をが空でも確認範囲と照らす
    xs = 明示 or 要る
    if xs:
        # 確認範囲の申告だけで別の型・会社全体の値を書けない。旧行と同じ実際の住所を照らす。
        対象の範囲 = [s for s in xs if s["段"] == tier and s["対象"] == target]
        xs = [s for s in 対象の範囲 if not name or s["項目"] == name or s["項目"] == _設定の内の名(name)]
        if _確定した勤怠の先か(f.反映先):
            # 日の既存 route の「何を」は設定項目でなく読みの型。日付が型として書かれた値だけで絞る。
            値の日 = _字(f.値).strip()
            日の範囲 = [s for s in (xs or 対象の範囲) if s["適用"]["単位"] == "日付"
                     and (not re.fullmatch(r"\d{4}-\d{2}-\d{2}", 値の日)
                          or s["適用"]["開始"] <= 値の日 <= s["適用"]["終了"])]
            # F に確定した単日を列挙した場合だけ、その集合を保つ。Q だけから複数日へは広げない。
            明示した単日集合 = bool(明示) and all(s["適用"]["開始"] == s["適用"]["終了"] for s in 日の範囲)
            xs = 日の範囲 if len(日の範囲) == 1 or 明示した単日集合 else []
            if xs and re.fullmatch(r"\d{4}-\d{2}-\d{2}", 値の日):
                xs = [{**s, "適用": {"単位": "日付", "開始": 値の日, "終了": 値の日}} for s in xs]
    elif _字(f.何を).strip() and f.反映先 not in (反映しない, *待ちの反映先たち):
        # 旧記録の自由文は読まない。既存の項目・反映先を一意に読める場合だけ。
        if (_確定した勤怠の先か(f.反映先)
                and f.対象 not in ("", "会社") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", _字(f.値).strip())):
            from 入口.口 import 日の答えの種類, 読みの型
            読み = 読みの型(f.何を)
            if 日の答えの種類(読み):
                xs = 確認範囲を読む([{"段": "人", "対象": f.対象, "項目": 読み,
                                   "適用": {"単位": "日付", "開始": f.値}}])
        if not xs:
            名 = _設定の内の名(name)
            try:
                口.項目(名)
            except (KeyError, ValueError):
                return []
            xs = [{"段": tier, "対象": target, "項目": 名,
                   "適用": {"単位": "継続"}}]
    out = []
    if not 明示 and len(xs) > 1 and all(s["適用"]["単位"] in ("継続", "支給月") for s in xs):
        # 開始月だけで離れた複数期間の承認を作らない。開始月を含む一つに限れる旧行だけ再利用する。
        xs = [s for s in xs if f.効く月 and _範囲の月に当たる(s, 月の形(f.効く月))]
        if len(xs) != 1:
            return []
    for s in xs:
        s = {**s, "適用": dict(s["適用"])}
        if s["適用"]["単位"] == "年度" and 年度 is not None:
            年 = _設問().段.年度を読む(年度)
            if not 年 or not s["適用"]["開始"] <= 年 <= s["適用"]["終了"]:
                continue
            s["適用"] = {"単位": "年度", "開始": 年, "終了": 年}
        if f.効く月:
            月 = _範囲の日の字(f.効く月, "支給月", "振り分けの効く月")
            if s.get("効く月") and s["効く月"] != 月:
                if 明示 or 月 < s["効く月"]:
                    return []   # F の下限の食い違い・Q より前への拡張は採らない。Q より後は確定 subset
            if s["適用"]["単位"] not in ("継続", "支給月") or s.get("効く月"):
                s["効く月"] = 月
            if s["適用"]["単位"] == "支給月" and not s["適用"]["開始"] <= 月 <= s["適用"]["終了"]:
                continue
        if f.効く月 and s["適用"]["単位"] == "継続":
            s["適用"]["開始"] = max(s["適用"].get("開始", ""), 月の形(f.効く月))
        if s["適用"].get("開始") and s["適用"].get("終了") and s["適用"]["開始"] > s["適用"]["終了"]:
            continue
        out.append(s)
    return 確認範囲を読む(out)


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
        return f"{年:04d}-{月 + 1:02d}"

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


def _訂正範囲を引く(範囲, 訂正範囲, *, 支給月: str = "") -> list[dict]:
    # 原本の訂正は古い原本そのものを変える。依存原本の違いを理由に訂正を無視しない。
    out = list(範囲)
    for s in 訂正範囲:
        次 = []
        for x in out:
            cut = {**s, **{k: x[k] for k in ("原本参照", "対象箇所") if k in x}}
            次 += 確認範囲から引く([x], [cut], 支給月=支給月)
        out = 次
    return out


起きた時に確かめる = "起きた時に確かめる"


def _回答日(v) -> str:
    """回答日・反映した日の字 → `YYYY-MM-DD`（`YYYY/M/D`・時刻付きも同じ日）。読めない字・空は ""。"""
    m = re.match(r"\s*(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})", _字(v))
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def _新しい答え(答えたち, *, 別の原本=False):
    """明示の訂正元の無い答えたちから、回答日の最も新しい答え。全部の回答日が読め、最も新しい日の中身が 1 つの時だけ返す。
    別の原本（違う file の受領）どうしでは、最も新しい日の答えが 1 つの時だけ返す（本文が同じでも振り分けの値は違いうる）。
    回答日が同じ・読めない・訂正元がある時は None（行順・本文で選ばない＝止める）。"""
    xs = list(答えたち)
    if not xs or any(訂正元を読む(a.訂正元) or not _回答日(a.回答日) for a in xs):
        return None
    最新 = max(_回答日(a.回答日) for a in xs)
    top = [a for a in xs if _回答日(a.回答日) == 最新]
    if 別の原本:
        return top[0] if len(top) == 1 else None
    return top[0] if len({(a.回答, a.年度) for a in top}) == 1 else None


def 採用を解く(今の表, 顧客ID: str, 仕事: str = "", 確認範囲=None, 支給月: str = "") -> dict:
    """原文を再解釈せず、受領原本×対象×項目×期間で採用を解く（I/O・書込み無し）。

    採用/起きた時/確認済み: [{範囲, 問いの鍵, 原本リンク, 振り分け}]。確認済みは反映不要の確認だけで計算値ではない。
    未解決: 同じ参照と 訳・適用待ち・参照不備。
    適用待ち=True は確定値を反映すれば解消（書戻し可・計算は未了）。参照不備=True だけが移行の構造不備。
    欠けは要求範囲から採用根拠を引いた物（確定済みマスタで閉じてよい）。旧 raw だけは採用せず、
    旧範囲空・旧反映済みの原本不明を全社の移行エラーにしない。本文・行順は優先順位にしない。
    1 つの問いに明示の訂正元の無い答えが複数ある時は、回答日の新しい答えが古い答えを訂正する（_新しい答え）。
    回答日が同じか読めない時は決めずに止める。原本リンクの無い旧振り分けは、反映した日までに受けた最も新しい答えへ結ぶ。
    答えが変わった問いの振り分けで反映した日が無い・読めない物は、どの答えの値か決めずに止める（まだ反映していない行は、
    同じ範囲に古い答えの反映済みの行が在る時だけ新しい答えの行とする）。
    """
    t = 表で受ける(今の表)
    要る = 確認範囲を読む(確認範囲)
    月 = 月の形(支給月)
    if 月 and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", 月):
        raise ValueError("採用を解く の支給月は YYYY-MM")
    if 月:
        要る = [{**s, "適用": {"単位": "支給月", "開始": 月, "終了": 月}}
                if s["適用"]["単位"] in ("継続", "支給月") else s for s in 要る if _範囲の月に当たる(s, 月)]
    out = {"採用": [], "未解決": [], "欠け": [], "起きた時": [], "確認済み": [], "使わない": []}
    qs = [q for q in t.問いたち if _社字(q.顧客ID) == _社字(顧客ID)]
    問い表 = {q.鍵: q for q in qs}

    def 当たる(s):
        項の仕事 = _項目の仕事(s["項目"])
        if 仕事 and 項の仕事 and 項の仕事 != 仕事:
            return False
        return _範囲の月に当たる(s, 月) and (確認範囲 is None or any(確認範囲が重なる(s, x) for x in 要る))

    def 未了(s, 鍵, 原本, 訳, *, 待ち=False, 不備=False):
        if not 当たる(s):
            return
        r = {"範囲": s, "問いの鍵": 鍵, "原本リンク": 原本, "訳": 訳, "適用待ち": 待ち, "参照不備": 不備}
        if r not in out["未解決"]:
            out["未解決"].append(r)

    受領たち = {}
    for a in t.答えたち:
        if a.鍵 not in 問い表:
            continue
        k = (a.鍵, 原本の参照(a.原本リンク))
        受領たち.setdefault(k, []).append(a)
        if not k[1]:
            q = 問い表[a.鍵]
            for s in 確認範囲を読む(q.確認範囲) or [s for c in 訂正元を読む(a.訂正元) for s in c["範囲"]]:
                未了(s, a.鍵, "", "受領原本への参照が無い", 不備=True)
    # 同じ原本（Drive の同じ file）に違う答えが並ぶ時は回答日の新しい答えを受領とする。決められなければ崩れた受領で止める。
    受領, 崩れた受領 = {}, set()
    for k, xs in 受領たち.items():
        新 = xs[0] if len({(a.回答, 訂正元の字(a.訂正元), a.年度) for a in xs}) == 1 else _新しい答え(xs)
        受領[k] = 新 or xs[0]
        if 新 is None:
            崩れた受領.add(k)
    # 違う原本の答えが同じ問いに並び、明示の訂正元がどれにも無い時は、回答日の新しい受領が古い受領を訂正する。
    暗黙の新 = {}
    for key in {k[0] for k in 受領}:
        nodes = [k for k in 受領 if k[0] == key and k[1] and k not in 崩れた受領]
        明示 = any(訂正元を読む(受領[k].訂正元) for k in 受領 if k[0] == key) or any(
            c["問いの鍵"] == key for a in 受領.values() for c in 訂正元を読む(a.訂正元))
        if len(nodes) > 1 and not 明示 and (新 := _新しい答え([受領[k] for k in nodes], 別の原本=True)) is not None:
            暗黙の新[key] = next(k for k in nodes if 受領[k] is 新)
    for k in 崩れた受領:
        a, q = 受領[k], 問い表[k[0]]
        for s in 確認範囲を読む(q.確認範囲) or [s for c in 訂正元を読む(a.訂正元) for s in c["範囲"]]:
            未了(s, a.鍵, a.原本リンク, "同じ受領原本に異なる回答・訂正関係がある", 不備=True)

    原子, 古い行の範囲, 待ちの行, 決まらない行 = [], [], [], []

    def 原子にする(f, q, node, a, 範囲):
        if any(s["適用"]["単位"] == "年度" for s in 範囲):
            年度の範囲 = [s for s in 範囲 if s["適用"]["単位"] == "年度"]
            範囲 = 振り分けの確認範囲(f, q, 年度=a.年度)
            if not any(s["適用"]["単位"] == "年度" for s in 範囲):
                for s in 年度の範囲:
                    未了(s, q.鍵, a.原本リンク, "採用する受領原本の年度が確認範囲と合わないか未確定")
        f = replace(f, 原本リンク=a.原本リンク)
        for s in 範囲:
            原子.append({"範囲": s, "問いの鍵": f.鍵, "回答日": a.回答日, "原本リンク": a.原本リンク, "振り分け": f, "node": node})

    for f in t.振り分けたち:
        if f.鍵 not in 問い表 or _社字(f.顧客ID) != _社字(顧客ID):
            continue
        q = 問い表[f.鍵]
        行の仕事 = q.仕事 or 項目から決まる仕事([f]) or 反映先の仕事を引く(f.反映先)
        if 仕事 and 行の仕事 and 行の仕事 != 仕事:
            continue
        範囲 = 振り分けの確認範囲(f, q)
        if f.選択肢 or 待ちか(f):
            out["使わない"].append({"振り分け": f, "訳": "候補・事務所待ちは計算値にしない"})
            continue
        if not 範囲:
            out["使わない"].append({"振り分け": f, "訳": "確認範囲を一意に読めない旧振り分け"})
            if q.確認範囲:
                for s in 確認範囲を読む(q.確認範囲):
                    未了(s, q.鍵, f.原本リンク, "振り分けの対象・項目が問いの確認範囲と合わない", 不備=True)
            continue
        原本 = 原本の参照(f.原本リンク)
        候補 = [k for k in 受領 if k[0] == f.鍵 and k[1] and (not 原本 or k[1] == 原本)]
        if not 原本 and len(候補) > 1 and f.鍵 in 暗黙の新:
            # 原本リンクの無い旧振り分けは、反映した日より後に受けた答えから作れない。その日までの最も新しい答えへ結ぶ。
            # 反映した日が無い・読めない行はどの答えから書いたか決められない（推し量らず、下で一意に決まらないとして止める）。
            # まだ反映していない行は、同じ範囲に古い答えの反映済みの行が在る時だけ新しい答えの行とする（下で決める）。
            最新 = 暗黙の新[f.鍵]
            if not f.反映済み:
                待ちの行.append((f, q, 最新, 受領[最新], 範囲))
                continue
            日 = _回答日(f.反映した日)
            前 = [k for k in 候補 if 日 and _回答日(受領[k].回答日) <= 日]
            新 = _新しい答え([受領[k] for k in 前], 別の原本=True) if 前 else None
            候補 = [k for k in 前 if 受領[k] is 新] or 候補
            if len(候補) == 1 and 候補[0] != 最新:
                古い行の範囲.extend((最新, s) for s in 範囲)
        if len(候補) != 1 or 候補[0] in 崩れた受領:
            out["使わない"].append({"振り分け": f, "訳": "受領原本が一意に決まらない"})
            if f.原本リンク or not f.反映済み or len(候補) > 1 or 候補 and 候補[0] in 崩れた受領:
                for s in 範囲:
                    未了(s, q.鍵, f.原本リンク, "実振り分けの受領原本が無いか複数ある。行の 答えの原本へのリンク を受領した答えの原本へ結ぶ"
                       "（3_振り分け に その見出しの列が無ければ足す。読む口は見出しの名で列を探す）", 不備=True)
            continue
        node = 候補[0]
        a = 受領[node]
        if len({(x.回答, 訂正元の字(x.訂正元), x.年度) for x in 受領たち[node]}) > 1:
            # 同じ原本に違う答えが並ぶ。振り分けの行が新しい答えから書いた物と言えるのは、反映した日が新しい答えの回答日
            # 以後と読める時だけ。前なら古い答えの値（新しい答えの行が範囲を覆わなければ下で止める）。
            日 = _回答日(f.反映した日) if f.反映済み else ""
            if 日 and 日 < _回答日(a.回答日):
                out["使わない"].append({"振り分け": f, "訳": "新しい答えを受ける前に反映した古い答えの振り分け"})
                古い行の範囲.extend((node, s) for s in 範囲)
                continue
            if not 日:
                # まだ反映していない行は、同じ範囲に古い答えの反映済みの行（反映した日が新しい答えより前）が在る時だけ
                # 新しい答えの行と言える（下で決める）。反映した日が無い・読めない反映済みの行は、どちらの答えの値か決めない。
                (待ちの行 if not f.反映済み else 決まらない行).append((f, q, node, a, 範囲))
                continue
        原子にする(f, q, node, a, 範囲)
    for f, q, node, a, 範囲 in 待ちの行:
        if all(any(n == node and 確認範囲が重なる(s, o) for n, o in 古い行の範囲) for s in 範囲):
            原子にする(f, q, node, a, 範囲)
        else:
            決まらない行.append((f, q, node, a, 範囲))
    for f, q, node, a, 範囲 in 決まらない行:
        out["使わない"].append({"振り分け": f, "訳": "どの答えから書いたか決められない振り分け"})
        # 行と答えを結ぶ正本は 答えの原本へのリンク。原本の違う答えなら、行をその原本へ結べば決まる（列が無いのは移行の不備）。
        # 同じ原本の中で答えが変わった時は、行がどの答えから書いたかを持つ欄が型に無い（オーナーの判断待ち＝推し量らない）。
        別の原本 = not 原本の参照(f.原本リンク) and len({k[1] for k in 受領 if k[0] == q.鍵 and k[1]}) > 1
        for s in 範囲:
            if 別の原本:
                未了(s, q.鍵, a.原本リンク, "答えが変わった問いの振り分けに 答えの原本へのリンク が無く、どの答えから書いたか"
                   "決められない。3_振り分け に 答えの原本へのリンク の見出しの列を足し、行に、行を書いた元の答えの原本を入れる",
                   不備=True)
            else:
                未了(s, q.鍵, a.原本リンク, "同じ答えの原本の中で答えが変わり、この振り分けがどの答えから書いた物か決められない"
                   "（行と答えを結ぶ欄が型に無い＝オーナーの判断待ち）。古い答えの値でも新しい答えの値でも計算しない")

    訂正 = []
    不正な訂正 = set()
    for node, a in 受領.items():
        for c in 訂正元を読む(a.訂正元):
            old = (c["問いの鍵"], 原本の参照(c["原本リンク"]))
            外 = not old[0] or not old[1] or old not in 受領 or old == node or node in 崩れた受領
            for s in c["範囲"]:
                # 年度・勤務日とは別の支給月下限。旧記録では当該原本の確定行から一意に読める時だけ補う。
                starts = {月の形(r["振り分け"].効く月) for r in 原子
                          if r["node"] == node and 確認範囲が重なる(r["範囲"], s) and r["振り分け"].効く月}
                if not s.get("効く月") and len(starts) == 1:
                    s = {**s, "効く月": next(iter(starts))}
                if 外:
                    未了(s, a.鍵, a.原本リンク, "訂正元の旧問い・原本を一意に参照できない", 不備=True)
                    不正な訂正.add(node)
                else:
                    訂正.append((node, old, s))
    for node, s in 古い行の範囲:
        if not any(r["node"] == node and 確認範囲が覆う(r["範囲"], s, 支給月=月) for r in 原子):
            未了(s, node[0], 受領[node].原本リンク, "新しい答えがまだ振り分けられていない（古い答えの値で計算しない）")
    for key, newest in 暗黙の新.items():
        新の範囲 = [r["範囲"] for r in 原子 if r["node"] == newest]
        for node in 受領:
            if node[0] != key or node == newest or not node[1] or node in 崩れた受領:
                continue
            # 新しい答えに振り分けが無ければ、古い答えの範囲を全部切る（古い値で計算せず、下で止める）。
            for s in 新の範囲 or [r["範囲"] for r in 原子 if r["node"] == node]:
                訂正.append((newest, node, s))
            if not 新の範囲:
                for r in 原子:
                    if r["node"] == node:
                        未了(r["範囲"], key, 受領[newest].原本リンク, "新しい答えがまだ振り分けられていない（古い答えの値で計算しない）")
    # 同じ対象・項目・期間で循環する訂正は、番号・受信日時で片方を勝たせない。
    def 戻る(今, 先, 範囲, 見た):
        if 今 == 先:
            return True
        if 今 in 見た:
            return False
        return any(戻る(old, 先, 範囲, 見た | {今}) for new, old, s in 訂正
                   if new == 今 and 確認範囲が重なる(範囲, s))

    for new, old, s in 訂正:
        if 戻る(old, new, s, set()):
            不正な訂正.add(new)
            未了(s, new[0], 受領[new].原本リンク, "訂正元が同じ範囲で循環している", 不備=True)

    生きた = []
    for r in 原子:
        if r["node"] in 不正な訂正:
            continue
        自分の範囲 = [r["範囲"]]
        if not r["振り分け"].適用する確認範囲:
            # 旧記録の確定範囲が無い時だけ、旧来の訂正範囲で一意に狭める。新 F は A と役目が違う。
            自分の訂正 = [s for new, old, s in 訂正 if new == r["node"] and _範囲の軸(s) == _範囲の軸(r["範囲"])]
            if 自分の訂正:
                自分の範囲 = 確認範囲の重なり(自分の範囲, 自分の訂正, 支給月=月)
        cuts = [s for new, old, s in 訂正 if old == r["node"] and new not in 不正な訂正 and _範囲の月に当たる(s, 月)]
        if not 月 and any(s["適用"]["単位"] not in ("継続", "支給月") and s.get("効く月", "") > r["範囲"].get("効く月", "")
                          and 確認範囲が重なる(r["範囲"], s) for s in cuts):
            未了(r["範囲"], r["問いの鍵"], r["原本リンク"], "支給月により訂正前後の採用が変わる（対象の支給月で照らす）")
            continue
        for s in _訂正範囲を引く(自分の範囲, cuts, 支給月=月):
            生きた.append({**r, "範囲": s})
    # 将来の開始月が明示された別版は、その開始月より前の既存値を保つ。同じ開始月の競合は下で止める。
    版を切った = []
    for r in 生きた:
        s, f = r["範囲"], r["振り分け"]
        cuts = []
        if s["適用"]["単位"] == "継続" and f.効く月:
            for n in 生きた:
                ns, nf = n["範囲"], n["振り分け"]
                if ns["適用"]["単位"] == "継続" and nf.効く月 and 月の形(nf.効く月) > 月の形(f.効く月) \
                        and 確認範囲が重なる(s, ns):
                    cuts.append(ns)
        for rest in _訂正範囲を引く([s], cuts):
            版を切った.append({**r, "範囲": rest})
    生きた = 版を切った

    部分回答の問い = {}
    for node, a in 受領.items():
        q = 問い表[a.鍵]
        # 受領済み訂正は実値の行がまだ無くても旧マスタより先に止める。
        xs = ([s for new, old, s in 訂正 if new == node] or [s for c in 訂正元を読む(a.訂正元) for s in c["範囲"]]
              or 確認範囲を読む(q.確認範囲) or [r["範囲"] for r in 原子 if r["問いの鍵"] == q.鍵]
              or [s for fs in q.選択肢の振り分け.values() for f in fs for s in 振り分けの確認範囲(f, q)])
        if (q.状態 == 取り下げ or (仕事 and q.仕事 and q.仕事 != 仕事)) and not 訂正元を読む(a.訂正元):
            continue
        if not xs or node in 崩れた受領 or node in 不正な訂正:
            continue
        xs = _訂正範囲を引く(xs, [s for new, old, s in 訂正 if old == node and new not in 不正な訂正], 支給月=月)
        covered = [r["範囲"] for r in 原子 if r["node"] == node]
        if covered and not 訂正元を読む(a.訂正元):
            # 複数の原本が同じ問いの別々の項目を答えた時は合成する。未処理の新着（自分の振分 0）は
            # 古い回答だけで済にしない。明示訂正も、別原本の旧値で満たしたことにしない。
            部分回答の問い.setdefault(q.鍵, a)
            continue
        # 開始をまだ聞いていない継続する決まりは、受領時に凍結した開始月からの答え。
        # 適用開始より前の全歴史まで未回答にしない。訂正に明示した開始・終了は動かさない。
        揃えた = []
        for s in xs:
            starts = [c["適用"].get("開始", "") for c in covered if _範囲の軸(s) == _範囲の軸(c)
                      and c["適用"]["単位"] in ("継続", "支給月")]
            if s["適用"]["単位"] == "継続" and not s["適用"].get("開始") and starts and all(starts):
                s = {**s, "適用": {**s["適用"], "開始": min(starts)}}
            揃えた.append(s)
        xs = 揃えた
        for s in 確認範囲から引く(xs, covered, 支給月=月):
            未了(s, a.鍵, a.原本リンク, "受領した範囲の値・条件がまだ振り分けられていない")

    for key, a in 部分回答の問い.items():
        q = 問い表[key]
        covered = [r["範囲"] for r in 生きた if r["問いの鍵"] == key]
        xs = 確認範囲を読む(q.確認範囲)
        xs = _訂正範囲を引く(xs, [s for new, old, s in 訂正 if old[0] == key and new not in 不正な訂正], 支給月=月)
        for s in xs:
            if s["適用"]["単位"] == "継続" and not s["適用"].get("開始"):
                starts = [c["適用"].get("開始", "") for c in covered if _範囲の軸(s) == _範囲の軸(c)]
                if starts and all(starts):
                    if s["適用"].get("終了") and min(starts) > s["適用"]["終了"]:
                        continue
                    s = {**s, "適用": {**s["適用"], "開始": min(starts)}}
            for rest in 確認範囲から引く([s], covered, 支給月=月):
                未了(rest, key, a.原本リンク, "受領済み部分回答の残る範囲がまだ確定していない")

    競合 = []
    for i, r in enumerate(生きた):
        for n in 生きた[i + 1:]:
            if not 当たる(r["範囲"]) or not 当たる(n["範囲"]):
                continue
            if 月 and any(x["振り分け"].効く月 and 月の形(x["振り分け"].効く月) > 月 for x in (r, n)):
                continue
            if not 確認範囲が重なる(r["範囲"], n["範囲"]):
                continue
            a, b = r["振り分け"], n["振り分け"]
            日の異文 = (_確定した勤怠の先か(a.反映先)
                     and r["node"] != n["node"] and 受領[r["node"]].回答 != 受領[n["node"]].回答)
            if (a.値, _振り分けの先の同一性(a)) != (b.値, _振り分けの先の同一性(b)) or 日の異文:
                ab, ae = _期間の数(r["範囲"])
                bb, be = _期間の数(n["範囲"])
                for x in (r, n):
                    交差 = _期間を替える(x["範囲"], max(ab, bb), min(ae, be))
                    if 効く := max(r["範囲"].get("効く月", ""), n["範囲"].get("効く月", "")):
                        交差["効く月"] = 効く
                    未了(交差, x["問いの鍵"], x["原本リンク"], "同じ範囲の回答が競合し、訂正関係が無い")
                    if (x, 交差) not in 競合:
                        競合.append((x, 交差))
    生きた = [{**r, "範囲": s} for r in 生きた
          for s in _訂正範囲を引く([r["範囲"]], [s for x, s in 競合 if x is r], 支給月=月)]
    for r in 生きた:
        if not 当たる(r["範囲"]):
            continue
        f = r["振り分け"]
        if 月 and f.効く月 and 月の形(f.効く月) > 月:
            out["使わない"].append({"振り分け": f, "訳": "受領時に確定した効く月より前"})
            continue
        if 問い表[f.鍵].状態 == 取り下げ:
            out["使わない"].append({"振り分け": f, "訳": "取り下げた問いの過去根拠は再適用しない"})
            continue
        公 = {k: v for k, v in r.items() if k != "node"}
        if f.反映先 == 反映しない:
            if f.値 == 起きた時に確かめる and r["範囲"].get("場面"):
                out["起きた時"].append(公)
            else:
                # 変更不要の受領も訂正・競合を通した原本と範囲で確認する。設定値の採用とは分ける。
                if not _字(f.値).strip() or _設問().前の答え.決まり切らない(f.値):
                    未了(r["範囲"], f.鍵, f.原本リンク, "反映不要の確認内容がまだ確定していない")
                else:
                    out["確認済み"].append(公)
                out["使わない"].append({"振り分け": f, "訳": "反映しないを計算値として採用しない"})
            continue
        if (_設問().前の答え.型付きの値が決まり切らない(f.値, 英字を値とみる=_英字を値として読む列か(f))
                and not _構造の値として読めるか(r["範囲"]["項目"], f.値)):
            未了(r["範囲"], f.鍵, f.原本リンク, "振り分けた値の結論がまだ確定していない")
            continue
        out["採用"].append(公)
        if not f.反映済み:
            未了(r["範囲"], f.鍵, f.原本リンク, "確定した回答の実物への反映・読戻しがまだ", 待ち=True)
    out["欠け"] = 確認範囲から引く(要る, [r["範囲"] for r in out["採用"]], 支給月=月)
    return out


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

def _行の値(タブ: str, x) -> list[str]:
    逆 = {v: k for k, v in _列[タブ].items()}
    out = []
    for 列名 in 見出し(タブ):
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


def _値を書く(タブ: str, 行: int, 値たち: dict[str, str]) -> list[dict]:
    """1 行の中の列（列の名 → 値）を書く手順。並んだ列は 1 つの範囲にまとめる。"""
    頭 = 見出し(タブ)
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


def 採用欄の行指紋(役: str, 行の値: list) -> str:
    """補完計画の読んだ行。末尾空欄・None だけをそろえ、原文の空白や改行は保つ。"""
    if 役 not in _列 or not isinstance(行の値, list):
        raise ValueError("採用欄の行指紋にはタブの役と生の行が要る")
    row = [_字(v) for v in 行の値]
    while row and row[-1] == "":
        row.pop()
    字 = json.dumps([役, row], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(字.encode("utf-8")).hexdigest()


def 採用欄の元指紋(格子たち: dict) -> str:
    """計画の根拠にした3タブ全体。補完しない受領原文・候補・件数も指紋へ含める。"""
    if not isinstance(格子たち, dict):
        raise ValueError("採用欄の補完には3タブの生の格子が要る")
    読んだ = []
    for 役 in タブたち:
        g = 格子たち.get(Driveのタブ(役))
        if not isinstance(g, list) or not all(isinstance(r, list) for r in g):
            raise ValueError("採用欄の補完には3タブの生の格子が要る")
        読んだ.append([役, [採用欄の行指紋(役, r) for r in g]])
    字 = json.dumps(読んだ, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(字.encode("utf-8")).hexdigest()


def 採用欄を補う手順(格子たち: dict, 補完: dict) -> dict:
    """外部で原本と照合した4採用欄だけを空欄へ補う。I/O・本文の解釈・状態更新はしない。

    qa-adoption-fill/1 は 元の3タブの 前の指紋 と 行 を持つ。
    行 は {役, 行, 問いの鍵, 前の指紋, 前の値, 補う}。
    前の値と補うは実見出し名の辞書。同一計画の途中再開は補完済みの同値だけを許す。
    全候補をコピーへ置き、参照・範囲・訂正を検証した後だけ移行専用の書く手順を返す。
    一般の書く手順の許可列は広げない。適用は 道具/移し/質問と回答.py の控え・読戻しの道を使う。
    """
    if not isinstance(補完, dict) or set(補完) != {"形式", "前の指紋", "行"} or 補完["形式"] != "qa-adoption-fill/1" \
            or not isinstance(補完["行"], list):
        raise ValueError("採用欄の補完は qa-adoption-fill/1 の形式・前の指紋・行で渡す")
    採用欄の元指紋(格子たち)  # コピーする前に3タブの型を照らす。
    後 = {Driveのタブ(t): [list(r) for r in 格子たち[Driveのタブ(t)]] for t in タブたち}
    前格子 = {t: [list(r) for r in g] for t, g in 後.items()}
    for 役 in タブたち:
        g = 後.get(Driveのタブ(役))
        h = [_字(v).strip() for v in (g[0] if g else [])]
        while h and not h[-1]:
            h.pop()
        if h != 見出し(役):
            raise ValueError("採用欄の補完の前に標準移行で3タブの見出しをそろえる")
    許す = {"問い": {"確認範囲"}, "答え": {"訂正元"},
           "振り分け": {振り分けの列["原本リンク"], "適用する確認範囲"}}

    def 値の字(列, v):
        if 列 in ("確認範囲", "適用する確認範囲"):
            return 確認範囲の字(v)
        if 列 == "訂正元":
            return 訂正元の字(v)
        if not isinstance(v, str) and v is not None:
            raise ValueError("採用欄の原本リンクは文字で渡す")
        return _字(v).strip()

    手順, 対象, 同値 = [], {}, 0
    for x in 補完["行"]:
        if not isinstance(x, dict) or set(x) != {"役", "行", "問いの鍵", "前の指紋", "前の値", "補う"}:
            raise ValueError("採用欄の補完行には役・行・問いの鍵・前の指紋・前の値・補うが要る")
        役, n = x["役"], x["行"]
        if 役 not in 許す or type(n) is not int or n < 2 or (役, n) in 対象:
            raise ValueError("採用欄の補完行の役・行が違うか、同じ行が重複している")
        cs, bs = x["補う"], x["前の値"]
        if not isinstance(cs, dict) or not cs or set(cs) - 許す[役] or not isinstance(bs, dict) or set(bs) != set(cs):
            raise ValueError("補う列は4採用欄だけで、前の値と同じ列を渡す")
        g, h = 後[Driveのタブ(役)], 見出し(役)
        if n > len(g):
            raise ValueError("採用欄の補完が指す既存行が無い")
        row = list(g[n - 1]) + [""] * max(0, len(h) - len(g[n - 1]))
        if not x["問いの鍵"] or _字(row[h.index("問いの鍵")]).strip() != x["問いの鍵"]:
            raise ValueError("採用欄の補完の行番号と問いの鍵が合わない")
        if 役 == "振り分け" and _字(row[h.index("選択肢")]).strip():
            raise ValueError("選択肢の候補を受領した答えの採用欄へ補完しない")
        前 = list(row)
        書く = {}
        for c, v in cs.items():
            j, 新 = h.index(c), 値の字(c, v)
            if not 新:
                raise ValueError("採用欄の補完は空欄を消す操作ではない")
            if bs[c] is not None and not isinstance(bs[c], str):
                raise ValueError("採用欄の前の値は読んだままの文字で渡す")
            前[j] = _字(bs[c])
            if _字(bs[c]).strip() and 値の字(c, bs[c]) != 新:
                raise ValueError("既存の非空の採用欄は別の値へ変えない")
            if _字(row[j]).strip():
                if 値の字(c, row[j]) != 新:
                    raise ValueError("採用欄が計画後に別の値へ変わった")
                同値 += 1
            else:
                if _字(bs[c]).strip():
                    raise ValueError("採用欄が計画後に空へ変わった")
                row[j] = 新
                書く[c] = 新
        if 採用欄の行指紋(役, 前) != x["前の指紋"]:
            raise ValueError("採用欄の補完前の行指紋が違う（並べ替え・原文や値の変更を確認する）")
        前格子[Driveのタブ(役)][n - 1] = 前
        if 書く:
            g[n - 1] = row
            手順.extend(_値を書く(役, n, 書く))
        対象[役, n] = x["問いの鍵"]

    if 採用欄の元指紋(前格子) != 補完["前の指紋"]:
        raise ValueError("採用欄の計画を作った元の3タブが違う（未補完行の原文・値・条件も読み直す）")
    前表, 後表 = 読む(格子たち), 読む(後)
    鍵たち = set(対象.values())

    def 問いを引く(k):
        qs = [q for q in 後表.問いたち if q.鍵 == k]
        if len(qs) != 1 or not qs[0].顧客ID:
            raise ValueError("採用欄の問いを会社と鍵で一意に参照できない")
        return qs[0]

    def 受領を引く(k, source):
        xs = [a for a in 後表.答えたち if a.鍵 == k and 原本の参照(a.原本リンク) == 原本の参照(source)]
        if not 原本の参照(source) or len(xs) != 1:
            raise ValueError("採用欄の原本が同じ問いの受領を一意に参照しない")
        return xs[0]

    for k in 鍵たち:
        問いを引く(k)
    for f in 後表.振り分けたち:
        if f.鍵 not in 鍵たち:
            continue
        q = 問いを引く(f.鍵)
        if _社字(f.顧客ID) != _社字(q.顧客ID):
            raise ValueError("採用欄の振り分けと問いの会社が違う")
        a = 受領を引く(f.鍵, f.原本リンク) if f.原本リンク else None
        宣言 = 確認範囲を読む(f.適用する確認範囲)
        if not 宣言:
            continue
        if a is None or (q.確認範囲 and 確認範囲から引く(宣言, q.確認範囲)):
            raise ValueError("振り分けの確定範囲が問いの範囲・受領原本と合わない")
        実先 = 振り分けの確認範囲(f, q, 年度=a.年度)
        期待 = 確認範囲を読む(宣言)
        for s in 期待:
            if f.効く月:
                月 = 月の形(f.効く月)
                if s["適用"]["単位"] not in ("継続", "支給月") or s.get("効く月"):
                    s["効く月"] = 月
                if s["適用"]["単位"] == "継続":
                    s["適用"]["開始"] = max(s["適用"].get("開始", ""), 月)
        if 確認範囲の字(実先) != 確認範囲の字(期待):
            raise ValueError("振り分けの確定範囲が実反映先の段・対象・項目・期間と合わない")
    for a in 後表.答えたち:
        if ("答え", a.行) not in 対象:
            continue
        q = 問いを引く(a.鍵)
        受領を引く(a.鍵, a.原本リンク)
        for c in 訂正元を読む(a.訂正元):
            oldq = 問いを引く(c["問いの鍵"])
            受領を引く(oldq.鍵, c["原本リンク"])
            if _社字(oldq.顧客ID) != _社字(q.顧客ID) or not q.確認範囲 or not oldq.確認範囲 \
                    or 確認範囲から引く(c["範囲"], q.確認範囲) or 確認範囲から引く(c["範囲"], oldq.確認範囲):
                raise ValueError("訂正元の会社・範囲が新旧の問いと合わない")
    未解決 = []
    for 会社 in dict.fromkeys(問いを引く(k).顧客ID for k in 鍵たち):
        前解, 後解 = 採用を解く(前表, 会社), 採用を解く(後表, 会社)
        前の不備 = [u for u in 前解["未解決"] if u.get("参照不備")]
        if any(u.get("参照不備") and u not in 前の不備 for u in 後解["未解決"]):
            raise ValueError("採用欄の補完で新しい参照不備が生じる（原本・範囲・訂正の孤立や循環を確認する）")
        未解決.extend({"顧客ID": 会社, **u} for u in 後解["未解決"])
    return {"書く手順": 手順, "格子": 後, "同値のセルの数": 同値, "未解決": 未解決}


_URL = re.compile(r"(?i)\b(?:https?|ftp|file)://|\bwww\.[^\s]+\.[a-z]{2,}")


def URLの無い文(文, 名: str = "問いの文") -> str:
    """問いの文に URL を入れない（確認ページへのリンクは 1_問い の列 確認ページへのリンク だけが持つ）。在れば ValueError。"""
    m = _URL.search(_字(文))
    if m:
        raise ValueError(f"{名} に URL（{m.group(0)}…）を入れない。リンクは列 確認ページへのリンク に書き、文は問いだけにする")
    return _字(文)


_外すURL = re.compile(r"(?i)(?:(?:https?|ftp|file)://|www\.)[^\s　、。，,（）()<>「」『』\[\]【】]+")
_文のリンク = re.compile(r"\[([^\[\]\n]*)\]\(\s*((?:(?:https?|ftp|file)://|www\.)[^\s()]+)\s*\)", re.I)
_URLの印 = "\x00"


def 文のURLを外す(文, リンク="") -> tuple[str, str]:
    """問いの文から URL を外した (文, リンク) の正本（聞き直す の次の問いの文と、古い問いの文を直す 道具/古い問いの文を直す.py の
    両方がこれで組む・書いた後の照らし `_在る行の書き換えの外` もこれと同じかで照らす）。資料の名は文に残す（`[名](URL)` は名だけ・
    「資料: URL」のように名の無い札は札ごと外す・空になった括弧も外す）。外した URL は リンク が空の時だけ リンク にする
    （「、」でつなぐ。リンク が在ればそのまま＝URL は前の問いの行と Sheets の履歴に残る）。URL が無ければ (文, リンク) のまま。
    外した後の文が空か、まだ URL が在れば ValueError（問いの文だけを書き換える道を作らない＝人が文を直す）。"""
    s, リンク = _字(文), _字(リンク).strip()
    if not _URL.search(s):
        return s, リンク
    外した: list[str] = []

    def 名だけ(m):
        外した.append(m.group(2))
        return m.group(1).strip() + _URLの印

    def 印へ(m):
        u = m.group(0).rstrip(".,;:!?")
        外した.append(u)
        return _URLの印 + m.group(0)[len(u):]

    s = _文のリンク.sub(名だけ, s)
    s = _外すURL.sub(印へ, s)
    s = re.sub(r"[ \t　]*" + _URLの印, _URLの印, s)
    s = re.sub(_URLの印 + r"(?:[ \t　]*[、，,][ \t　]*" + _URLの印 + ")+", _URLの印, s)   # 並んだ URL は 1 つの所
    札 = r"(?:(?<=^)|(?<=[\s、。，,（(【「『]))([^\s:：、。，,（）()【】「」『』]{1,12})[:：]" + _URLの印
    s = re.sub(札 + r"(?=[ \t　]*(?:$|[）)】」』]))", _URLの印, s, flags=re.M)   # 名の無い札（資料: URL）は札ごと外す
    s = re.sub(札, r"\1" + _URLの印, s, flags=re.M)                                        # 文の中の札は語だけ残す
    s = re.sub("(?<=[^\x00-\x7f])" + _URLの印 + r"[ \t　]+(?=[^\x00-\x7f\s])", _URLの印, s)   # 日本語の間の URL は空白ごと外す
    s = s.replace(_URLの印, "")
    for _ in range(2):
        s = re.sub(r"[（(【「『\[][ \t　、，,]*[）)】」』\]]", "", s)
    行たち = [re.sub(r"[ \t　]{2,}", " ", r).strip(" \t　、，,:：") for r in s.split("\n")]
    s = "\n".join(r for r in 行たち if r)
    if not s.strip() or _URL.search(s):
        raise ValueError(f"問いの文から URL を外すと {'文が空になる' if not s.strip() else 'まだ URL が残る'}（人が問いの文を直す）")
    return s, リンク or "、".join(dict.fromkeys(外した))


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
    月ごと（毎月同じ文で聞く問い＝原本の事実・その月だけの物）は同じ支給月に聞いた問いだけを同じと見る。"""
    if 今の表 is None:
        return []
    月 = 月の形(月) if 月ごと else ""
    範囲 = 確認範囲を読む(確認範囲)
    if 範囲:
        return [q for q in 今の表.問いたち if q.状態 != 取り下げ
                and (顧客ID is None or _社字(q.顧客ID) == _社字(顧客ID)) and (not 仕事 or q.仕事 == 仕事)
                and any(確認範囲が重なる(a, b) for a in 確認範囲を読む(q.確認範囲) for b in 範囲)
                and (not 月ごと or 月の形(q.聞いた支給月) == 月)]
    return [q for q in 今の表.問いたち if q.状態 != 取り下げ
            and (顧客ID is None or _社字(q.顧客ID) in (_社字(顧客ID), ""))
            and 同じ文か(q.文, 文)
            and (not 月ごと or 月の形(q.聞いた支給月) == 月)]


def 答え済みの同じ問い(今の表: 表 | None, 顧客ID: str, 文: str, 月: str, 月ごと: bool, *,
              確認範囲=None, 仕事: str = "") -> 問い | None:
    """`同じ問いたち` のうち答えで閉じた（状態 答えた＝振り分けを書いた）物の最後。無ければ None。答えた問いをまた足さない
    1 か所。月ごとの問いは同じ支給月の答えだけを数える（次の月は新しく聞く）。分からない・その他で 聞いている のまま・
    取り下げた問いは数えない（聞き直す＝`聞き直す`）。"""
    範囲 = 確認範囲を読む(確認範囲)
    xs = [q for q in 同じ問いたち(今の表, 顧客ID, 文, 月, 月ごと, 確認範囲=範囲, 仕事=仕事) if q.状態 == 答えた
          and (not 範囲 or not 確認範囲から引く(範囲, 確認範囲を読む(q.確認範囲)))]
    return xs[-1] if xs else None


def 答え済みの人日項目(今の表: 表 | None, 顧客ID: str, 聞いた支給月: str, 確認範囲, 月ごと: bool = False, *,
              仕事: str = "") -> tuple[問い, dict] | None:
    """新しい問いの 確認範囲（人・日・項目）のうち、同じ人・日・項目（確認範囲が重なる）に 2_答え の答えを持つ前の問いが在れば
    (前の問い, 重なった片)・無ければ None（設計 §4.3・§5.2「答えた事は問いにしない」の 1 か所）。数える答えは 2_答え に行が在り、
    回答 が `開いたままの見出し`（分からない・その他＝値でない）でない物。取り下げた問い・ほかの会社の問いは数えない。
    毎月の問いは同じ支給月に聞いた問いの答えだけ。仕事 を渡せば、仕事 の違う問い（締め と 計算）の答えは数えない（`答え済みの同じ問い` と同じ）。
    確認範囲の無い問いはここでは照らさない（`答え済みの同じ問い` が文で照らす）。"""
    if 今の表 is None:
        return None
    新 = 確認範囲を読む(確認範囲)
    if not 新:
        return None
    答えた鍵 = {a.鍵 for a in 今の表.答えたち if _字(a.回答).strip() and _字(a.回答).strip() not in 開いたままの見出し}
    for q in reversed(今の表.問いたち):
        if q.状態 == 取り下げ or q.鍵 not in 答えた鍵 or _社字(q.顧客ID) != _社字(顧客ID):
            continue
        if 月ごと and 月の形(q.聞いた支給月) != 月の形(聞いた支給月):
            continue
        if 仕事 and q.仕事 and q.仕事 != 仕事:
            continue
        try:
            前 = 確認範囲を読む(q.確認範囲)
        except ValueError:
            continue
        残り = 確認範囲から引く(新, 前, 支給月=聞いた支給月) if 前 else 新
        if 削れた := [x for x in 新 if x not in 残り]:
            return q, 削れた[0]
    return None


def _範囲の名(x: dict) -> str:
    適 = x.get("適用") or {}
    日 = "〜".join(dict.fromkeys(v for v in (適.get("開始"), 適.get("終了")) if v)) or 適.get("単位", "")
    return f"{x.get('対象', '')}・{日}・{x.get('項目', '')}"


def _問いを書く(問いたち: list[問い]) -> list[dict]:
    """新しい問いを 問い のタブへ足し、選択肢ごとの振り分けを 振り分け のタブへ候補の行（列 選択肢＝見出し）として足す手順。
    候補の行が在る問いの止まりはその行の 対象 だけ（候補の無い問いは会社を止める）。"""
    行たち = [_行の値("問い", q) for q in 問いたち]
    候補 = [_行の値("振り分け", replace(f, 鍵=q.鍵, 顧客ID=f.顧客ID or q.顧客ID, 反映済み=False, 反映した日="", 選択肢=見, 回答日=""))
          for q in 問いたち for 見, fs in q.選択肢の振り分け.items() for f in fs]
    足す = [dict(_行を足す("問い", 行たち), 証=[_行の証("問い", r) for r in 行たち])] if 行たち else []
    return 足す + ([_行を足す("振り分け", 候補)] if 候補 else [])


def _行の証(タブ: str, 値たち) -> str:
    """この口の書く口（_問いを書く・_状態を書く・反映済みを照らして書く）が組んだ書く手順に付ける証（タブの役と、書いた後の行の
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


def _行の月ごと(問いの行: dict | None, 文: str) -> bool | None:
    """設問が返した問いの行（`設問.まとめる` の 問い の 1 行）が持つ 月ごと（毎月同じ文で聞く問いか）。行を渡さなければ None。
    月ごと は設問だけが決める＝行に無い・真偽でない・行の 質問 がこの問いの文と違う（分からない の添え書きは外して照らす）・
    設問の付けた 月ごとの証 が合わないなら ValueError（呼ぶ側が値を選ぶ道を作らない）。"""
    if 問いの行 is None:
        return None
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
    毎月聞く問いか（月ごと）は 問いの行（設問が返した行）の列 月ごと だけが決める（呼ぶ側は値を選べない）。月ごと の問いは
    同じ支給月の答えだけが止め、そうでない問いは月を問わず答え済みの同じ文の問いが止める。どちらの仕事（締め・計算）の問いかも
    問いの行の列 仕事 だけが決める＝問いの行 を渡さなければ ValueError（1_問い の 仕事 を空で書かない）。
    聞いた支給月 は YYYY-MM だけ書ける（記録の月＝「共通」や空などほかの形は ValueError。効く月は振り分けが持つ）。
    鍵 を渡せばその鍵で足す（確認ページに出した問いの鍵＝設問が `鍵たちを振る` で振った鍵。空・今の表に在る鍵は ValueError）。
    問いはいつも事務所の担当者が答える（誰の答え待ちかの列は持たない）。"""
    if 問いの行 is not None and 鍵 is not None and _字(問いの行.get("問いの鍵")).strip() not in ("", _字(鍵).strip()):
        raise ValueError(f"問いの行の 問いの鍵 {問いの行.get('問いの鍵')!r} と 鍵 {鍵!r} が違う（その問いの行を渡す）")
    return _問いを足す(今の表, 顧客ID, 聞いた支給月, 聞いた日, 文, リンク, 選択肢の振り分け, 鍵, _行の月ごと(問いの行, 文),
                     _行の仕事(問いの行), 確認範囲=(問いの行 or {}).get("確認範囲"), 前提=前提の字(問いの行))


def 問いたちを足す(今の表: 表, 顧客ID: str, 聞いた支給月: str, 聞いた日: str, リンク: str,
              足すたち: list[dict]) -> tuple[list[問い], list[dict]]:
    """まとめた問いを 1_問い（と 3_振り分け の候補の行）へ 1 回で書く 1 本の口の中身（問いを書く道はこれと 聞き直す だけ）。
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
    """1_問い の列 仕事 の選べる値（正本は 型.json＝ここで直書きしない。空は入っていない）。"""
    return tuple(x for c in 口.タブ(口.名("質問と回答"), "問い")["列"] if c["名"] == "仕事" for x in c["選べる値"])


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
            月ごと: bool | None, 仕事: str, *, 確認範囲=None, 前提: str = "") -> tuple[問い, list[dict]]:
    """問いを足す の中身（月ごと は `_行の月ごと` が問いの行から読んだ値だけを受ける。前提 は `前提の字` の字か、
    聞き直す が前の問いから受け継ぐ字）。"""
    範囲 = 確認範囲の字(確認範囲)
    外 = _問いの決まりの外(今の表, 顧客ID, 聞いた支給月, 文, 鍵, 月ごと, 確認範囲=範囲, 仕事=仕事)
    if 外:
        if any("答えが在る" in x for x in 外):
            _断ったを数える(顧客ID, 聞いた支給月, "聞き直し")
        raise ValueError(外[0])
    鍵 = 鍵を振る(今の表) if 鍵 is None else _字(鍵).strip()
    振 = {k: [replace(f, 鍵=鍵, 顧客ID=f.顧客ID or 顧客ID, 反映済み=False, 反映した日="", 選択肢=k, 行=None, 回答日="") for f in v]
         for k, v in (選択肢の振り分け or {}).items()}
    if 外 := 前提と振り分けの外(鍵, 前提, 振):   # 前提の選択肢と候補がそろわない問いを書かない（聞き直す で前の前提を受け継ぐ時も）
        raise ValueError("／".join(外) + "＝設問から問いの行を組み直し、選択肢と振り分けをそろえて足す")
    外 = _候補の振り分けの外([f for v in 振.values() for f in v])
    if 外:   # 選んだ時に 振り分けを書く が拒む候補を先に止める（答えが届いてから行き止まりにしない）
        raise ValueError(外[0])
    if 外 := 仕事と反映先の外(仕事, [f for v in 振.values() for f in v], 鍵):   # 候補の反映先は問いの行の 仕事 とそろう
        raise ValueError(外[0])
    if 外 := 前提の空の外(鍵, 前提):   # 何を読んで・なぜ足りないかの無い問いは書かない（聞き直す が空の前提を受け継ぐ時も）
        _断ったを数える(顧客ID, 聞いた支給月, "前提の空")
        raise ValueError(外[0])
    q = 問い(鍵, 顧客ID, 聞いた支給月, 聞いた日, 文, リンク, 聞いている if _字(リンク).strip() else まだ聞いていない, 振, 仕事=仕事, 月ごと=_月ごとの字[月ごと], 確認範囲=範囲,
           前提=_字(前提))
    return q, _問いを書く([q])


セルの字の上限 = 50000   # 表の 1 つのセルに入る字の上限（表の側の決まり＝緩めない。超える前提は切り抜きを小さくして出し直す）
# 前提に持たない列: 1_問い のほかの列が正本の物（鍵・文・確認範囲・聞いた日・支給月・月ごと・仕事）と、設問だけが付ける証
_前提に持たない = ("問いの鍵", "質問", "確認範囲", "聞いた日", "支給月", "月ごと", "仕事", "月ごとの証")
振り分けあり = "振り分けあり"   # 前提の選択肢の印＝問いの行でこの選択肢が振り分けを持っていた（候補の行が 3_振り分け に要る）


def 前提の字(問いの行: dict | None) -> str:
    """設問が返した問いの行 → 1_問い の列 前提 へ書く字（確認ページの前提の正本＝出し直す時はここから組み直す）。
    1_問い のほかの列が持つ物（`_前提に持たない`）は持たない（写しを作らない）。選択肢は 振り分け だけ外して持つ（見出し・
    変わる事 は前提・振り分けの正本は 3_振り分け の候補の行）。字が `セルの字の上限` を超えれば ValueError＝問いの鍵を名指しし、切り抜きを小さくして組み直させる
    （黙って切り詰めない・上限を緩めない）。問いの行 None は空（問いを足す は 仕事 が読めず先に止まる）。"""
    if 問いの行 is None:
        return ""
    d = {k: v for k, v in 問いの行.items() if k not in _前提に持たない}
    if isinstance(d.get("選択肢"), list):   # 選択肢は見出し・変わる事 などを持ち、振り分けだけ外す（正本は 3_振り分け）
        d["選択肢"] = [{**{k: v for k, v in o.items() if k not in ("振り分け", 振り分けあり)},
                       **({振り分けあり: True} if o.get("振り分け") else {})} if isinstance(o, dict) else o
                      for o in d["選択肢"]]   # 振り分けを持つ選択肢には印だけ残す＝3_振り分け に候補が要る選択肢を前提が覚える
    字 = json.dumps(d, ensure_ascii=False, sort_keys=True)
    if len(字) > セルの字の上限:
        raise ValueError(f"問い {_字(問いの行.get('問いの鍵')).strip() or '鍵なし'} の前提が {len(字)} 字＝表の 1 つのセルの上限 "
                         f"{セルの字の上限} 字を超える（切り抜きの画像を小さくするか枚数を減らして問いの行を組み直す）")
    return 字


def 選択肢の見出し(o) -> str:
    """選択肢（見出しの字か {"見出し": …} の dict）→ 振り分けを引く見出し（「（補足に…）」を落とす）。
    前提の選択肢と 3_振り分け の候補の見出しを照らす 1 か所の読み（確認ページもこれを使う）。"""
    見 = _字(o.get("見出し", "") if isinstance(o, dict) else o).strip()
    if m := re.fullmatch(r"(.+?)（(補足に[^）]*)）", 見):
        見 = m.group(1)
    return 見


def 前提と振り分けの外(鍵: str, 前提: str, 選択肢の振り分け: dict | None) -> list[str]:
    """1_問い の列 前提 の選択肢と 3_振り分け の候補の見出しが合わない訳たち（合えば空）。両方向を照らす:
    - 候補の見出しが前提の選択肢に無い＝ページに出ない候補が残る。
    - 前提の選択肢のうち印 `振り分けあり`（問いの行で振り分けを持っていた）の物に候補が無い＝選んでも `答えを原本へ入れる` が
      原本だけ書いて問いが閉じない（答えが効かない選択肢をお客さんに見せ、同じ問いが出し直され続ける）。印の無い選択肢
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
        訳.append(f"問い {鍵} の 3_振り分け の候補の見出し（{'・'.join(外)}）が前提の選択肢に無い（前提と振り分けが合わない）")
    要る = [h for h in dict.fromkeys(選択肢の見出し(o) for o in 選 if isinstance(o, dict) and o.get(振り分けあり))
          if h not in 開いたままの見出し]
    if 無 := [h for h in 要る if h not in 振]:
        訳.append(f"問い {鍵} の前提の選択肢（{'・'.join(無)}）に 3_振り分け の候補が無い＝選んでも答えが効かない"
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
# 種を 差し戻し にする＝ここは書く口の最後の関所（手で組んだ行・聞き直す が受け継ぐ前の版の空の前提も止める）
前提の要る列 = ("場所", "AIの読み")


def 前提の空の外(鍵, 前提) -> list[str]:
    """問いの前提に 何を読んで・なぜ足りないか が無い訳たち（在れば空）。前提が空・読めない・`前提の要る列` のどれかが空なら訳を返す。
    `_問いを足す` が書く前に拒み、`問いの見張りの数` が 1_問い の聞いている問いを数える 1 か所の決まり。"""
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


# この回しで書く前に断った数（聞き直し＝答え済みの同じ問い・前提の空）を (会社, 支給月) ごとに持つ。見張りの数の写しで、
# Drive には書かない。1 つの回しで何社・何月を回しても、ほかの会社・月の数が混ざらない
_断った: dict[tuple[str, str], dict[str, int]] = {}


def _断ったを数える(顧客ID: str, 聞いた支給月: str, 訳: str) -> None:
    数 = _断った.setdefault((_社字(顧客ID), 月の形(聞いた支給月) if 聞いた支給月 else ""), {"聞き直し": 0, "前提の空": 0})
    数[訳] += 1


def 断った数(顧客ID: str | None = None, 支給月: str | None = None) -> dict:
    """この回し（プロセス）で `_問いを足す` が書く前に断った数の写し {聞き直し, 前提の空}。顧客ID を渡せばその会社だけ、
    支給月 も渡せばその月に聞こうとした問いだけ（渡さなければ全部の和）。"""
    顧 = _社字(顧客ID) if 顧客ID is not None else None
    月 = (月の形(支給月) if 支給月 else "") if 支給月 is not None else None
    out = {"聞き直し": 0, "前提の空": 0}
    for (k, m), 数 in _断った.items():
        if (顧 is None or k == 顧) and (月 is None or m == 月):
            for x in out:
                out[x] += 数[x]
    return out


def _振り分けが月に効く(f: 振り分け, 月: str, 鍵の問い: dict[str, 問い], 振りたち: list[振り分け]) -> bool:
    """振り分け f（問い q の答え）が支給月 月（YYYY-MM）に効くか＝見張りの数がその月で効いていない答えを数えるかの 1 か所。
    始まりは 効く月（空なら q の聞いた支給月）。f の確認範囲（`振り分けの確認範囲`）が継続・支給月なら、その期間（`_範囲の月に当たる`
    ＝始まりから終了まで）に効く。ただし同じ範囲に後の効く月の継続の振り分け（後の版＝答えの在る・取り下げでない問いの・
    効く月 の読める物）が在れば、その版の月からは効かない（月次の `版を切った` と同じ考え。ただし月次と違い、効く月 の空の f も
    聞いた月を始まりとして後の版に切る）。日付・年度と確認範囲の読めない振り分けは、始まりの月と、始まりより後に聞いた時は聞いた月に
    効く（日の答えを後の月まで持ち越さない）。振りたち はこの会社の答えの在る振り分け（後の版を探す所＝答えの無い行は版にしない）。"""
    q = 鍵の問い[f.鍵]
    聞いた = 月の形(q.聞いた支給月)
    始 = 月の形(f.効く月) if f.効く月.strip() else 聞いた
    if 始 > 月:
        return False
    try:
        範囲たち = 振り分けの確認範囲(f, q)
    except ValueError:
        範囲たち = []
    期間 = [s for s in 範囲たち if s["適用"]["単位"] in ("継続", "支給月")]
    if not 期間:
        return 月 in (始, 聞いた)
    for s in 期間:
        if s["適用"]["単位"] == "継続" and not f.効く月.strip():
            s = {**s, "適用": {**s["適用"], "開始": max(s["適用"].get("開始", ""), 始)}}
        if not _範囲の月に当たる(s, 月):
            continue
        if s["適用"]["単位"] != "継続":
            return True
        後の版 = False
        for g in 振りたち:
            if (g.鍵 == f.鍵 or g.鍵 not in 鍵の問い or 鍵の問い[g.鍵].状態 == 取り下げ or 待ちか(g)
                    or not g.効く月.strip()) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", 月の形(g.効く月)):
                continue
            if not 始 < 月の形(g.効く月) <= 月:
                continue
            try:
                gs = 振り分けの確認範囲(g, 鍵の問い[g.鍵])
            except ValueError:
                continue
            if any(x["適用"]["単位"] == "継続" and 確認範囲が重なる(s, x) for x in gs):
                後の版 = True
                break
        if not 後の版:
            return True
    return False


def 問いの見張りの数(今の表: 表, 顧客ID: str, 支給月: str | None = None, *, 確定した勤怠) -> dict:
    """1 会社（支給月を渡せばその月に聞いた問い）の問いの見張りの数＝締めの報告と担当者へ渡すシートに出す数（設計 §4.3）。
    表と台帳だけから数える（AI の申告を読まない）。確定した勤怠 は 台帳の 確定した勤怠 の格子（頭の行つき）か行の dict の並び
    （直した訳 の列が要る。無ければ ValueError＝効いていない答えを 0 と言わない）。1_問い の 月ごと が知らない字の問いが在れば
    ValueError（`_問いの月ごと`＝一度と読んで聞き直しを数え違えない）。返す物:
    - 聞き直し: 同じ人・日・項目に前の問いの答えが在る（`答え済みの人日項目`）か、確認範囲の無い問いで答え済みの同じ文の問い
      （`答え済みの同じ問い`）が前に在るのに、また足した問いの鍵たち（取り下げ は数えない）。
    - 効いていない答え: 2_答え に在るのに、確定した勤怠 のどの行の 直した訳 にも `問い:<鍵>` が無い答えの鍵たち（止めない＝並べる）。
      数えるのは 3_振り分け の反映先が 台帳/確定した勤怠（月次と同じく `反映先の台帳` で読む）の答えと、振り分けの無い答えだけ。
      支給月を渡した時は、振り分けがこの月に効く答えだけを数える（`_振り分けが月に効く`＝継続・支給月の期間は効く月から期間の
      終わりまで・後の版の継続に切られた月は効かない。日付・年度と期間の読めない振り分けは 効く月（空なら聞いた月）と聞いた月）。
      振り分けの無い答えは聞いた月で数える。取り下げ の問いの答えは数えない。渡した支給月が月と読めないか、この会社の数える
      振り分け（答えの在る・取り下げでない問いの・反映先が 確定した勤怠）の 効く月 が月と読めない字で聞いた月がこの月かその前なら
      数えずに止める（ValueError。数えない行・聞いた月より前の月は止めない）。
      マスタ・ルールへ反映した答えは 直した訳 に載らないので数えない。
    - 前提の空: 聞いている問いのうち前提に何を読んで・なぜ足りないかが無い物（`前提の空の外`）の鍵たち。
    - 問いの無い答え: 1_問い に問いの無い答えの鍵たち（会社が読めない＝表の全部から。どの会社の数にも入らない）。
    - 断った: この回しでこの会社（支給月を渡せばその月）に書く前に断った数（`断った数(顧客ID, 支給月)`）。
    - 数: 聞き直し・効いていない答え・前提の空 の数。"""
    if isinstance(確定した勤怠, (list, tuple)) and 確定した勤怠 and isinstance(確定した勤怠[0], dict):
        行たち = [{k: _字(v) for k, v in r.items()} for r in 確定した勤怠]
        頭 = set().union(*(r.keys() for r in 行たち))
    else:
        行たち, 頭 = _格子を行へ(確定した勤怠), set(_表の頭(確定した勤怠))
    if "直した訳" not in 頭:
        raise ValueError("確定した勤怠 に 直した訳 の列が無い＝効いていない答えを数えられない（台帳の 確定した勤怠 の格子を渡す）")
    効いた = {x.strip() for r in 行たち for x in re.split(r"[、,]", _字(r.get("直した訳")))}
    顧 = _社字(顧客ID)
    月 = 月の形(支給月) if 支給月 else ""
    if 月 and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", 月):
        raise ValueError(f"支給月 {支給月!r} が月と読めない＝どの月を数えるか決まらない（YYYY-MM で渡す）")
    全 = 今の表.問いたち
    この = [(i, q) for i, q in enumerate(全) if _社字(q.顧客ID) == 顧 and (not 月 or 月の形(q.聞いた支給月) == 月)]
    聞き直し = []
    for i, q in この:
        if q.状態 == 取り下げ:
            continue
        毎月 = bool(_問いの月ごと(q))   # 知らない字は ValueError＝「一度」と読んで数えない
        前の表 = 表(問いたち=[x for x in 全[:i] if x.鍵 != q.鍵], 答えたち=今の表.答えたち, 振り分けたち=今の表.振り分けたち)
        try:
            重なり = 答え済みの人日項目(前の表, q.顧客ID, q.聞いた支給月, q.確認範囲, 毎月, 仕事=q.仕事)
        except ValueError:
            重なり = None
        if 重なり is not None or (not _字(q.確認範囲).strip() and 答え済みの同じ問い(
                前の表, q.顧客ID, q.文, q.聞いた支給月, 毎月, 仕事=q.仕事) is not None):
            聞き直し.append(q.鍵)
    鍵の問い = {q.鍵: q for q in 全}
    この鍵 = {q.鍵 for _, q in この}
    答えた鍵 = {a.鍵 for a in 今の表.答えたち}
    振り先: dict[str, list[str]] = {}   # 鍵 → この支給月に効く振り分けの反映先（`_振り分けが月に効く`）
    振りの在る鍵: set[str] = set()        # この会社の問いの、振り分けの在る鍵（どれもこの月に効かなければ数えない）
    この会社の振り = [f for f in 今の表.振り分けたち if f.鍵 in 鍵の問い and _社字(鍵の問い[f.鍵].顧客ID) == 顧]
    答えの在る振り = [f for f in この会社の振り if f.鍵 in 答えた鍵]   # 後の版になれるのは答えの在る行だけ
    for f in この会社の振り:
        q = 鍵の問い[f.鍵]
        振りの在る鍵.add(f.鍵)
        if 月 and f.効く月.strip() and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", 月の形(f.効く月)):
            # 数えに入らない行（答えの無い行・取り下げ の問いの行・反映先が 確定した勤怠 でない行）と、聞いた月より前の月は
            # 止めない（1 行で全部の月を止めない・数えない答えで会社の締めを止めない）
            if (f.鍵 in 答えた鍵 and q.状態 != 取り下げ and 月の形(q.聞いた支給月) <= 月
                    and _確定した勤怠の先か(f.反映先.strip())):
                raise ValueError(f"振り分け {f.鍵} の 効く月 {f.効く月!r} が月と読めない＝どの月で数えるか決まらない"
                                 "（書くのはパックだけ＝人が書き換えた字は読まない）")
            continue
        if not 月 or _振り分けが月に効く(f, 月, 鍵の問い, 答えの在る振り):
            振り先.setdefault(f.鍵, []).append(反映先の台帳.get(f.反映先.strip(), f.反映先.strip()))
    効かない, 持ち主なし = [], []
    for a in 今の表.答えたち:
        if a.鍵 not in 鍵の問い:
            持ち主なし.append(a.鍵)
        elif 鍵の問い[a.鍵].状態 == 取り下げ:
            continue   # 取り下げた問いの答えは効かせない物＝効いていない答えに数えない
        elif (a.鍵 in 振り先 or (a.鍵 in この鍵 and a.鍵 not in 振りの在る鍵)) and f"問い:{a.鍵}" not in 効いた and (
                any(_確定した勤怠の先か(x) for x in 振り先.get(a.鍵, [])) or a.鍵 not in 振りの在る鍵):
            効かない.append(a.鍵)   # マスタ・ルールへ反映した答えは 直した訳 に載らない＝数えない
    空 = [q.鍵 for _, q in この if q.状態 == 聞いている and 前提の空の外(q.鍵, q.前提)]
    out = {"聞き直し": 聞き直し, "効いていない答え": list(dict.fromkeys(効かない)), "前提の空": 空,
           "問いの無い答え": list(dict.fromkeys(持ち主なし)), "断った": 断った数(顧客ID, 支給月)}
    return {**out, "数": {k: len(out[k]) for k in ("聞き直し", "効いていない答え", "前提の空")}}


def 出し直す問いたち(今の表: 表, 顧客ID: str) -> list[問い]:
    """顧客ID の会社のまだ答えの無い問い（状態 まだ聞いていない・聞いている＝`開いた状態`）＝確認ページに出し直す（載せる）問い。
    答えた・取り下げ は入らない。"""
    return [q for q in 今の表.問いたち if q.状態 in 開いた状態 and _社字(q.顧客ID) == _社字(顧客ID)]


_月ごとの字 = {True: "毎月", False: "一度", None: ""}   # 1_問い の列 月ごと の字（型.json の選べる値）


def _問いの決まりの外(今の表: 表 | None, 顧客ID: str, 聞いた支給月, 文, 鍵, 月ごと: bool | None, *, 確認範囲=None, 仕事="") -> list[str]:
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
    if not 外:
        前 = 答え済みの同じ問い(今の表, 顧客ID, 文, 聞いた支給月, 月ごと is True, 確認範囲=確認範囲, 仕事=仕事)
        if 前 is not None and 月ごと is None and 月の形(前.聞いた支給月) != 月の形(聞いた支給月):
            外.append(f"同じ文の問い {前.鍵} は {前.聞いた支給月 or '月が空'} に答えが在る＝毎月聞く問いか読めない。"
                     "設問が返した問いの行を 問いの行 に渡す（行の 月ごと が毎月の問いか決める。毎月の問いでなければ"
                     "前の答えで閉じる＝また聞かない）")
        elif 前 is not None:
            外.append(f"同じ文の問い {前.鍵}（{前.聞いた支給月 or '月が空'}に聞いた）は答えが在る＝また聞かない"
                     "（前の答えで閉じる＝設問.閉じる。答えが合わなくなったなら、前の問いを 取り下げる で外してから聞く）")
    if not 外 and (前 := 答え済みの人日項目(今の表, 顧客ID, 聞いた支給月, 確認範囲, 月ごと is True,
                                                     仕事=仕事)) is not None:
        外.append(f"同じ人・日・項目（{_範囲の名(前[1])}）は問い {前[0].鍵} の答えが 2_答え に在る＝答えが在る事は問いにしない"
                 "（受け付けずに返す＝その答えを読んで決める。答えが合わなくなったなら、前の問いを 取り下げる で外してから聞く）")
    if 鍵 is not None:
        k = _字(鍵).strip()
        if not k:
            外.append("問いの鍵が空（渡すなら確認ページに出した問いの鍵を渡す）")
        elif any(x.鍵 == k for x in (今の表.問いたち if 今の表 else [])):
            外.append(f"問いの鍵 {k} は既に 問い のタブに在る（同じ鍵で 2 つ足さない）")
    return 外


def 月に効く問いか(q, 月) -> bool:
    """問い q（`問い` か、列 聞いた支給月・月ごと を持つ行の dict）が支給月 月 に効くか＝その月の問いとして数えるかの正本の 1 か所。
    どの問いも対象の月＝聞いた支給月 を持つ。月ごと が「一度」（会社の決まり＝月をまたいで閉じる）は聞いた月とその先の月に効く。
    「毎月」と空（前の版で足した問い・本番の 1_問い の列 月ごと は空が多い）は聞いた月だけに効く＝答え済みの問いを次の月へ持ち越さない。
    ただし空でまだ答えの無い（状態 聞いている）問いは先の月にも数える（開いた問いを月が変わっただけで隠さず、適用先未確認で止める）。
    聞いた支給月・月 が読めない時と、月ごと が知らない字の時は ValueError（対象の月の無い問いを数えず止める）。"""
    get = q.get if isinstance(q, dict) else (lambda k, d="": getattr(q, k, d))
    聞いた = 口.支給月の字.そろえる(_字(get("聞いた支給月", "")).strip(), "中") if _字(get("聞いた支給月", "")).strip() else ""
    m = 口.支給月の字.そろえる(_字(月).strip(), "中") if _字(月).strip() else ""
    鍵 = get("鍵", "") or get("問いの番号", "")
    if not 聞いた:
        raise ValueError(f"問い {鍵} の 聞いた支給月 {get('聞いた支給月', '')!r} が読めない（対象の月の無い問いは数えない）")
    if not m:
        raise ValueError(f"支給月 {月!r} が読めない")
    字 = _字(get("月ごと", "")).strip()
    if 字 not in _月ごとの字.values():
        raise ValueError(f"問い {鍵} の 月ごと {字!r} は {'・'.join(repr(v) for v in _月ごとの字.values())} のどれか")
    if 字 == _月ごとの字[None] and _字(get("状態", "")).strip() in 開いた状態:
        return 聞いた <= m
    return 聞いた <= m if 字 == _月ごとの字[False] else 聞いた == m


def _問いの月ごと(q: 問い) -> bool | None:
    """1_問い の列 月ごと（問いを足す が設問の問いの行から書いた字）を読む。空＝前の版で足した問い＝None。知らない字は ValueError。"""
    for k, v in _月ごとの字.items():
        if _字(q.月ごと).strip() == v:
            return k
    raise ValueError(f"問い {q.鍵} の 月ごと {q.月ごと!r} は {'・'.join(repr(v) for v in _月ごとの字.values())} のどれか"
                     "（書くのはパックだけ＝人が書き換えた字は読まない）")


# --- 確認ページへ渡す問いの行（型.json の 問いの行＝シートのタブではない） ---------------------------------------------

def 問いの行の列名() -> list[str]:
    """問いの行の列の名の並び（正本は 型.json の 問いの行）。"""
    return [c["名"] for c in 口.型()["問いの行"]["列"]]


def 問いの行(**値) -> dict:
    """確認ページへ渡す問いの 1 行（型.json の 問いの行 の列）を組む 1 か所（設問・始める・有給が呼ぶ）。列の外の鍵は拒む。
    渡さない・空の列は空（見当・見当の拠り所 の列は無い＝値が足りなければ計算せず問いで止める）。問いの鍵 は空を拒む（1_問い の鍵＝`鍵たちを振る` で振る）。
    支給月 は読める月だけ（共通・空は ValueError＝効く月は 3_振り分け）。"""
    見 = 問いの行の列名()
    外 = [k for k in 値 if k not in 見]
    if 外:
        raise ValueError(f"問いの行に無い列: {外}（問いの記録は 1_問い・答えは 2_答え・効く月は 3_振り分け が持つ）")
    行 = {k: ("" if 値.get(k) is None else 値[k]) for k in 見}
    if not _字(行["問いの鍵"]).strip():
        raise ValueError("問いの鍵 が空（質問と回答.鍵たちを振る で 1_問い の鍵を振って渡す）")
    URLの無い文(行.get("質問", ""), "問いの行の 質問")
    if 口.支給月の字.そろえる(行["支給月"], "中") is None:
        raise ValueError(f"支給月 {行['支給月']!r} から年月が読めない（共通 などは書かない＝効く月は 3_振り分け が持つ）")
    return 行


def _状態を書く(q: 問い, 状態: str) -> list[dict]:
    """問いの 状態 を書く手順（読んだ表の行が要る）。呼ぶのは 取り下げる・取り下げを戻す と答えの道（答えを振り分ける・答えを原本へ入れる）だけ
    ＝答えの無いまま 答えた を書く道を外に出さない。書く前に q.行 が今も読んだ問いの行か（問いの鍵・顧客ID・読んだ時の 状態）を
    `前の行` で照らす＝読んでから当てるまでに 1_問い の行が並び替わった・人が直した時は、別の問いを閉じずに 1 つも書かず止まる。"""
    if q.行 is None:
        raise ValueError(f"問い {q.鍵} の行が分からない（表から読んだ問いを渡す）")
    前の行 = _読んだ問いの行のままか(q)
    証 = [_行の証("問い", [q.鍵, q.顧客ID, 状態])]
    return [dict(x, 前の行=前の行, 証=証) for x in _値を書く("問い", q.行, {"状態": 状態})]


# 状態を書く前に今も読んだ問いの行かを照らす列（問いを決める列と、書き換える前の 状態）
_問いを決める列 = ("鍵", "顧客ID", "状態")


def _読んだ問いの行のままか(q: 問い, 列たち=_問いを決める列) -> dict:
    """q.行 が今も読んだ問いの行かを照らす `前の行`（`_読んだ行のままか` の問いの形）。照らさない列は None。"""
    頭 = 見出し("問い")
    位置 = {頭.index(問いの列[k]): _字(getattr(q, k)) for k in 列たち}
    始, 終 = min(位置), max(位置)
    return {"範囲": f"{列の字(始 + 1)}{q.行}:{列の字(終 + 1)}{q.行}",
            "値": [[位置.get(c) for c in range(始, 終 + 1)]]}


_URLを外す印 = "URLを外す"   # 問いの文を直す手順 の _行の証 の終わり（_状態を書く の証と混ざらない）


def 問いの文を直す手順(今の表: 表) -> tuple[list[dict], list[tuple[str, str]]]:
    """前の版で問いの文に資料の URL を入れた問い（取り下げでない）の文を `文のURLを外す` の形に直す手順と、直せない問い
    [(問いの鍵, 訳)]。文の外した URL は 確認ページへのリンク が空の時だけその列へ書く（在れば書かない）。
    書く前に行が読んだままか（問いの鍵・顧客ID・状態・問いの文・確認ページへのリンク）を `前の行` で照らす。書いた後の照らし
    （`_在る行の書き換えの外`）は 文のURLを外す と同じ値で、この手順の証（`_行の証`）が在る時だけ通す＝手で組んだ 値を書く で
    問いの文を書き換える道を作らない。道具/古い問いの文を直す.py だけが使う。"""
    手順, 直せない = [], []
    for q in 今の表.問いたち:
        if q.状態 == 取り下げ or not _URL.search(_字(q.文)):
            continue
        if q.行 is None:
            直せない.append((q.鍵, "行が分からない（表から読んだ問いを渡す）"))
            continue
        try:
            文, リンク = 文のURLを外す(q.文, q.リンク)
        except ValueError as e:
            直せない.append((q.鍵, str(e)))
            continue
        書く = {"文": 文} | ({"リンク": リンク} if リンク != _字(q.リンク).strip() else {})
        前の行 = _読んだ問いの行のままか(q, ("鍵", "顧客ID", "状態", "文", "リンク"))
        証 = [_行の証("問い", [q.鍵, q.顧客ID, 文, リンク, _URLを外す印])]
        手順 += [dict(x, 前の行=前の行, 証=証) for x in _値を書く("問い", q.行, {問いの列[k]: v for k, v in 書く.items()})]
    return 手順, 直せない


def _文のURLを外した書き換えか(前: dict, 後: dict, 証たち: set) -> bool:
    """在る問いの行の 問いの文・確認ページへのリンク だけを書き換え、書いた後が `文のURLを外す`（前の文・前のリンク）と同じで、
    `問いの文を直す手順` の印が手順に在る時だけ True。"""
    よい = (問いの列["文"], 問いの列["リンク"])
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    if 問いの列["文"] not in 変わった or any(k not in よい for k in 変わった):
        return False
    try:
        正 = 文のURLを外す(前.get(問いの列["文"]), 前.get(問いの列["リンク"]))
    except ValueError:
        return False
    後の = (_字(後.get(問いの列["文"])).strip(), _字(後.get(問いの列["リンク"])).strip())
    q = {k: _字(後.get(問いの列[k])).strip() for k in ("鍵", "顧客ID")}
    return 後の == (正[0].strip(), 正[1]) and _行の証が在る(証たち, "問い", [q["鍵"], q["顧客ID"], *後の, _URLを外す印])


def 項目から決まる仕事(振り分けたち) -> str | None:
    """振り分けの行の 何を の項目（項目.json）から 1 つに決まる 仕事、決まらなければ None。
    仕事を持つ先の行（`反映先の仕事を引く` が空でない行）が 1 つ以上在り、その全部がルールのタブ（締めのルール・計算のルール）への行で、
    全部の 何を の項目の 仕事 が同じ 1 つ（`仕事たち` の値）の時だけ決まる。知らない項目・ルールのタブでない仕事を持つ先
    （確定した勤怠の日・その月だけの指示・台帳/…）が 1 つでも混じれば決まらない（推さない）。
    仕事 の列が出来る前に足した問い（仕事 が空）の 1_問い の行を移しで埋める案（道具/移し/問いの仕事.py）だけに使う
    （答えを受ける時に空の 仕事 を埋めない＝空の問いは 仕事 が足りないで止まる）。"""
    引いた = [f for f in 振り分けたち if 反映先の仕事を引く(f.反映先)]
    if not 引いた or not all(_ルールの先か(f.反映先) for f in 引いた):
        return None
    仕事 = {_項目の仕事(f.何を) for f in 引いた}
    return next(iter(仕事)) if len(仕事) == 1 and next(iter(仕事)) in 仕事たち() else None


_リンクを張り替える印 = "リンクを張り替える"   # リンクを張り替える の _行の証 の終わり（ほかの手順の証と混ざらない）


def リンクを張り替える(q: 問い, 新しいリンク: str) -> list[dict]:
    """確認ページを差し替えた時、新しいページへ持ち越す開いた問い（`開いた状態`）の 確認ページへのリンク を新しいページへ張り替え、
    状態を 聞いている にする手順（載せた＝聞いている）。答えた・取り下げ の問いは張り替えない（ValueError）。
    書く前に行が読んだまま（問いの鍵・顧客ID・状態・リンク）かを `前の行` で照らし、この手順の証を付ける＝書いた後の照らし
    （`_在る行の書き換えの外`）はこの証の在る時だけ リンク の書き換えを通す。"""
    if q.行 is None:
        raise ValueError(f"問い {q.鍵} の行が分からない（表から読んだ問いを渡す）")
    if q.状態 not in 開いた状態:
        raise ValueError(f"問い {q.鍵} は {q.状態}＝持ち越さない（張り替えるのは {'・'.join(開いた状態)} の問いだけ）")
    リンク = _字(新しいリンク).strip()
    if not リンク:
        raise ValueError(f"問い {q.鍵} の新しい確認ページへのリンクが空")
    前の行 = _読んだ問いの行のままか(q, ("鍵", "顧客ID", "状態", "リンク"))
    証 = [_行の証("問い", [q.鍵, q.顧客ID, リンク, 聞いている, _リンクを張り替える印])]
    書く = {問いの列["リンク"]: リンク, 問いの列["状態"]: 聞いている}
    return [dict(x, 前の行=前の行, 証=証) for x in _値を書く("問い", q.行, 書く)]


def _リンクを張り替えた書き換えか(前: dict, 後: dict, 証たち: set) -> bool:
    """在る問いの行の 確認ページへのリンク（と 状態 を 開いた状態→聞いている）だけを書き換え、`リンクを張り替える` の証が在る時だけ True。"""
    よい = (問いの列["リンク"], 問いの列["状態"])
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    if 問いの列["リンク"] not in 変わった or any(k not in よい for k in 変わった):
        return False
    if _字(前.get(問いの列["状態"])).strip() not in 開いた状態:
        return False
    q = {k: _字(後.get(問いの列[k])).strip() for k in ("鍵", "顧客ID", "リンク", "状態")}
    return bool(q["リンク"]) and q["状態"] == 聞いている and _行の証が在る(
        証たち, "問い", [q["鍵"], q["顧客ID"], q["リンク"], 聞いている, _リンクを張り替える印])


def 取り下げる(q: 問い) -> list[dict]:
    """問いを取り下げる手順＝状態を 取り下げ にする（答えの文に印を書かない）。"""
    return _状態を書く(q, 取り下げ)


def 取り下げを戻す(q: 問い) -> list[dict]:
    """取り下げた問いを開いた問いへ戻す手順（2026-12-04・取り下げた版の答えが戻らない事故の口）。状態が 取り下げ の問いだけを
    受け、確認ページへのリンクが在れば 聞いている・無ければ まだ聞いていない に戻す（`問いを足す` の決め方と同じ）。
    戻した後は貼り戻しがその問いへの答えを入れる。戻してよいか（二重に聞かないか・訳）は `月次/問いの取り下げ.py` の口 戻す が照らす。"""
    if q.状態 != 取り下げ:
        raise ValueError(f"問い {q.鍵} の状態は {q.状態}＝取り下げ の問いだけを戻す")
    return _状態を書く(q, 聞いている if _字(q.リンク).strip() else まだ聞いていない)


def 振り分けを書く(振り分けたち: list[振り分け], 問いたち: list[問い] | None = None,
                在る振り分けたち: list[振り分け] | None = None) -> list[dict]:
    """答えから決めた振り分けの行を足す手順。反映済み・反映した日・選択肢はいつも空で書く（済 は `反映済みを照らして書く`
    だけが書く・候補の行は `_問いを書く` だけが書く）。値の要る先で値の空の行（`_値が補足から決まる`）は書けない＝ValueError
    （書き戻しが拒んで 済 にならない行を出さない）。待ちの行と見出しの無い答えの値の行も書けない（照らしの正本は
    `_答えの振り分けの外`＝書く手順を当てる の照らしと同じ訳で止まる・待ちの行は `聞き直す` が書く）。
    反映先が 4 つ（仕事を持つ先）の行は、同じ 顧客ID・鍵 の問い（問いたち）の 仕事 と合う物だけ書く（`問いの仕事の外`・
    問いが無い・仕事が空なら止める）。書く行には証（`_仕事の行の証`）を付け、書く手順を当てる の照らしは証の無い行を止める
    ＝手で組んだ 行を足す が問いの仕事を飛ばして 4 つの先へ書けない。
    前の行 を持つ行（取り消し・書き直し）は、在る振り分けたち（今の 3_振り分け の候補でない行・効かない行も）と足す行の全部を
    読む側と同じ `_前の行の外` で照らし、読めなくなる行は書かない（同じ行を 2 度指す・済の行を指す・取り消しの行を指す・
    反映先を変える 等）。在る行を渡さない時も、足す行どうしの決まり（2 度指す 等）は照らす。"""
    振り分けたち = [行で受ける("振り分け", f) for f in 振り分けたち]
    外 = _答えの振り分けの外(振り分けたち) + 問いの仕事の外(問いたち, 振り分けたち)
    if 外:
        raise ValueError(外[0])
    for f in 振り分けたち:
        q = next((q for q in 問いたち or () if q.鍵 == f.鍵 and _社字(q.顧客ID) == _社字(f.顧客ID)), None)
        if q and q.確認範囲:
            if not f.原本リンク:
                raise ValueError("確認範囲のある実振り分けには受領原本へのリンクが要る")
            if f.反映先 != 反映しない and not f.効く月:
                raise ValueError("実振り分けの効く月を受領時に確定する（実行月で補わない）")
            if not f.適用する確認範囲:
                raise ValueError("実振り分けには当該原本から確定した 適用する確認範囲 が要る（受領の振り分けで確定する）")
            if not 振り分けの確認範囲(f, q):
                raise ValueError("実振り分けの対象・項目・日付が確認範囲を一意に指さない")
    行たち = [replace(f, 反映済み=False, 反映した日="", 選択肢="") for f in 振り分けたち]
    if not 行たち:
        return []
    if any(f.前の行 for f in 行たち):
        在る = [f for f in 在る振り分けたち or () if not f.選択肢]
        外 = _前の行の外([*在る, *行たち]) if 在る振り分けたち is not None else _前の行どうしの外(行たち)
        if 外:
            raise ValueError(外[0])
    証 = [_仕事の行の証(f, _問いの仕事(問いたち, f.顧客ID, f.鍵)[0]) for f in 行たち if 反映先の仕事を引く(f.反映先)]
    足す = _行を足す("振り分け", [_行の値("振り分け", f) for f in 行たち])
    return [dict(足す, 証=証) if 証 else 足す]


def _前の行どうしの外(行たち) -> list[str]:
    """在る行を受けない時に、足す行どうしで決まる外（前の行 が読めない・同じ行を 2 度指す・足す行の取り消しの行を指す）。"""
    外, 指された = [], {}
    for f in 行たち:
        if not f.前の行:
            continue
        try:
            する, 指す = _前の行を読む(f)
        except ValueError as e:
            return [str(e)]
        if 指す in 指された:
            return [f"{Driveのタブ('振り分け')} の同じ行を 2 つの行が取り消す・書き直す（{_どの行(指された[指す]).strip()}・"
                    f"{_どの行(f).strip()}）。どちらが効くか決めず止める"]
        指された[指す] = f
    取り消し = {振り分けの指紋(f) for f in 行たち if f.前の行 and _前の行を読む(f)[0] == "取り消す"}
    for f in 行たち:
        if f.前の行 and _前の行を読む(f)[1] in 取り消し:
            外.append(f"{Driveのタブ('振り分け')} の{_どの行(f)}が取り消しの行を指す（取り消しの行は取り消せない）")
    return 外


def _仕事の値(f, 仕事) -> list:
    return _行の値("振り分け", replace(f, 反映済み=False, 反映した日="", 選択肢="")) + [_字(仕事).strip()]


def _仕事の行の証(f, 仕事) -> str:
    """`振り分けを書く` が問いの 仕事 で `仕事と反映先の外` を通して書く 4 つの先の行に付ける証（行と 仕事 を結ぶ。
    `_行の証`＝`_書く口の証` の 1 か所で組む）。書いた後の照らしは証の 仕事 で同じ `仕事と反映先の外` を通し直す。"""
    return _行の証("振り分け/問いの仕事", _仕事の値(f, 仕事))


def _待ちの行の値(f) -> list:
    """待ちの行の証に入れる値（行を決める列と 待ちへ の字）。f は 振り分け か 列の名→字 の dict。"""
    return [(f.get(k) if isinstance(f, dict) else getattr(f, k)) for k in _行を決める列] + [_待ちへの印]


def _待ちの行の証(f) -> str:
    """`聞き直す`（`_待ちの振り分け`）が書く待ちの行に付ける証（`_行の証`＝`_書く口の証` の 1 か所で組む）。"""
    return _行の証("振り分け", _待ちの行の値(f))


def _答えの振り分けの外(振り分けたち: list[振り分け], 証たち=()) -> list[str]:
    """答えから決めた振り分けの行（選択肢の空の行）を書いてよいかの照らしの正本 → 書けない訳の並び（類ごとに 1 つ・空なら書ける）。
    `振り分けを書く` と 書く手順を当てる の照らし（`書いた後の表の外の訳`＝手で組んだ 行を足す）が同じこれで拒む＝道で照らしが割れない。
    待ちの行（反映先 事務所待ち）は `聞き直す` の印（`_待ちの行の証`）が 証たち に在る行だけ通す
    （振り分けを書く は印を持たない＝いつも止まる）。見出しの無い答え（分からない・その他）を値にした行はどの道でも書かない。"""
    外 = []
    証たち = set(証たち or ())
    待ちの = [f for f in 振り分けたち if 待ちか(f) and not _行の証が在る(証たち, "振り分け", _待ちの行の値(f))]
    if 待ちの:
        外.append(f"反映先「{'・'.join(待ちの反映先たち)}」の行は `聞き直す` が次の問いの鍵を値にして書く（ほかの道では書かない）: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}" for f in 待ちの))
    開いた = [f for f in 振り分けたち if _字(f.値).strip() in 開いたままの見出し]
    if 開いた:
        外.append(f"見出しの無い答え（{'・'.join(開いたままの見出し)}）は値として書かない（書き戻せない値が残る）。"
                 "`聞き直す` で次の問いを足し、振り分けを待ちの行にする: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}「{f.値}」" for f in 開いた))
    空 = [f for f in 振り分けたち if _値が補足から決まる(f)]
    if 空:
        外.append("値の要る先で値が空の振り分けは書けない（値を補足から決めて渡す）: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}" for f in 空))
    列の外 = [(f, t) for f in 振り分けたち if (t := マスタの列の外の訳(f.反映先, f.何を))]
    if 列の外:
        外.append("今のマスタに無いタブ・列を指す振り分けは書けない（反映先と何をは今のマスタの見出しの列を指す）: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}: {t}" for f, t in 列の外))
    鍵の外 = [(f, t) for f in 振り分けたち if (t := 振り分けの鍵の訳(f))]
    if 鍵の外:
        外.append("顧客ID・対象（社員ID）・効く月 が鍵の列の形で読めない振り分けは書けない: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}: {t}" for f, t in 鍵の外))
    形の外 = [(f, t) for f in 振り分けたち if (t := 振り分けの形の訳(f))]
    if 形の外:
        外.append("設定の形で読めない値の振り分けは書けない（答えの文でなく、その列の形の値＝日付・数・選択肢を書く）: "
                 + "、".join(f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}「{f.値}」: {t}" for f, t in 形の外))
    return 外


def 振り分けの鍵の訳(f) -> str:
    """振り分けの行の鍵の列（顧客ID・対象＝会社 か 社員ID・効く月）が形で読めなければ訳・読めれば ""。
    形の正本は 芯/設定.鍵の列で読めない訳 の 1 か所（書く口 `振り分けを書く` と書き戻しの口が同じこれで拒む＝
    読めない効く月を支給月と読み替えて書かない）。"""
    from 芯 import 設定 as 芯の設定
    f = 行で受ける("振り分け", f)
    対象 = _字(f.対象).strip()
    for 列, v, 空でよい in (("顧客ID", f.顧客ID, False), ("社員ID", "" if 対象 in ("", "会社") else f.対象, True),
                       ("効く月", f.効く月, True)):
        if t := 芯の設定.鍵の列で読めない訳(列, v, 空でよい=空でよい):
            return t
    return ""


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


def _英字を値として読む列か(f: 振り分け) -> bool:
    """マスタの既存の型が参照IDか1行の字と決めた列だけ、英字を選択肢記号と読まない。"""
    from 芯 import 設定 as 芯の設定
    片 = [p.strip() for p in _字(f.反映先).split("/")]
    if len(片) < 2 or 片[0] != 口.Driveの名("マスタ"):
        return False
    型の, _ = _マスタのタブ({}, 片[1])
    if 型の is None:
        return False
    名 = _設定の内の名(_字(f.何を).strip() or "/".join(片[2:]).strip())
    return bool(口.列の指す段の表(型の["タブ"], 名) or 芯の設定.鍵の列の形.get(名) == "1行の字")


def _構造の値として読めるか(項目: str, 値) -> bool:
    """既存の型と読み手が受ける構造値だけ、原文の括弧・結論として読み直さない。"""
    名 = _設定の内の名(項目)
    if 設定の形の訳(名, 値):
        return False
    return isinstance(_設問().段.セルを読む(名, 値), (dict, list))


def マスタの列の外の訳(反映先: str, 何を: str = "") -> str:
    """反映先 `マスタ/<タブ>[/<列>]`（と 何を）が今のマスタの型に無いタブか、段の表（社員・勤務の型）の型に無い列を指せば訳・在れば ""。
    列は型.json の見出し（内の名と Drive の列の名）の 1 つの正本で照らす（前の列名が残った振り分けを書かない・読む時は形の崩れで止める）。
    会社のタブは会社の事実（支払.締め日・支払.支給日）と製品の行だけ＝ほかの項目.json の項目を指せば訳（ルールのタブの行へ）。
    マスタの外の先（反映しない・台帳・md）は ""。"""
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
    ほかの先（反映しない・台帳・md）と値の空の行は "" （値の空は `_値が補足から決まる` が止める）。"""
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
    """名（何を か列の名）が 項目.json の 値の形 選べる値 の項目なら、選択肢 の並びに無い値の訳（型の口.選べる値の外 が正本）。
    項目でない名・ほかの値の形・空の値は ""。"""
    if not _字(値).strip():
        return ""
    from 芯 import 設定 as 芯の設定
    名たち = {it["項目"] for it in 口.項目たち()}
    for n in dict.fromkeys((_字(名).strip(), _設定の内の名(名))):
        if n in 名たち:
            if (芯の設定.名を確かめる(n) or {}).get("形") == "JSON":   # 芯の読み手が JSON で読む項目（法の線.承知）は芯の形が正本
                return ""   # 芯の読み手が選べる値で読むまでは選べる値で止めない（止めると今の道の値が書けない）
            return 口.選べる値の外(n, 値)
    return ""


def _候補の振り分けの外(振り分けたち: list[振り分け]) -> list[str]:
    """答えが来る前の候補の行（選択肢の空でない行）を書いてよいかの照らしの正本 → 書けない訳の並び（空なら書ける）。
    値の形だけを照らす（値の空は選んだ時に補足から決まる＝`_値が補足から決まる`。選んだ候補は 振り分けを書く が全部照らす）。
    `問いを足す` と 書く手順を当てる の照らし（`書いた後の表の外の訳`）が同じこれで拒む。"""
    形の外 = [(f, t) for f in 振り分けたち if (t := 振り分けの形の訳(f))]
    if not 形の外:
        return []
    return ["選択肢の振り分けに設定の形で読めない値が在る: "
            + "、".join(f"「{f.選択肢}」{f.反映先}/{f.何を}「{f.値}」: {t}" for f, t in 形の外)]


# --- 書いた後の表の照らし（書く手順を当てる が全部の手順を手元の写しへ当てた後に呼ぶ） ------------------------------------------
# 振り分けを書く・_問いを書く・_状態を書く・反映済みを照らして書く を通らずに組んだ 行を足す・値を書く も、手順ごとでなく
# 書いた後の表の姿で、書く口と同じ照らしの正本（_問いの決まりの外・_答えの振り分けの外・_候補の振り分けの外・
# マスタへ書く行の外の訳）に通す＝手順の分け方・並べ方・空の表によって形の外の値が入らない。

_振り分けの書き換えてよい列 = ("反映済み", "反映した日")   # 在る振り分けの行で書いてよいのは 反映済みを照らして書く の 2 列だけ
_待ちへの書き換えてよい列 = ("反映先", "値")   # 聞き直す が在る行を待ちの行にする 2 列（`_待ちの振り分け` の印つきだけ）
_待ちへの印 = "待ちへ"
_問いの書き換えてよい列 = ("状態",)                    # 在る問いの行で書いてよいのは _状態を書く の 1 列だけ
# （仕事 は書き換えない＝空でも値でも。空の 仕事 は移し〔道具/移し/問いの仕事.py〕が埋める）
_月ごとの読み = {v: k for k, v in _月ごとの字.items()}


def _反映済みか(v) -> bool:
    """反映済み の値が済か: True か「済」の 1 字だけが済（ほかの字は全部まだ）。読む口・行で受ける・_済の行か がこの 1 つで決める
    （真偽で受けても表の字で受けても同じ答え＝「まだ」「未」の字を、選ぶ側はまだ・照らす側は済と読み分けない）。"""
    return v is True or _字(v).strip() == 済


def _済の行か(反映済み, 反映した日) -> bool:
    """振り分けの行が済か（反映済みが済か、反映した日が在る）。足す行の照らし・聞き直す が待ちにする行の選び・
    待ちへの書き換えの照らしが、この 1 つで決める（選ぶ側と照らす側がずれて、組んでから止まる回り道を作らない）。
    反映済み は 振り分け の真偽か、表から読んだ字（どちらも `_反映済みか`）。"""
    return _反映済みか(反映済み) or bool(_字(反映した日).strip())


def _振り分けの行の外(d: dict, 証たち=()) -> list[str]:
    try:
        f = 行で受ける("振り分け", d)
    except ValueError as e:
        return [str(e)]
    if _済の行か(f.反映済み, f.反映した日):
        return [f"足す振り分けの行の 反映済み・反映した日 は空で書く（済 は 反映済みを照らして書く が実物と照らして書く）: {f.鍵}/{f.反映先}"]
    if _字(f.選択肢).strip():
        return _候補の振り分けの外([f])
    外 = _答えの振り分けの外([f], 証たち)
    if 反映先の仕事を引く(f.反映先):   # 証の 仕事（振り分けを書く が問いから引いた物）で同じ `仕事と反映先の外` を通す
        仕事 = next((w for w in 仕事たち() if _行の証が在る(証たち, "振り分け/問いの仕事", _仕事の値(f, w))), None)
        if 仕事 is None:
            外.append(f"反映先「{f.反映先}」の行は `振り分けを書く` が問いの 仕事 と照らして書く（ほかの道では書かない）: "
                     f"{f.鍵}/{f.対象}/{f.反映先}/{f.何を}")
        else:
            外 += 仕事と反映先の外(仕事, [f], f.鍵)
    return 外


def _格子の字(格子) -> list[list[str]]:
    out = [[_字(v) for v in (r or [])] for r in (格子 or [])]
    for r in out:
        while r and not r[-1].strip():
            r.pop()
    while out and not out[-1]:
        out.pop()
    return out


def _要る列の外(名: str, 頭, 要る: tuple[str, str] | None) -> list[str]:
    欠け = 口.要る列の欠け(*要る, 頭) if 要る else []
    欠け = [口.列の名たち(要る[0], c)[-1] for c in 欠け]   # 人が Drive で見る名（読み替える列は Drive の名）
    return [f"{名}に要る列 {'・'.join(欠け)} が無い（書かない・読まない＝人が Drive で見出しに列を起こしてから打ち直す）"] \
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
                + "（人が Drive で見出しを型の名に直してから打ち直す）"]
    return _要る列の外(f"{名} の在る表の見出し", 頭, 要る)


def _見出しの外(名: str, 前, 後, h: int, 型たち: list[list[str]] | None, 要る: tuple[str, str] | None = None) -> list[str]:
    """見出しの行（0..h）は書き換えない。見出しの並びは `_頭の外` で照らす（書く口と同じ正本）。"""
    if any(any(c.strip() for c in r) for r in 前):
        if any(not _同じ行(前[i] if i < len(前) else [], 後[i] if i < len(後) else []) for i in range(h + 1)):
            return [f"{名} の見出しの行は書き換えない"]
        if 型たち is None:
            return []
        return _頭の外(名, _詰めた頭(前[h] if h < len(前) else []), 型たち, 要る, 空=False)
    if not 後 or 型たち is None:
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
    古い行番号へ書く）のどれも、行の位置に頼らず鍵ごとの数で照らす。前から在る同じ鍵の行（数が増えない）は止めない。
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
    頭 = [c.strip() for c in 後[h]] if h < len(後) else []
    前の, 後の = 数え(前), 数え(後)
    外 = []
    for k, ns in 後の.items():
        if len(ns) <= 1 or len(ns) <= len(前の.get(k, ())):
            continue
        行たち = [後[n - 1] for n in ns]
        列たち = list(鍵の名(行たち[0])) if 鍵の名 else []
        名 = "・".join(列たち) if 列たち else "行の全部の列"
        頭字 = f"{どこ} の {'・'.join(map(str, ns))} 行目: 同じ鍵（{名}）の行が {len(ns)} 行になる（書く前は {len(前の.get(k, ()))} 行）"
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
    内 = {v: k for k, v in 外へ.items()}
    内の頭 = [内.get(c.strip(), c.strip()) for c in 頭]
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
    見出しの型たち＝見出しとして受ける並び（1 つ目が Drive の見出し＝空の表へ書く見出し・2 つ目が内の名）。"""
    if 名 == ファイル():
        役 = _タブの役(タブ)
        return None if 役 is None else (Driveのタブ(役), シート, 役, 見出し(役), [口.Driveの見出し(シート, 役), 見出し(役)])
    別の本 = {t["本"]: t["タブ"] for t in 口.シートの型("マスタ")["タブ"] if t.get("本")}   # マスタのタブで別の本に在る物（変更の記録）
    if 名 in (口.Driveの名("マスタ"), 口.名("マスタ")) or 名 in 別の本:   # Drive の名でも内の名でも同じマスタ
        型の, _ = _マスタのタブ({}, タブ)
        if 型の is None or (名 in 別の本) != bool(型の.get("本")) or (名 in 別の本 and 別の本[名] != 型の["タブ"]):
            return None
        内 = [c["名"] for c in 口.タブの列(型の)]
        換 = 口.Driveの列の読み替え(口.名("マスタ"))
        return (f"{名}「{タブ}」", 口.名("マスタ"), 型の["タブ"], 内, [[換.get(c, c) for c in 内], 内])
    for s in 口.型()["シート"]:
        役 = s.get("役")
        if 役 in ("質問と回答", "マスタ", "台帳") or 名 not in (口.Driveの名(役), 口.名(役)):
            continue
        t = next((t for t in s["タブ"] if t.get("形") == "表" and タブ in (t["タブ"], t.get("名"))), None)
        if t is None:
            return None
        シ = s["シート"]
        内 = 口.見出し(シ, t["タブ"])
        return (f"{名}「{タブ}」", シ, t["タブ"], 内, [口.Driveの見出し(シ, t["タブ"]), 内])
    return None


def 足す行を置く(名: str, タブ: str, 後, 行たち: list) -> list[list[str]]:
    """行を足す の行たち → 表 後（今の姿）の終わりへ足す行（字の格子）。書く行は名の行 {列の名: 値}（内の名・Drive の名の
    どちらでも）だけ＝位置の並び（list）の行は訳を言って ValueError（並びの違う見出しへ位置で入るのを入口で塞ぐ）。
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
            raise ValueError(f"{名}「{タブ}」は型の無い表で、空の表へは足さない（見出しを照らす型が無い＝人が Drive で見出しを"
                             "起こしてから打ち直す）")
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
    別名 = {n: c for c in 内 for n in 口.列の名たち(シ, c)}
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
            位置.setdefault(別名[c], j)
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
                                     "人が Drive で見出しに型の列を起こしてから打ち直す）")
                continue
            行[位置[c]] = 字(v)
        out.append(行)
    return out


def 足す行の鍵(名: str, タブ: str, 格子) -> tuple | None:
    """共有の表へ行を足す時、2 つの窓が同時に足した行を揃える鍵（drive口.鍵で足す へ渡す）→ (鍵の関数, 見出しの行の数)。
    鍵の正本は 書いた後の表の外の訳 の 同じ鍵の行の外 と同じ: 管理表＝管理表.行の鍵・マスタ＝_マスタの行の鍵・
    質問と回答の 1_問い・3_振り分け とほかの file（台帳など）＝行の全部の列（鍵の関数 None）。
    質問と回答のほかのタブ（2_答え＝原文のまま置く・同じ字の答えも 2 つ在ってよい）は None＝揃えずにそのまま足す。"""
    g = _格子の字(格子)
    if 名 == ファイル():
        役 = _タブの役(タブ)
        if 役 not in ("問い", "振り分け"):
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
    """質問と回答（1_問い・3_振り分け）かマスタのタブを、書く前の姿 前 と全部の手順を当てた後の姿 後（どちらも格子）で照らす
    → 形の外の訳の並び（空なら書いてよい）。質問と回答のほかのタブ（2_答え＝原文のまま置く）は []。ほかの file（管理表・台帳など）は
    同じ鍵の行が増えたかだけ照らす（管理表は型.json の鍵＝管理表.行の鍵・型の鍵の無い表は行の全部の列）。空の表・この命令で足したタブも
    前 を空の格子にして同じ道を通す。照らしの正本は書く口と同じ 1 か所:
    - 1_問い の新しい行＝`_問いの決まりの外`（問いを足す と同じ・書く前の行と同じ命令で先に足した行の両方に照らす）。状態は
      聞いている・月ごと の付いた行は _問いを書く の証（`_行の証`）が要る。在る行は 状態
      だけ・_状態を書く の証つきで書き換えてよい。
    - 3_振り分け の新しい行＝`_振り分けの行の外`（振り分けを書く・_問いを書く と同じ）。在る行は 反映済み・反映した日 だけ・
      反映済みを照らして書く の証つきで書き換えてよい（ほかに 聞き直す の証つきで、済でない行の 反映先・値 だけを待ちの行へ書き換えてよい）。
    - マスタ＝後の姿の全部の行を `マスタへ書く行の外の訳`（行の全部の列＝会社は 項目 と 今の値 の組で照らす）。止めるのは
      この命令で変わった行（足した・書き換えた行）の外だけ。変わっていない行（ほかの会社の行・前から在る行）の外は止めずに
      `知らせ`（渡された並び）へ足す＝ほかの会社の 1 行の外れで、関係の無い会社の行が 1 行も書けなくならない（K5）。
      `知らせの問い` を渡せば、その外れをその行の会社への問いの元（設問.知らせの問いの種 が読む形・列ごとに 1 つ）にも足す
      （顧客ID の読めない行＝事務所の行は 顧客ID 空＝事務所の既定の問い・窓 13）。
      同じ鍵の行が増える・見出しの外は表の全部で止める（行の鍵は表の全部で 1 つ）。
    見出しの行は書き換えない（空の表へ書く見出しは型の見出しだけ）。見出しより広い列へは書かない。"""
    前, 後 = _格子の字(前), _格子の字(後)
    証たち = set(証たち or ())
    if 名 == ファイル():
        役 = _タブの役(タブ)
        if 役 not in ("問い", "振り分け"):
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
            今の表 = 読む({Driveのタブ("問い"): 前}) if 役 == "問い" else None
        except ValueError as e:
            return [str(e)]
        for n, p, r in _変わった行(前, 後, h):
            どこ = f"{Driveのタブ(役)} の {n} 行目"
            if len(r) > len(頭):
                外.append(f"{どこ}: 見出し {len(頭)} 列より広い行（{len(r)} 列）")
                continue
            d = dict(zip(頭, r + [""] * (len(頭) - len(r))))
            if not any(c.strip() for c in r):
                外.append(f"{どこ}: 在る行を空にしない（行を消すのは人が Drive で）")
            elif p is None and 役 == "振り分け":
                外 += [f"{どこ}: {t}" for t in _振り分けの行の外(d, 証たち)]
            elif p is None:
                外 += [f"{どこ}: {t}" for t in _新しい問いの行の外(今の表, d, 証たち)]
            else:
                q = dict(zip(頭, p + [""] * (len(頭) - len(p))))
                外 += [f"{どこ}: {t}" for t in _在る行の書き換えの外(役, q, d, 証たち)]
        if 役 == "振り分け" and not 外:   # 書いた後の表が 読む で止まらないか（前の行 の決まりは読む側と同じ 1 つ）
            try:
                後の行 = [f for f in _タブを読む(役, 後) if not f.選択肢]
            except ValueError as e:
                return [str(e)]
            if any(f.前の行 for f in 後の行):
                外 += _前の行の外(後の行)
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
    if q.状態 not in 開いた状態:
        外.append(f"足す問いの 状態「{q.状態}」は {まだ聞いていない}・{聞いている} だけ（{答えた}・{取り下げ} は 答えの道・取り下げる で書く）")
    elif q.状態 == まだ聞いていない and _字(q.リンク).strip():
        外.append(f"確認ページへのリンクの在る問いの 状態 は {聞いている}（{まだ聞いていない} は確認ページに載せる前＝リンクが空の問い）")
    if q.月ごと not in _月ごとの読み:
        外.append(f"月ごと「{q.月ごと}」は 毎月・一度・空 のどれでもない")
    elif q.月ごと and not _行の証が在る(証たち, "問い", _行の値("問い", q)):
        外.append(_証.合わない時の文("月ごと の付いた問いの行の証"))
    外 += _問いの決まりの外(今の表, q.顧客ID, q.聞いた支給月, q.文, q.鍵, _月ごとの読み.get(q.月ごと), 確認範囲=q.確認範囲, 仕事=q.仕事)
    今の表.問いたち.append(q)   # 同じ命令で続けて足す行も、先に足した行と照らす（同じ鍵・答え済みの同じ問い）
    return 外


def _待ちへの書き換えの外(前: dict, 後: dict, 証たち: set) -> list[str] | None:
    """在る振り分けの行の 反映先・値 だけを書き換えて反映先を待ち（事務所待ち）にする書き換えの照らし
    → None＝待ちへの書き換えでない（ほかの照らしへ）／[]＝書いてよい／訳の並び＝止める。書いてよいのは、前の行が済でなく
    （反映済み・反映した日が空）、`聞き直す`（`_待ちの振り分け`）の証が手順に在る時だけ＝手で組んだ 値を書く も、正しい道で
    組んだ証の使い回しも、済の行（もう原本へ入れた答え）を待ちへ戻せない。"""
    よい = [_列["振り分け"][k] for k in _待ちへの書き換えてよい列]
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    if not 変わった or any(k not in よい for k in 変わった):
        return None
    f = {k: _字(後.get(振り分けの列[k])).strip() for k in _行を決める列}
    if f["反映先"] not in 待ちの反映先たち:
        return None
    if _済の行か(前.get(振り分けの列["反映済み"]), 前.get(振り分けの列["反映した日"])):
        return [f"振り分け {f['鍵']}/{f['対象']} は済の行（反映済み・反映した日が在る）＝待ちの行へ書き換えない"
                "（もう原本へ入れた答え。聞き直すなら済でない行だけが待ちになる）"]
    if not _行の証が在る(証たち, "振り分け", _待ちの行の値(f)):
        return [_証.合わない時の文(f"振り分け {f['鍵']}/{f['対象']} を待ちの行へ書き換える手順の証")]
    return []


def _在る行の書き換えの外(役: str, 前: dict, 後: dict, 証たち: set) -> list[str]:
    if 役 == "振り分け" and (待ち := _待ちへの書き換えの外(前, 後, 証たち)) is not None:
        return 待ち
    if 役 == "問い" and (_文のURLを外した書き換えか(前, 後, 証たち) or _リンクを張り替えた書き換えか(前, 後, 証たち)):
        return []
    変わった = [k for k in 後 if _字(前.get(k)).strip() != _字(後.get(k)).strip()]
    よい = [_列[役][k] for k in (_振り分けの書き換えてよい列 if 役 == "振り分け" else _問いの書き換えてよい列)]
    外 = [f"列「{k}」は書き換えない（答えから決めた値は "
          + ("振り分けを書く で新しい行として足す）" if 役 == "振り分け" else "確認ページ の 新しい問いを書く で新しい問いとして足す）")
          for k in 変わった if k not in よい]
    if 外:
        return 外
    if 役 == "問い":
        q = 行で受ける("問い", 後)
        if q.状態 not in 口.問いの状態たち():
            return [f"状態「{q.状態}」は {'・'.join(口.問いの状態たち())} のどれでもない"]
        if not _行の証が在る(証たち, "問い", [q.鍵, q.顧客ID, q.状態]):
            return [_証.合わない時の文(f"問い {q.鍵} の 状態 を書き換える手順の証")]
        return []
    f = {k: _字(後.get(振り分けの列[k])).strip() for k in (*_行を決める列, "反映済み", "反映した日")}
    if f["反映済み"] not in ("", 済):
        return [f"反映済み「{f['反映済み']}」は「{済}」か空だけ"]
    if not _行の証が在る(証たち, "振り分け", [f[k] for k in _行を決める列] + [f["反映済み"], f["反映した日"]]):
        return [_証.合わない時の文(f"振り分け {f['鍵']}/{f['反映先']} の 反映済み・反映した日 を書く手順の証")]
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


def 答えを振り分ける(q: 問い, 振り分けたち: list[振り分け], 今の表: 表 | None = None, *,
             チャットの答え: tuple[str, str] | None = None, 原本リンク: str = "", 効く月: str = "", 訂正元=None,
             _後の表: list | None = None) -> list[dict]:
    """答えが届いたが選んだだけでは振り分けが決まらない問い（その他・分からない・問いに無い見出し・値が補足から決まる選択肢・
    チャットの答え）を、AI が答えの字から決めた振り分けで閉じる手順＝振り分けを書く ＋ 状態を 答えた に。
    答えの行（2_答え の同じ問いの鍵）が無いまま閉じない: 今の表 にその行が在るか、チャットの答え=(文, 日) を渡す
    （その時は `チャットの答えを原本へ入れる` の手順を頭に足す＝答えの原本と答えの行を同じ手順で書く）。
    行の分からない問い（表から読んでいない問い）はここで止まる（振り分けだけ入って 聞いている のまま残る形を出さない）。
    振り分けたち が空なら閉じない（反映しない の行を 1 つ渡す＝今の設定のままで合うと確かめた答え）。
    仕事 が空の問い（仕事 の列が出来る前に足した問い）は 仕事 が足りないで止まる（ここで推して埋めない＝移しが埋める）。"""
    if q.状態 == 取り下げ:
        raise ValueError("取り下げた問いを受領・振り分けで開き直さない（有効な問いで受領する）")
    if not 振り分けたち:
        raise ValueError(f"問い {q.鍵} の振り分けが無い（今のままで合う答えは 反映先 反映しない の行を渡す）")
    受けた = [行で受ける("振り分け", f) for f in 振り分けたち]
    if 外 := 仕事と反映先の外(q.仕事, 受けた, q.鍵):
        raise ValueError(外[0])
    if チャットの答え is not None:
        文, 日 = チャットの答え
        if not _字(文).strip():
            raise ValueError(f"問い {q.鍵} のチャットの答えの文が空")
        refs = _受領の訂正元(訂正元, 効く月)
        頭 = チャットの答えを原本へ入れる(文, 日, q.鍵, 今の表=今の表, 訂正元=refs)
        原本リンク = f"{原本の置き場()}/{原本の名(日, 文)}"
        a = 答え(q.鍵, 文, 日, 原本リンク, 訂正元=refs)
        受領済 = list((今の表 or 表()).答えたち)
        if not any(x.鍵 == q.鍵 and 原本の参照(x.原本リンク) == 原本の参照(原本リンク) for x in 受領済):
            受領済.append(a)
        t = 表(list((今の表 or 表()).問いたち), 受領済, list((今の表 or 表()).振り分けたち))
    elif 今の表 is not None and any(a.鍵 == q.鍵 and _字(a.回答).strip() for a in 今の表.答えたち):
        頭 = []
        t = 今の表
        指定 = {原本の参照(x) for x in [原本リンク, *(f.原本リンク for f in 受けた)] if _字(x).strip()}
        if len(指定) > 1:
            raise ValueError("1 回の振り分けには 1 つの受領原本を渡す（部分回答は原本ごとに振り分ける）")
        候補 = [a for a in t.答えたち if a.鍵 == q.鍵 and (not 指定 or 原本の参照(a.原本リンク) in 指定)]
        原本たち = {原本の参照(a.原本リンク) for a in 候補}
        if len(原本たち) != 1 or (q.確認範囲 and not next(iter(原本たち), "")):
            raise ValueError("振り分ける受領原本を一意に指定する（回答日時・行順では選ばない）")
        if len({(a.回答, 訂正元の字(a.訂正元), a.年度) for a in 候補}) != 1:
            raise ValueError("同じ受領原本に異なる回答がある")
        if 訂正元 is not None and any(訂正元の字(a.訂正元) != 訂正元の字(訂正元) for a in 候補):
            raise ValueError("訂正元が受領記録と違う（受領原本の訂正関係を先に照合する）")
        原本リンク = 候補[0].原本リンク
    else:
        raise ValueError(f"問い {q.鍵} の答えの行（{Driveのタブ('答え')}）が無い＝答えの原本の無い振り分けは書かない"
                         "（届いた答えは 答えを原本へ入れる・チャットの答えは チャットの答え=(文, 日) で一緒に書く）")
    if チャットの答え is None:
        a = 候補[0]
    fs = [_受領の振り分け(f, q, 原本リンク, 効く月, 年度=a.年度, 回答日=a.回答日) for f in 受けた]
    fs = _まだ無い振り分け(fs, t.振り分けたち)
    後 = 表([x for x in t.問いたち if x.鍵 != q.鍵] + [q], t.答えたち, [*t.振り分けたち, *fs])
    状態 = _回答範囲の状態を書く(q, 後)
    手順 = 頭 + 振り分けを書く(fs, [q]) + 状態
    if _後の表 is not None:
        _後の表.append(後)
    return 手順


def 答えたちを振り分ける(組たち, 今の表: 表 | None = None) -> list[dict]:
    """複数の問いの答えを 1 回で振り分ける手順＝`答えを振り分ける` を問いごとに回し、手順を 1 本に繋ぐ
    （出た手順は `書く手順を当てる` へ 1 回で渡す＝読む・書く・読み戻す・月の表の同期が 1 回で済む）。
    組たち は (問い, 振り分けたち, 付け足し) の並び（付け足し は 答えを振り分ける の keyword: チャットの答え・原本リンク・効く月・訂正元）。
    前の問いで足した答え・振り分け・状態は次の問いの表に入れて回す（同じ行を二重に足さない）。同じ問いの鍵を 2 回渡さない
    （1 つの問いの部分回答を原本ごとに振り分ける時は呼び出しを分ける）。1 問でも止まれば全部止める（半分だけ書く手順を出さない）。"""
    組たち = list(組たち)
    if not 組たち:
        raise ValueError("振り分ける問いが無い")
    鍵たち = [(_社字(q.顧客ID), q.鍵) for q, *_ in 組たち]
    if len(set(鍵たち)) != len(鍵たち):
        raise ValueError("同じ問いの鍵を 1 回に 2 つ渡さない（部分回答は原本ごとに呼び出しを分ける）")
    t, 問いごと = 今の表, []
    for q, fs, *付け in 組たち:
        付け = dict(付け[0]) if 付け else {}
        if t is not None:   # 前の問いで直した行（状態・仕事）を見て決める
            q = next((x for x in t.問いたち if x.鍵 == q.鍵 and _社字(x.顧客ID) == _社字(q.顧客ID)), q)
        後 = []
        問いごと.append(答えを振り分ける(q, fs, t, _後の表=後, **付け))
        t = 後[0]
    return _同じ先の手順をまとめる(問いごと)


def _手順の先(x: dict) -> tuple:
    return x.get("する"), x.get("ファイル"), x.get("タブ"), x.get("先"), x.get("書き方")


def _同じ先の手順をまとめる(問いごと: list[list[dict]]) -> list[dict]:
    """問いごとの手順を、同じ先（する・ファイル・タブ）の手順の並びへ組み直す＝同じタブへ足す行は 1 つの 行を足す に繋ぐ
    （当てる側の読み戻しがタブごとに 1 回で済む）・同じ中身の ファイルを作る は 1 つ・値を書く は先ごとに並べて続ける
    （当てる側が続く 値を書く の照らしと読み戻しを 1 回で読む）。問いどうしは鍵が違う＝互いに頼らない。
    どの問いの中の手順の順も変えない時だけ組み直し、変わる時（問いによって先の順が違う）は問いの順のまま繋ぐ。"""
    順: list[tuple] = []
    for 手 in 問いごと:
        for x in 手:
            if _手順の先(x) not in 順:
                順.append(_手順の先(x))
    位 = {k: i for i, k in enumerate(順)}
    if any([位[_手順の先(x)] for x in 手] != sorted(位[_手順の先(x)] for x in 手) for 手 in 問いごと):
        return [x for 手 in 問いごと for x in 手]
    束: dict[tuple, list[dict]] = {k: [] for k in 順}
    for 手 in 問いごと:
        for x in 手:
            束[_手順の先(x)].append(x)
    out: list[dict] = []
    for k in 順:
        xs = 束[k]
        if k[0] == "行を足す" and all(set(x) <= {"する", "ファイル", "タブ", "値", "書き方"} for x in xs):
            out.append({**xs[0], "値": [r for x in xs for r in x["値"]]})
        elif k[0] == "ファイルを作る":
            for x in xs:
                if x not in out:
                    out.append(x)
        else:
            out += xs
    return out


def _受領の振り分け(f, q: 問い, 原本リンク: str, 効く月: str = "", *, 年度: str = "", 回答日: str = "") -> 振り分け:
    f = 行で受ける("振り分け", f)
    f = replace(f, 鍵=q.鍵, 顧客ID=f.顧客ID or q.顧客ID, 原本リンク=原本リンク, 選択肢="", 反映済み=False, 反映した日="",
                回答日=_字(回答日).strip())
    if q.確認範囲 and not f.原本リンク:
        raise ValueError("確認範囲のある回答の振り分けには受領原本が要る")
    if q.確認範囲 and f.反映先 != 反映しない and not f.効く月:
        scopes = 振り分けの確認範囲(f, q, 年度=年度)
        月たち = {s.get("効く月") or s["適用"].get("開始", "") for s in scopes
                 if s.get("効く月") or s["適用"]["単位"] in ("継続", "支給月")}
        月 = 月の形(効く月) or (next(iter(月たち)) if len(月たち) == 1 else "")
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", 月):
            raise ValueError("受領した回答の効く月が未確定（原本の開始月・受付時の未発行月を渡す。実行月で補わない）")
        f = replace(f, 効く月=月)
    if q.確認範囲 and not 振り分けの確認範囲(f, q, 年度=年度):
        raise ValueError("振り分けの対象・項目が確認範囲を一意に指さない")
    if q.確認範囲 or f.適用する確認範囲:
        範囲 = 振り分けの確認範囲(f, q, 年度=年度)
        if any(s["適用"]["単位"] in ("継続", "支給月") and s["適用"].get("開始")
               and f.効く月 and 月の形(f.効く月) < s["適用"]["開始"] for s in 範囲):
            raise ValueError("効く月が当該原本から確定した範囲より前（適用範囲の外へ書かない）")
        f = replace(f, 適用する確認範囲=確認範囲の字(範囲))
    return f


def _まだ無い振り分け(fs, 前) -> list[振り分け]:
    def 鍵(f):
        return f.鍵, 原本の参照(f.原本リンク), _社字(f.顧客ID), f.対象, f.反映先, f.何を, f.値, f.効く月, 確認範囲の字(f.適用する確認範囲)
    済んだ = {鍵(f) for f in 前 if not f.選択肢}
    out = []
    for f in fs:
        k = 鍵(f)
        if k not in 済んだ:
            out.append(f)
            済んだ.add(k)
    return out


def _回答範囲の状態を書く(q: 問い, t: 表) -> list[dict]:
    if not q.確認範囲:
        return [] if q.状態 == 答えた else _状態を書く(q, 答えた)
    要る = 確認範囲を読む(q.確認範囲)
    # 回答の充足と給与月への適用は別。確定した各期間の開始で同じ解決器を通し、過去全部への回答を要求しない。
    調べる = []
    for f in t.振り分けたち:
        if _社字(f.顧客ID) != _社字(q.顧客ID) or f.選択肢 or 待ちか(f):
            continue
        parent = next((x for x in t.問いたち if x.鍵 == f.鍵 and _社字(x.顧客ID) == _社字(q.顧客ID)), None)
        if parent is None:
            continue
        answers = [a for a in t.答えたち if a.鍵 == f.鍵 and (not f.原本リンク or 原本の参照(a.原本リンク) == 原本の参照(f.原本リンク))]
        year = answers[0].年度 if len({(a.原本リンク, a.年度) for a in answers}) == 1 else None
        for s in 振り分けの確認範囲(f, parent, 年度=year):
            if any(確認範囲が重なる(s, need) for need in 要る):
                調べる.append((s, f.効く月 or s.get("効く月", "")))
    for a in t.答えたち:
        if not any(x.鍵 == a.鍵 and _社字(x.顧客ID) == _社字(q.顧客ID) for x in t.問いたち):
            continue
        starts = {f.効く月 for f in t.振り分けたち if f.鍵 == a.鍵 and f.効く月 and
                  原本の参照(f.原本リンク) == 原本の参照(a.原本リンク)}
        for c in 訂正元を読む(a.訂正元):
            for s in c["範囲"]:
                if any(確認範囲が重なる(s, need) for need in 要る):
                    調べる.append((s, s.get("効く月") or (next(iter(starts)) if len(starts) == 1 else "")))
    rs = [採用を解く(t, q.顧客ID, q.仕事, [s], m) for s, m in 調べる or [(s, s.get("効く月", "")) for s in 要る]]
    covered = [x["範囲"] for r in rs for x in (*r["採用"], *r["起きた時"], *r["確認済み"])]
    まだ = []
    for s in 要る:
        if s["適用"]["単位"] == "継続" and not s["適用"].get("開始"):
            bases = [x for x in covered if _範囲の軸(x) == _範囲の軸(s) and x.get("場面", "") == s.get("場面", "")]
            if bases:
                continue
        内容 = [{k: v for k, v in x.items() if k != "効く月"} if not s.get("効く月") and s["適用"]["単位"] in ("日付", "年度") else x
              for x in covered]
        まだ += 確認範囲から引く([s], 内容)
    未確定 = any(not x["適用待ち"] for r in rs for x in r["未解決"])
    開 = q.状態 if q.状態 in 開いた状態 else 聞いている   # 開いたままなら今の開いた状態（まだ聞いていない も）を変えない
    状態 = 開 if まだ or 未確定 else 答えた
    return [] if 状態 == q.状態 else _状態を書く(q, 状態)


先方に確かめる = "（先方に確かめてから答える）"   # 分からない の聞き直しで文に 1 度だけ添える字


def 聞き直しの道(q: 問い, 選んだ見出し: str) -> dict | None:
    """答えが 分からない・その他（`開いたままの見出し`）で問いが閉じない時の次の道。値は置かない（振り分けを書かない）。
    返す物: {"訳", "次の問いの文", "次のリンク"}（次の問いもいつも事務所の担当者が答える）。閉じる見出しなら None。前の問いの文に URL が在れば
    `文のURLを外す` で外した文にし、次のリンク は文から外した URL だけ（前の問いの リンク は写さない＝前の問いの確認ページを
    次の問いへ渡さない。文に URL が無ければ空）。
    - 分からない: 事務所の担当者も知らない事実か決まり＝担当者がお客さんに確かめてから答える問いにする（文に 1 度だけ添え書き）。
    - その他: 担当者の書いた中身で振り分けが 1 つに決まらなかった＝事務所の担当者に、書いた中身を選択肢へ寄せて聞き直す。
    聞き直す手順は `聞き直す`（前の問いを取り下げ、次の問いを 問いを足す で足す）。"""
    見 = _字(選んだ見出し).strip()
    if 見 not in 開いたままの見出し:
        return None
    文, リンク = 文のURLを外す(q.文)   # 前の版で文に資料の URL を持った問いも、次の問いは URL の無い文で組む（前のリンクは渡さない）
    if 見 == "分からない":
        文 = 質問の字(文)
        return {"訳": f"問い {q.鍵} は事務所の担当者が 分からない と答えた＝先方に確かめてから答える",
                "次の問いの文": 文 if 文.endswith(先方に確かめる) else f"{文}{先方に確かめる}", "次のリンク": リンク}
    return {"訳": f"問い {q.鍵} は その他 の中身から振り分けが 1 つに決まらない＝選択肢を足して聞き直す",
            "次の問いの文": 文, "次のリンク": リンク}


def 聞き直す(今の表: 表, q: 問い, 選んだ見出し: str, 聞いた支給月: str, 聞いた日: str, リンク: str,
          選択肢の振り分け: dict | None = None, 鍵: str | None = None) -> dict:
    """分からない・その他で開いたままの問いを次の問いへ進める手順: 前の問いを取り下げ、`聞き直しの道` の文で問いを足し、
    前の問いの振り分けを待ちの行（事務所待ち）にする。前の問いが 答えた でも
    （見出しの無い答えの値で振り分けの行が残った問い）同じ口で直す。
    返す物: {"訳", "問い"（足した次の問い）, "振り分け"（待ちの行＝`_待ちの振り分け`）, "手順"}。閉じる見出し（選んだ選択肢）なら
    ValueError（その答えは `答えを原本へ入れる` が閉じる）。
    毎月聞く問いか は前の問い q の 1_問い の列 月ごと（問いを足す が設問の問いの行から書いた字）だけが決め、次の問いへ
    そのまま受け継ぐ＝窓は問いの行を持ち回らない（空の問い＝前の版で足した問いは `問いを足す` に問いの行を渡さない時と同じ）。
    仕事（締め・計算）も q の列 仕事 をそのまま受け継ぐ。空（列の足される前の版の問い）・選べる値の外は推さずに ValueError。"""
    道 = 聞き直しの道(q, 選んだ見出し)
    月ごと = _問いの月ごと(q)
    if 道 is None:
        raise ValueError(f"問い {q.鍵} の答え「{選んだ見出し}」は閉じる答え＝聞き直さない（答えを原本へ入れる で閉じる）")
    # 仕事 も前の問い q の 1_問い の列から受け継ぐ＝空（列の足される前の版の問い）・選べる値の外は推さずに止める
    仕事 = _仕事の字(q.仕事, f"問い {q.鍵}（前の版の問いは 仕事 の列を埋めてから聞き直す）")
    # 鍵は表の全部（取り下げる前の問いを含む）から振る＝次の問いが前の問いの鍵を使い回さない
    鍵 = 鍵 or 鍵を振る(今の表)
    残り = 表(問いたち=[x for x in 今の表.問いたち if x.鍵 != q.鍵], 答えたち=今の表.答えたち, 振り分けたち=今の表.振り分けたち)
    新, 足す = _問いを足す(残り, q.顧客ID, 聞いた支給月, 聞いた日, 道["次の問いの文"],
                         _字(リンク).strip() or 道["次のリンク"], 選択肢の振り分け, 鍵, 月ごと, 仕事, 確認範囲=q.確認範囲,
                         前提=q.前提)
    待ち, 待ちの手順 = _待ちの振り分け(今の表, q, 事務所待ち, 新.鍵)
    return {"訳": 道["訳"], "問い": 新, "振り分け": 待ち, "手順": 取り下げる(q) + 足す + 待ちの手順}


def _待ちの振り分け(今の表: 表, q: 問い, 先: str, 次の鍵: str) -> tuple[list[振り分け], list[dict]]:
    """聞き直す問い q の振り分けを待ちの行（反映先 先・値＝次の問いの鍵）にする手順。値は置かない（その人は止まったまま）。
    - 書き換える行: q の答えから出来た振り分けの行（同じ鍵・済でない・反映しない でない）と、q を待っている待ちの行（値＝q.鍵）。
      見出しの無い答え（分からない・その他）の値が残った行も、ここで待ちの行になる（書き戻せない値を残さない）。
    - 書き換える行が無い時: q の候補の行（選択肢の振り分け）の対象ごとに 1 行足す（候補が無ければ 会社 の 1 行）。
    書く前に読んだ行のままかを `前の行` で照らす（並び替わった行を書き換えない）。"""
    顧 = _社字(q.顧客ID)
    元 = [f for f in 今の表.振り分けたち
         if _社字(f.顧客ID) == 顧 and not _済の行か(f.反映済み, f.反映した日) and f.行 is not None
         and ((f.鍵 == q.鍵 and _字(f.反映先).strip() != 反映しない) or (待ちか(f) and _字(f.値).strip() == q.鍵))]
    if 元:
        手順, 出来 = [], []
        for f in 元:
            前の行 = _読んだ行のままか(f)
            待ちの行 = replace(f, 反映先=先, 値=次の鍵)
            証 = [_待ちの行の証(待ちの行)]
            手順 += [dict(x, 前の行=前の行, 証=証) for x in _値を書く("振り分け", f.行, {"反映先": 先, "値": 次の鍵})]
            出来.append(待ちの行)
        return 出来, 手順
    候補 = [x for xs in (q.選択肢の振り分け or {}).values() for x in (xs or ())
           if _字(x.反映先).strip() != 反映しない]
    対象たち = list(dict.fromkeys(_字(x.対象).strip() or 段の会社 for x in 候補)) or [段の会社]
    月たち = {_字(x.効く月).strip() for x in 候補}
    効く月 = 月たち.pop() if len(月たち) == 1 else ""
    出来 = [振り分け(鍵=q.鍵, 顧客ID=q.顧客ID, 対象=t, 反映先=先, 何を=f"問い {次の鍵} の答え", 値=次の鍵, 効く月=効く月)
          for t in 対象たち]
    return 出来, [dict(_行を足す("振り分け", [_行の値("振り分け", f) for f in 出来]), 証=[_待ちの行の証(f) for f in 出来])]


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


def _値が補足から決まる(f: 振り分け) -> bool:
    """値の要る先（反映しない・台帳 の外＝台帳は値を見ない）で値が空の振り分けの行＝値は答えの補足の字から決まる。
    `答えを原本へ入れる`（選んだだけでは書かない）と `照らす`（合わない）の 2 つが同じこの 1 つで決める。"""
    先 = _字(f.反映先).strip()
    return 先 != 反映しない and not _字(f.値).strip() and 先.split("/")[0] != "台帳"


def 答えを原本へ入れる(q: 問い, 選んだ見出し: str, 回答: str, 回答日: str, 受付: str = "",
               原本の本文: str | None = None, 年度: str = "", *, 今の表: 表 | None = None,
               訂正元=None, 効く月: str = "", 補足あり: bool = False) -> list[dict]:
    """確認ページの貼り戻しの 1 つの答え → 書く手順:
    (a) 答えの原本に 1 ファイル（原本の本文＝届いた 1 送信を手を加えずに。省けば 回答）・(b) 答え のタブに 1 行（回答は原文のまま）・
    (c) 選んだ選択肢の振り分けをそのまま 振り分け のタブへ・(d) 問いの状態を 答えた に。
    選んだ見出しが その他・分からない（か問いに無い見出し）の時は (c)(d) をしない＝問いは 聞いている のまま。
    振り分けに値の要る先で値の空の行（`_値が補足から決まる`）がある選択肢も同じ＝値は補足の字から AI が `振り分けを書く` で書く
    （値の空の行は書き戻しが拒み 済 にならない＝その人が管理表に戻れない形を出さない）。
    (c) と (d) は 2 つで 1 つ＝表から読んだ問い（行の分かる問い）でなければ (c) も書かず止める（振り分けだけ入って問いが
    聞いている のまま残る形を出さない）。
    1 送信に幾つも問いがあれば (a) は同じ名の 1 ファイル（名は受付から決まる＝当てる側は同じ名を 1 回だけ作る）。
    年度: 年度つきの名（住民税.6月分・住民税.7月以降）を聞いた問いだけ、特別徴収税額の通知書の年度を字のまま（直さず・推さず）。"""
    if q.状態 == 取り下げ:
        raise ValueError("取り下げた問いを受領で開き直さない（有効な問いで受領する）")
    リンク, 作る = _原本を作る(回答 if 原本の本文 is None else 原本の本文, 回答日, 受付)
    前 = 今の表 or 表([q])
    同じ受領 = [x for x in 前.答えたち if x.鍵 == q.鍵 and (原本の参照(x.原本リンク) == 原本の参照(リンク)
             or (受付 and 原本の名の送信(x.原本リンク) == 受付))]
    if len({原本の参照(x.原本リンク) for x in 同じ受領}) > 1:
        raise ValueError("同じ受付の原本参照が複数ある（原本を一意に照合する）")
    if 同じ受領:
        リンク = 同じ受領[0].原本リンク   # 前の名の原本も、新しい写しを作らず同じ受領へ結ぶ
    refs = 同じ受領[0].訂正元 if 訂正元 is None and 同じ受領 else _受領の訂正元(訂正元, 効く月)
    # 再受領は記録済みの答えの 回答日 を持つ（振り分けの 回答日 は受けた日＝再開した日でない）
    a = 答え(q.鍵, 回答, 同じ受領[0].回答日 if 同じ受領 else 回答日, リンク, _字(年度), 訂正元=refs)
    if 同じ受領:
        if any(x.回答 != 回答 or 訂正元の字(x.訂正元) != a.訂正元 or x.年度 != a.年度 for x in 同じ受領):
            raise ValueError("同じ受領原本に異なる回答・訂正関係を上書きしない（別の受領として保存する）")
    手順 = [] if 同じ受領 else [作る, _行を足す("答え", [_行の値("答え", a)])]

    def 原本だけ():
        if 同じ受領 and any(f.鍵 == q.鍵 and not f.選択肢 and 原本の参照(f.原本リンク) == 原本の参照(リンク)
                         for f in 前.振り分けたち):
            return _回答範囲の状態を書く(q, 前)   # 手で型付けした後の原本を再受領しても未処理へ戻さない
        return 手順 + (_状態を書く(q, 聞いている) if (q.確認範囲 or 補足あり) and q.状態 == 答えた else [])

    見 = _字(選んだ見出し).strip()
    if 見 in 開いたままの見出し or 見 not in q.選択肢の振り分け:
        return 原本だけ()
    if 補足あり or (q.確認範囲 and _受領に補足がある(回答, 見)):
        # 補足が期間・対象・発生条件を変えるかは受領の読みで決める。選択肢だけを固定値にしない。
        return 原本だけ()
    if any(_値が補足から決まる(f) for f in q.選択肢の振り分け[見]):
        return 原本だけ()   # 値は答えの補足から決まる＝問いは 聞いている のまま（止まりの候補は残る）
    if 外 := 仕事と反映先の外(q.仕事, q.選択肢の振り分け[見], q.鍵):
        raise ValueError(外[0])   # 仕事と食い違う候補は書かない（答えの原本も書かず止める＝全部か無しか）
    候補 = q.選択肢の振り分け[見]
    if q.確認範囲 and 見 == 起きた時に確かめる:
        候補 = [振り分け(q.鍵, q.顧客ID, s["対象"], 反映しない, s["項目"], 起きた時に確かめる)
              for s in 確認範囲を読む(q.確認範囲) if s.get("場面")]
        if not 候補:
            return 原本だけ()
    try:
        # 再実行で受付月をずらさない。保存済みの同じ原本の確定行があれば、その下限を使う。
        記録 = [f for f in 前.振り分けたち if f.鍵 == q.鍵 and not f.選択肢 and 原本の参照(f.原本リンク) == 原本の参照(リンク)]
        starts = {f.効く月 for f in 記録 if f.効く月}
        if not starts:
            starts = {s["効く月"] for c in 訂正元を読む(a.訂正元) for s in c["範囲"] if s.get("効く月")}
        月 = next(iter(starts)) if len(starts) == 1 else 効く月
        fs = [_受領の振り分け(f, q, リンク, 月, 年度=a.年度, 回答日=a.回答日) for f in 候補]
    except ValueError:
        if not q.確認範囲:
            raise
        return 原本だけ()   # 原本は受領する。範囲・効く月の未確定は次の型付き振り分けで解消する
    fs = _まだ無い振り分け(fs, 前.振り分けたち)
    後 = 表([x for x in 前.問いたち if x.鍵 != q.鍵] + [q], 前.答えたち if 同じ受領 else [*前.答えたち, a], [*前.振り分けたち, *fs])
    状態 = _回答範囲の状態を書く(q, 後)
    return 手順 + 振り分けを書く(fs, [q]) + 状態


def _受領に補足がある(回答: str, 見出し: str) -> bool:
    """新しい範囲つき受領の安全な選択肢の道。自由文の条件を選択肢の値で消さない。"""
    s = _字(回答).strip()
    if s == 見出し:
        return False
    # 空の補足欄だけは選択肢と同じ。内容のある補足は原文の読みと型付き振り分けへ渡す。
    m = re.fullmatch(re.escape(見出し) + r"\s*(?:[／/]\s*)?(?:補足|ひとこと)\s*[:：]\s*", s)
    return m is None


def チャットの答えを原本へ入れる(文: str, 日: str, 鍵: str = "", *, 今の表: 表 | None = None, 訂正元=None, 効く月: str = "") -> list[dict]:
    """オーナーがチャットで直に返した文 → 答えの原本に 1 ファイル（文のまま）と 答え のタブに 1 行。
    振り分けはこの口で書かない（AI が文を読んで `答えを振り分ける(…, チャットの答え=(文, 日))` で一緒に書く）。"""
    リンク, 作る = _原本を作る(文, 日)
    same = [a for a in (今の表 or 表()).答えたち if a.鍵 == 鍵 and 原本の参照(a.原本リンク) == 原本の参照(リンク)]
    refs = same[0].訂正元 if 訂正元 is None and same else _受領の訂正元(訂正元, 効く月)
    if same:
        if any(a.回答 != 文 or 訂正元の字(a.訂正元) != refs for a in same):
            raise ValueError("同じチャット受領原本の異なる回答・訂正関係を上書きしない")
        return []
    return [作る, _行を足す("答え", [_行の値("答え", 答え(鍵, 文, 日, リンク, 訂正元=refs))])]


# --- 反映済みを照らす -----------------------------------------------------------------------------------------------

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


答えの印の頭 = "⟦答え:"
答えの印の尾 = "⟧"
答えの印の区切り = "｜"
答えの印の見出し = "答えの印"   # 何を が md の見出しでなく 反映先 に #<見出し> も無い答えの行を置く節（`# 答えの印`・決まりの文は変えない）
_答えの印の禁じ字 = ("\n", "\r", 答えの印の尾, 答えの印の区切り, "<!--", "-->")


def md_の答えの行(f: 振り分け) -> str:
    """md（作業のルール.md）へ答えを書く 1 行の正本: `- ⟦答え:<問いの鍵>｜<何を>⟧ <値>`。
    照らす側（`照らす` の md の枝）はこの印の行だけを読む＝本文の字の含みでは照らさない。書く側（書き戻しの口）はこの口で行を作る
    （形を写さない）。鍵・何を・値が空か、改行・印の字（⟧ ｜）・HTML の注の印を含む時は組まない（その振り分けは 済 にならない）。"""
    鍵, 何を, 値 = _字(f.鍵).strip(), _字(f.何を).strip(), _字(f.値).strip()
    if not (鍵 and 何を and 値):
        raise ValueError(f"md の答えの行を組まない: 問いの鍵・何を・値のどれかが空（鍵={鍵!r} 何を={何を!r}）")
    for 字 in (鍵, 何を, 値):
        if any(x in 字 for x in _答えの印の禁じ字):
            raise ValueError(f"md の答えの行を組まない: 改行・印の字（{答えの印の尾} {答えの印の区切り}）・HTML の注の印を含む（{字!r}）")
    return f"- {答えの印の頭}{鍵}{答えの印の区切り}{何を}{答えの印の尾} {値}"


def md_の答えの値たち(本文: str, 鍵: str, 何を: str) -> list[str]:
    """md の本文から `- ⟦答え:<鍵>｜<何を>⟧ <値>` の行（行の頭から・前後の空白は外す）の 値 の並び。印の無い行は読まない。
    引用（`>` で始まる行）とコードの囲み（``` か ~~~ の間）の中の行は本文の決まりでない＝読まない（例・写しの行で 済 にしない）。"""
    印 = f"- {答えの印の頭}{_字(鍵).strip()}{答えの印の区切り}{_字(何を).strip()}{答えの印の尾}"
    out = []
    囲み = ""   # 開いているコードの囲みの印（``` か ~~~）
    for 行 in _字(本文).splitlines():
        行 = 行.strip()
        if 囲み:
            if 行.startswith(囲み) and not 行[len(囲み):].strip(囲み[0]).strip():
                囲み = ""
            continue
        if m := re.match(r"(`{3,}|~{3,})", 行):
            囲み = m.group(1)
            continue
        if 行.startswith(">"):
            continue
        if 行 == 印:
            out.append("")
        elif 行.startswith(印 + " "):
            out.append(行[len(印) + 1:].strip())
    return out


def _md_を照らす(f: 振り分け, 先: str, 会社の物: dict) -> bool:
    try:
        行 = md_の答えの行(f)   # 組めない振り分けは書けない＝合わない
    except ValueError:
        return False
    片たち = 口.反映先を読む(先)
    if len(片たち) != 1 or 片たち[0].種 != "md":   # 振り分けの 1 行は先 1 つ（並べた先は照らせない＝合わない）
        return False
    片 = 片たち[0]
    本文 = 会社の物.get(片.甲)
    if not isinstance(本文, str):
        本文 = 会社の物.get(片.md_の名)
    if not isinstance(本文, str):
        return False
    if 片.乙:   # `<md の名>#<見出し>` はその節の中だけを見る（節を引く口の正本は 設問.md_の節）
        本文 = _設問().md_の節(本文, 片.乙)
    値たち = md_の答えの値たち(本文, f.鍵, f.何を)
    値 = 行.split(答えの印の尾, 1)[1].strip()
    return bool(値たち) and all(v == 値 for v in 値たち)   # 同じ印に違う値の行が在れば合わない（どちらが効くか決まらない）


def _設問():
    """設問（段の解決・md の節を引く口を持つ）。設問はこの file を import する＝循環を避けて使う時に引く。"""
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


def _項目の表の値の列(型の: dict | None) -> str | None:
    """1 行に 1 項目の表の値の列: 会社の表（マスタ/会社＝今の値）・人の表（マスタ/人ごとの支給控除＝額）。そうでない表は None。"""
    型の列 = {c["名"] for c in (型の or {}).get("列", [])}
    return next((c for c in ("今の値", "額") if {"項目", c, "適用開始"} <= 型の列), None)


def _マスタの枝(型の: dict | None) -> str:
    """マスタのタブの型 → 門（`_マスタを照らす`）の枝の名: 項目（1 行に 1 項目の表＝会社 と 人ごとの支給控除）・
    項目の行（1 行に 1 項目で値を幾つもの列に持つ表＝支給控除の項目・`型の口.項目の行のタブたち`）・勤務の型・
    人（行の鍵が人の列）・ほか。
    門と `照らしに要るマスタのタブ` が同じ分け方を使う正本（2 つに写さない）。"""
    if _項目の表の値の列(型の) is not None:
        return "項目"
    if 口.項目の行のタブか((型の or {}).get("タブ", "")):   # 1 行に 1 項目で値を幾つもの列に持つ表（支給控除の項目）
        return "項目の行"
    段の鍵 = 口.段の行の鍵((型の or {}).get("タブ", ""))   # 段の表の 1 行を決める列（正本は型の口・勤務の型 → 型の名）
    if 段の鍵 == 口.段の鍵["勤務の型"]:
        return "勤務の型"
    return "人" if 段の鍵 in (None, "NO") else "ほか"


def _住民税の先(f: 振り分け, タブ: str) -> bool:
    """年度つきの名（住民税）の振り分け: 反映先が 人ごとの支給控除 か 住民税と委託 で、何を が年度つきの名＝書き戻しが書き、解く が読む
    所は マスタ 6_住民税と委託の人の額 の 1 か所（`段の解決.住民税の行を寄せる`）＝照らすのもそのタブ。"""
    段 = _設問().段
    型の = next((t for t in 口.シートの型("マスタ")["タブ"] if タブ.strip() in (t["タブ"], t.get("名"))), None)
    return bool(型の) and 型の["タブ"] in ("人ごとの支給控除", 段.住民税のタブ) and _字(f.何を).strip() in 段.年度つきの名


def 照らしに要るマスタのタブ(f: 振り分け) -> list[str]:
    """この振り分けを `照らす` が照らす時に読むマスタのタブ（型.json の マスタ の「タブ」の名）＝読む側（月次/反映済みを照らす.実物を読む）が
    門と別に要るタブを決めない正本。門と同じ分け方（`_マスタの枝`）から出す:
    1 行に 1 項目の表（会社・人ごとの支給控除）→ そのタブ／勤務の型 → そのタブ（効く月が在れば 変更の記録 も）／人の行の表 → そのタブ（社員で効く月が在れば
    社員・計算のルール・変更の記録 も＝効く月の記録と 徴収の月 の縦のルール）／ルールのタブ（締めのルール・計算のルール）→ そのタブ／ほか → そのタブ。
    マスタの反映先でない・型に無いタブ → []。"""
    if タブ := 口.振り分けのルールのタブ(f.反映先):
        return [タブ]
    片 = _字(f.反映先).strip().split("/")
    if 片[0] != 口.Driveの名("マスタ") or len(片) < 2:
        return []
    if _住民税の先(f, 片[1]):
        return [_設問().段.住民税のタブ]
    型の = next((t for t in 口.シートの型("マスタ")["タブ"] if 片[1].strip() in (t["タブ"], t.get("名"))), None)
    if 型の is None:
        return []
    要る = [型の["タブ"]]
    効く = bool(_字(f.効く月).strip())
    枝 = _マスタの枝(型の)
    if 枝 == "勤務の型" and 効く:
        要る += ["変更の記録"]
    elif 枝 == "人" and f.対象 not in ("", 段の会社):
        # 人の値は 変更の記録 で 確かめ＝仮 が残っていないかも照らす（`記録が仮のまま`）。効く月が在れば効く月の記録と 徴収の月 の段も
        要る += ["社員", "計算のルール", "変更の記録"] if 効く else ["変更の記録"]
    return list(dict.fromkeys(要る))


def _マスタを照らす(f: 振り分け, 片: list[str], 値: str, マスタ: dict) -> bool:
    """マスタ/<タブ>[/<列>] を照らす（`照らす` の マスタ の枝）。読むタブは `照らしに要るマスタのタブ` の外へ出ない。"""
    住民税 = _住民税の先(f, 片[1])
    型の, 格子 = _マスタのタブ(マスタ, _設問().段.住民税のタブ if 住民税 else 片[1].strip())
    頭 = _表の頭(格子)
    行たち = _格子を行へ(格子)
    if 住民税:   # 6_住民税と委託の人の額 の 種 は人ごとの表の 項目 と同じ役（書き戻しが書く 1 か所）
        頭 = ["項目" if c == "種" else c for c in 頭]
        行たち = [{("項目" if k == "種" else k): v for k, v in r.items()} for r in 行たち]
        型の = {"タブ": "人ごとの支給控除", "列": [{"名": c} for c in ("項目", "額", "適用開始")]}
    何を = _字(f.何を).strip() or "/".join(片[2:]).strip()   # 書き戻しと同じ（何を が先・空なら反映先の <列>）
    枝 = _マスタの枝(型の)
    if 枝 == "項目":
        # 1 行に 1 項目の表: 会社の表（マスタ/会社＝項目 の行の 今の値）と人の表（マスタ/人ごとの支給控除＝その人の 項目 の行の 額）。
        # 書き戻し（月次.答えの書き戻し の会社の枝・_人ごとの行へ）と同じ読み
        値の列 = _項目の表の値の列(型の)
        人の表 = 値の列 == "額"
        社, 人 = _鍵の列("マスタ", 頭)
        if (f.対象 in ("", 段の会社)) == 人の表 or not 何を or not {"項目", 値の列, "適用開始"} <= set(頭) \
                or (人の表 and 人 not in 頭):
            return False
        選んだ = [r for r in 行たち if _この会社の行か(r, 社, f.顧客ID) and r["項目"] == 何を
                  and (not 人の表 or r[人] == f.対象)]
        if _字(f.効く月).strip():
            月 = _設問().段.月にそろえる(f.効く月)
            if 月 is None:
                return False
            選んだ = [r for r in 選んだ if _設問().段.月にそろえる(r["適用開始"]) == 月]
        elif 選んだ:
            始め = [("" if not r["適用開始"] else _設問().段.月にそろえる(r["適用開始"])) for r in 選んだ]
            if None in 始め:
                return False
            一番 = max(始め)
            選んだ = [r for r, m in zip(選んだ, 始め) if m == 一番]
        return bool(選んだ) and all(r[値の列] == 値 for r in 選んだ)
    if 枝 == "項目の行":
        return _項目の行を照らす(f, 値, 頭, 行たち)
    if 枝 == "勤務の型":   # 勤務の型 は書き戻しと同じ読み（会社の値・<型の名>/<項目>）で照らす
        return _型のタブを照らす(f, 片, 値, 頭, 行たち, マスタ)
    段の鍵 = 口.段の行の鍵((型の or {}).get("タブ", ""))   # 段の表の 1 行を決める列（正本は型の口）
    列名 = "/".join(片[2:]).strip() or 何を
    社, 人 = _鍵の列("マスタ", 頭)
    行の鍵 = 人 if 段の鍵 in (None, "NO") else 口.Driveの列の読み替え(口.名("マスタ")).get(段の鍵, 段の鍵)
    if 列名 not in 頭 or (f.対象 != 段の会社 and (行の鍵 is None or 行の鍵 not in 頭)):
        return False
    選んだ = [r for r in 行たち if _この会社の行か(r, 社, f.顧客ID) and (f.対象 == 段の会社 or r[行の鍵] == f.対象)]
    if not (bool(選んだ) and all(r[列名] == 値 for r in 選んだ)):
        return False
    # ここで照らす変更の記録は人の行の記録だけ（行の鍵が人でない表の行は記録を持たない＝値で合う・勤務の型は `_型のタブを照らす`）
    return f.対象 == 段の会社 or 行の鍵 != 人 or (not 記録が仮のまま(f, 列名, 値, マスタ) and 記録の効く月が合う(f, 列名, 値, マスタ))


def 項目の行の効く行(行たち: list[dict], 社: str | None, 顧客ID, 項目: str, 効く月: str = "", *,
              ちょうど: bool = False) -> list[tuple[int, dict]] | None:
    """項目の行のタブ（支給控除の項目）のこの会社の 項目 の行のうち、効く月に効く行（適用開始 が効く月か前で一番新しい行・
    空の 適用開始 は一番前）→ [(行の番号 2 始まり, 行)]。効く月が空なら一番新しい 適用開始 の行。ちょうど＝適用開始 が効く月と
    同じ行だけ（書き戻しが直す行）。適用開始 の読めない行が在る・効く月が読めない時は None（どの行が効くか決まらない）。
    照らす（`_項目の行を照らす`）と書き戻し（月次/答えの書き戻し.py）が同じこの 1 か所で行を選ぶ＝書いた行と照らす行が割れない。"""
    段 = _設問().段
    当たる = [(i, r) for i, r in enumerate(行たち, 2) if _この会社の行か(r, 社, 顧客ID) and _字(r.get("項目")).strip() == 項目]
    始め = [("" if not _字(r.get("適用開始")).strip() else 段.月にそろえる(r.get("適用開始"))) for _, r in 当たる]
    if None in 始め:
        return None
    if _字(効く月).strip():
        月 = 段.月にそろえる(効く月)
        if 月 is None:
            return None
        if ちょうど:
            return [x for x, m in zip(当たる, 始め) if m == 月]
        始め_ = [m for m in 始め if m <= 月]
        if not 始め_:
            return []
        一番 = max(始め_)
    else:
        if not 当たる:
            return []
        一番 = max(始め)
    return [x for x, m in zip(当たる, 始め) if m == 一番]


def _項目の行を照らす(f: 振り分け, 値: str, 頭: list, 行たち: list[dict]) -> bool:
    """項目の行のタブ（`マスタ/支給控除の項目/<項目>/<列>`・対象は会社）を照らす: この会社の その項目 の効く月（空＝一番新しい
    適用開始）の行が 1 つ以上在り、全部の <列> の値が 値 と一字同じ（選べる値を持つ列は表の字へそろえて比べる＝書き戻しが
    そろえて書く）。行を選ぶのは書き戻しと同じ `項目の行の効く行`。"""
    読 = 口.項目の行を読む(f.反映先, f.何を)
    if 読 is None or not 読[2] or f.対象 not in ("", 段の会社) or マスタの列の外の訳(f.反映先, f.何を):
        return False
    _, 項目, 列 = 読
    社, _ = _鍵の列("マスタ", 頭)
    if 列 not in 頭 and 口.Driveの列の読み替え(口.名("マスタ")).get(列, 列) not in 頭:
        return False
    列 = 列 if 列 in 頭 else 口.Driveの列の読み替え(口.名("マスタ")).get(列, 列)
    選んだ = 項目の行の効く行(行たち, 社, f.顧客ID, 項目, f.効く月)
    そろえ = 項目の行の値をそろえる(列, 値)
    return bool(選んだ) and all(_字(r.get(列)).strip() == そろえ for _, r in 選んだ)


def 項目の行の値をそろえる(列: str, 値) -> str:
    """項目の行のタブの列へ書く値の字: 選べる値を持つ列（芯/支給控除の列.json）は空白・全角半角の揺れを表の字にそろえる
    （そろえられない字はそのまま＝`項目の行の値の訳` が止める）。ほかの列は前後の空白を外した字。"""
    from 芯 import 設定 as 芯の設定
    v = _字(値).strip()
    e = 芯の設定.部品の列().get(列)
    if e is None:
        return v
    return {芯の設定.揃える(x): x for x in e["選べる値"]}.get(芯の設定.揃える(v), v)


def 項目の行の値の訳(列: str, 値) -> str:
    """項目の行のタブの <列> へ書く値が読めなければ訳・読めれば ""。選べる値を持つ列（芯/支給控除の列.json＝芯が計算の最初に
    照らす字の正本）はその値の 1 つ・率 は数。ほかの列（給与ソフトの欄・足す行・式の形の列）は字のまま（芯/計算 が読む所で止める）。"""
    from 芯 import 設定 as 芯の設定
    v = _字(値).strip()
    e = 芯の設定.部品の列().get(列)
    if e is not None and 項目の行の値をそろえる(列, v) not in e["選べる値"]:
        return f"{列} の値「{v}」は選べる値（{'・'.join(e['選べる値'])}）のどれでもない"
    if 列 == "率":
        try:
            float(v.replace(",", ""))
        except ValueError:
            return f"率 の値「{v}」が数でない"
    return ""


型の名と項目が無い = "型の名と項目が無い"
何をと項目が違う = "何をと項目が違う"


def 型の名と項目を読む(埋: str, 元の何を: str) -> tuple[str, str, str]:
    """マスタ/勤務の型 の 1 つの値の住所 `<型の名>/<項目>` を読む正本（照らす `_型のタブを照らす` と
    書き戻し `月次.答えの書き戻し._ルールの行へ` が同じ読みを使う）。埋＝反映先の `マスタ/勤務の型/` より後、
    元の何を＝振り分けの 何を。埋が在れば埋を、無ければ 何を を `<型の名>/<項目>` として読む。
    返すのは (型名, 項目, 止め)。止めは "" か 型の名と項目が無い（2 つに割れない・どちらかが空）か
    何をと項目が違う（埋と 何を が両方在り、何を が 項目 とも 埋 とも違う＝どちらへ書くか決まらない）。"""
    埋, 元の何を = 埋.strip(), 元の何を.strip()
    片 = [x.strip() for x in (埋 or 元の何を).split("/")]
    if len(片) != 2 or not all(片):
        return "", "", 型の名と項目が無い
    型名, 項目 = 片
    if 埋 and 元の何を and 元の何を not in (項目, 埋):
        return 型名, 項目, 何をと項目が違う
    return 型名, 項目, ""


def _型のタブを照らす(f: 振り分け, 片: list[str], 値: str, 頭: list, 行たち: list[dict], マスタ: dict, *,
                  ルールのタブ: str = "", 支給月: str = "") -> bool:
    """勤務の型の段の値を照らす（何を が `<型の名>/<項目>`）。値の置き場はルールのタブ（締めのルール・計算のルール）の
    段＝勤務の型・対象＝型の名 の行だけ＝書き戻し（`月次.答えの書き戻し._ルールの行へ`）が書く形を、`_ルールを照らす` と同じ読みで照らす:
    この顧客ID・段 勤務の型・対象＝型の名・項目・適用開始＝効く月（空なら聞いた支給月）の行がちょうど 1 つ在り、値 が一字同じで
    出所 がこの問いの鍵。振り分けの 対象 は 会社 か空だけ。
    マスタ/勤務の型 のタブ（`_マスタを照らす` から ルールのタブ 無しで呼ばれる）は型の名だけの表＝値の置き場でない（書き戻しは書かない）
    ＝合わない。"""
    if not ルールのタブ or _字(f.対象).strip() not in ("", 段の会社):
        return False
    型名, 項目, 止め = 型の名と項目を読む("", _字(f.何を))
    鍵 = _字(f.鍵).strip()
    if 止め or not 型名 or not 鍵:
        return False
    型の = next((t for t in 口.シートの型("マスタ")["タブ"] if t["タブ"] == ルールのタブ), None)
    格子 = next((マスタ[k] for k in (ルールのタブ, (型の or {}).get("名")) if k and k in マスタ), None)
    頭 = _表の頭(格子)
    会社の列, _ = _鍵の列("マスタ", 頭)
    月 = 月の形(f.効く月) or 月の形(支給月)
    if 会社の列 is None or not {"段", "対象", "項目", "値", "適用開始", "出所"} <= set(頭) or not 月:
        return False
    選んだ = [r for r in _格子を行へ(格子) if _社字(r[会社の列]) == _社字(f.顧客ID) and r["段"] == "勤務の型"
            and _字(r["対象"]).strip() == 型名 and r["項目"] == 項目 and 月の形(r["適用開始"]) == 月]
    return len(選んだ) == 1 and 選んだ[0]["値"] == 値 and 選んだ[0]["出所"] == 鍵


def 記録が仮のまま(f: 振り分け, 列名: str, 値: str, マスタ: dict) -> bool:
    """人の値が答えの値と同じでも、その値の源の変更の記録（`段の解決.値の源の記録`＝段の解決が仮にする行）が 確かめ＝仮 で
    この値への記録なら True＝まだ反映していない（その人は仮のまま止まる＝済 にしない）。答えの書き戻しは同じ読みで
    確認済の行を足して済ませる。記録が無い・別の値への記録なら False（値だけで照らす）。変更の記録 が渡されない・
    誰の記録か読めない時は True＝仮が残るかを読めない（黙って 済 にしない・`照らしに要るマスタのタブ` の無いタブと同じ側）。"""
    _, 格子 = _マスタのタブ(マスタ, "変更の記録")
    if not 格子:
        return True
    社, 人 = _鍵の列("マスタ", _表の頭(格子))
    if 人 is None:
        return True
    段 = _設問().段
    行たち = [r for r in _格子を行へ(格子) if _この会社の行か(r, 社, f.顧客ID) and r[人] == f.対象]
    源 = 段.値の源の記録(行たち, 列名)   # 項目の選び方も 段の解決 の 1 か所（空白・言い換え）
    return 段.仮のままの記録か(源) and _字(源.get("新しい値", "")) == 値


def 記録の効く月が合う(f: 振り分け, 列名: str, 値: str, マスタ: dict) -> bool:
    """人の値に 効く月 が在り 変更の記録 が渡された時、その項目の一番新しい記録（効く月の直しの記録を除く）が この値へ
    変えた記録なら、その 適用支給月 が 効く月 と同じ月か。記録が無い・別の値への記録なら値だけで合う（変わり目の無い答え）。
    保険料の月で書く項目（標準報酬など）は 効く月 を 社保.徴収の月 で保険料の月へ直して `YYYY.MM分` の記録と比べ、比べられなければ合わない。"""
    効く = _字(f.効く月).strip()
    _, 格子 = _マスタのタブ(マスタ, "変更の記録")
    if not 効く or not 格子:
        return True
    月 = _設問().段.月にそろえる(効く)
    社, 人 = _鍵の列("マスタ", _表の頭(格子))
    if 人 is None:
        return False   # 誰の記録か読めない変更の記録＝比べられない（値だけで 済 にしない）
    行たち = [r for r in _格子を行へ(格子) if _この会社の行か(r, 社, f.顧客ID) and r[人] == f.対象
            and _設問().段.同じ項目の記録か(r, 列名) and not _設問().段.効く月の直しか(r.get("項目"))]
    if not 行たち:
        return True
    最後 = 行たち[-1]
    if 最後.get("新しい値", "") != 値:
        return True
    if 月 is None:
        return False
    段 = _設問().段
    if 段.社員の列の名.get(列名, 列名) in _保険料の月で書く項目():
        return _保険料の月の記録が合う(f, 月, 最後.get("適用支給月", ""), マスタ)
    return 段.月にそろえる(最後.get("適用支給月", "")) == 月


def _保険料の月で書く項目() -> tuple[str, ...]:
    from 芯.計算 import 支給控除 as 控   # 正本は芯（段の解決・書き戻しと同じ 1 か所）
    return tuple(控.保険料の月で書く項目)


def _保険料の月の記録が合う(f: 振り分け, 月: str, 記録の字, マスタ: dict) -> bool:
    """標準報酬など（保険料の月 `YYYY.MM分` で書く記録）: 効く月（支給月）をその人の 社保.徴収の月 で保険料の月へ直し、記録の月と同じか。
    記録が印（分）の無い字・徴収の月が マスタ/計算のルール のどの段（人・勤務の型・会社）にも決まらないか語の外＝比べられない＝合わない（値だけで 済 にしない）。"""
    from 芯.計算 import 支給控除 as 控
    記録の月 = 控.保険料の月の字(記録の字)
    if 記録の月 is None:
        return False
    徴収 = 徴収の月(f, マスタ, 月=月)
    try:
        return 控.保険料の月(int(月[:4]), int(月[5:]), 徴収) == 記録の月
    except 控.式が無い:
        return False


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
    初期設定/項目.json の その名の 段 だけ・人→勤務の型→会社 の狭い順）で読む。会社のタブ・事務所の既定は読まない
    （徴収の月は会社の事実でない＝会社のタブに置く値でない・毎月の段は事務所の値を読まない＝段の解決.月の段の外）。
    行: 計算のルール のこの顧客ID の 項目＝社保.徴収の月 の行。段＝会社（対象 空）・勤務の型（対象＝その人の型＝社員 の 勤務の型）・
    人（対象＝その人）。月（支給月）を渡せば 適用開始 がその月以前の行だけで、段ごとに一番新しい 適用開始 の 値。
    決まらない（表が無い・要る列が無い・段が読めない・項目の段に無い段の行が効く＝解く が仮にする行・型が読めない・
    適用開始 や月が読めない・値が割れる・どの段にも値が無い）時は ""＝比べられない＝合わない（問いで止める・既定で埋めない）。
    照らすと書き戻しの読みはここ 1 か所。"""
    名 = "社保.徴収の月"
    段 = _設問().段
    辞書 = {it["項目"]: it for it in 口.項目たち()}
    置ける = set(辞書[名]["段"])
    _, 格子 = _マスタのタブ(マスタ, "計算のルール")
    頭 = _表の頭(格子)
    if not _中の在る表(格子) or 口.要る列の欠け(口.名("マスタ"), "計算のルール", 頭):
        return ""   # 縦のルールが無い・読めない＝決まらない（会社のタブや事務所の既定へ落ちない）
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
        型 = 型たち.pop()
    効く: dict[str, list[dict]] = {}
    for r in 行たち:
        d, 対 = _字(r.get("段")).strip(), _字(r.get("対象")).strip()
        if d not in 段.段の狭い順:
            return ""   # 読めない段（解く はその会社を仮にする）
        if not ((d == "会社" and 対 in ("", 段の会社)) or (d == "勤務の型" and 型 is not None and 対 == 型)
                or (d == "人" and 人 and 対 == 人)):
            continue
        if d not in 置ける:
            return ""   # 項目の段に無い段の行が効く＝解く は仮にする＝決まらない
        効く.setdefault(d, []).append({"今の値": r.get("値"), "適用開始": r.get("適用開始", "")})
    段の値: dict[str, dict] = {d: {} for d in 段.段の狭い順 if d in 置ける}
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


def _確定した勤怠の先か(反映先: str) -> bool:
    """反映先が台帳の 確定した勤怠（役の名・型のタブの名のどちらで書いた先でも）か。タブの名は型から引く（字を写さない）。"""
    x = 反映先の台帳.get(反映先, 反映先)
    return x in ("台帳/確定した勤怠", f"台帳/{口.タブの名(口.名('台帳'), '確定した勤怠')}")
反映先の仕事 = {"締めのルール": "締め", "確定した勤怠の日": "締め", "計算のルール": "計算", "その月だけの指示": "計算"}
# 反映先 → 仕事 の正本（docs/設計/締めと計算.md）。書き戻しのルールのタブの仕事もここから引く


def _振り分けの先の同一性(f) -> tuple:
    """既存の反映先別名を同じ型へ寄せる。本文や似た文字からは寄せない。"""
    s = _字(f.反映先).strip()
    if tab := 口.振り分けのルールのタブ(s):
        return "ルール", tab, _設定の内の名(f.何を)
    s = 反映先の台帳.get(s, s)
    parts = [x.strip() for x in s.split("/")]
    if len(parts) >= 2 and parts[0] in ("マスタ", "台帳"):
        tab = next((t["タブ"] for t in 口.シートの型(parts[0])["タブ"] if parts[1] in (t["タブ"], t.get("名"))), parts[1])
        column = "/".join(parts[2:])
        if parts[0] == "マスタ":
            column = _設定の内の名(column or f.何を)
        return parts[0], tab, column
    return (s,)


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
    """何を の項目の 仕事＝正本 型の口.項目の仕事 を呼ぶだけ（無い名は None＝項目の名の照らしは書き戻しの `_ルールの行へ` が止める・
    仕事 が選べる値の外なら ''）。"""
    return 口.項目の仕事(_字(何を).strip())


def _問いの仕事(問いたち, 顧客ID, 鍵) -> tuple[str | None, str]:
    """同じ 顧客ID・鍵 の問い（1_問い の行）の 仕事 → (仕事, 訳)。問いがちょうど 1 つ無ければ (None, 止める訳)。"""
    顧, 鍵 = _社字(顧客ID), _字(鍵).strip()
    qs = [q for q in (問いたち or ()) if _字(q.鍵).strip() == 鍵 and _社字(q.顧客ID) == 顧]
    if len(qs) != 1:
        return None, f"問い {鍵 or '(鍵が空)'} が 1_問い に{'無い' if not qs else ' 2 つ以上在る'}＝仕事 と照らせない"
    return _字(qs[0].仕事).strip(), ""


def 問いの仕事の外(問いたち, 振り分けたち) -> list[str]:
    """振り分けの行ごとに同じ 顧客ID・鍵 の問いを 1_問い の行（問いたち）から引き、その 仕事 で `仕事と反映先の外` を通す
    （照らしは `仕事と反映先の外` の 1 つだけ・ここは問いを引くだけ）。仕事を持つ先の行の問いが引けなければ止める。
    振り分けを書く と 書き戻し（`月次.答えの書き戻し.振り分けの書き戻し`）が同じこれを使う。"""
    組 = {}
    for f in 振り分けたち:
        if 反映先の仕事を引く(f.反映先):
            組.setdefault((_社字(f.顧客ID), _字(f.鍵).strip()), []).append(f)
    外 = []
    for (顧, 鍵), fs in 組.items():
        仕事, 訳 = _問いの仕事(問いたち, 顧, 鍵)
        外 += [f"{訳}＝反映先「{fs[0].反映先}」へ書かない"] if 仕事 is None else 仕事と反映先の外(仕事, fs, 鍵)
    return 外


def _ルールを照らす(f: 振り分け, タブ: str, 値: str, マスタ: dict, 支給月: str) -> bool:
    """締めのルール・計算のルール: この顧客ID・段（対象が 会社 か空＝会社・社員ID＝人）・対象・項目＝何を・適用開始＝効く月
    （空なら聞いた支給月）の行がちょうど 1 つ在り、値 が一字同じで 出所 がこの問いの鍵（書き戻しが書く形）。月が分からない時は合わない。"""
    型の = next((t for t in 口.シートの型("マスタ")["タブ"] if t["タブ"] == タブ), None)
    格子 = next((マスタ[k] for k in (タブ, (型の or {}).get("名")) if k and k in マスタ), None)
    頭 = _表の頭(格子)
    会社の列, _ = _鍵の列("マスタ", 頭)
    月 = 月の形(f.効く月) or 月の形(支給月)
    鍵 = _字(f.鍵).strip()
    if 会社の列 is None or not {"段", "対象", "項目", "値", "適用開始", "出所"} <= set(頭) or not 月 or not 鍵:
        return False
    段, 対 = ("会社", "") if f.対象 in ("", 段の会社) else ("人", _字(f.対象).strip())
    選んだ = [r for r in _格子を行へ(格子) if _社字(r[会社の列]) == _社字(f.顧客ID) and r["段"] == 段 and r["対象"] == 対
            and r["項目"] == _字(f.何を).strip() and 月の形(r["適用開始"]) == 月]
    return len(選んだ) == 1 and 選んだ[0]["値"] == 値 and 選んだ[0]["出所"] == 鍵


def 照らす(f: 振り分け, 実物たち: dict, *, 支給月: str = "") -> bool:
    """振り分けの 1 行が反映先の実物と合うか（反映済み=済 を書く唯一の門＝合うと言えない時は全部 合わない）。反映しない も合わない
    （照らす実物が無い＝自動で済にしない。済でない行を直す・取り消すのは `聞き直す`＝待ちの行への書き換え）。
    実物たち = {"マスタ": {タブ: 格子}, "会社": {顧客ID: {"作業のルール.md": 本文, "台帳": {タブ: 格子}}}}
    - マスタ/<タブ>: <タブ> は型.json のマスタのタブの「タブ」（例 会社）か Drive の名（例 1_会社の事実）のどちらでもよい。
      社保.徴収の月 は マスタ の 計算のルール（と勤務の型の段の行が在れば 社員）から読む（`徴収の月`）。
      - 項目・今の値・適用開始 の列を持つタブ（会社＝1 行に 1 項目）: 対象 `会社` で、顧客ID と 項目＝何を で選び、効く月 が在れば
        適用開始 がその月の行・無ければ 適用開始 が一番新しい行（空は一番古い）が 1 つ以上在り、全部の 今の値 が 値 と一字同じ。
        適用開始 が月と読めない行が混じれば合わない。
      - 勤務の型（マスタ/勤務の型/…）: 型の名だけの表＝値の置き場でない＝合わない（型の値はルールのタブの 段＝勤務の型 の行）。
    - 締めのルール・計算のルール（裸の名か マスタ/<ルールのタブ>）: `_ルールを照らす`（段 会社・人）。何を が `<型の名>/<項目>` なら
      `_型のタブを照らす`（段 勤務の型・対象＝型の名）。
      - 項目・額・適用開始 の列を持つタブ（人ごとの支給控除＝人の 1 行に 1 項目）: 対象が社員ID で、顧客ID・社員ID・項目＝何を で
        選び、会社の表と同じ月の選び方で 全部の 額 が 値 と一字同じ。
      - ほかのタブ（マスタ/<タブ>/<列>）: 顧客ID（と対象が社員なら社員ID）で選んだ行が 1 つ以上在り、全部の <列>（無ければ 何を）が
        値 と一字同じ。社員で 効く月 が在り 変更の記録 も渡された時は、その項目の一番新しい記録が この値への記録なら
        適用支給月 が 効く月 と同じ月（効く月の直しの記録は数えない・保険料の月で書く項目は 効く月 を 社保.徴収の月 で
        保険料の月へ直して `YYYY.MM分` の記録と比べる・比べられなければ合わない）。
    - 台帳/<タブ>: 書き戻し（月次/答えの書き戻し.py）が書く形を照らす。<タブ> と 実物たち の台帳の鍵は型.json の台帳のタブの
      「タブ」（例 確定した勤怠）か Drive の名（同じタブの「名」・例 4_直した勤怠（日））のどちらでもよい（正本は型.json の 1 か所）。
      - 直した訳 の列を持つタブ（確定した勤怠）: その支給月（効く月・空なら 支給月＝問いを聞いた支給月）の行のうち、人の列（NO）が
        対象 の行に、直した訳 の片 `問い:<鍵>` を持つ行が在る。対象 `会社`・月が分からない・支給月 の列が無い時は合わない
        （ほかの月の行の `問い:<鍵>` で済にしない＝書き戻しはその支給月の行だけを置き換える）。
        値 は見ない（日の問いの値の正本は 確定した勤怠 の行＝書き戻しも振り分けの 値 を使わない）。
      - 項目・値・問いの番号 の列を持つタブ（その月だけの指示）: 人の列が 対象（対象 `会社` なら空）・項目 が 何を・問いの番号 が
        この鍵の行が 1 つ以上在り、全部の 値 が 値 と一字同じ。書き戻しは必ず 問いの番号 を書くので、この鍵の行が無ければ
        （同じ項目のほかの月・ほかの問い・番号の空の行しか無くても）書かれていない＝合わない。
      - ほかの形のタブ・人の列の無いタブは照らせない＝合わない。
    - <md の名>（`#<見出し>` つきならその節）: `md_の答えの行` の印の行（問いの鍵と 何を）が在り、その値が全部 値 と一字同じ。
      本文の字の含みでは照らさない。
    値が空（確定した勤怠 を除く）・値が見出しの無い答え（`開いたままの見出し`）・知らない反映先・実物が渡されていない時は合わない。
    マスタの反映先で門が読むタブは `照らしに要るマスタのタブ` が返すタブだけ（読む側はそれだけを読んで渡せば足りる）。"""
    先 = _字(f.反映先).strip()
    値 = _字(f.値).strip()
    if 先 == 反映しない:
        return False   # 反映しない は反映先が無い＝照らす実物が無い＝合うと言えない（済にしない・人が聞き直すか取り消す）
    if 待ちか(f):
        return False   # 待ちの行は `反映済みを照らして書く` が次の問いの採用範囲と実物を照らす
    if 値 in 開いたままの見出し:
        return False   # 見出しの無い答えは値でない＝実物と合っても済にしない（済にする道は `聞き直す` が書く待ちの行だけ）
    会社の物 = ((実物たち or {}).get("会社") or {}).get(f.顧客ID) or {}
    if _値が補足から決まる(f):
        return False
    if タブ := 口.振り分けのルールのタブ(先):   # 裸の名も `マスタ/<ルールのタブ>` も同じ口で読む
        片 = 先.split("/")
        if len(片) > 2 and "/".join(片[2:]).strip() != _字(f.何を).strip():
            return False   # 反映先に埋まった項目と 何を が食い違う＝どの行か言えない
        if "/" in _字(f.何を):   # `<型の名>/<項目>`＝勤務の型の段の行（書き戻しと同じ読み）
            return _型のタブを照らす(f, 片, 値, [], [], (実物たち or {}).get("マスタ") or {}, ルールのタブ=タブ, 支給月=支給月)
        return _ルールを照らす(f, タブ, 値, (実物たち or {}).get("マスタ") or {}, 支給月)
    先 = 反映先の台帳.get(先, 先)   # 確定した勤怠の日・その月だけの指示＝台帳の同じ形で照らす
    片 = 先.split("/")
    if 片[0] == 口.Driveの名("マスタ") and len(片) >= 2:
        return _マスタを照らす(f, 片, 値, (実物たち or {}).get("マスタ") or {})
    if 片[0] == "台帳" and len(片) >= 2:
        名 = "/".join(片[1:]).strip()
        帳 = 会社の物.get("台帳") or {}
        型の = next((t for t in 口.シートの型("台帳")["タブ"] if 名 in (t["タブ"], t.get("名"))), None)
        if 型の is None:
            return False
        格子 = next((帳[k] for k in (型の["タブ"], 型の.get("名")) if k and k in 帳), None)
        頭 = _表の頭(格子)
        _, 人 = _鍵の列("台帳", 頭)
        鍵 = _字(f.鍵).strip()
        if 人 is None or not 鍵:
            return False
        行たち = _格子を行へ(格子)
        if "直した訳" in 頭:
            if f.原本リンク:
                from 月次.答えの書き戻し import 期待した勤怠と合う
                return 期待した勤怠と合う(f, 実物たち, 支給月)
            月 = 月の形(f.効く月) or 月の形(支給月)
            if not 月 or "支給月" not in 頭:
                return False
            return f.対象 not in ("", 段の会社) and any(
                r[人] == f.対象 and 月の形(r["支給月"]) == 月
                and f"問い:{鍵}" in {x.strip() for x in re.split(r"[、,]", r["直した訳"])} for r in 行たち)
        何を = _字(f.何を).strip()
        if not {"項目", "値", "問いの番号"} <= set(頭) or not 何を or not 値:
            return False
        誰 = "" if f.対象 in ("", 段の会社) else f.対象
        選んだ = [r for r in 行たち if r[人] == 誰 and r["項目"] == 何を and r["問いの番号"] == 鍵]
        if f.原本リンク:
            月 = 月の形(f.効く月 or 支給月)
            if not 月 or "支給月" not in 頭:
                return False
            選んだ = [r for r in 選んだ if 月の形(r.get("支給月")) == 月]
        return bool(選んだ) and all(r["値"] == 値 for r in 選んだ)
    if 先.endswith(".md") or ".md#" in 先:
        return _md_を照らす(f, 先, 会社の物)
    return False


# 門に渡す実物の読んだ証（`_書く口の証`）。付けるのは Drive から実物を読む道（月次/反映済みを照らす.実物を読む）だけ・照らすのは
# 門だけ＝呼ぶ側が手で組んだ・書き換えた実物では 済 を書けない（実物の字の形はここ 1 か所）。
実物の証の用途 = "反映済みを照らす実物"
読んだ証 = "読んだ証"


def 実物の字(実物たち: dict) -> list[str]:
    """読んだ証を組む・照らす時の実物の字（読んだ証 の鍵は除く・鍵の順に依らない）。"""
    return [json.dumps({k: v for k, v in (実物たち or {}).items() if k != 読んだ証}, ensure_ascii=False, sort_keys=True)]


def 待ちの参照先(今の表, f, 支給月: str = "") -> list[振り分け]:
    """待ち行の必要な部分を満たす子の実振分。読込と済の門はこの同じ参照だけを使う。"""
    t, f = 表で受ける(今の表), 行で受ける("振り分け", f)
    if not 待ちか(f):
        return []
    qs = {q.鍵: q for q in t.問いたち if _社字(q.顧客ID) == _社字(f.顧客ID)}
    child = qs.get(_字(f.値).strip())
    if child is None:
        return []
    parent = qs.get(f.鍵)
    needs = 確認範囲を読む(f.適用する確認範囲) or [s for s in 確認範囲を読む(parent.確認範囲 if parent else "") if s["対象"] == f.対象]
    month = 月の形(支給月 or f.効く月)
    resolved = 採用を解く(t, f.顧客ID, child.仕事, needs or None, month)
    adopted = [*resolved["採用"], *resolved["起きた時"], *resolved["確認済み"]]
    out = []
    for g in t.振り分けたち:
        if g.鍵 != child.鍵 or _社字(g.顧客ID) != _社字(f.顧客ID) or 待ちか(g) or g.選択肢 or g.対象 != f.対象:
            continue
        scopes = 振り分けの確認範囲(g, child)
        matched = [r["範囲"] for r in adopted if r["問いの鍵"] == g.鍵 and r["振り分け"].行 == g.行
                   and all(getattr(r["振り分け"], k) == getattr(g, k) for k in ("対象", "反映先", "何を", "値", "効く月"))
                   and (not g.原本リンク or 原本の参照(r["原本リンク"]) == 原本の参照(g.原本リンク))]
        confirmed = 確認範囲の重なり(scopes, matched, 支給月=month)
        if needs:
            confirmed = 確認範囲の重なり(needs, confirmed, 支給月=month)
        if not confirmed or any(not r["適用待ち"] and any(確認範囲が重なる(s, r["範囲"], 支給月=month) for s in confirmed)
                                for r in resolved["未解決"]):
            continue
        for s in confirmed:
            # 親の確認時点を子の受領時の効く月へ上書きしない。元の下限を保ったまま必要部分を照らす。
            bounds = {x.get("効く月", "") for x in scopes if 確認範囲が重なる(x, s)}
            if len(bounds) == 1:
                bound = next(iter(bounds))
                if bound:
                    s["効く月"] = bound
                else:
                    s.pop("効く月", None)
        # 子の元行は書き換えず、親を照らす・実物を読む範囲だけを採用された部分へ限る。
        out.append(replace(g, 適用する確認範囲=確認範囲の字(confirmed)))
    return out


def 反映済みを照らして書く(今の表: 表, 実物たち: dict, 今日: str, *, 対象の振り分け=None, 支給月: str = "") -> dict:
    """振り分けの行を実物と照らす唯一の門 → {済にする [振り分け], 合わない [振り分け], 済だが合わない [振り分け], 書く手順}。
    済の行も同じ `照らす` で今の実物と照らし、合わなければ 済だが合わない に出す（済の印は書き換えない・書く手順も出さない
    ＝済の後にマスタの値が消えた・変わった行を見落とさない。待ち・反映しない の済の行は照らさない）。
    実物たち は Drive から読んだ道が 読んだ証 を付けた物だけを受ける（証が無い・合わない＝手で組んだ・読んだ後に書き換えた
    実物は ValueError で止め、1 行も 済 にしない。待ちの行だけの時も同じ＝済を書く道は 1 本）。
    合った行だけ 反映済み=済・反映した日=今日 を書く手順を返す（合わない行は書かない）。報告（済にする・合わない）と書く手順は
    同じ 1 回の `照らす` から出す＝見せる判定と書く判定が割れない。支給月は同じ鍵・顧客ID の問いの 聞いた支給月
    （確定した勤怠 をその月の行で照らす）。待ちの行（`待ちか`）は、値の鍵の問い（同じ顧客ID）の採用された実振分が
    待つ範囲を満たし、その原本・値が実物と合う時だけ済にする。問いの状態だけでは済にしない。"""
    if not _証.合う([(実物たち or {}).get(読んだ証)], 実物の証の用途, 実物の字(実物たち)):
        raise ValueError(_証.合わない時の文("照らす実物 の読んだ証（Drive から読んだ道 月次/反映済みを照らす.py の 実物を読む が付ける）"))
    聞いた月 = {(q.鍵, _社字(q.顧客ID)): q.聞いた支給月 for q in 今の表.問いたち}
    問いたち = {(q.鍵, _社字(q.顧客ID)): q for q in 今の表.問いたち}
    解いた = {}

    def 解く(f):
        月 = 月の形(支給月 or f.効く月 or 聞いた月.get((f.鍵, _社字(f.顧客ID)), ""))
        key = (_社字(f.顧客ID), 月)
        if key not in 解いた:
            解いた[key] = 採用を解く(今の表, key[0], 支給月=月)
        return 解いた[key]

    def 採用できる(f):
        q = 問いたち.get((f.鍵, _社字(f.顧客ID)))
        r = 解く(f)
        範囲 = 振り分けの確認範囲(f, q) if q else []
        if any(not x["適用待ち"] and any(確認範囲が重なる(s, x["範囲"]) for s in 範囲)
               for x in r.get("未解決", ())):
            return False
        if not f.原本リンク:
            return True   # 旧記録の既存読戻しを維持。受領した訂正の停止は上で先に照らす
        if not q or q.状態 == 取り下げ:
            return False
        if f.反映先 == 反映しない and not 範囲 and not q.確認範囲:
            xs = [a for a in 今の表.答えたち if a.鍵 == f.鍵 and 原本の参照(a.原本リンク) == 原本の参照(f.原本リンク)]
            return bool(xs) and len({(a.回答, 訂正元の字(a.訂正元)) for a in xs}) == 1
        有効 = [*r["採用"], *r["起きた時"], *r["確認済み"]]
        確か = [x["範囲"] for x in 有効 if x["振り分け"].行 == f.行 and x["問いの鍵"] == f.鍵
              and 原本の参照(x["原本リンク"]) == 原本の参照(f.原本リンク)]
        return bool(確か) and not 確認範囲から引く(範囲, 確か, 支給月=支給月 or f.効く月)

    def 待ちが解けた(f):
        次 = 問いたち.get((_字(f.値).strip(), _社字(f.顧客ID)))
        if 次 is None:
            return False
        前 = 問いたち.get((f.鍵, _社字(f.顧客ID)))
        要る = 確認範囲を読む(f.適用する確認範囲) or [s for s in 確認範囲を読む(前.確認範囲 if 前 else "") if s["対象"] == f.対象]
        fs = 待ちの参照先(今の表, f, 支給月 or f.効く月)
        if not fs or not all(採用できる(g) and 照らす(g, 実物たち, 支給月=g.効く月 or 次.聞いた支給月) for g in fs):
            return False
        return not 要る or not 確認範囲から引く(要る, [s for g in fs for s in 振り分けの確認範囲(g, 次)], 支給月=支給月 or f.効く月)
    済にする, 合わない, 済だが合わない, 手順 = [], [], [], []
    for f in 今の表.振り分けたち:
        if 対象の振り分け is not None and f.行 not in {x.行 if isinstance(x, 振り分け) else x for x in 対象の振り分け}:
            continue
        if f.行 is None:
            continue
        if f.反映済み:
            # 済の行も今の実物と照らし直す（済の印は書き換えない＝報告だけ。待ち・反映しない は照らす値が無い）
            if not 待ちか(f) and _字(f.反映先).strip() != 反映しない and not 照らす(
                    f, 実物たち, 支給月=f.効く月 or 聞いた月.get((f.鍵, _社字(f.顧客ID)), "")):
                済だが合わない.append(f)
            continue
        if (待ちが解けた(f) if 待ちか(f) else 採用できる(f) and
                照らす(f, 実物たち, 支給月=f.効く月 or 聞いた月.get((f.鍵, _社字(f.顧客ID)), ""))):
            済にする.append(f)
            前の行 = _読んだ行のままか(f)
            証 = [_行の証("振り分け", [getattr(f, k) for k in _行を決める列] + [済, 今日])]
            手順 += [dict(x, 前の行=前の行, 証=証) for x in _値を書く("振り分け", f.行, {"反映済み": 済, "反映した日": 今日})]
        else:
            合わない.append(f)
    return {"済にする": 済にする, "合わない": 合わない, "済だが合わない": 済だが合わない, "書く手順": 手順}


# 書く前に今も読んだ行かを照らす列（行を決める列の全部＝同じ鍵の兄弟の行が並べ替わっても気づく）
_行を決める列 = ("鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月", "原本リンク", "適用する確認範囲")


def _読んだ行のままか(f: 振り分け) -> dict:
    """f.行 が今も読んだ行かを、済を書く前に照らす `前の行`（当てる口が書く前にその行を読み、読んだ字と 1 つでも違えば
    1 つも書かずに止まる）。照らすだけで書き戻さない＝数の社員ID・日付の字の型を変えない。照らさない列は None。"""
    頭 = 見出し("振り分け")
    位置 = {頭.index(振り分けの列[k]): _字(getattr(f, k)) for k in _行を決める列}
    始, 終 = min(位置), max(位置)
    return {"範囲": f"{列の字(始 + 1)}{f.行}:{列の字(終 + 1)}{f.行}",
            "値": [[位置.get(c) for c in range(始, 終 + 1)]]}


# ── 呼び口（python3 -m 初期設定.質問と回答 <口> < 入力.json）──────────────
# 入力の "表" は タブの名 → 格子（読む と同じ）。"問いの鍵"（と "顧客ID"）でその表の問いを選ぶ。振り分けの行は 行で受ける の形
# （属性の名でも列の名でもよい）。file の path で読み込まず、普通の import（`from 初期設定 import 質問と回答`）で使う 1 つの口。
口たち = ("読む", "振り分けを書く", "答えを振り分ける", "答えたちを振り分ける", "聞き直しの道", "聞き直す", "答えを原本へ入れる", "採用を解く", "チャットの答えを原本へ入れる")


def _問いを選ぶ(t: 表, 入力: dict) -> 問い:
    鍵, 顧客ID = _字(入力.get("問いの鍵")).strip(), 入力.get("顧客ID")
    xs = [q for q in t.問いたち if q.鍵 == 鍵 and (顧客ID is None or _社字(q.顧客ID) == _社字(顧客ID))]
    if len(xs) != 1:
        raise ValueError(f"表に問いの鍵 {鍵!r} の問いが {len(xs)} 行（1 行だけ選べる時に使う。顧客ID も渡すと絞れる）")
    return xs[0]


def _振り分けたち(xs) -> list[振り分け]:
    return [行で受ける("振り分け", f) for f in (xs or ())]


def _選択肢の振り分け(d) -> dict | None:
    return None if d is None else {k: _振り分けたち(v) for k, v in d.items()}


def 呼ぶ(名: str, 入力: dict):
    """CLI の 1 か所（試験もここを呼ぶ）。知らない口は ValueError。"""
    if "月ごと" in 入力:
        raise ValueError("月ごと は渡さない（毎月聞く問いかは 問いの行＝設問が返した行 の列 月ごと だけが決める）")
    t = 読む(入力.get("表") or {})
    if 名 == "読む":
        return t
    if 名 == "採用を解く":
        return 採用を解く(t, 入力["顧客ID"], 入力.get("仕事", ""), 入力.get("確認範囲"), 入力.get("支給月", ""))
    if 名 == "チャットの答えを原本へ入れる":
        return チャットの答えを原本へ入れる(入力["文"], 入力["日"], 入力.get("問いの鍵", ""), 今の表=t,
                                 訂正元=入力.get("訂正元"), 効く月=入力.get("効く月", ""))
    if 名 == "振り分けを書く":
        return 振り分けを書く(_振り分けたち(入力["振り分けたち"]), t.問いたち, [*t.振り分けたち, *t.効かない振り分けたち])
    if 名 == "答えを振り分ける":
        c = 入力.get("チャットの答え")
        return 答えを振り分ける(_問いを選ぶ(t, 入力), _振り分けたち(入力["振り分けたち"]), t,
                         チャットの答え=tuple(c) if c else None, 原本リンク=入力.get("原本リンク", ""), 効く月=入力.get("効く月", ""), 訂正元=入力.get("訂正元"))
    if 名 == "答えたちを振り分ける":
        組たち = []
        for x in 入力["問いたち"]:
            c = x.get("チャットの答え")
            組たち.append((_問いを選ぶ(t, x), _振り分けたち(x["振り分けたち"]),
                        {"チャットの答え": tuple(c) if c else None, "原本リンク": x.get("原本リンク", ""),
                         "効く月": x.get("効く月", ""), "訂正元": x.get("訂正元")}))
        return 答えたちを振り分ける(組たち, t)
    if 名 == "聞き直しの道":
        return 聞き直しの道(_問いを選ぶ(t, 入力), 入力["選んだ見出し"])
    if 名 == "聞き直す":
        if "問いの行" in 入力:
            raise ValueError("聞き直す に 問いの行 は渡さない（毎月聞く問いかは 1_問い の列 月ごと から読む）")
        return 聞き直す(t, _問いを選ぶ(t, 入力), 入力["選んだ見出し"], 入力["聞いた支給月"], 入力["聞いた日"],
                    入力.get("リンク", ""), _選択肢の振り分け(入力.get("選択肢の振り分け")), 入力.get("鍵"))
    if 名 == "答えを原本へ入れる":
        return 答えを原本へ入れる(_問いを選ぶ(t, 入力), 入力["選んだ見出し"], 入力["回答"], 入力["回答日"],
                         入力.get("受付", ""), 入力.get("原本の本文"), 入力.get("年度", ""), 今の表=t,
                         訂正元=入力.get("訂正元"), 効く月=入力.get("効く月", ""), 補足あり=入力.get("補足あり", False))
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
