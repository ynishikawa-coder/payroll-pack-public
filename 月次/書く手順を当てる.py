#!/usr/bin/env python3
"""書く手順を当てる — 口（月次・初期設定・管理表の純な口）が返した「書く手順」を、会社の置き場の Drive へ 1 つの命令で
当てる口（〔口: 書く手順を当てる〕の正本。パックが自分で Drive を開く。殻は Drive の口を直に打たない・python を手で組まない）。

使い方:
  python3 月次/口.py <口> < 入力.json > 手順.json         # 純な口（Drive を開かない）が 書く手順 を返す
  python3 月次/書く手順を当てる.py --会社 <会社> [--支給月 YYYY-MM --段 <0|1|2|3> [--回 給与|賞与]] [--根 <id>]
                                 [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--試しに書かない] < 手順.json

- --支給月 の時（月の置き場へ書く時）は、書く前に段の関所（月次/段の関所.py の 入る）を --段・--回（既定 給与）で通る。
  --段 が無い・7_段 がその段まで来ていない時は何も書かず止める（「前の段を 7_段 に書いてから」）。試し（書かない）は通らない。

- 標準入力は口の返す物（{書く手順 | 手順 | 残りの手順: [...], …}）か手順の並び。入力に 赤 が在れば 1 つも当てない。
- 当てるする: 値を書く・行を足す・スプレッドシートを作る（続く同じ file の タブを足す はここで一緒に作る）・ファイルを写す（Drive の口
  ファイルを複製する＝丸ごと写す。シートは全部のタブ＝台帳を書く前に 9_履歴 へ控える時も 1 枚目だけにならない）・
  ファイルを作る・md を書き換える（月次/決まりのmdを書き換える.py の 当てる へ渡す）・形を照らす（戻す手順の頭＝
  台帳へ書く.戻す手順を照らす で今の形と照らす）・在る file への タブを足す（Drive の口 タブを足す＝足りないタブだけ足す・
  既に在れば足さない）・file を移す（前＝月の置き場からの <フォルダ>/<名>・後＝後の根 が 会社の根 なら会社の置き場からの道。
  今を見て 移す／既に移した／移した後の名だけ変える のどれかにする・前と後の両方に在れば選ばず止める・フォルダは作らない。
  名も変える時は移す前に file へ移す元の印（Drive の口 印を書く）を書き、名だけ変えるのはその印が同じ移す元の file だけ）。
- 行を足す の行は名の行（{列の名: 値}）だけ。書いた後の姿を組む口（`_写しへ当てる`）1 つが、今のタブ（とその前の手順を当てた
  写し）の見出しへ 質問と回答.足す行を置く で名から置き、② はその行だけを書く。並びの行・見出しに無い名・型の無い空の表は
  訳を言って止める。質問と回答とマスタの外は、今のタブに同じ中身の行（`drive口.同じ行`）が在れば足さない＝Drive が足した後に
  返事が落ちて打ち直しても二重にならない。質問と回答とマスタで同じ鍵の行が増える書き込み（2 度足す・既に在る行を足す・
  値を書く で在る行をほかの行と同じ鍵にする）は 質問と回答.書いた後の表の外の訳 が訳つきで止める（黙って 1 つにしない。
  マスタの鍵の列は 段の解決.マスタの鍵の列＝読む口と同じ・鍵の無いタブと質問と回答は行の全部の列）。
- 当てない（赤で止める＝人の関所か別の命令）: 行を消す・タブを消す・置き場の行を消す（消すは戻せない＝人が Drive で消す。
  止めた返りの 人が消す に、手順の番号・ファイル・タブ・行・今の行の中身（行を消す）・訳を手順の順で置く。消す口は持たない）・
  移す・取り下げ・タブの名を変える・知らない「する」・管理表「段」（7_段）への 値を書く／行を足す（空のタブの 1 行目へ型の見出しを書くのは除く。段の行は
  月次/段の関所.py 終える だけが書く＝段を進めた形を関所の外で作らない）・タブ が 1 つのタブの名（空でない字）でない
  値を書く／行を足す（並びや数を渡されても型の誤りで落ちず、① で訳を付けて止める）。
- 書く先: 手順の ファイル を会社の置き場の名で引く（無ければ `型の口.タブの本(ファイル, タブ)` の本の名で引く・同じ命令の中で
  作った file）。ファイル の無い手順は 管理表。根／先 の 1_届いた物・2_出す物 は --支給月 の月の置き場（出口/出す.py と同じ引き方）、
  ほかの名は会社の置き場の名。
- 形の照らし（① の中）: 質問と回答（1_問い・3_振り分け）とマスタへの 行を足す／値を書く は、全部の手順を手元の表の写し
  （書く前に 1 度読んだ表・空の表と同じ命令で足すタブは空の格子）へ当て、当てた後の姿を `初期設定/質問と回答.py` の
  書いた後の表の外の訳 に通す（書く口と同じ照らしの正本・写さない＝手順の分け方・並べ方で照らしが割れない）。在る行の書き換えは
  書く口（_状態を書く・反映済みを照らして書く）が手順に付けた証（手元の鍵の HMAC＝`初期設定/_書く口の証.py`・値から組み直せない）が在る時だけ。1 つでも外なら何も書かず訳つきで止める。
  質問と回答・マスタを ファイルを写す で作る手順も止める（写した行が照らしを通らない）。
- 2 段で当てる: ① 全部の手順の書く先を引き、前（値を書く の 前）・格子・在る名・戻す手順の頭を照らす（1 つでも赤なら何も書かない）。
  ② 順に当てる。途中で落ちたら、当てた手順と 残りの手順（当てていない物）を返す＝残りの手順を渡して打ち直せば続きから当たる
  （同じ命令で作ったシートへの手順が残る時は、残りの頭に 作ったシートを引く＝作った名と親で引き直す手順を置く。手順は
  作った file の 印（id の写しでなく id から引いた短い字＝`_作った印`）を持ち、引き直した物の印が合わなければ止める＝
  この命令が作った物だけを引く。人が作った・名の合う別の file へは書かない）。
  作るシートの落ち所ごとの続き:
    作る前（file が無い）              → 残りは スプレッドシートを作る のまま＝作る
    file を作った後・タブをそろえる前   → 頭に 作ったシートを引く（タブ＝作るはずの並び）＝引き直して足りないタブを持たせる
                                         （Drive の口 作ったシートにタブを持たせる＝作ったばかりのシートにだけ打つ。足りない
                                         タブを足し、在るタブがどれも並びに無い 1 枚だけ（作った時の初めの 1 枚）ならそれを
                                         最初の名へ改名する・消さない・何度打っても同じ）
    タブの後・書く途中                  → 頭に 作ったシートを引く（タブ無し）＝引き直して続きを書く
    落ちた後に名で引けない              → 作る手順のまま＝次の打ちの ① が在る物を見つければ作り直さず止める
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
  stdout の JSON の訳から Drive の id の形は伏せる（`出口/出す.伏せる`）。
exit: 0＝当てた（か試しで通る）／2＝止めた（① で止めた時は何も書いていない・② で落ちた時は 当てた と 残りの手順 を返す）。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 出口.出す import 伏せる, フォルダのmime  # noqa: E402  訳から id を伏せる正本・フォルダの形
from 管理表 import 管理表 as 表  # noqa: E402  7_段 のタブの名の正本（型.json）


def _作った印(fid: str) -> str:
    """この命令が作ったシートの印（id から引いた 16 字＝id を出さずに、引き直した物が作った物かを照らす）。"""
    import hashlib
    return hashlib.sha256(fid.encode("utf-8")).hexdigest()[:16]


def _タブの字(t) -> str:
    """手順の タブ（1 つの名か、作ったシートを引く の持たせるタブの並び）を印の字にする。"""
    return "・".join(t) if isinstance(t, list) else str(t)


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


md口 = _読み込む("月次_決まりのmdを書き換える", ここ / "決まりのmdを書き換える.py")
台帳の名口 = _読み込む("月次_台帳の名", ここ / "台帳の名.py")   # 役の名（例 読んだままの勤怠）→ 今在るタブの名（例 1_読んだままの勤怠）の正本
台帳へ書く = _読み込む("月次_台帳へ書く", ここ / "台帳へ書く.py")

当てるする = ("値を書く", "行を足す", "スプレッドシートを作る", "タブを足す", "ファイルを写す", "ファイルを作る",
              "file を移す", "md を書き換える", "形を照らす", "作ったシートを引く")
人の関所 = {
    "行を消す": "行を消すは戻せない＝この命令で当てない（人が Drive で消す・消した後に書く手順を組み直す）",
    "タブを消す": "タブを消すは戻せない＝この命令で当てない（人が Drive で消す）",
    "置き場の行を消す": "事務所の設定「置き場」の行を消すは戻せない＝この命令で当てない（人が Drive で消す）",
}
def _段の見出しだけ(x: dict) -> bool:
    """空の 7_段 の 1 行目へ型の見出しだけを書く手順（管理表.py 立ち上げ）か。見出しは段を進めないので当ててよい。"""
    return x["する"] == "値を書く" and str(x.get("範囲") or "").startswith("A1:") and x.get("値") == [表.見出し("段")]


def _段のタブ() -> set[str]:
    """管理表「段」（7_段）のタブの名（役の名と Drive の名）。段の行を書く入口は 段の関所 終える の 1 つ＝ここでは書かない。"""
    return {"段", 表.Driveのタブ("段")}


_置き場の表 = ("事務所の設定", "置き場")   # 置き場の行を消す の行が在る所（drive口/置き場.py の 登録を読む と同じ表）
_字のまま = (None, "", "RAW")
# file を移す が移す前に file へ書く印の鍵（値＝移す元の 親の id/名）。移した後で名を変える前に落ちた後の打ち直しは、後のフォルダに
# 前の名で在る file のこの印が この手順の移す元 と同じ時だけ名を変える（同じ名の別の file を取り違えない）
移す元の印 = "給与のパック_移す元"


def _移す元(親id: str, 名: str) -> str:
    return f"{親id}/{名}"


class _止める(Exception):
    """① の照らしで止める（何も書かない）。"""


def _手順を読む(入力) -> list:
    if isinstance(入力, dict):
        for k in ("書く手順", "手順", "残りの手順"):
            if k in 入力:
                入力 = 入力[k]
                break
        else:
            raise ValueError("書く手順（口の返す物の 書く手順・手順・残りの手順 か手順の並び）が要る")
    if not isinstance(入力, list) or not all(isinstance(x, dict) and x.get("する") for x in 入力):
        raise ValueError("書く手順は「する」を持つ手順の並び")
    return 入力


def _月の物(口, 置き場: dict, 支給月: str | None) -> dict:
    """--支給月 の月の置き場 {1_届いた物: id, 2_出す物: id}（出口/出す.py の 出す置き場へ と同じ引き方・何も作らない）。"""
    from drive口 import 置き場 as 置
    from 芯 import 支給月の字
    if not 支給月:
        raise _止める("月の置き場（1_届いた物・2_出す物）へ書く手順は --支給月 YYYY-MM が要る")
    try:
        年, 月 = int(支給月[:4]), int(支給月[5:7])
    except ValueError:
        raise _止める(f"支給月: {支給月} が YYYY-MM でない") from None
    月ごと = 置き場.get(型の口.名("月ごと"))
    if not 月ごと:
        raise _止める(f"置き場: 会社の置き場に {型の口.名('月ごと')} が無い")
    当たり = [x["name"] for x in 口.子を並べる(月ごと)
            if x.get("mimeType") == フォルダのmime and (支給月の字.置き場の字を読む(x["name"]) or ())[:2] == (年, 月)]
    if len(当たり) != 1:
        raise _止める(f"置き場: {型の口.名('月ごと')} に {支給月} 支給の月のフォルダが {len(当たり)} つ（1 つでなければ選ばず止める）")
    return 置.月の置き場(口, 月ごと, 当たり[0])


class _引く:
    """書く先の名 → id（① で全部引く・② で作った file を足す）。"""

    def __init__(self, 口, 置き場: dict, 支給月: str | None):
        self.口, self.置き場, self.支給月 = 口, 置き場, 支給月
        self._月 = None
        self.作る名: dict[str, str] = {}   # 同じ命令で作る file の名 → 親の名（② で id に替える）
        self.作った: dict[str, str] = {}
        self.引いた: dict[str, str] = {}   # 前の打ちでこの命令が作ったシート（作ったシートを引く）の名 → id

    def 親(self, 名) -> str:
        if 名 in 型の口.物たち("月の物"):
            if self._月 is None:
                self._月 = _月の物(self.口, self.置き場, self.支給月)
            return self._月[名]
        if 名 and self.置き場.get(名):
            return self.置き場[名]
        raise _止める(f"置き場: 書く先「{名}」が会社の置き場に無い")

    def 本の名(self, x: dict) -> str:
        """手順の file を引く名（会社の置き場・作る・作ったの名）。型の中の名（例 2_マスタ＋役のタブ 会社）は
        `型の口.タブの本` で Drive の本の名へ直す＝名の層を直すのはここ 1 か所（_タブへ結ぶ がこの名で手順を書き直す）。"""
        名 = x.get("ファイル")
        if not 名:
            名 = 型の口.Driveの名("管理表")
        if 名 in self.作る名 or 名 in self.引いた or self.置き場.get(名):
            return 名
        try:
            本 = 型の口.タブの本(名, x.get("タブ"))
        except (KeyError, StopIteration, TypeError):
            本 = None
        if 本 and self.置き場.get(本):
            return 本
        raise _止める(f"置き場: file「{名}」が会社の置き場に無い（型の本の名でも引けない）")

    def ファイル(self, x: dict) -> str | None:
        """手順の file の id（同じ命令で作る file は None＝② で作った id を使う）。"""
        名 = self.本の名(x)
        if 名 in self.作る名:
            return None
        if 名 in self.引いた:
            return self.引いた[名]
        return self.置き場[名]


def _人が消す(口, 引く: "_引く", 手順: list) -> list[dict]:
    """人の関所の手順 → 人が Drive のどこで何を消すかの並び（消す口は持たない＝人が消し、消した後に書く手順を組み直す）。
    並びは手順の順（行を消す は口が下の行から順に組む＝この順に消せば番号がずれない）。行を消す は今の行の中身を添える
    （人が消す前に、消す行が手順を組んだ時の行かを見比べる）。引けない・読めない所は 中身 を空にして 訳 に書く。"""
    out = []
    for i, x in enumerate(手順):
        s = x["する"]
        if s not in 人の関所:
            continue
        e = {"手順": i + 1, "する": s, "訳": 人の関所[s]}
        if s == "置き場の行を消す":
            e.update({"ファイル": _置き場の表[0], "タブ": _置き場の表[1]})
            e["行"] = {k: v for k, v in x.items() if k != "する"}
        else:
            e.update({"ファイル": x.get("ファイル") or 型の口.Driveの名("管理表"), "タブ": x.get("タブ")})
        if s == "行を消す":
            e["行"] = x.get("行")
            try:
                n = int(x.get("行"))
                if n < 1:
                    raise ValueError
                今 = 口.表を読む(引く.ファイル(x), drive口.範囲(x.get("タブ"), f"A{n}:ZZ{n}"))
                e["中身"] = list(今[0]) if 今 else []
            except drive口.上限:
                raise
            except Exception as ex:  # noqa: BLE001  引けない・読めない＝中身を添えず訳に書く（人が Drive で見る）
                e["中身"] = None
                e["訳"] += f"（今の行が読めない: {type(ex).__name__}: {ex}）"
        out.append(e)
    return out


def _道を引く(口, 引く: "_引く", 道, 根) -> tuple[str, str]:
    """file を移す の 前・後（`<フォルダ>/…/<名>`）→ (親の id, 名)。頭のフォルダは置き場の名で引く（根＝会社の根 なら
    会社の置き場の名・無ければ月の置き場の 1_届いた物・2_出す物）。下のフォルダは名で引くだけで作らない。"""
    if not isinstance(道, str) or "/" not in 道.strip("/"):
        raise _止める(f"file を移す の道「{道}」が <フォルダ>/<名> でない")
    頭, *中, 名 = 道.strip("/").split("/")
    月の物 = 頭 in 型の口.物たち("月の物")
    if (根 == "会社の根") == 月の物:
        raise _止める(f"file を移す の道「{道}」: {'会社の根' if 根 == '会社の根' else '月の置き場'}からの道でない"
                     f"（{'後の根' if 根 else '根'} と頭のフォルダ「{頭}」が合わない）")
    親 = 引く.親(頭)
    for d in 中:
        f = 口.名で引く(親, d)
        if not f or f.get("mimeType") != フォルダのmime:
            raise _止める(f"file を移す の道「{道}」: フォルダ「{d}」が無い（作らない）")
        親 = f["id"]
    return 親, 名


def _範囲の頭(x: dict) -> tuple[str, list[list]]:
    if x.get("範囲"):
        値 = x.get("値")
        if not isinstance(値, list) or not all(isinstance(r, list) for r in 値):
            raise _止める(f"{x.get('タブ')}: 値を書く の 値 は 2 次元の並び")
        return str(x["範囲"]), 値
    if x.get("セル"):
        値 = x.get("値")
        return str(x["セル"]), (値 if isinstance(値, list) and all(isinstance(r, list) for r in 値) else [[値]])
    raise _止める(f"{x.get('タブ')}: 値を書く に 範囲 か セル が要る")


def _行たち(x: dict) -> list[dict]:
    """行を足す の 値＝名の行（{列の名: 値}）の並び。名の行でない物は 足す行を置く が訳を言って止める（並びの行は受けない）。"""
    値 = x.get("値")
    if not isinstance(値, list) or not 値:
        raise _止める(f"{x.get('タブ')}: 行を足す の 値 が空（名の行 {{列の名: 値}} の並びで渡す）")
    return 値


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def _写しへ当てる(写し: dict, s: str, x: dict, 間引く: bool = False) -> list[list[str]] | None:
    """1 つの 値を書く・行を足す を手元の表の写し（格子の字）へ当てる。当てた後の表を作るのはここ 1 か所:
    照らす（質問と回答.書いた後の表の外の訳）のはこの表で、② が書くのもここで決めた物だけ（値を書く＝手順の値・行を足す＝返す行）。
    ② は質問と回答・マスタの手順を自分で解き直さない（同じ中身の行を黙って 1 つにしない＝照らしが止めて直す所を言う）。"""
    後 = 写し["後"]
    if s == "値を書く":
        頭のセル, 値 = _範囲の頭(x)
        行0, 列0 = drive口.セルの番地(頭のセル.split(":")[0])
        for ri, r in enumerate(値):
            n = 行0 + ri
            while len(後) < n:
                後.append([])
            行 = 後[n - 1]
            for ci, v in enumerate(r):
                j = 列0 + ci
                while len(行) < j:
                    行.append("")
                行[j - 1] = "" if v is None else str(v)
        return None
    while 後 and not any(str(c).strip() for c in 後[-1]):
        後.pop()
    from 初期設定 import 質問と回答   # 表の型の正本（足す行を置く）
    足す = 質問と回答.足す行を置く(写し["名"], 写し["タブ"], 後, _行たち(x))   # 見出しの位置へ名で置く（表の型の正本）
    if 間引く:
        # 質問と回答・マスタの外＝同じ中身の行が在れば足さない（Drive が足した後に落ちて打ち直しても二重にならない。
        # 足す行は鍵か日を持つ＝同じ中身の 2 行は二重）。マスタの同じ鍵の行は書いた後の検査（段の解決.マスタの行の鍵）が止める＝ここでは見ない
        足す = [r for r in 足す if not any(drive口.同じ行(r, t) for t in 後)]
    後.extend([list(r) for r in 足す])
    return 足す


def 当てる(口, 会社の置き場: dict, 入力, *, 支給月: str | None = None, 書かない: bool = False) -> tuple[int, dict]:
    """書く手順を会社の置き場の Drive へ当てる。返り: (exit, stdout に出す JSON)。"""
    code, out = _当てる(口, 会社の置き場, 入力, 支給月=支給月, 書かない=書かない)
    if out.get("赤"):
        out["赤"] = 伏せる(out["赤"])
    return code, out


def _タブへ結ぶ(口, 引く: "_引く", 手順: list) -> list:
    """手順の `タブ`（役の名で組んでよい・例 読んだままの勤怠）→ その file に今在るタブの名（型の「名」・例 1_読んだままの勤怠）。
    `ファイル` も同じ所で引いた本の名（型の中の名 2_マスタ → Drive の本 マスタ）へ書き直す。
    結ぶのはここ 1 か所（どの命令の手順もここを通る＝1 回目・2 回目で名が割れない）。作る file・引けない file・結べないタブは
    そのまま（後の照らしが「タブが無い」で止める）。同じ命令で作る file の手順は結ばない（作るのはその名のまま）。"""
    在る: dict[str, list] = {}
    出す = []
    # 同じ命令で作る・作ったシートを引く file の名は、結ぶ前に手順から決める（① の後で埋まる 引く.作る名・引いた を待つと、
    # 型の中の名のままの名〔例 2_マスタ〕で作るシートへの手順が、置き場に在る本〔マスタ〕へ書き直されて在る方へ向く）
    作る = {y.get("名") for y in 手順 if isinstance(y, dict) and y.get("する") in ("スプレッドシートを作る", "作ったシートを引く")}
    for x in 手順:
        if not (isinstance(x, dict) and isinstance(x.get("タブ"), str) and x["タブ"].strip()) or x.get("ファイル") in 作る:
            出す.append(x)
            continue
        try:
            本 = 引く.本の名(x)
            fid = 引く.ファイル(x)
        except _止める:
            fid = None
        if fid is None:
            出す.append(x)
            continue
        if fid not in 在る:
            在る[fid] = list(口.タブを並べる(fid))
        # file とタブを一緒に Drive の名へ直す（タブだけ直すと 型の中の file の名＋Drive のタブの名 が割れて引けない）
        出す.append({**x, **({"ファイル": 本} if x.get("ファイル") else {}),
                     "タブ": 台帳の名口.タブの名("", x["タブ"], 在る[fid])})
    return 出す


def _当てる(口, 置き場: dict, 入力, *, 支給月, 書かない) -> tuple[int, dict]:
    def 止める(赤, 当てた=(), 残り=()):
        return 2, {"当てた": list(当てた), "残りの手順": list(残り), "赤": list(赤)}

    try:
        手順 = _手順を読む(入力)
    except ValueError as e:
        return 止める([f"形: {e}"])
    if isinstance(入力, dict) and 入力.get("赤"):
        return 止める(["口の返す物が赤（手順を当てない）: " + "・".join(map(str, 入力["赤"]))])

    # ── ① 全部引いて照らす（何も書かない） ──
    引く = _引く(口, 置き場, 支給月)
    赤: list[str] = []
    for i, x in enumerate(手順):
        s = x["する"]
        if s in 人の関所:
            赤.append(f"手順 {i + 1}: {人の関所[s]}")
        elif s not in 当てるする:
            赤.append(f"手順 {i + 1}: 「{s}」はこの命令で当てない（知らない手順か別の命令の物）")
        elif x.get("書き方") not in _字のまま:
            赤.append(f"手順 {i + 1}: 書き方「{x.get('書き方')}」は当てない（RAW だけ）")
        elif s in ("値を書く", "行を足す") and not (isinstance(x.get("タブ"), str) and x["タブ"].strip()):
            赤.append(f"手順 {i + 1}: {s} の タブ が 1 つのタブの名（字）でない（{type(x.get('タブ')).__name__}）")
        elif s in ("値を書く", "行を足す") and x.get("タブ") in _段のタブ() and not _段の見出しだけ(x):
            赤.append(f"手順 {i + 1}: 管理表「段」（{表.Driveのタブ('段')}）へはこの命令で書かない"
                      "（段の行は 月次/段の関所.py 終える だけが書く）")
    if 赤:
        code, out = 止める(赤)
        if any(x["する"] in 人の関所 for x in 手順):
            try:
                out["人が消す"] = _人が消す(口, 引く, 手順)
            except _止める as e:
                out["赤"].append(str(e))
        return code, out

    try:
        手順 = _タブへ結ぶ(口, 引く, 手順)
    except _止める as e:
        return 止める([str(e)])
    計画: list[tuple] = []   # (手順, する, 中身)
    md手順 = [x for x in 手順 if x["する"] == "md を書き換える"]
    頭 = [x for x in 手順 if x["する"] == "形を照らす"]
    格子: dict[str, dict] = {}
    from 初期設定 import 質問と回答   # 形の照らしの正本（書いた後の表の外の訳）
    写し: dict = {}   # (file, タブ) → {名, タブ, 前, 後}＝質問と回答・マスタの表の手元の写し（全部の手順を当てた後の姿で照らす）
    足したタブ: set = set()   # この命令で足す (file, タブ)＝写しの 前 は空の表
    足す先 = {(x.get("ファイル") or 型の口.Driveの名("管理表"), x.get("タブ")) for x in 手順 if x["する"] == "行を足す"}
    # ↑ 行を足す の在る (file, タブ)＝その前の 値を書く も写しへ当てる（足す行を置く が書いた後の見出しで名を置く）
    証たち: list = []   # 質問と回答の書く口が手順に付けた証（_行の証）
    try:
        if 頭:
            今 = {"シート": {}, "md": {}, "置き場": []}
            for x in 頭:
                if "md" in x:
                    try:
                        f = 口.名で引く(置き場.get(型の口.名("決まり")) or "", x["md"])
                    except drive口.上限:
                        raise
                    except Exception as e:  # noqa: BLE001
                        raise _止める(f"md {x['md']} が引けない（{type(e).__name__}: {e}）") from None
                    if f:
                        今["md"][x["md"]] = 口.字を読む(f["id"])
                elif "在る" in x:
                    # 頭の名が <フォルダ>/<名>（file を移す の前）なら、本体のその file を移す の 前の根 からの道で引く
                    # （置き場の名だけで引くと在る物も「無い」になり、戻す手順が当たらない）。引けなければ渡さない＝照らしが止める
                    try:
                        if "/" in str(x["在る"]).strip("/"):
                            根 = next((y.get("前の根") for y in 手順
                                      if y["する"] == "file を移す" and y.get("前") == x["在る"]), None)
                            if 口.名で引く(*_道を引く(口, 引く, x["在る"], 根)):
                                今["置き場"].append(x["在る"])
                        else:
                            引く.ファイル({"ファイル": x["在る"]})
                            今["置き場"].append(x["在る"])
                    except _止める:
                        pass
                else:
                    fid = 引く.ファイル(x)
                    タブたち = 今["シート"].setdefault(x.get("ファイル"), {})
                    if x.get("タブ") in 口.タブを並べる(fid):   # 無いタブは渡さない＝戻す手順を照らす が止める
                        タブたち[x.get("タブ")] = 口.表を読む(fid, drive口.範囲(x.get("タブ")))
            外 = 台帳へ書く.戻す手順を照らす(今, 手順)
            if 外:
                return 止める([f"戻す手順の頭: {m}" for m in 外])
        for i, x in enumerate(手順):
            s = x["する"]
            if s in ("形を照らす", "md を書き換える"):
                continue
            if s == "作ったシートを引く":
                名 = x.get("名")
                親 = 引く.親(x.get("根"))
                f = 口.名で引く(親, 名) if 名 else None
                if not f or 名 in 引く.作る名 or 名 in 引く.引いた:
                    raise _止める(f"手順 {i + 1}: 前の打ちで作ったシート「{名}」が {x.get('根')} に無い（人が消した・動かした＝今を確かめて手順を組み直す）")
                if not x.get("印") or x.get("印") != _作った印(f["id"]):
                    raise _止める(f"手順 {i + 1}: {x.get('根')} の「{名}」は前の打ちでこの命令が作ったシートでない（印が合わない＝"
                                 "人が作った・置き直した物へは書かない。今を確かめて手順を組み直す）")
                引く.引いた[名] = f["id"]
                タブ = x.get("タブ")
                if タブ is not None and (not isinstance(タブ, list) or not all(isinstance(t, str) and t for t in タブ)):
                    raise _止める(f"手順 {i + 1}: 作ったシートを引く の タブ はタブの名の並び")
                if not タブ:
                    計画.append((x, "既に在る", None))
                    continue
                # 作った後でタブをそろえる前に落ちたシート＝足りないタブを持たせてから続きを書く（足すだけ・消さない）
                在る = 口.格子を読む(f["id"])
                格子[f["id"]] = {**{t: drive口.新しいタブの格子 for t in タブ if t not in 在る}, **在る}
                計画.append((x, "作ったシートにタブを持たせる", (f["id"], タブ)))
                continue
            if s == "スプレッドシートを作る":
                名 = x.get("名")
                親 = 引く.親(x.get("根"))
                if not 名 or 名 in 引く.作る名:
                    raise _止める(f"手順 {i + 1}: スプレッドシートの名が無いか、同じ名を 2 度作る")
                if 口.名で引く(親, 名):
                    raise _止める(f"手順 {i + 1}: {x.get('根')} に「{名}」が既に在る（作り直さない＝今の物を確かめる）")
                タブ = [x.get("タブ")] + [y.get("タブ") for y in 手順[i + 1:]
                                       if y["する"] == "タブを足す" and y.get("ファイル") == 名]
                引く.作る名[名] = 親
                格子[名] = {t: drive口.新しいタブの格子 for t in タブ}
                計画.append((x, s, (親, 名, タブ)))
                continue
            if s == "タブを足す":
                if x.get("ファイル") in 引く.作る名:   # 同じ命令で作るシートのタブ＝作る時に一緒に作る
                    continue
                # 在るシートへ足りないタブを足す（Drive の口 タブを足す＝足すだけ・改名しない・消さない・何度打っても同じ）
                タブ = x.get("タブ")
                if not isinstance(タブ, str) or not タブ.strip():
                    raise _止める(f"手順 {i + 1}: タブを足す の タブ が無い")
                fid = 引く.ファイル(x)
                if fid not in 格子:
                    格子[fid] = dict(口.格子を読む(fid))
                if タブ in 格子[fid]:
                    計画.append((x, "既に在る", None))
                    continue
                格子[fid][タブ] = drive口.新しいタブの格子   # 続く 値を書く・行を足す が ① で足すタブを見る
                足したタブ.add((fid, タブ))
                計画.append((x, s, (fid, タブ)))
                continue
            if s == "file を移す":
                # 前の版を移す（前＝月の置き場から・後＝後の根 からの道）。在る所を見て何度打っても同じ:
                # 後に在り前に無い＝既に移した・前に在る＝移す・後の名が違い 後のフォルダに前の名で在る＝名だけ変える
                前親, 前名 = _道を引く(口, 引く, x.get("前"), x.get("前の根"))
                後親, 後名 = _道を引く(口, 引く, x.get("後"), x.get("後の根"))
                if any(y is not x and y["する"] == "file を移す" and y.get("前") == x.get("前") for y in 手順):
                    raise _止める(f"手順 {i + 1}: 同じ「{x.get('前')}」を 2 度移す")
                前, 後 = 口.名で引く(前親, 前名), 口.名で引く(後親, 後名)
                if 後 and 前:
                    raise _止める(f"手順 {i + 1}: 「{x.get('前')}」と「{x.get('後')}」の両方に在る（どちらかを選ばず止める＝人が今を確かめる）")
                if 後:
                    計画.append((x, "既に在る", None))
                    continue
                if 前:
                    計画.append((x, s, (前["id"], 後親, 後名 if 後名 != 前名 else None, _移す元(前親, 前名))))
                    continue
                途中 = 口.名で引く(後親, 前名) if 後名 != 前名 else None
                if 途中:   # 移した後で名を変える前に落ちた（移す前に書いた印が この手順の移す元 と同じ物だけ）
                    if 口.印を読む(途中["id"]).get(移す元の印) != _移す元(前親, 前名):
                        raise _止める(f"手順 {i + 1}: 移す元「{x.get('前')}」が無く、移す先のフォルダに同じ名の file が在るが"
                                    " この手順が移した印が無い（別の file かもしれない＝名を変えずに止める・人が今を確かめる）")
                    計画.append((x, "名を変える", (途中["id"], 後名)))
                    continue
                raise _止める(f"手順 {i + 1}: 移す元「{x.get('前')}」が無い（移す先「{x.get('後')}」にも無い＝人が今を確かめる）")
            if s == "ファイルを写す":
                if x.get("名") in (質問と回答.ファイル(), 型の口.Driveの名("マスタ")):
                    raise _止める(f"手順 {i + 1}: {x.get('名')} はファイルを写す で作らない（写した元の行が形の照らしを通らない）")
                親 = 引く.親(x.get("先"))
                if 口.名で引く(親, x.get("名")):
                    計画.append((x, "既に在る", None))
                    continue
                計画.append((x, s, (親, x.get("元"), x.get("名"))))
                continue
            if s == "ファイルを作る":
                親 = 引く.親(x.get("先"))
                本文 = x.get("本文")
                if not isinstance(本文, str) or not x.get("名"):
                    raise _止める(f"手順 {i + 1}: ファイルを作る の 名・本文 が要る")
                f = 口.名で引く(親, x["名"])
                if f:
                    if drive口.同じ字(口.ファイルを読む(f["id"]), 本文):
                        計画.append((x, "既に在る", None))
                        continue
                    raise _止める(f"手順 {i + 1}: {x.get('先')}/{x['名']} が既に在り中身が違う（上書きしない）")
                計画.append((x, s, (親, x["名"], 本文)))
                continue
            # 値を書く・行を足す
            名 = x.get("ファイル") or 型の口.Driveの名("管理表")
            写した行 = None   # 行を足す＝当てた後の表の見出しへ名で置いた行（② はこれだけを書く）
            fid = 引く.ファイル(x)
            タブ = x.get("タブ")
            if fid is not None:
                if fid not in 格子:
                    格子[fid] = 口.格子を読む(fid)
                g = 格子[fid]
            else:
                g = 格子[名]
            if タブ not in g:
                raise _止める(f"手順 {i + 1}: {名} に タブ「{タブ}」が無い")
            鍵 = (fid if fid is not None else 名, タブ)
            型の表 = 名 in (質問と回答.ファイル(), 型の口.Driveの名("マスタ"))
            if 型の表 or s == "行を足す" or (名, タブ) in 足す先:   # 行を足す の行は全部 当てた後の写しの見出しへ名で置く
                if 鍵 not in 写し:
                    前 = [] if fid is None or 鍵 in 足したタブ else \
                        [["" if v is None else str(v) for v in r] for r in 口.表を読む(fid, drive口.範囲(タブ))]
                    写し[鍵] = {"名": 名, "タブ": タブ, "前": 前, "後": [list(r) for r in 前]}
                try:
                    写した行 = _写しへ当てる(写し[鍵], s, x, 間引く=not 型の表)
                except ValueError as e:
                    raise _止める(f"手順 {i + 1}: {名}「{タブ}」: {e}") from None
                if 型の表:
                    証たち += [str(v) for v in (x.get("証") or [])]
            if s == "値を書く":
                頭のセル, 値 = _範囲の頭(x)
                if "前" in x:
                    if fid is None:
                        raise _止める(f"手順 {i + 1}: 作る file の値に 前 は照らせない")
                    今 = 口.表を読む(fid, drive口.範囲(タブ, 頭のセル.split(":")[0]))
                    今の字 = _字(今[0][0]) if 今 and 今[0] else ""
                    if 今の字 != _字(x["前"]):
                        raise _止める(f"手順 {i + 1}: {名}「{タブ}」{頭のセル} の今「{今の字}」が手順の 前「{_字(x['前'])}」と違う"
                                     "（人が直した・ほかの手が入った＝書かない。今を読んで手順を組み直す）")
                if "前の行" in x:
                    # 書く前に同じ行のほかの列も読んだ字のままかを照らす（書かない・照らすだけ＝字の型を書き換えない）
                    p = x["前の行"]
                    if fid is None or not isinstance(p, dict) or not isinstance(p.get("範囲"), str) \
                            or not isinstance(p.get("値"), list) or not all(isinstance(r, list) for r in p["値"]):
                        raise _止める(f"手順 {i + 1}: 前の行 は 在る file の {{範囲, 値（2 次元の並び）}}")
                    今 = 口.表を読む(fid, drive口.範囲(タブ, p["範囲"]))
                    for ri, r in enumerate(p["値"]):
                        for ci, v in enumerate(r):
                            if v is None:   # 照らさない列
                                continue
                            今の字 = _字(今[ri][ci]) if ri < len(今) and ci < len(今[ri]) else ""
                            if 今の字 != _字(v):
                                raise _止める(f"手順 {i + 1}: {名}「{タブ}」{p['範囲']} の今の {ci + 1} 列目「{今の字}」が"
                                             f"手順の 前の行「{_字(v)}」と違う（行が並べ替わった・人が直した＝書かない。今を読んで組み直す）")
                要 = drive口.要る格子(頭のセル.split(":")[0], 値)
                計画.append((x, s, (fid, 名, タブ, 頭のセル, 値, 要)))
            else:
                if 写した行 and max(len(r) for r in 写した行) > g[タブ][1]:
                    raise _止める(f"手順 {i + 1}: {名}「{タブ}」の列の数 {g[タブ][1]} より広い行を足す")
                計画.append((x, s if 写した行 else "既に在る", (fid, 名, タブ, 写した行)))
        for w in 写し.values():
            訳 = 質問と回答.書いた後の表の外の訳(w["名"], w["タブ"], w["前"], w["後"], 証たち)
            if 訳:
                raise _止める(f"{w['名']}「{w['タブ']}」へ形の外の値を書く（当てない・1 つも書かない）: " + "／".join(訳))
        if md手順:
            code, mo = md口.当てる(口, 置き場, {"手順": md手順}, 書かない=True)
            if code:
                return 止める([f"md: {m}" for m in mo.get("赤", [])])
    except _止める as e:
        return 止める([str(e)])

    if 書かない:
        return 0, {"当てた": [], "残りの手順": 手順, "試し": "書いていない",
                   "当てる": [f"{x['する']}: {x.get('ファイル') or x.get('名') or x.get('先') or '管理表'}"
                            f"{'／' + _タブの字(x['タブ']) if x.get('タブ') else ''}" for x in 手順]}

    # ── ② 順に当てる ──
    当てた: list[str] = []
    済み: set[int] = set()
    途中: dict[int, tuple[list[str], str]] = {}   # 作る途中で落ちて file だけ在るシートの手順 → (作るはずのタブの並び, id)

    def 残り():
        後 = [x for x in 手順 if id(x) not in 済み]
        # 作ったシートへの手順が残れば、頭に 作ったシートを引く を置く＝残りを渡せば同じシートへ続きから当たる
        # （置き場の表に無いシートを、作った名と親で引き直す。作り直さない・別の在る物と取り違えない）
        # 作る途中で落ちて file だけ在るシート（途中）は、作るはずのタブの並びを持たせて引き直す＝続きがタブをそろえる
        引き直す = [{"する": "作ったシートを引く", "根": x.get("根"), "名": x.get("名"),
                 "印": _作った印(引く.作った.get(x.get("名")) or 引く.引いた[x.get("名")])}
                for x in 手順 if x["する"] in ("スプレッドシートを作る", "作ったシートを引く") and id(x) in 済み
                and any(y.get("ファイル") == x.get("名") for y in 後)]
        引き直す += [{"する": "作ったシートを引く", "根": x.get("根"), "名": x.get("名"), "印": _作った印(途中[id(x)][1]),
                  "タブ": 途中[id(x)][0]} for x in 手順 if id(x) in 途中]
        return 引き直す + [x for x in 後 if id(x) not in 途中]

    def 印(x):
        return f"{x['する']}: {x.get('ファイル') or x.get('名') or x.get('先') or x.get('前') or '管理表'}" \
               f"{'／' + _タブの字(x['タブ']) if x.get('タブ') else ''}"

    try:
        for x, s, c in 計画:
            if s == "既に在る":
                pass
            elif s == "スプレッドシートを作る":
                親, 名, タブ = c
                try:
                    引く.作った[名] = 口.シートを作る(親, 名, タブ)
                except Exception:
                    # 作る打ち（file）とタブの打ちは別＝落ちた後に名で引いて在れば、この命令が作った途中の物
                    # （① で無いと照らしてから作った）。残りの頭で引き直してタブをそろえる。引けなければ作る手順のまま
                    # 返す＝次の打ちの ① が在る物を見つければ作り直さず止める。
                    try:
                        f = 口.名で引く(親, 名)
                    except Exception:  # noqa: BLE001
                        f = None
                    if f:
                        途中[id(x)] = (list(タブ), f["id"])
                        for y in 手順:
                            if y["する"] == "タブを足す" and y.get("ファイル") == 名:
                                済み.add(id(y))
                    raise
                for y in 手順:
                    if y["する"] == "タブを足す" and y.get("ファイル") == 名:
                        済み.add(id(y))
            elif s == "作ったシートにタブを持たせる":
                fid, タブ = c
                口.作ったシートにタブを持たせる(fid, タブ)
            elif s == "タブを足す":
                fid, タブ = c
                口.タブを足す(fid, [タブ])
            elif s == "file を移す":
                fid, 親, 新しい名, 元 = c
                if 新しい名:   # 移す前に移す元の印を書く（名を変える前に落ちた後の打ち直しが 同じ名の別の file を取り違えない）
                    口.印を書く(fid, 移す元の印, 元)
                口.移す(fid, 親)   # 移してから名を変える（間で落ちたら 次の打ちの ① が 後のフォルダの前の名 と印を見て名だけ変える）
                if 新しい名:
                    口.名を変える(fid, 新しい名)
            elif s == "名を変える":
                fid, 新しい名 = c
                口.名を変える(fid, 新しい名)
            elif s == "ファイルを写す":
                親, 元, 名 = c
                口.ファイルを複製する(元, 親, 名)   # 丸ごと写す（シートは全部のタブ・中身を手元へ持たない）
            elif s == "ファイルを作る":
                親, 名, 本文 = c
                口.ファイルを置く(親, 名, 本文.encode("utf-8"), "text/plain")
            elif s == "値を書く":
                fid, 名, タブ, セル, 値, 要 = c
                fid = fid or 引く.作った[名]
                行, 列 = 口.格子を読む(fid)[タブ]
                if 要[0] > 行 or 要[1] > 列:
                    口.格子を広げる(fid, タブ, max(行, 要[0]), max(列, 要[1]))
                口.表へ書く(fid, drive口.範囲(タブ, セル), 値)
            else:
                # 行を足す＝① で当てた後の写しの見出しへ名で置いた行をそのまま足す（解き直さない。質問と回答・マスタの外は
                # ① が読んだ今のタブと同じ中身の行を間引いた＝打ち直しても二重にならない）
                fid, 名, タブ, 写した行 = c
                fid = fid or 引く.作った[名]
                口.表へ足す(fid, drive口.範囲(タブ, "A1"), 写した行)
            済み.add(id(x))
            当てた.append(印(x) + ("（既に在った）" if s == "既に在る" else "（足りないタブを持たせた）" if s == "作ったシートにタブを持たせる"
                                 else "（名だけ変えた）" if s == "名を変える" else ""))
        for x in 手順:
            if x["する"] == "形を照らす":
                済み.add(id(x))
        if md手順:
            code, mo = md口.当てる(口, 置き場, {"手順": md手順})
            if code:
                return 止める([f"md: {m}" for m in mo.get("赤", [])], 当てた, 残り())
            for x in md手順:
                済み.add(id(x))
            当てた += [f"md を書き換える: {n}" for n in mo.get("書いた", [])]
            当てた += [f"md を書き換える: {n}（既に当たっていた）" for n in mo.get("既に当たっていた", [])]
    except Exception as e:  # noqa: BLE001  当てる途中で落ちた＝当てた物と残りを返す（残りを渡せば続きから当たる）
        return 止める([f"当てる途中で止まった: {type(e).__name__}: {e}"], 当てた, 残り())
    return 0, {"当てた": 当てた, "残りの手順": []}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="口の返す 書く手順 を会社の置き場の Drive へ当てる")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--支給月")
    ap.add_argument("--段")
    ap.add_argument("--回", default="給与")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--試しに書かない", action="store_true")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    try:
        入力 = json.load(sys.stdin)
    except ValueError as e:
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": [f"形: 標準入力が JSON でない（{e}）"]})
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
        if a.支給月 and not a.試しに書かない:   # 月の置き場へ書く時は段の関所を通る（通らなければ何も書かない）
            from 月次 import 段の関所 as 関   # 関所が 出口.出す を読むので、ここで遅れて読む
            try:
                if not a.段:
                    raise 関.止めた("段: --支給月 の時は --段 <0|1|2|3> が要る（段の関所を通ってから書く）")
                関.入る(口, 置き場, a.支給月, a.回, a.段)
            except 関.止めた as e:
                return 出す(2, {"当てた": [], "残りの手順": [], "赤": [str(e)]})
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*当てる(口, 置き場, 入力, 支給月=a.支給月, 書かない=a.試しに書かない))
    except drive口.上限 as e:   # ① の読む所の上限＝まだ何も書いていない（② の上限は 当てる が当てた物と返す）
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([str(e)])})
    except Exception as e:  # noqa: BLE001  ① の読む所の誤り（Drive の HttpError など）＝まだ何も書いていない・訳の id を伏せる
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([f"Drive を読む所で止まった（何も書いていない）: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
