#!/usr/bin/env python3
"""書く手順を当てる — 口（月次・初期設定・管理表の純な口）が返した「書く手順」を、会社の置き場の Drive へ 1 つの命令で
当てる口（〔口: 書く手順を当てる〕の正本。パックが自分で Drive を開く。殻は Drive の口を直に打たない・python を手で組まない）。
パックの中で Drive へ書く機械はこの `当てる` 1 つ（出口/出す.py の出す物と管理表を除く）。口（台帳へ書く・管理表・質問と回答・
出口/書き口 の表）は形（書く手順・表）だけを返し、Drive を開かない。書く前の照らし（表の形・見出し・会社）は
`_書いた後の外` の 1 か所で、見出しは 質問と回答._頭の外（書く口 足す行を置く と同じ正本）で照らす。

使い方:
  python3 月次/口.py <口> < 入力.json > 手順.json         # 純な口（Drive を開かない）が 書く手順 を返す
  python3 月次/書く手順を当てる.py --会社 <顧客ID> [--支給年月 YYYYMM [--回 月|賞与]] [--根 <id>]
                                 [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>] [--担当の組 <組>] < 手順.json

- --担当の組（1 つの組だけを受け持つ窓が渡す）: 事務所の 管理表 へ当たる手順（`管理表へ当たるか`）が在れば Drive を開かずに、
  会社の組が違う・会社が引けなければ何も書かずに止める（exit 3・標準出力に何も出さず、標準エラーに「担当の組と合わない（…）」）。
  下の 飛ばした の exit 3 は標準出力に {"飛ばした"} を出すので、標準出力が空かで分ける。

- --支給年月 の月の置き場へ書く時は、書く前に月次の処理の入口の関所（月次/段の関所.py の 入る）を --回（既定 月）で通る
  （止まり が「止めた」なら止める）。工程の欄（原本受領〜最終納品）は書かない＝その工程を終えた口が
  月次/月の表.py の 工程を書く で自分の欄だけ書く。
- 本番開始支給月より前（通常の月次処理の対象外）の月は
  何も書かず {"飛ばした"} と exit 3（回さない）。月の置き場のフォルダの名は今のまま（支給年月から引く）。
- 旧日付の空欄や月全体の未完了は、準備できた人の処理を止めない。明示された手動停止と、人ごとの入力・勤怠の関所は保つ。
- 成功・一部保存・失敗の後に、月次/月の表.py の共通口で書いた工程・変更・失敗だけを月の状態へ書く。業務が保存済みで管理表だけが
  更新できなければ exit 2 と保存状況を返し、管理表の同期だけを再開する。

- 標準入力は口の返す物（{書く手順 | 手順 | 残りの手順: [...], …}）か手順の並び。入力に 赤 が在れば 1 つも当てない。
- 当てるする: 値を書く・行を足す・スプレッドシートを作る（続く同じ file の タブを足す はここで一緒に作る）・ファイルを写す（Drive の口
  ファイルを複製する＝丸ごと写す。シートは全部のタブ＝1 枚目だけにならない）・
  ファイルを作る・形を照らす（戻す手順の頭＝
  台帳へ書く.戻す手順を照らす で今の形と照らす）・在る file への タブを足す（Drive の口 タブを足す＝足りないタブだけ足す・
  既に在れば足さない）・file を移す（前＝月の置き場からの <フォルダ>/<名>・後＝後の根 が 会社の根 なら会社の置き場からの道。
  今を見て 移す／既に移した／移した後の名だけ変える のどれかにする・前と後の両方に在れば選ばず止める・フォルダは作らない。
  名も変える時は移す前に file へ移す元の印（Drive の口 印を書く）を書き、名だけ変えるのはその印が同じ移す元の file だけ）。
- 行を足す の行は名の行（{列の名: 値}）だけ。書いた後の姿を組む口（`_写しへ当てる`）1 つが、今のタブ（とその前の手順を当てた
  写し）の見出しへ 質問と回答.足す行を置く で名から置き、② はその行だけを書く。並びの行・見出しに無い名・型の無い空の表は
  訳を言って止める。質問と回答とマスタの外は、今のタブに同じ中身の行（`drive口.同じ行`）が在れば足さない＝Drive が足した後に
  返事が落ちて打ち直しても二重にならない。マスタは、足す行と同じ事の行（`_マスタの同じ事の関数`＝鍵が同じで値の列の字も同じ・
  適用開始の字の書き方と出所だけ違う）が在れば足さない＝道具の字の都合を事務所への問いにしない。質問と回答とマスタで同じ鍵の行が増える書き込み（2 度足す・既に在る行を足す・
  値を書く で在る行をほかの行と同じ鍵にする）は 質問と回答.書いた後の表の外の訳 が訳つきで止める（黙って 1 つにしない。
  マスタの鍵の列は 型.json の列の "鍵": true（型の口.行の鍵の列）＝読む口と同じ・鍵の無いタブと質問と回答は行の全部の列）。
- 行を消す（パックの口が書いた行を、口が組んだ手順で消す）: 手順は 行（シートの行の番号）・鍵の列・前の行（手順を組んだ時の行の中身）を持つ。
  消すのはこの命令の 1 か所だけ（`drive口.消しを開く` ＋ `drive口.数えて消す`）＝同じタブの続く 行を消す を束ね、今の行が 前の行 と
  違えば何も消さず止め、消した後に読み直して鍵の列の値ごとの数が合うかを照らす。
- 列を消す（前の版で外した列＝型.json の 畳んだ列 のうち 移した先 を持つ列を消す。手順は 質問と回答 の口 古い列を数える が組む＝
  手順を組む段で 会社ごとの数え と 前の列 が見える）: ① で今のタブを読み直し、型.json の 移した先（同じタブの列の名か、別のタブの行の形＝そのタブも読む）と同じか・今の列が 前の列 と同じか・
  数えが同じか・値が在り移した先が空の行が 0 かを照らす（1 つでも外れれば何も消さない）。② で `drive口.数えて列を消す` が消す前に
  もう 1 度数え、消した後に読み直してほかの列の中身が同じかを照らす。消した事は 9_履歴 の書いた記録へ 列を消す の 1 行で残し
  （値は残さない）、消す前の数えは返りの 消した列 に置く。列を消す はほかの する と一緒に当てない（列が詰まる）。
- 当てない（赤で止める＝別の命令）: 移す・取り下げ・タブの名を変える・知らない「する」・管理表「月の表」（1_月ごとの進み具合）への 値を書く／行を足す（空のタブの 1 行目へ型の見出しを
  書くのは除く。工程の欄は 月次/月の表.py の 工程を書く で、止まり は 月次/段の関所.py だけが書く）・タブ が 1 つのタブの名（空でない字）でない
  値を書く／行を足す（並びや数を渡されても型の誤りで落ちず、① で訳を付けて止める）・式だけのタブ（型の形「見る」・
  質問と回答 の 0_一覧）への 値を書く／行を足す（書く道は Drive の口 式を書く 1 つ＝`型の口.式だけのタブか`）。
- 書く先: 手順の ファイル を会社の置き場の名で引く（無ければ `型の口.タブの本(ファイル, タブ)` の本の名で引く・同じ命令の中で
  作った file）。ファイル の無い手順は 管理表。根／先 の 1_届いた物・2_出す物 は --支給年月 の月の置き場（出口/出す.py と同じ引き方）、
  ほかの名は会社の置き場の名。
- 形の照らし（① の中）: 質問と回答（1_問い）・11_調べの記録 とマスタへの 行を足す／値を書く は、全部の手順を手元の表の写し
  （書く前に 1 度読んだ表・空の表と同じ命令で足すタブは空の格子）へ当て、当てた後の姿を `初期設定/質問と回答.py` の
  書いた後の表の外の訳 に通す（書く口と同じ照らしの正本・写さない＝手順の分け方・並べ方で照らしが割れない）。在る行の書き換えは
  書く口が手順に付けた証（手元の鍵の HMAC＝`初期設定/_書く口の証.py`・値から組み直せない）が在る時だけ。1 つでも外なら何も書かず訳つきで止める。
  マスタで止めるのは、この命令で変わった行の外だけ。書かない行（ほかの会社の行など）の前からの外れは止めず、返りの `知らせ` に置く。
  同じ外れは返りの `知らせの問い`（その行の会社への問いの元）にも置く。殻は 回した の 知らせの問い に入れ 設問.種を集める → まとめる へ。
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
exit: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）／0＝当てた／2＝止めた（① で止めた時は何も書いていない・② で落ちた時は 当てた と 残りの手順 を返す）。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 出口.出す import 伏せる, フォルダのmime  # noqa: E402  訳から id を伏せる正本・フォルダの形
from 管理表 import 管理表 as 表  # noqa: E402  月の表 のタブの名の正本（型.json）


def _作った印(fid: str) -> str:
    """この命令が作ったシートの印（id から引いた 16 字＝id を出さずに、引き直した物が作った物かを照らす）。"""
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


台帳の名口 = _読み込む("月次_台帳の名", ここ / "台帳の名.py")   # 役の名（例 読んだままの勤怠）→ 今在るタブの名（例 1_原本の勤怠（日））の正本
台帳へ書く = _読み込む("月次_台帳へ書く", ここ / "台帳へ書く.py")

当てるする = ("値を書く", "行を足す", "スプレッドシートを作る", "タブを足す", "ファイルを写す", "ファイルを作る",
              "file を移す", "形を照らす", "作ったシートを引く", "フォルダを作る", "ファイルを置く", "履歴へ動かす", "ファイルを書き換える",
              "行を消す", "列を消す")
作る手順 = ("フォルダを作る", "ファイルを置く", "ファイルを写す")   # 返りの 作った物 に id を返す手順（既に在った物の id も返す）
def _月の表の見出しだけ(x: dict) -> bool:
    """空の 月の表 の 1 行目へ型の見出しだけを書く手順（管理表.py 立ち上げ）か。見出しは段を進めないので当ててよい。"""
    return x["する"] == "値を書く" and str(x.get("範囲") or "").startswith("A1:") and x.get("値") == [表.見出し(表.月の表)]


def _月の表のタブ() -> set[str]:
    """管理表「月の表」（1_月ごとの進み具合）のタブの名（役の名と Drive の名）。工程の欄は 月の表.工程を書く で、止まり は段の関所で書く＝直には書かない。"""
    return {表.月の表, 表.Driveのタブ(表.月の表)}


_字のまま = (None, "", "RAW")
_表を触る = ("値を書く", "行を足す", "行を消す", "列を消す")   # 1 つのタブの行・列へ書く・消す手順（① でタブの名・式だけのタブ・月の表を照らす）
# file を移す が移す前に file へ書く印の鍵（値＝移す元の 親の id/名 の指紋）。移した後で名を変える前に落ちた後の打ち直しは、後のフォルダに
# 前の名で在る file のこの印が この手順の移す元 と同じ時だけ名を変える（同じ名の別の file を取り違えない）。
# 鍵の字は drive口.印の鍵の字 だけ（日本語の鍵は Google が 403 で拒む）。値は 親の id/名 そのままだと日本語の長い名で
# 鍵と値の上限（drive口.印の上限）を越えるので、sha256 の頭 32 字（同じ移す元かを比べるだけ＝中身は読まない）にする。
移す元の印 = "payroll_move_src"


def _移す元(親id: str, 名: str) -> str:
    return hashlib.sha256(f"{親id}/{名}".encode("utf-8")).hexdigest()[:32]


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
    """--支給年月 の月の置き場 {1_届いた物: id, 2_出す物: id}（出口/出す.py の 出す置き場へ と同じ引き方・何も作らない）。"""
    from drive口 import 置き場 as 置
    from 芯 import 支給月の字
    if not 支給月:
        raise _止める("月の置き場（1_届いた物・2_出す物）へ書く手順は --支給年月 YYYYMM が要る")
    x = 支給月の字.読む(支給月)
    if x is None:
        raise _止める(f"支給年月: {支給月} が読めない（6 桁の YYYYMM で渡す）")
    年, 月 = x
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


def _書くセル(x: dict) -> dict:
    """値を書く の手順が書くセル → 書く字（{(行, 列): 字}・行と列は 1 から）。"""
    頭のセル, 値 = _範囲の頭(x)
    r0, c0 = drive口.セルの番地(頭のセル.split(":")[0])
    return {(r0 + ri, c0 + ci): _字(v) for ri, r in enumerate(値) for ci, v in enumerate(r)}


def _書いた字へ前をそろえる(残り: list, 済んだ: list) -> list:
    """残りの 値を書く の 前・前の行 のうち、済んだ 値を書く（同じファイル・タブ）が書いたセルを書いた字へそろえた写しを返す
    （同じ行の D 列と F 列を別の手順で書き、D が済み F が残って落ちた時、打ち直しの F の照らしが D の書いた字で止まらない）。"""
    書いた: dict = {}
    for x in 済んだ:
        if x.get("する") == "値を書く" and x.get("ファイル") and isinstance(x.get("タブ"), str):
            書いた.setdefault((x["ファイル"], x["タブ"]), {}).update(_書くセル(x))
    if not 書いた:
        return 残り
    外 = []
    for y in 残り:
        w = 書いた.get((y.get("ファイル"), y.get("タブ"))) if y.get("する") == "値を書く" else None
        if not w or not ("前" in y or "前の行" in y):
            外.append(y)
            continue
        y = dict(y)
        if "前" in y and (y.get("範囲") or y.get("セル")):
            k = drive口.セルの番地(str(y.get("範囲") or y.get("セル")).split(":")[0])
            if k in w:
                y["前"] = w[k]
        p = y.get("前の行")
        if isinstance(p, dict) and isinstance(p.get("範囲"), str) and isinstance(p.get("値"), list):
            pr0, pc0 = drive口.セルの番地(p["範囲"].split(":")[0])
            y["前の行"] = {**p, "値": [[w.get((pr0 + ri, pc0 + ci), v) if v is not None else None
                                       for ci, v in enumerate(r)] if isinstance(r, list) else r
                                      for ri, r in enumerate(p["値"])]}
        外.append(y)
    return 外


def _行たち(x: dict) -> list[dict]:
    """行を足す の 値＝名の行（{列の名: 値}）の並び。名の行でない物は 足す行を置く が訳を言って止める（並びの行は受けない）。"""
    値 = x.get("値")
    if not isinstance(値, list) or not 値:
        raise _止める(f"{x.get('タブ')}: 行を足す の 値 が空（名の行 {{列の名: 値}} の並びで渡す）")
    return 値


def _字(v) -> str:
    return "" if v is None else str(v).strip()



def _写しへ当てる(写し: dict, s: str, x: dict, 間引く: bool = False, 落とした: list | None = None) -> list[list[str]] | None:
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
        # 足す行は鍵か日を持つ＝同じ中身の 2 行は二重）。マスタは下の else（同じ事の行だけ足さない・値の違う同じ鍵の行は書いた後の検査が止める）
        足す = [list(r) for r in 足す if not any(drive口.同じ行(r, t) for t in 後)]
        日の鍵 = 台帳へ書く.足す行の鍵(写し["名"], 写し["タブ"], 後[0]) if 後 else None
        if 日の鍵 is not None:   # 年の台帳の日・区間のタブは 1 日 1 行＝同じ日の行が在れば足さない（直すのは 台帳へ書く の口）
            在る = {日の鍵(t) for t in 後[1:] if any(str(c).strip() for c in t)}
            for r in 足す:
                if 日の鍵(r) in 在る:
                    raise ValueError(f"同じ日の行が在る（{'・'.join(日の鍵(r)[2:])}）＝日の行は足さない。"
                                     "直すのは python3 月次/口.py の 勤怠・答えを書く の手順（日を置き換える）")
                在る.add(日の鍵(r))
        足す = _受付で1つ選ぶ(写し, 後, 足す, 落とした)
    else:
        足す = [list(r) for r in 足す]
        if 写し["名"] == 型の口.Driveの名("マスタ") and 後:
            同じ事 = _マスタの同じ事の関数(写し["タブ"], 後[0])
            if 同じ事 is not None:   # 同じ事（字の書き方と出所だけ違う）の行が在れば足さない＝道具の都合を事務所への問いにしない
                残す = []
                for r in 足す:
                    if not any(同じ事(r, t) for t in 後[1:] + 残す):
                        残す.append(r)
                足す = 残す
    後.extend(足す)   # 返す行と同じ物（_受付で1つ選ぶ が後で先に足した行を置き換えると、先の手順が書く行も変わる）
    return 足す


# マスタの行の値でない列（値の出所の記録・型.json の 締めのルール・計算のルール の 出所）。同じ事かは比べない（出所は 11_調べの記録 にも残る）
_出所の列 = ("出所",)


def _マスタの同じ事の関数(タブ: str, 頭: list):
    """マスタのタブ（Drive の名か型の名）と見出し → (行 a, 行 b) が同じ事か の関数（鍵の列の無いタブ・型に無いタブは None）。
    同じ事＝鍵（段の解決.マスタの行の鍵＝読む口が同じ値と見る字のそろえ方・適用開始は支給月の字の正本でそろえる）が同じで、
    鍵でも出所でもない列（値）の字が全部同じ。鍵と値を同じそろえ方で見る 1 か所＝適用開始の字の書き方（YYYY.MM支給／YYYY-MM）や
    出所（問いの鍵／書類の名）だけ違う行は同じ事。値の違う行は同じ事でない（足す＝書いた後の照らしが止めて問う）。"""
    from 初期設定 import 質問と回答 as 問
    try:
        鍵, 鍵の名 = 問.表の鍵(型の口.Driveの名("マスタ"), タブ, 頭)   # 表の鍵を選ぶ 1 か所
    except Exception:  # noqa: BLE001  型に無いタブ＝比べる物が無い
        return None
    if 鍵 is None:
        return None
    頭 = [_字(c) for c in 頭]
    外へ = 型の口.Driveの列の読み替え(型の口.名("マスタ"))
    出所 = {外へ.get(c, c) for c in _出所の列}

    def 同じ事(a, b) -> bool:
        ka = 鍵(a)
        if ka is None or ka != 鍵(b):
            return False
        鍵の列 = set(鍵の名(a))
        n = max(len(a), len(b), len(頭))
        return all(_字(a[j] if j < len(a) else "") == _字(b[j] if j < len(b) else "") for j in range(n)
                   if not (j < len(頭) and (頭[j] in 鍵の列 or 頭[j] in 出所)))
    return 同じ事


def _受付で1つ選ぶ(写し: dict, 後: list, 足す: list, 落とした: list | None) -> list:
    """この命令で足す行（前の手順で足した行も含む）のうち、型の鍵（管理表の型.json の「鍵」）が同じで中身の違う行が来て、どちらかが
    受付番号（確認ページの送信の印 R<YYMMDD>-<英数 4 字>）を持つ時は、受付の日（R<YYMMDD>）のいちばん新しい行を 1 つ選ぶ（後の行が
    黙って勝つ・止まる、をしない）。後ろ 4 字は順を持たないので、同じ日の 2 つは選ばない（書いた後の照らしが止める）。後の行が勝てば先に足した行の中身をその場で置き換える（同じ行の物＝先の手順が書く行も変わる）。
    選ばなかった行は足さず 落とした へ置く＝当てる が 知らせ・知らせの問い に出す（問いの側で見える）。
    受付番号がどちらにも無い組・命令の前から同じ鍵の行が在る組は選ばない＝書いた後の照らし（同じ鍵の行が増えたら止める）がそのまま見る。"""
    if not 後 or not 足す or 写し["名"] not in (型の口.Driveの名("管理表"), 型の口.名("管理表")):
        return 足す
    if "月次_確認ページ" not in sys.modules:   # 確認ページ/ は package でない＝file から読む（初期設定/始める.py と同じ）
        _spec = importlib.util.spec_from_file_location("月次_確認ページ", Path(__file__).resolve().parent.parent / "確認ページ" / "確認ページ.py")
        sys.modules["月次_確認ページ"] = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(sys.modules["月次_確認ページ"])
    受付番号の形 = sys.modules["月次_確認ページ"].受付番号の形
    from 初期設定 import 質問と回答 as 問
    鍵, _ = 問.表の鍵(写し["名"], 写し["タブ"], 後[0])   # 表の鍵を選ぶ 1 か所（ここは管理表＝管理表.行の鍵）
    if 鍵 is None:
        return 足す
    if "前の鍵" not in 写し:
        写し["前の鍵"] = {鍵(r) for r in 写し["前"][1:]}
    足した = 写し.setdefault("足した", {})   # 鍵 → この命令で足した行（後 に入れた物そのもの）

    def 受付(r) -> str:
        return max((m for c in r for m in 受付番号の形.findall(str(c or ""))), default="")
    頭 = [str(c).strip() for c in 後[0]]
    残す: list = []
    for r in 足す:
        k = 鍵(r)
        先 = None if k is None or k in 写し["前の鍵"] else 足した.get(k)
        # 受付番号で順が決まるのは日の字（R<YYMMDD>）だけ＝後ろ 4 字は乱数・中身の印で順を持たない。
        # 同じ日の別の受付は新しい方が分からない＝選ばずに両方を残す（書いた後の照らしが同じ鍵の行の増えで止める）
        if 先 is None or drive口.同じ行(先, r) or not (受付(先) or 受付(r)) or 受付(先)[:7] == 受付(r)[:7]:
            残す.append(r)
            if k is not None and k not in 写し["前の鍵"]:
                足した.setdefault(k, r)
            continue
        前の中身 = list(先)
        if 受付(r)[:7] > 受付(先)[:7]:
            先[:] = r   # 後の行が新しい＝先に足した行の中身を置き換える
            勝ち, 負け = r, 前の中身
        else:
            勝ち, 負け = 前の中身, r
        if 落とした is not None:
            n = max(len(勝ち), len(負け))
            違う = [頭[j] for j in range(min(n, len(頭))) if 頭[j] and
                  str(勝ち[j] if j < len(勝ち) else "").strip() != str(負け[j] if j < len(負け) else "").strip()]
            落とした.append({"タブ": 写し["タブ"], "鍵": "・".join(map(str, k)), "受付": 受付(負け), "選んだ受付": 受付(勝ち),
                          "違う列": 違う, "行": dict(zip(頭, [str(c) for c in 負け]))})
    return 残す


def _マスタの変更(写し: dict) -> list[dict]:
    """マスタ（とマスタの変更の記録）へ書いた表の 前 と 後 から、変えた人の工程を戻す変更（月の状態.影響する工程 の形）。

    書いた口がその場で状態を書く: 前と後で違う行の NO を対象の鍵にする（NO の無い行＝会社の決まりが替わった時は対象を絞らない）。
    種は 給与設定（締めの段はここで戻さない＝値が替わった締めた人を開くのは 台帳へ書く.答えを書く手順 の 1 か所。
    そこが 開いた にした人を 締め直す人 で返し、勤怠設定 の変更を返す＝docs/設計/問いの輪.md ④）。11_調べの記録 は証拠の記録＝
    行が替わっても工程を戻さない（値が替わるのはマスタのタブで、それがここで戻す）。支給年月は付けない（当てる が月の表の
    この会社の途中の月へ＝_途中の月）。"""
    import re
    from collections import Counter
    from 初期設定 import 型の口
    本たち = {型の口.Driveの名("マスタ"), 型の口.名("マスタ")} | {t["本"] for t in 型の口.シートの型("マスタ")["タブ"] if t.get("本")}
    out: dict[str, set] = {}
    全部: set = set()
    for x in 写し.values():
        if x.get("名") not in 本たち or re.sub(r"^\d+_", "", _タブの字(x.get("タブ"))) == "調べの記録":
            continue
        前, 後 = ([[_字(v) for v in r] for r in x.get(k) or []] for k in ("前", "後"))
        頭 = 型の口.内の見出し(型の口.名("マスタ"), (後 or 前 or [[]])[0])   # 型の内の名で読む（Drive の 社員ID＝NO・畳んだ列 NO＝旧NO は読まない）
        違う = (Counter(map(tuple, 後[1:])) - Counter(map(tuple, 前[1:]))) + (Counter(map(tuple, 前[1:])) - Counter(map(tuple, 後[1:])))
        行たち = [dict(zip(頭, r)) for r in 違う if any(r)]
        if not 行たち:
            continue
        種 = "給与設定"
        if any(not r.get("NO") for r in 行たち):
            全部.add(種)
        else:
            out.setdefault(種, set()).update(r["NO"] for r in 行たち)
    return [{"種": 種, **({} if 種 in 全部 else {"対象の鍵": sorted(out[種])}),
             "理由": "マスタの値が替わった"}
            for 種 in sorted(set(out) | 全部)]


def _変更たち(入力) -> list[dict]:
    """口の返す物の `変更`（勤怠・マスタ・指示を書く口が、変えた人の工程を戻すために返す・月の状態.影響する工程 の形）の並び。
    1 つの辞書か辞書の並び。無ければ空。"""
    c = 入力.get("変更") if isinstance(入力, dict) else None
    if not c:
        return []
    cs = [c] if isinstance(c, dict) else c
    if not isinstance(cs, list) or not all(isinstance(x, dict) for x in cs):
        raise ValueError("変更 は 月の状態.影響する工程 の形の辞書か、その並び")
    return cs


def _その月の変更(入力, 支給年月: str, 回: str, 途中: set) -> list[dict] | None:
    """その月（と回）へ戻す変更。支給年月 の無い変更は 途中の月（_途中の月）にだけ渡す＝--支給年月 や手順の行の月でも、
    済み切った月は開かない。無ければ None。"""
    from 月次 import 月の表 as 月
    cs = [c for c in _変更たち(入力)
          if (月.支給年月(c["支給年月"]) == 支給年月 if c.get("支給年月") else (支給年月, 回) in 途中)
          and (not c.get("回") or 月.回(c["回"]) == 回)]
    return [{k: v for k, v in c.items() if k != "回"} for c in cs] or None


def _月で分けた変更(変更: list[dict]) -> dict:
    """同期する月を決める前に止まった時の変更を、月の在る物（支給年月・回ごと）と月の無い物に分ける。
    月の在る物はその月へ、月の無い物は済み切っていない月だけへ渡す（同期が錠の中で 月の表.月の無い変更を受けるか で決める）。"""
    from 月次 import 月の表 as 月
    在る: dict[tuple, list] = {}
    無い = []
    for c in 変更:
        if not c.get("支給年月"):
            無い.append(c)
            continue
        try:
            ym = 月.支給年月(c["支給年月"])
            k = 月.回(c["回"]) if c.get("回") else None
        except Exception:  # noqa: BLE001  読めない月はそのまま（同期の 保存した根拠を照らす が形で止める）
            ym, k = str(c["支給年月"]), c.get("回")
        在る.setdefault((ym, k), []).append({x: v for x, v in c.items() if x != "回"})
    out = {}
    if 在る:
        out["月の在る変更"] = [{"支給年月": ym, **({"回": k} if k else {}), "保存した根拠": {"変更": cs}}
                             for (ym, k), cs in sorted(在る.items(), key=lambda x: (x[0][0], x[0][1] or ""))]
    if 無い:
        out["月の無い変更"] = {"保存した根拠": {"変更": 無い}}
    return out


def _途中の月(口, 置き場: dict, 変更: list[dict]) -> set[tuple[str, str]]:
    """月を持たない変更（マスタ・答え）を同期で渡す月＝月の表のこの会社の行で、9 工程が済み切っておらず
    （月の表.月の無い変更を受けるか）、その変更が戻す工程のどれかが 完了 の月。同期を回す月を減らすため（1 月約 70 秒）の
    錠の外の絞りで、済み切った月を開かない守りは 状態を更新する が錠の中で決める。行が前の同期の失敗で古いと、完了に見えない月を外す。"""
    from 管理表 import 管理表 as 表, 月の状態 as 状態
    from 月次 import 月の表 as 月
    from 芯.字 import 同じ会社か
    out = set()
    for r in 表.行の辞書(表.月の表, 月._読む(口, 置き場)):
        if not 同じ会社か(r.get(表.顧客ID), 置き場.get("顧客ID")) or not r.get("支給年月"):
            continue
        ym = 月.支給年月(r["支給年月"])
        if 月.月の無い変更を受けるか(r) and any(r.get(n) == "完了" for c in 変更 for n in 状態.影響する工程(c, ym)):
            out.add((ym, 月.回(r.get("回") or "月")))
    return out


def _同期する月(口, 置き場: dict, 入力, 支給月, 回, 途中: set = frozenset()) -> list[tuple[str, str]]:
    """明示した支給月と、手順・行に出る月（この会社の行だけ）を返す。

    管理表の 月の表 にある会社の全部の月は足さない（1 月ごとに同期が約 70 秒かかり、
    書いていない月まで回していた）。書いた月だけを書く。月の出ない手順には月が無い。
    """
    from 月次 import 月の表 as 月
    from 芯.字 import 同じ会社か
    try:
        手順 = _手順を読む(入力)
    except ValueError:
        return []
    if not 手順:
        return [(月.支給年月(支給月), 月.回(回 or "月"))] if 支給月 else []
    月たち = {(月.支給年月(支給月), 月.回(回 or "月"))} if 支給月 else set()
    変更 = _変更たち(入力)
    for c in 変更:   # 書いた口が返した変更（変えた人の工程を戻す月）
        if c.get("支給年月"):
            月たち.add((月.支給年月(c["支給年月"]), 月.回(c.get("回") or 回 or "月")))
    月たち |= set(途中)   # 月を持たない変更（マスタ・答え）が戻す、この会社の途中の月の全部（_途中の月）
    for x in 手順:
        for r in x.get("値") if isinstance(x.get("値"), list) else []:
            if isinstance(r, dict) and r.get("支給年月") and 同じ会社か(r.get("顧客ID") or 置き場.get("顧客ID"), 置き場.get("顧客ID")):
                月たち.add((月.支給年月(r["支給年月"]), 月.回(r.get("回") or 回 or "月")))
    return sorted((m, k) for m, k in 月たち if 月.本番対象か(置き場, m))




def _書いた後の外(口, 引く: "_引く", 置き場: dict, 写し: dict, 格子: dict, 証たち=(), 知らせ: list | None = None,
               知らせの問い: list | None = None) -> list[str]:
    """全部の手順を当てた後の写しを、書く前に照らす → 止める訳の並び（空なら書いてよい）。書いた後の照らしはこの 1 か所:
    - 表の形: 写しごとに 質問と回答.書いた後の表の外の訳（1_問い・11_調べの記録・マスタの行の形と見出し・同じ鍵の行）。
    - 見出し: ほかの型の在る表（管理表＝管理表/型.json・マスタの別の本＝型.json）も、書いた後の見出しを 質問と回答._頭の外
      （書く口 足す行を置く と同じ見出しの照らしの正本）で照らす＝型に無い列・2 度在る列・要る列の欠けの見出しへは書かない。
    - 会社の取り違え: 置き場の 顧客ID（--会社）が在れば、マスタ（別の本の 変更の記録 も）・質問と回答（1_問い）の
      この命令で足す・書き換える行の 顧客ID が --会社 と同じ会社かを照らす（違う・空の行は書かない＝行の番号と訳）。
    ルールのタブ（締めのルール・計算のルール）へ答えを写す道は畳んだ（人の答えは 11_調べの記録 の 方法＝答え の行）。"""
    from 初期設定 import 質問と回答 as 問
    from 初期設定 import 答えの表 as 答
    from 芯.字 import 同じ会社か
    顧列 = 型の口.顧客IDの列()
    会社 = str(置き場.get("顧客ID") or "").strip()
    マ = 型の口.Driveの名("マスタ")
    別の本 = {t["本"] for t in 型の口.シートの型("マスタ")["タブ"] if t.get("本")}
    外: list[str] = []

    def 内のタブ(名, タブ):
        if 名 != マ and 名 not in 別の本:
            return None
        try:
            型の, _ = 問._マスタのタブ({}, タブ)
        except Exception:  # noqa: BLE001  型に無いタブ＝照らす物が無い
            return None
        return 型の.get("タブ") if 型の else None

    def 辞書(頭, r):
        r = list(r or [])
        return {k: str(v).strip() for k, v in zip(頭, r + [""] * (len(頭) - len(r))) if k}

    for w in 写し.values():
        外 += [f"{w['名']}「{w['タブ']}」: {t}"
              for t in 問.書いた後の表の外の訳(w["名"], w["タブ"], w["前"], w["後"], 証たち, 知らせ, 知らせの問い)]
        後 = 問._格子の字(w["後"])
        if not 後 or not any(c.strip() for c in 後[0]):
            continue
        # 管理表（管理表/型.json・畳んだ列が残る表も通す）とマスタの別の本（型.json）の見出し＝表の型を引く 1 か所 _書く表の型
        if (w["名"] in 別の本 or w["名"] in (型の口.Driveの名("管理表"), 型の口.名("管理表"))) and \
                (型 := 問._書く表の型(w["名"], w["タブ"], 管理表も=True)) is not None:
            どこ, シ, 役, _, 型たち = 型
            外 += 問._頭の外(どこ, 問._詰めた頭(後[0]), 型たち, None if シ is None else (シ, 役), 空=False)
        # 質問と回答・マスタの見出しは 書いた後の表の外の訳 が同じ _頭の外 で照らした
    if 外:
        return 外   # 表の形の外が在れば、行ごとの照らし（会社）は形の決まった表にだけ当てる
    if not 会社:
        return 外
    for w in 写し.values():
        名, タブ = w["名"], w["タブ"]
        前, 後 = 問._格子の字(w["前"]), 問._格子の字(w["後"])
        if 名 == 問.ファイル():
            if 問._タブの役(タブ) != "問い":
                continue
            h = 問._見出しの行(前 if any(any(c.strip() for c in r) for r in 前) else 後, {c: c for c in 答.問いの列})
        elif 内のタブ(名, タブ) is not None:
            h = 0
        else:
            continue
        if not 後 or len(後) <= h:
            continue
        頭 = [c.strip() for c in 後[h]]
        for n, p, r in 問._変わった行(前, 後, h):
            if not any(c.strip() for c in r):
                continue   # 在る行を空にする は 書いた後の表の外の訳 が止める
            d = 辞書(頭, r)
            どこ = f"{名}「{タブ}」の {n} 行目"
            if 顧列 in 頭 and not 同じ会社か(d.get(顧列), 会社):
                外.append(f"{どこ}: 顧客ID「{d.get(顧列, '')}」が --会社「{会社}」と違う（ほかの会社・事務所の行を書かない）")
    return 外


def 当てる(口, 会社の置き場: dict, 入力, *, 支給月: str | None = None, 回=None) -> tuple[int, dict]:
    """業務の書込みの後、成功・一部保存・失敗とも書いた工程・変更・失敗だけを月の状態へ書く（書いていない工程は評価し直さない）。"""
    from 月次 import 月の表 as 月
    try:
        入力 = 月.原本の版を付ける(口, 会社の置き場, 入力, 支給月)   # 原本の行には書く前の原本の版を必ず付ける
        code, out = _当てる(口, 会社の置き場, 入力, 支給月=支給月, 回=回)
        if code == 0 and isinstance(入力, dict) and 入力.get("締め直す人"):
            out["締め直す人"] = list(入力["締め直す人"])   # 口が 開いた にした人（[{NO, 支給月}]）＝手順 9 締める で締め直す
    except (Exception, KeyboardInterrupt) as e:
        code, out = 2, {"当てた": [], "残りの手順": [], "赤": [f"処理を中断した: {type(e).__name__}: {e}"]}
    if out.get("変更"):   # マスタへ書いた手順の 変えた人（_マスタの変更）も、書いた口の返した変更と同じ道で戻す
        入力 = {**(入力 if isinstance(入力, dict) else {"手順": 入力}), "変更": _変更たち(入力) + out["変更"]}
    if code != 3 and not out.get("飛ばした"):
        月たち, 同期, 根拠, 同期中, 変更, 途中 = [], [], None, None, None, set()
        try:
            月なし = [c for c in _変更たち(入力) if not c.get("支給年月")]
            途中 = _途中の月(口, 会社の置き場, 月なし) if 月なし else set()
            月たち = _同期する月(口, 会社の置き場, 入力, 支給月, 回, 途中)
            for m, k in 月たち:
                同期中, 根拠, 変更 = {"支給年月": m, "回": k}, None, None
                根拠 = 月.書込みの根拠(口, 会社の置き場, m, k, 入力) if code == 0 else None
                # 書いた口がその場で、変えた人の工程を戻す（書けた・一部だけ・1 つも書けなかったに関わらず戻す＝
                # 戻し過ぎは次の回で埋まる・戻し損ねは古い完了が残る。止まった後に残りの手順だけで打ち直しても変更は落ちない）
                変更 = _その月の変更(入力, m, k, 途中)
                結果 = 月.状態を更新する(口, 会社の置き場, m, k,
                    事実=根拠, 変更=変更,
                    失敗={"工程": "業務の保存", "理由": list(out.get("赤") or ["書込みを中断した"])} if code and 支給月 and 月.支給年月(支給月) == m else None)
                同期.append({"支給年月": m, "回": k, **結果})
            if 月たち:
                out.update({"管理表更新": "完了", "月の表": 同期})
        except (Exception, KeyboardInterrupt) as e:  # 業務の残りと管理表だけの再開を分ける
            out.update({"管理表更新": "未完了", "結果保存": "完了" if code == 0 else "一部または未完了",
                        "赤": list(out.get("赤") or []) + [f"管理表の同期: {type(e).__name__}: {e}"],
                        "再開": "月次/月の表.py 同期（同じ会社・支給年月・回。保存済みの業務手順は実行し直さない）"})
            if 同期:
                out["月の表"] = 同期
            if 同期中:
                out["同期が止まった月"] = 同期中
                # 同期できなかった月にも、その月へ戻す変更を残す（月の表.py 同期 --保存した根拠 に {"変更": …} を渡して戻す）
                out["未同期の月"] = [{"支給年月": m, "回": k,
                                     **({"保存した根拠": {"変更": v}} if (v := _その月の変更(入力, m, k, 途中)) else {})}
                                    for m, k in 月たち[len(同期):]]
            if not 月たち and _変更たち(入力):   # 同期する月を決める前に止まった（月の表を読めない等）＝変更を全部残す
                out["月を決められなかった変更"] = _月で分けた変更(_変更たち(入力))
                out["再開"] += ("。月を決められなかった変更は、月の在る変更 を各行の支給年月・回（回が無ければその月の各回）へ、"
                               "月の無い変更 を月の表でこの会社の 9 工程が済み切っていない月ごとに、その 保存した根拠 を"
                               " 同期 --保存した根拠 へ渡す（済み切った月へは同期が錠の中で月の無い変更を当てない）")
            if 根拠 or 変更:
                out["保存した根拠"] = {**(根拠 or {}), **({"変更": 変更} if 変更 else {})}
                out["再開記録が未保存の場合"] = "同期に --保存した根拠 を付け、保存した根拠の JSON を標準入力に渡す"
            code = 2
    if out.get("赤"):
        out["赤"] = 伏せる(out["赤"])
    return code, out


def _タブへ結ぶ(口, 引く: "_引く", 手順: list) -> list:
    """手順の `タブ`（役の名で組んでよい・例 読んだままの勤怠）→ その file に今在るタブの名（型の「名」・例 1_原本の勤怠（日））。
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


def _親を決める(引く: "_引く", i: int, x: dict, 出来た: dict):
    """手順の親: 親のid（id のまま）／親の手順（前の手順が作る物の番・1 から）／親・先（会社の置き場の名）。
    前の手順が同じ命令で作る物は ① で id が無い＝("手順", n) で返し ② で作った id に替える。"""
    if x.get("親のid"):
        return str(x["親のid"])
    if x.get("親の手順") is not None:
        n = x["親の手順"]
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= i:
            raise _止める(f"手順 {i + 1}: 親の手順 {n!r} はこの手順より前の手順の番（1 から）でない")
        return 出来た.get(n) or ("手順", n)
    return 引く.親(x.get("親") or x.get("先"))


def _中身の字(x: dict, i: int) -> bytes:
    import base64
    if "中身のbase64" in x:
        try:
            return base64.b64decode(str(x["中身のbase64"]), validate=True)
        except ValueError as e:
            raise _止める(f"手順 {i + 1}: 中身のbase64 が読めない（{e}）")
    v = x.get("中身")
    if isinstance(v, str):
        return v.encode("utf-8")
    if isinstance(v, (bytes, bytearray)):
        return bytes(v)
    raise _止める(f"手順 {i + 1}: ファイルを置く の 中身（字か bytes）か 中身のbase64 が要る")


def _ファイルの手順を組む(口, 引く: "_引く", i: int, x: dict, 出来た: dict, 質問と回答, 丸ごと写す: bool = False) -> tuple:
    """ファイルを写す・フォルダを作る・ファイルを置く・履歴へ動かす・ファイルを書き換える の ① （読むだけ）。在れば ("既に在る", id)。"""
    s = x["する"]
    if s == "ファイルを書き換える":   # 前（① で読んだ中身）と同じ時だけ書く。今が書く中身なら書かない
        fid = x.get("ファイルのid")
        if not fid or x.get("前") is None:
            raise _止める(f"手順 {i + 1}: ファイルを書き換える の ファイルのid・前 が要る")
        中身 = _中身の字(x, i)
        前 = x["前"].encode("utf-8") if isinstance(x["前"], str) else bytes(x["前"])
        今 = 口.ファイルを読む(fid)
        if 今 == 中身:
            return (x, "既に在る", fid)
        if 今 != 前:
            raise _止める(f"手順 {i + 1}: 書き換える file の今が 前 と違う（別の窓か人が書いた＝書かない）")
        return (x, s, (fid, 前, 中身))
    親 = _親を決める(引く, i, x, 出来た)
    後で = isinstance(親, tuple)   # 親を同じ命令で作る＝中はまだ空（在るかを引かない）

    def 在る(fid):
        出来た[i + 1] = fid
        return (x, "既に在る", fid)

    if s == "履歴へ動かす":
        fid = x.get("ファイルのid")
        if not fid:
            raise _止める(f"手順 {i + 1}: 履歴へ動かす の ファイルのid が要る")
        if not 後で and (口.親を読む(fid) or {}).get("親") == 親:
            return 在る(fid)
        return (x, s, (fid, 親))
    名 = x.get("名")
    if not 名:
        raise _止める(f"手順 {i + 1}: {s} の 名 が要る")
    f = None if 後で or 丸ごと写す else 口.名で引く(親, 名)   # 丸ごと写す の先は作ったばかりの写しの根の下（続きは呼ぶ側が作った id で持つ）
    if s == "ファイルを写す":
        if not 丸ごと写す and 名 in (質問と回答.ファイル(), 型の口.Driveの名("マスタ")):
            raise _止める(f"手順 {i + 1}: {名} はファイルを写す で作らない（写した元の行が形の照らしを通らない）")
        元 = x.get("元")
        if not 元:
            raise _止める(f"手順 {i + 1}: ファイルを写す の 元（写す元の id）が要る")
        return 在る(f["id"]) if f else (x, s, (親, 元, 名))
    if s == "フォルダを作る":
        if f:
            if (x.get("在れば") or "使う") == "止める":
                raise _止める(f"手順 {i + 1}: フォルダ「{名}」が既に在る（在れば 止める）")
            return 在る(f["id"])
        return (x, s, (親, 名))
    # ファイルを置く
    中身 = _中身の字(x, i)
    mime = str(x.get("mime") or "application/octet-stream")
    if f:
        if 口.ファイルを読む(f["id"]) == 中身:
            return 在る(f["id"])
        raise _止める(f"手順 {i + 1}: 「{名}」が既に在り中身が違う（上書きしない）")
    return (x, s, (親, 名, 中身, mime))


def 管理表へ当てる(口, 本: str, 手順: list[dict]) -> None:
    """管理表の変更セルを前値と照らして書き、同じ範囲を読戻す（書く窓は鍵ごとに 1 つ。それでも別の窓の書きと重なれば、束を書かずに止めて行を失わず・重ねない）。

    - 値を書く は「前」（計画した時に読んだ値）が要る。無い手順は書かない（版が違う）。続く 値を書く を 1 束にし、束の頭で
      要るタブを 1 回の頼みで読む（drive口.まとめて読む）。目当ての値なら飛ばし・前と同じなら束へ入れ・違えば 版が違う
      （別の窓が先に書いた＝読み直して組み直す。束のどれも書かない）。束は drive口 の 表へまとめて書く 1 回で書く
      （書く直前の前の値の照らしと読み返しも束で 1 回）。同じセルへ 2 度書く手順は、先の束を書いてから次の束へ入れる。
      「鍵」と「列」を持つ手順は、書く時に鍵で行を引き直す（別の窓が行を足して・空にして行の場所が変わっても同じ行へ書く）。
    - 行を足す は drive口.鍵で足す（足して読み戻し、同じ鍵の行が重なれば上の行を勝ちにし下の同じ行を空にする）。
    同じ会社・月を 1 台の上で直列にするのは月の共通更新口の錠。窓（機械）をまたぐ守りはここの前値の照合と読戻し。
    """
    from 初期設定 import 質問と回答
    from 管理表 import 管理表 as 表
    名 = 型の口.Driveの名("管理表")

    def 字(v):
        return "" if v is None else str(v)

    def 格子(g):
        return [[字(v) for v in row] for row in (g or [])]

    def 切る(g, 範囲, 値):
        """タブの格子 g から、範囲の頭のセルを左上に 値 と同じ形の矩形（無いセルは ""）。"""
        r0, c0 = drive口.セルの番地(範囲)
        w = max((len(r) for r in 値), default=1)
        return [[g[r0 - 1 + i][c0 - 1 + j] if r0 - 1 + i < len(g) and c0 - 1 + j < len(g[r0 - 1 + i]) else ""
                 for j in range(w)] for i in range(max(len(値), 1))]

    def 置く(g, 範囲, 値):
        r0, c0 = drive口.セルの番地(範囲)
        for i, row in enumerate(値):
            while len(g) < r0 + i:
                g.append([])
            r = g[r0 - 1 + i]
            for j, v in enumerate(row):
                while len(r) < c0 + j:
                    r.append("")
                r[c0 - 1 + j] = 字(v)

    def 番地たち(範囲, 値):
        r0, c0 = drive口.セルの番地(範囲)
        return {(r0 + i, c0 + j) for i, row in enumerate(値) for j in range(len(row))}

    def 同じ(今, want):
        return all(字(今[i][j]) == 字(v) for i, row in enumerate(want) for j, v in enumerate(row))

    def 鍵の関数(t, h):
        f, _ = 質問と回答.表の鍵(名, t, h)   # 表の鍵を選ぶ 1 か所（管理表＝管理表.行の鍵）
        return f

    i = 0
    while i < len(手順):
        s = 手順[i]
        t = s["タブ"]
        if s["する"] == "行を足す":
            g = 格子(口.表を読む(本, drive口.範囲(t)))
            while g and not any(c.strip() for c in g[-1]):
                g.pop()
            行 = 質問と回答.足す行を置く(名, t, g, s["値"])
            h = g[0] if g else []
            drive口.鍵で足す(口, 本, t, 行, 鍵の関数(t, h) if h else None, 何=f"管理表「{t}」", 読んだ表=g)
            i += 1
            continue
        if s["する"] != "値を書く":
            raise ValueError(f"管理表「{t}」: 当てない手順「{s['する']}」（行を足す・値を書く だけ）")
        束 = []
        while i + len(束) < len(手順) and 手順[i + len(束)]["する"] == "値を書く":
            束.append(手順[i + len(束)])
        for x in 束:
            if "前" not in x:
                raise drive口.版が違う("管理表: 前の値を持たない手順は書かない（読んでから手順を組み直す）")
        タブたち = list(dict.fromkeys(x["タブ"] for x in 束))
        鏡 = dict(zip(タブたち, [格子(g) for g in drive口.まとめて読む(口, 本, [drive口.範囲(t) for t in タブたち])]))
        書くたち: list[tuple] = []   # (タブ, 範囲, 値, 前)
        for x in 束:
            t = x["タブ"]
            範囲 = x.get("範囲") or x["セル"]
            if "鍵" in x and "列" in x:
                範囲 = _鍵で引いたセル(鏡[t], t, x["鍵"], x["列"], 表)
            値 = x["値"] if "範囲" in x else [[x["値"]]]
            今 = 切る(鏡[t], 範囲, 値)
            if 同じ(今, 値):
                continue
            前 = x["前"] if isinstance(x["前"], list) else [[x["前"]]]
            if not 同じ(今, 前):
                raise drive口.版が違う("管理表: 前の値と違う（再読して手順を組み直す）")
            if any(u == t and 番地たち(r, v) & 番地たち(範囲, 値) for u, r, v, _ in 書くたち):
                _管理表へまとめて書く(口, 本, 書くたち)   # 同じセルへ 2 度＝先の束を書いてから（束の中の前の値は書く前の姿）
                書くたち = []
            書くたち.append((t, 範囲, 値, 今))
            置く(鏡[t], 範囲, 値)
        _管理表へまとめて書く(口, 本, 書くたち)
        i += len(束)


def _管理表へまとめて書く(口, 本: str, 書くたち: list[tuple]) -> None:
    """管理表の (タブ, 範囲, 値, 前) たちを 表へまとめて書く 1 回で書く（前の値の照らし・読み返しも束で 1 回・
    合わなければ 版が違う＝束のどれも書かない）。空なら何もしない。"""
    if 書くたち:
        口.表へまとめて書く(本, [(drive口.範囲(t, r), 値) for t, r, 値, _ in 書くたち], 前の値=[前 for *_, 前 in 書くたち])


def _鍵で引いたセル(g: list[list[str]], t: str, 鍵: dict, 列: str, 表) -> str:
    """管理表のタブの今の姿 g で、鍵 {列の名: 値} の行（空の行は飛ばし、同じ鍵が重なれば上の行＝勝ち）の 列 のセル（A1）。
    行が無い・列が無いは 版が違う（読み直して組み直す）。"""
    h = [str(c).strip() for c in (g[0] if g else [])]
    if 列 not in h or any(k not in h for k in 鍵):
        raise drive口.版が違う("管理表: 見出しに列が無い（読み直して手順を組み直す）")
    from 初期設定 import 質問と回答 as 問
    f, _ = 問.表の鍵(型の口.Driveの名("管理表"), t, h)   # 表の鍵を選ぶ 1 か所（管理表＝管理表.行の鍵）
    if f is None:
        raise drive口.版が違う("管理表: 鍵の無いタブへ鍵で書く手順（読み直して手順を組み直す）")
    目当て = [""] * len(h)
    for k, v in 鍵.items():
        目当て[h.index(k)] = "" if v is None else str(v)
    k = f(目当て)
    for i, r in enumerate(g[1:], start=2):
        if any(str(c).strip() for c in r) and f(r) == k:
            return f"{表.列の字(h.index(列))}{i}"
    raise drive口.版が違う("管理表: 書く行が無い（読み直して手順を組み直す）")


class 当てられない(RuntimeError):
    """手順を当てる が止まった（赤・残りの手順・作った物は out に持つ）。"""

    def __init__(self, out: dict):
        # 字は出してよい字だけ（止めた型＝drive口.訳か ① の破った決まりと数・飛ばした＝本番開始より前）。赤 は生の字（Google の赤は要求の URL に id を、照らしの赤は木とタブの名を持つ）＝out にだけ持つ
        super().__init__(out.get("止めた型") or out.get("飛ばした") or f"当てる前の照らしで赤 {len(out.get('赤') or [])} つ")
        self.out = out


def 手順を当てる(口, 置き場: dict, 手順: list[dict], *, 支給月: str | None = None, 丸ごと写す: bool = False) -> dict:
    """パックの中の書き（出す物を置く・履歴へ動かす・写しの根を作る・管理表へ書く）を 当てる の 1 つの道で当てる。
    月の表の同期・原本の版を付ける はしない（呼ぶ側が 当てる の中＝回り込まない）。止まれば 当てられない（out 付き）。"""
    code, out = _当てる(口, 置き場, {"手順": 手順}, 支給月=支給月, 丸ごと写す=丸ごと写す)
    if code != 0:
        raise 当てられない(out)
    return out


def 作った物のid(out: dict, n: int) -> str:
    """手順を当てる の返しから 手順 n（1 から）が作った・既に在った物の id。"""
    for d in out.get("作った物") or []:
        if d["手順"] == n:
            return d["id"]
    raise 当てられない({"赤": [f"手順 {n} が物を作っていない"], "止めた型": f"手順 {n} が物を作っていない"})


def _当てる(口, 置き場: dict, 入力, *, 支給月, 回=None, 丸ごと写す: bool = False) -> tuple[int, dict]:
    """丸ごと写す は 写しの根へ本番の木を丸ごと写す時だけ（パックの中の口だけが渡す・手順の入力からは立たない）:
    ファイルを写す が 質問と回答・マスタ も写す（写した物は元と同じ＝形の照らしが要らない）。在るかを名で引かない
    （先は作ったばかりの写しの根の下＝同じ所の同じ名の物を取り違えない・続きは呼ぶ側が 作った物 の id で持つ）。
    写した物の中の本番の id を写しの id へ書き換える 値を書く も 丸ごと写す の内（中身は元と同じ・指す先だけ写しへ）＝
    管理表「月の表」の写しへも書く（月の表へ直に書かない決まりは本番の工程の欄を守る物・写しの書き換えは工程を進めない）。"""
    def 止める(赤, 当てた=(), 残り=()):
        return 2, {"当てた": list(当てた), "残りの手順": list(残り), "赤": list(赤)}

    try:
        手順 = _手順を読む(入力)
    except ValueError as e:
        return 止める([f"形: {e}"])
    if isinstance(入力, dict) and 入力.get("赤"):
        return 止める(["口の返す物が赤（手順を当てない）: " + "・".join(map(str, 入力["赤"]))])

    # ── ① 全部引いて照らす（何も書かない） ──
    # 赤 は手順ごとの生の字（木とタブの名を持つ）、決まり は破った決まりの字（id・名を持たない）＝止めた型 に数ごと出す
    引く = _引く(口, 置き場, 支給月)
    赤: list[str] = []
    決まり: dict[str, int] = {}
    for i, x in enumerate(手順):
        s = x["する"]
        if s not in 当てるする:
            k, d = "知らない手順か別の命令の物", f"「{s}」はこの命令で当てない"
        elif x.get("書き方") not in _字のまま:
            k, d = "書き方は RAW だけ", f"書き方「{x.get('書き方')}」は当てない"
        elif s in _表を触る and not (isinstance(x.get("タブ"), str) and x["タブ"].strip()):
            k, d = "タブ が 1 つのタブの名（字）でない", f"{s} の タブ が {type(x.get('タブ')).__name__}"
        elif s in _表を触る and 型の口.式だけのタブか(x.get("ファイル") or 型の口.Driveの名("管理表"), x["タブ"]):
            k, d = ("式だけのタブへ書かない（Drive の口 式を書く だけが正本の式 1 つを置く＝値が残ると式が広がれず #REF! になる）",
                    f"{s}（{x.get('ファイル')}／{x['タブ']}）")
        elif (s in _表を触る and x.get("タブ") in _月の表のタブ() and not _月の表の見出しだけ(x)
              and not 丸ごと写す):
            k, d = (f"管理表「月の表」（{表.Driveのタブ(表.月の表)}）へ直には書かない"
                    "（工程の欄は 月次/月の表.py の 工程を書く で・止まり は 月次/段の関所.py だけが書く）", s)
        else:
            continue
        赤.append(f"手順 {i + 1}: {d}: {k}")
        決まり[k] = 決まり.get(k, 0) + 1
    if 赤:
        code, out = 止める(赤)
        out["止めた型"] = f"当てる前の照らしで赤 {len(赤)} つ（" + "・".join(f"{k} {n}" for k, n in 決まり.items()) + "）"
        return code, out
    if 支給月:
        from 月次 import 月の表 as 月
        if not 月.本番対象か(置き場, 支給月):
            return 3, {"当てた": [], "残りの手順": [], "飛ばした": "本番開始支給月より前（通常の月次処理の対象外）"}

    try:
        手順 = _タブへ結ぶ(口, 引く, 手順)
    except _止める as e:
        return 止める([str(e)])
    計画: list[tuple] = []   # (手順, する, 中身)
    出来た: dict[int, str] = {}   # 手順の番（1 から）→ ① で既に在ると引けた物の id（親の手順 で後の手順の親に使う）
    頭 = [x for x in 手順 if x["する"] == "形を照らす"]
    格子: dict[str, dict] = {}
    from 初期設定 import 質問と回答   # 形の照らしの正本（書いた後の表の外の訳）
    写し: dict = {}   # (file, タブ) → {名, タブ, 前, 後}＝質問と回答・マスタの表の手元の写し（全部の手順を当てた後の姿で照らす）
    足したタブ: set = set()   # この命令で足す (file, タブ)＝写しの 前 は空の表
    # ↑ 行を足す の在る (file, タブ)＝その前の 値を書く も写しへ当てる（足す行を置く が書いた後の見出しで名を置く）
    証たち: list = []   # 質問と回答の書く口が手順に付けた証（_行の証）
    知らせ: list = []   # 書かない行の前からの外れ（マスタ）＝止めずに返す（K5）
    知らせの問い: list = []   # 同じ外れのその行の会社への問いの元（殻が 回した の 知らせの問い に入れ 設問.種を集める へ＝窓 13）
    落とした: list = []   # 同じ鍵の行を受付番号で 1 つ選んで足さなかった行（_受付で1つ選ぶ）
    try:
        if 頭:
            今 = {"シート": {}, "置き場": []}
            for x in 頭:
                if "在る" in x:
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
        前の読み: dict = {}   # (fid, タブ, 範囲) → ① の読み（① は書かない＝同じ打ちの中で読み直さない）

        def _前を読む(i, x, fid, タブ, 範囲):
            """値を書く の 前・前の行 の照らしの読み。同じファイルの残りの 値を書く の照らしをまとめて 1 回で読む
            （問いが 7 つでも Sheets の 1 分の枠を問いの数だけ使わない）。"""
            k = (fid, タブ, 範囲)
            if k not in 前の読み:
                ks = [k]
                for y in 手順[i:]:   # この手順の読みも同じ 1 回へ（照らしの頭・前の行・書く範囲）
                    if y.get("する") != "値を書く" or y.get("ファイル") != x.get("ファイル") or not y.get("タブ"):
                        continue
                    if "前の行" in y and isinstance(y["前の行"], dict) and isinstance(y["前の行"].get("範囲"), str):
                        ks.append((fid, y["タブ"], y["前の行"]["範囲"]))
                    if "前" in y and (y.get("範囲") or y.get("セル")):
                        ks.append((fid, y["タブ"], str(y.get("範囲") or y.get("セル")).split(":")[0]))
                ks = [kk for kk in dict.fromkeys(ks) if kk not in 前の読み]
                for kk, v in zip(ks, drive口.まとめて読む(口, fid, [drive口.範囲(t, r) for _f, t, r in ks])):
                    前の読み[kk] = v
            return 前の読み[k]

        for i, x in enumerate(手順):
            s = x["する"]
            if s == "形を照らす":
                continue
            if s == "作ったシートを引く":
                名 = x.get("名")
                親 = x.get("親のid") or 引く.親(x.get("根"))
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
                足したタブ.update((f["id"], t) for t in タブ if t not in 在る)   # ① で持たせるタブ＝写しの 前 は空の表
                計画.append((x, "作ったシートにタブを持たせる", (f["id"], タブ)))
                continue
            if s == "スプレッドシートを作る":
                名 = x.get("名")
                親 = x.get("親のid") or 引く.親(x.get("根"))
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
            if s in ("ファイルを写す", "フォルダを作る", "ファイルを置く", "履歴へ動かす", "ファイルを書き換える"):
                計画.append(_ファイルの手順を組む(口, 引く, i, x, 出来た, 質問と回答, 丸ごと写す))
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
            if s == "行を消す":
                # パックの口が書いた行を消す（行番号は 1 始まり・見出しの行は消さない）。消すのは ② の 1 か所だけ
                # （drive口.消しを開く ＋ drive口.数えて消す＝今の行が 前の行 と違えば消さず止め、消した後に数を照らす）
                名 = x.get("ファイル") or 型の口.Driveの名("管理表")
                タブ, 行, 前の行, 鍵の列 = x.get("タブ"), x.get("行"), x.get("前の行"), x.get("鍵の列")
                if not isinstance(行, int) or isinstance(行, bool) or 行 < 2:
                    raise _止める(f"手順 {i + 1}: 行を消す の 行 は 2 以上の数（見出しの下の行）")
                if not isinstance(鍵の列, str) or not 鍵の列.strip() or not isinstance(前の行, list):
                    raise _止める(f"手順 {i + 1}: 行を消す の 鍵の列（数える列の見出し）と 前の行（消す行の今の中身）が要る")
                fid = 引く.ファイル(x)
                if fid is None:
                    raise _止める(f"手順 {i + 1}: {名} はまだ無い（作る file の行は消せない）")
                if fid not in 格子:
                    格子[fid] = 口.格子を読む(fid)
                if タブ not in 格子[fid]:
                    raise _止める(f"手順 {i + 1}: {名} に タブ「{タブ}」が無い")
                計画.append((x, s, (fid, タブ, 行, 前の行, 鍵の列.strip())))
                continue
            if s == "列を消す":
                # 前の版で外した列を消す（質問と回答 の口 古い列を数える が組んだ手順）。消すのは ② の 1 か所だけ
                # （drive口.消しを開く ＋ drive口.数えて列を消す）。ここでは消す物を見せるだけ＝今のタブを読み、同じ数えで照らす:
                # 列 が 型.json の畳んだ列で 移した先 が同じ（型.json が正本）・今の列が 前の列 と同じ・数え が同じ・合わない行が 0
                名 = x.get("ファイル")
                タブ, 列, 先, 鍵の列 = x.get("タブ"), x.get("列"), x.get("移した先"), x.get("鍵の列")
                if not all(isinstance(v, str) and v.strip() for v in (名, 列)) or not (isinstance(先, dict) or (isinstance(先, str) and 先.strip())) \
                        or not isinstance(x.get("前の列"), list):
                    raise _止める(f"手順 {i + 1}: 列を消す の ファイル・列・移した先・前の列 が要る")
                型の = 質問と回答._書く表の型(名, タブ)
                if 型の is None or 型の[1] is None or 型の口.Driveの移した先(型の[1], 型の[2]).get(列) != 先:
                    raise _止める(f"手順 {i + 1}: {名}「{タブ}」の「{列}」は型.json で 移した先「{drive口.移した先の字(先)}」を持つ畳んだ列でない（消さない）")
                if any(y is not x and y.get("する") != "列を消す" for y in 手順):
                    raise _止める(f"手順 {i + 1}: 列を消す はほかの する と一緒に当てない（列が詰まり、後の手順の照らしがずれる）")
                fid = 引く.ファイル(x)
                if fid is None:
                    raise _止める(f"手順 {i + 1}: {名} はまだ無い")
                if fid not in 格子:
                    格子[fid] = 口.格子を読む(fid)
                if タブ not in 格子[fid] or (isinstance(先, dict) and 先["タブ"] not in 格子[fid]):
                    raise _止める(f"手順 {i + 1}: {名} に タブ「{タブ}」か 移した先のタブが無い")
                try:
                    先の格子 = 口.表を読む(fid, drive口.範囲(先["タブ"])) if isinstance(先, dict) else None
                    数 = drive口.古い列を数える(口.表を読む(fid, drive口.範囲(タブ)), 列, 先, 鍵の列=鍵の列, 先の格子=先の格子)
                except drive口.版が違う as e:
                    raise _止める(f"手順 {i + 1}: {e}") from None
                if 数["列"] is None or 数["前の列"] != drive口.列の値([[c] for c in x["前の列"]], 0) or 数["数え"] != x.get("数え"):
                    raise _止める(f"手順 {i + 1}: {名}「{タブ}」の「{列}」が手順を組んだ時と違う（数え直して組み直す）")
                if 数["合わない行の数"]:
                    raise _止める(f"手順 {i + 1}: 「{列}」に値が在り「{drive口.移した先の字(先)}」が空の行が {数['合わない行の数']} 行ある（消さない）")
                計画.append((x, s, (fid, タブ, 列, 数["前の列"], 先, 鍵の列)))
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
            # 値を書く・行を足す は全部 当てた後の写しへ当て、書いた後の表を照らす（管理表・台帳など型の無い表も同じ鍵の行が
            # 増えたら止める＝質問と回答.書いた後の表の外の訳）。行を足す の行は当てた後の写しの見出しへ名で置く
            if 鍵 not in 写し:
                前 = [] if fid is None or 鍵 in 足したタブ else \
                    [["" if v is None else str(v) for v in r] for r in 口.表を読む(fid, drive口.範囲(タブ))]
                写し[鍵] = {"名": 名, "タブ": タブ, "前": 前, "後": [list(r) for r in 前]}
            書く前の姿 = [list(r) for r in 写し[鍵]["後"]]   # 値を書く の ② の照らし（このセルの書く前の字＝① で読んだ表へ前の手順を当てた姿）
            try:
                写した行 = _写しへ当てる(写し[鍵], s, x, 間引く=not 型の表, 落とした=落とした)
            except ValueError as e:
                raise _止める(f"手順 {i + 1}: {名}「{タブ}」: {e}") from None
            if 型の表:
                証たち += [str(v) for v in (x.get("証") or [])]
            if s == "値を書く":
                頭のセル, 値 = _範囲の頭(x)
                if ("前" in x or "前の行" in x) and fid is None:
                    raise _止める(f"手順 {i + 1}: 作る file の値に 前・前の行 は照らせない")
                # 照らしは 1 つの形: 照らす各セルの今は手順の 前（前の行）の字か、そのセルをこの打ちのどれかの 値を書く
                # （同じファイル・タブ）が書くならその書く字（＝前の打ちが書けて読み戻す前に落ちた所。② が「既に書いてあった」で飛ぶ）。
                # どの手順も書かない列はいつも照らす。前の打ちで済んだ手順が書いた字は 残りの手順 の 前・前の行 へそろえて返してある。
                r0, c0 = drive口.セルの番地(頭のセル.split(":")[0])
                書く字たち: dict = {}
                for y in 手順:
                    if y.get("する") == "値を書く" and y.get("ファイル") == x.get("ファイル") and y.get("タブ") == x.get("タブ"):
                        for k, v in _書くセル(y).items():
                            書く字たち.setdefault(k, set()).add(v)

                def 通る(今の字, 前の字, 行, 列):
                    return 今の字 == 前の字 or 今の字 in 書く字たち.get((行, 列), ())

                if "前" in x:
                    今 = _前を読む(i, x, fid, タブ, 頭のセル.split(":")[0])
                    今の字 = _字(今[0][0]) if 今 and 今[0] else ""
                    if not 通る(今の字, _字(x["前"]), r0, c0):
                        raise _止める(f"手順 {i + 1}: {名}「{タブ}」{頭のセル} の今「{今の字}」が手順の 前「{_字(x['前'])}」と違う"
                                     "（人が直した・ほかの手が入った＝書かない。今を読んで手順を組み直す）")
                if "前の行" in x:
                    # 書く前に同じ行のほかの列も読んだ字のままかを照らす（書かない・照らすだけ＝字の型を書き換えない）
                    p = x["前の行"]
                    if not isinstance(p, dict) or not isinstance(p.get("範囲"), str) \
                            or not isinstance(p.get("値"), list) or not all(isinstance(r, list) for r in p["値"]):
                        raise _止める(f"手順 {i + 1}: 前の行 は 在る file の {{範囲, 値（2 次元の並び）}}")
                    今 = _前を読む(i, x, fid, タブ, p["範囲"])
                    pr0, pc0 = drive口.セルの番地(p["範囲"].split(":")[0])
                    for ri, r in enumerate(p["値"]):
                        for ci, v in enumerate(r):
                            if v is None:   # 照らさない列
                                continue
                            今の字 = _字(今[ri][ci]) if ri < len(今) and ci < len(今[ri]) else ""
                            if not 通る(今の字, _字(v), pr0 + ri, pc0 + ci):
                                raise _止める(f"手順 {i + 1}: {名}「{タブ}」{p['範囲']} の今の {ci + 1} 列目「{今の字}」が"
                                             f"手順の 前の行「{_字(v)}」と違う（行が並べ替わった・人が直した＝書かない。今を読んで組み直す）")
                要 = drive口.要る格子(頭のセル.split(":")[0], 値)
                r0, c0 = drive口.セルの番地(頭のセル.split(":")[0])
                書く前 = [[書く前の姿[r0 - 1 + ri][c0 - 1 + ci]
                         if r0 - 1 + ri < len(書く前の姿) and c0 - 1 + ci < len(書く前の姿[r0 - 1 + ri]) else ""
                         for ci in range(len(r))] for ri, r in enumerate(値)]
                計画.append((x, s, (fid, 名, タブ, 頭のセル, 値, 要, 書く前)))
            else:
                if 写した行 and max(len(r) for r in 写した行) > g[タブ][1]:
                    raise _止める(f"手順 {i + 1}: {名}「{タブ}」の列の数 {g[タブ][1]} より広い行を足す")
                計画.append((x, s if 写した行 else "既に在る", (fid, 名, タブ, 写した行, 書く前の姿)))
        for d in 落とした:   # 同じ鍵の行を受付番号で 1 つ選んだ残り＝足さず、問いの側で見える（止めない）
            知らせ.append(f"{d['タブ']}: 同じ鍵（{d['鍵']}）の行が この命令に 2 つ以上: 受付 {d['選んだ受付']} の行を書き、"
                       f"受付 {d['受付'] or '無し'} の行は書かない（どちらが正かは問いで直す）")
            顧 = str(d["行"].get(型の口.顧客IDの列()) or "").strip()
            知らせの問い.append({"会社": 顧, "顧客ID": 顧, "タブ": d["タブ"], "行": d["鍵"], "列": (d["違う列"] or [""])[0],
                              "前": " ／ ".join(f"{k}: {v}" for k, v in d["行"].items() if k and str(v).strip()),
                              "訳": "", "出所": "書く手順", "人": [],
                              "くわしく": f"同じ行へ 2 つの答えが届きました。受付 {d['選んだ受付']} の答えを書き、"
                                          f"受付 {d['受付'] or '無し'} の答えは書いていません。違えば教えてください。"})
        訳 = _書いた後の外(口, 引く, 置き場, 写し, 格子, 証たち, 知らせ, 知らせの問い)   # 書いた後の照らしの 1 か所（書く前・1 つも書かない）
        if 訳:
            raise _止める("書く口の外・形の外の値を書く（当てない・1 つも書かない）: " + "／".join(訳))
    except _止める as e:
        return 止める([str(e)])

    # ── ② 順に当てる ──
    当てた: list[str] = []
    済み: set[int] = set()
    途中: dict[int, tuple[list[str], str]] = {}   # 作る途中で落ちて file だけ在るシートの手順 → (作るはずのタブの並び, id)

    def 残り():
        # 親の手順 で前の手順が作った物を指す手順は、作った id の 親のid へ直して返す（残りは番が詰まる＝番のままでは別の手順を指す）
        後 = [x for x in 手順 if id(x) not in 済み]
        後 = [{k: v for k, v in {**x, "親のid": 作った物[x["親の手順"]]}.items() if k != "親の手順"}
              if x.get("親の手順") in 作った物 else x for x in 後]
        # 作ったシートへの手順が残れば、頭に 作ったシートを引く を置く＝残りを渡せば同じシートへ続きから当たる
        # （置き場の表に無いシートを、作った名と親で引き直す。作り直さない・別の在る物と取り違えない）
        # 作る途中で落ちて file だけ在るシート（途中）は、作るはずのタブの並びを持たせて引き直す＝続きがタブをそろえる
        引き直す = [{"する": "作ったシートを引く", "根": x.get("根"), **({"親のid": x["親のid"]} if x.get("親のid") else {}), "名": x.get("名"),
                 "印": _作った印(引く.作った.get(x.get("名")) or 引く.引いた[x.get("名")])}
                for x in 手順 if x["する"] in ("スプレッドシートを作る", "作ったシートを引く") and id(x) in 済み
                and any(y.get("ファイル") == x.get("名") for y in 後)]
        引き直す += [{"する": "作ったシートを引く", "根": x.get("根"), **({"親のid": x["親のid"]} if x.get("親のid") else {}), "名": x.get("名"), "印": _作った印(途中[id(x)][1]),
                  "タブ": 途中[id(x)][0]} for x in 手順 if id(x) in 途中]
        return 引き直す + _書いた字へ前をそろえる([x for x in 後 if id(x) not in 途中], [x for x in 手順 if id(x) in 済み])

    def 印(x):
        return f"{x['する']}: {x.get('ファイル') or x.get('名') or x.get('先') or x.get('前') or (x.get('元の名') or 'file' if x.get('ファイルのid') else '管理表')}" \
               f"{'／' + _タブの字(x['タブ']) if x.get('タブ') else ''}"

    # 値を書く の照らし（書く直前の読み）は、同じシートの分をまとめて 1 回で読む（drive口.まとめて読む）＝
    # 問いが 7 つでも Sheets の 1 分の枠を問いの数だけ使わない。照らしの読みは この打ちが其のセルへ書く手前の今の字
    # （書けば其のセルの読みを捨てる・行を足せば其のタブの読みを捨てる＝鍵で揃えると下の行が空になる）。
    # 書くのは続く同じシートの 値を書く を束ねて 1 回（drive口 の 表へまとめて書く が前の値を照らし・書き・読み返す）
    照らし: dict = {}   # (fid, タブ, セル) → 今の格子
    番 = {id(x): i + 1 for i, x in enumerate(手順)}
    作った物: dict[int, str] = {}   # 手順の番 → 作った（既に在った）物の id

    def _親のid(親):
        if isinstance(親, tuple):
            if 親[1] not in 作った物:
                raise _止める(f"親の手順 {親[1]} が物を作っていない（フォルダを作る・ファイルを置く・ファイルを写す の番を渡す）")
            return 作った物[親[1]]
        return 親

    def _作った物():
        return [{"手順": n, "する": 手順[n - 1]["する"], "名": 手順[n - 1].get("名") or "", "id": v}
                for n, v in sorted(作った物.items())]
    書き待ち: list = []   # 束ねて まだ書いていない 値を書く（書けて読み返すまで 済み にしない＝落ちても残りに残り、打ち直しは「既に書いてあった」で飛ぶ）

    def _枠(セル, 値):
        r0, c0 = drive口.セルの番地(セル)
        r1, c1 = drive口.要る格子(セル.split(":")[0], 値)
        return r0, c0, r1, c1

    def _セルの枠(セル):   # 範囲の字の枠（尾が読めなければ大きく取る＝重なると見て読み直す）
        r0, c0 = drive口.セルの番地(セル)
        try:
            r1, c1 = drive口.セルの番地(セル.split(":")[1]) if ":" in セル else (r0, c0)
        except ValueError:
            r1, c1 = 10 ** 9, 10 ** 9
        return r0, c0, r1, c1

    def _重なる(a, b):
        return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]

    def _格子の字(今, 値):
        今 = 今 or []
        return [[_字(今[ri][ci]) if ri < len(今) and ci < len(今[ri]) else "" for ci in range(len(r))]
                for ri, r in enumerate(値)]

    def _照らしを読む(fid, タブ, セル):
        k = (fid, タブ, セル)
        if k not in 照らし:   # 残りの 値を書く のうち同じシートでまだ読んでいない物をまとめて読む
            ks = list(dict.fromkeys([k] + [(c[0], c[2], c[3]) for x2, s2, c2 in 計画 if s2 == "値を書く"
                                           for c in [c2] if c[0] == fid and id(x2) not in 済み
                                           and (c[0], c[2], c[3]) not in 照らし]))
            for kk, v in zip(ks, drive口.まとめて読む(口, fid, [drive口.範囲(t, セ) for _f, t, セ in ks])):
                照らし[kk] = v
        return 照らし[k]

    def _書く():
        """書き待ち（同じシート・同じ照らし方の 値を書く）を 1 回で書く。前の値の照らしと読み返しは drive口 が束で 1 回ずつ。
        作ったシートへの書きは前の値を照らさない（① で空と決めたシート・打ち直しは途中まで書けている＝読み返しだけ）。"""
        if not 書き待ち:
            return
        fid, 作った = 書き待ち[0][1], 書き待ち[0][7]
        口.表へまとめて書く(fid, [(drive口.範囲(w[2], w[3]), w[4]) for w in 書き待ち],
                       前の値=None if 作った else [w[6] for w in 書き待ち])
        for w in 書き待ち:
            済み.add(id(w[0]))
            当てた.append(印(w[0]))
        書き待ち.clear()

    def _書けたかを読む():
        """書く途中で落ちた時: 書き待ちのうち今が書く字の物だけ 済み にする（違えば残りに残す＝打ち直しの ① が照らす）。"""
        if not 書き待ち:
            return
        for w, 今 in zip(list(書き待ち), drive口.まとめて読む(口, 書き待ち[0][1], [drive口.範囲(w[2], w[3]) for w in 書き待ち])):
            if _格子の字(今, w[4]) == [[_字(v) for v in r] for r in w[4]]:
                済み.add(id(w[0]))
                当てた.append(印(w[0]))
        書き待ち.clear()

    消し待ち: list[tuple] = []   # 同じタブの続く 行を消す（数えて消す へ 1 回で渡す）
    消した数: list[dict] = []

    消した列: list[dict] = []
    開いた口: list = []

    def _消せる口():
        """この命令が消しを開く 1 か所（行を消す・列を消す が同じ開けた口を使う）。"""
        if not 開いた口:
            開いた口.append(drive口.消しを開く(口, "月次/書く手順を当てる.py"))
        return 開いた口[0]

    def _消す():
        """消し待ちを消す＝この命令が行を消す 1 か所（消しを開く で開けた口を 数えて消す へ渡す）。"""
        if not 消し待ち:
            return
        fid, タブ, 鍵の列 = 消し待ち[0][1]
        数 = drive口.数えて消す(_消せる口(), fid, タブ,
                              [(w[2], w[3]) for w in 消し待ち], 鍵の列=鍵の列)
        for k in [k for k in 照らし if k[0] == fid and k[1] == タブ]:   # 行がずれた＝其のタブの照らしは読み直す
            照らし.pop(k)
        for w in 消し待ち:
            済み.add(id(w[0]))
            当てた.append(印(w[0]))
        消した数.append({"タブ": タブ, "鍵の列": 鍵の列, "消した行": len(消し待ち),
                        "前と後": {k: list(v) for k, v in 数.items() if v[0] != v[1]}})
        消し待ち.clear()

    # ② の手順の種ごとの当て方（する → 関数）。関数は 当てた の印へ添える字を返す。None は ここで 済み に入れない
    # （値を書く・行を消す は続く同じ物と束ねて _書く・_消す が済みにする／既に書いてあった時は関数の中で済みにする）
    def _既に在る(x, c):
        if c:
            作った物[番[id(x)]] = c
        return "（既に在った）"

    def _スプレッドシートを作る(x, c):
        親, 名, タブ = c
        try:
            引く.作った[名] = 口.シートを作る(親, 名, タブ)
        except (Exception, KeyboardInterrupt):
            # 作る打ち（file）とタブの打ちは別＝落ちた後に名で引いて在れば、この命令が作った途中の物
            # （① で無いと照らしてから作った）。残りの頭で引き直してタブをそろえる。引けなければ作る手順のまま
            # 返す＝次の打ちの ① が在る物を見つければ作り直さず止める。
            try:
                f = 口.名で引く(親, 名)
            except (Exception, KeyboardInterrupt):  # 作成後の中断でも元の失敗と再開手順を保つ
                f = None
            if f:
                途中[id(x)] = (list(タブ), f["id"])
                for y in 手順:
                    if y["する"] == "タブを足す" and y.get("ファイル") == 名:
                        済み.add(id(y))
            raise
        作った物[番[id(x)]] = 引く.作った[名]
        for y in 手順:
            if y["する"] == "タブを足す" and y.get("ファイル") == 名:
                済み.add(id(y))
        return ""

    def _作ったシートにタブを持たせる(x, c):
        fid, タブ = c
        口.作ったシートにタブを持たせる(fid, タブ)
        return "（足りないタブを持たせた）"

    def _タブを足す(x, c):
        fid, タブ = c
        口.タブを足す(fid, [タブ])
        return ""

    def _fileを移す(x, c):
        fid, 親, 新しい名, 元 = c
        if 新しい名:   # 移す前に移す元の印を書く（名を変える前に落ちた後の打ち直しが 同じ名の別の file を取り違えない）
            口.印を書く(fid, 移す元の印, 元)
        口.移す(fid, 親)   # 移してから名を変える（間で落ちたら 次の打ちの ① が 後のフォルダの前の名 と印を見て名だけ変える）
        if 新しい名:
            口.名を変える(fid, 新しい名)
        return ""

    def _名を変える(x, c):
        fid, 新しい名 = c
        口.名を変える(fid, 新しい名)
        return "（名だけ変えた）"

    def _ファイルを写す(x, c):
        親, 元, 名 = c
        作った物[番[id(x)]] = 口.ファイルを複製する(元, _親のid(親), 名)   # 丸ごと写す（シートは全部のタブ・中身を手元へ持たない）
        return ""

    def _フォルダを作る(x, c):
        親, 名 = c
        作った物[番[id(x)]] = 口.フォルダを作る(_親のid(親), 名)
        return ""

    def _ファイルを置く(x, c):
        親, 名, 中身, mime = c
        fid = 口.ファイルを置く(_親のid(親), 名, 中身, mime)
        作った物[番[id(x)]] = fid
        if 口.ファイルを読む(fid) != 中身:   # 置いた後に読み戻す（違えば止める＝残りに残す）
            raise drive口.版が違う("置いた file の読み戻しが合わない")
        return ""

    def _履歴へ動かす(x, c):
        fid, 親 = c
        口.移す(fid, _親のid(親))
        return ""

    def _ファイルを書き換える(x, c):
        fid, 前, 中身 = c
        if 口.ファイルを読む(fid) != 前:   # 書く直前に読み直す（① の後に別の窓が書いた＝書かずに止まる）
            raise drive口.版が違う("書き換える file の今が ① で読んだ中身と違う")
        口.ファイルを書き換える(fid, 中身)
        if 口.ファイルを読む(fid) != 中身:
            raise drive口.版が違う("書き換えた後の読み戻しが合わない")
        return ""

    def _ファイルを作る(x, c):
        親, 名, 本文 = c
        口.ファイルを置く(親, 名, 本文.encode("utf-8"), "text/plain")
        return ""

    def _値を書く(x, c):
        # 書く直前に読み直す（Sheets に比べて置く打ちは無い＝別の窓との間は 読み直し→書く→読み戻す で狭める）:
        # 今が書く字なら書かない・① の書く前の字なら書く・どちらでもなければ別の窓か人が書いた＝書かずに残りを返して止まる
        fid, 名, タブ, セル, 値, 要, 書く前 = c
        作った = fid is None
        fid = fid or 引く.作った[名]
        if any(w[2] == タブ and _重なる(_枠(w[3], w[4]), _枠(セル, 値)) for w in 書き待ち):
            _書く()   # 同じ打ちで前に書くセルへ重ねて書く＝重ねる前に前の書きを書いて読み返す
        if not 作った:
            今の字 = _格子の字(_照らしを読む(fid, タブ, セル), 値)
            if 今の字 == [[_字(v) for v in r] for r in 値]:
                済み.add(id(x))
                当てた.append(印(x) + "（既に書いてあった）")
                return None
            if 今の字 != [[_字(v) for v in r] for r in 書く前]:
                raise drive口.版が違う(f"{セル} の今が ① で読んだ字と違う"
                                   "（別の窓か人が先に書いた＝書かない。今を読んで手順を組み直す）")
        g = 格子[fid] if fid in 格子 else 格子[名]   # ① で読んだ格子（作ったシートは新しいタブの格子）
        行, 列 = g[タブ]
        if 要[0] > 行 or 要[1] > 列:
            口.格子を広げる(fid, タブ, max(行, 要[0]), max(列, 要[1]))
            g[タブ] = (max(行, 要[0]), max(列, 要[1]))
        枠 = _枠(セル, 値)
        for k in [k for k in 照らし if k[0] == fid and k[1] == タブ]:
            if _重なる(枠, _セルの枠(k[2])):
                照らし.pop(k)
        書き待ち.append((x, fid, タブ, セル, 値, 名, 書く前, 作った))   # 続く同じシートの 値を書く と束ねて 1 回で書く（_書く）
        return None

    def _行を消す(x, c):
        fid, タブ, 行, 前の行, 鍵の列 = c
        消し待ち.append((x, (fid, タブ, 鍵の列), 行, 前の行))   # 続く同じタブの 行を消す と束ねて 1 回で消す（_消す）
        return None

    def _列を消す(x, c):
        # 前の版で外した列を消す（drive口.数えて列を消す＝消す前に読み直して数え、合う時だけ消し、消した後に読み直して照らす）。
        # 消した事は 記録する口 が 9_履歴 の書いた記録へ 列を消す の 1 行で残す（値は残さない）。消す前の数えは返りの 消した列 に置く
        fid, タブ, 列, 前の列, 先, 鍵の列 = c
        数 = drive口.数えて列を消す(_消せる口(), fid, タブ, 列, 前の列, 移した先=先, 鍵の列=鍵の列)
        for k in [k for k in 照らし if k[0] == fid and k[1] == タブ]:   # 列が詰まった＝其のタブの照らしは読み直す
            照らし.pop(k)
        消した列.append({"ファイル": x.get("ファイル"), "タブ": タブ, "列": 列, "移した先": 先, **数})
        return ""

    def _行を足す(x, c):
        # 行を足す＝① で当てた後の写しの見出しへ名で置いた行をそのまま足す（解き直さない。質問と回答・マスタの外は
        # ① が読んだ今のタブと同じ中身の行を間引いた＝打ち直しても二重にならない）
        # 足す前に読み直し、足した後に読み戻す（drive口.鍵で足す）＝2 つの窓が同じ行を同時に足しても 1 行に揃える
        # （上の行が勝ち・下の同じ行を空にする）。別の窓が同じ鍵を別の中身で先に書いていれば 版が違う＝残りを返して止まる
        # 足す前の読みは ① の写し（この手順の前までを当てた姿）を使う＝足すごとに読むのは読み戻しの 1 回
        fid, 名, タブ, 写した行, 書く前の姿 = c
        fid = fid or 引く.作った[名]
        for k in [k for k in 照らし if k[0] == fid and k[1] == タブ]:   # 鍵で揃えると下の行が空になる＝其のタブの照らしは読み直す
            照らし.pop(k)
        # 空の表へは見出しごと足す＝見出しの行は行の全部の列で揃え（2 つの窓が同時に見出しを足しても 1 つ）、中身の行を鍵で揃える
        空 = not any(any(_字(v) for v in r) for r in 書く前の姿)
        揃え = 質問と回答.足す行の鍵(名, タブ, 写した行 if 空 else 書く前の姿)
        日の鍵 = 台帳へ書く.足す行の鍵(名, タブ, (写した行 if 空 else 書く前の姿)[0])
        if 日の鍵 is not None:   # 年の台帳の日・区間のタブは (NO, 日付) で揃える＝同じ日の 2 行目を足さない（違う中身は 版が違う）
            揃え = (日の鍵, 1)
        何 = f"{名}「{_タブの字(タブ)}」"
        if 揃え is None:
            口.表へ足す(fid, drive口.範囲(タブ, "A1"), 写した行)
        else:
            頭 = 揃え[1] if 空 else 0
            if 頭:
                drive口.鍵で足す(口, fid, タブ, 写した行[:頭], None, 頭の行数=0, 何=何, 読んだ表=書く前の姿)
            if 写した行[頭:]:
                drive口.鍵で足す(口, fid, タブ, 写した行[頭:], 揃え[0], 頭の行数=揃え[1], 何=何,
                             読んだ表=写した行[:頭] if 空 else 書く前の姿)
        return ""

    当て方 = {
        "既に在る": _既に在る,
        "スプレッドシートを作る": _スプレッドシートを作る,
        "作ったシートにタブを持たせる": _作ったシートにタブを持たせる,
        "タブを足す": _タブを足す,
        "file を移す": _fileを移す,
        "名を変える": _名を変える,
        "ファイルを写す": _ファイルを写す,
        "フォルダを作る": _フォルダを作る,
        "ファイルを置く": _ファイルを置く,
        "履歴へ動かす": _履歴へ動かす,
        "ファイルを書き換える": _ファイルを書き換える,
        "ファイルを作る": _ファイルを作る,
        "値を書く": _値を書く,
        "行を消す": _行を消す,
        "列を消す": _列を消す,
    }

    try:
        for x, s, c in 計画:
            if 消し待ち and not (s == "行を消す" and (c[0], c[1], c[4]) == 消し待ち[0][1]):
                _消す()
            if 書き待ち and not (s == "値を書く" and (c[0] or 引く.作った.get(c[1])) == 書き待ち[0][1]
                                 and (c[0] is None) == 書き待ち[0][7]):
                _書く()
            r = 当て方.get(s, _行を足す)(x, c)   # 当て方に無い する は 行を足す
            if r is None:
                continue
            済み.add(id(x))
            当てた.append(印(x) + r)
        _書く()
        _消す()
        for x in 手順:
            if x["する"] == "形を照らす":
                済み.add(id(x))
    except (Exception, KeyboardInterrupt) as e:  # 中断もここで受け、当てた物と残りを失わず返す
        赤 = [f"当てる途中で止まった: {type(e).__name__}: {e}"]
        try:   # 落ちる前に書けた 値を書く を読み戻して 当てた へ（読み戻せなければ残りに残す＝打ち直しは「既に書いてあった」で飛ぶ）
            _書けたかを読む()
        except (Exception, KeyboardInterrupt) as e2:
            赤.append(f"書いた後の読み戻しも止まった: {type(e2).__name__}: {e2}")
        code, out = 止める(赤, 当てた, 残り())
        out["止めた型"] = drive口.訳(e)   # 出してよい字（drive口.訳＝出してよい型の訳か型の名と状態の番号＝id・名を持たない）。赤 は生の字
        out["作った物"] = _作った物()
        if 当てた and _マスタの変更(写し):   # 一部だけ書けた時も戻す（戻し過ぎは次の回で埋まる）
            out["変更"] = _マスタの変更(写し)
        if 消した数:
            out["消した数"] = 消した数
        if 消した列:
            out["消した列"] = 消した列
        return code, out
    変更 = _マスタの変更(写し)
    return 0, {"当てた": 当てた, "残りの手順": [], "作った物": _作った物(), **({"変更": 変更} if 変更 else {}),
               **({"消した数": 消した数} if 消した数 else {}),
               **({"消した列": 消した列} if 消した列 else {}),
               **({"知らせ": 知らせ, "知らせの問い": 知らせの問い} if 知らせ else {})}


担当と合わない = 3   # --担当の組 の窓へ断った時の終わりの値（確認ページ/前の答えの表を置く.py と同じ）


def 管理表へ当たるか(入力) -> bool:
    """書く手順に事務所の 管理表 へ当たる手順が在るか（_引く.本の名 と同じ引き方: 表へ書く手順・タブを足す で ファイル が
    無い物は 管理表）。手順の形で読めない入力は当たる側に倒す（担当の窓で書かせない）。"""
    try:
        手順 = _手順を読む(入力)
    except ValueError:
        return True
    名たち = (型の口.Driveの名("管理表"), 型の口.名("管理表"))
    return any(((x.get("ファイル") or "").strip() or 名たち[0]) in 名たち and x["する"] in (*_表を触る, "タブを足す")
               for x in 手順)


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="口の返す 書く手順 を会社の置き場の Drive へ当てる")
    ap.add_argument("--会社", required=True)
    from 月次 import 月の表 as _月の表
    _月の表.支給年月の引数(ap, required=False)
    ap.add_argument("--回", help="月|賞与（既定 月）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（会社の組が違う・事務所の管理表へ当たる手順が在れば当てずに exit 3）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    def 断る(訳):   # 担当の組と合わない（訳に会社の名・id を出さない・何も書かない）
        print(f"担当の組と合わない（{訳}）", file=sys.stderr)
        return 担当と合わない

    from 芯.字 import 会社の照らし字 as j
    担当 = None if a.担当の組 is None else j(a.担当の組)
    if 担当 is not None and not 担当:
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": ["形: --担当の組 が空"]})

    if a.支給年月 is not None:
        try:
            _月の表.引数の支給年月(a.支給年月)   # 6 桁だけ通す（前の名・前の字は正しい形を見せて止める）
        except 表.拒む as e:
            return 出す(2, {"当てた": [], "残りの手順": [], "赤": [f"形: {e}"]})
    try:
        入力 = json.load(sys.stdin)
    except ValueError as e:
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": [f"形: 標準入力が JSON でない（{e}）"]})
    if 担当 is not None and 管理表へ当たるか(入力):   # 事務所の管理表は全部の組の行を持つ＝担当の窓は当てない（Drive を開かずに止める）
        return 断る("事務所の管理表へ当たる手順が在る・社内の窓で当てる・開かずに止めた")
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        try:
            置き場 = 置.会社の置き場(口, 根, a.会社)
        except Exception:  # noqa: BLE001  担当の窓は組を照らせない＝合うと言えない（訳に名を出さない）
            if 担当 is not None:
                return 断る("引けない・書かずに止めた")
            raise
        if 担当 is not None and j(置き場.get("組")) != 担当:
            return 断る("書かずに止めた")
        if a.支給年月:   # 月の置き場へ書く時は書く前に入口の関所を通る（止めた月は書かない）
            from 月次 import 段の関所 as 関   # 関所が 出口.出す を読むので、ここで遅れて読む
            try:
                関.入る(口, 置き場, a.支給年月, a.回 or "月")
            except 関.飛ばした as e:   # 本番開始支給月より前＝回さない（何も書かない・待ちに数えない）
                return 出す(3, {"当てた": [], "残りの手順": [], "飛ばした": str(e)})
            except (関.止めた, 表.拒む) as e:
                return 出す(2, {"当てた": [], "残りの手順": [], "赤": [str(e)]})
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*当てる(口, 置き場, 入力, 支給月=a.支給年月, 回=a.回))
    except drive口.上限 as e:   # ① の読む所の上限＝まだ何も書いていない（② の上限は 当てる が当てた物と返す）
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([str(e)])})
    except Exception as e:  # noqa: BLE001  ① の読む所の誤り（Drive の HttpError など）＝まだ何も書いていない・訳の id を伏せる
        return 出す(2, {"当てた": [], "残りの手順": [], "赤": 伏せる([f"Drive を読む所で止まった（何も書いていない）: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
