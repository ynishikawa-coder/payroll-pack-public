#!/usr/bin/env python3
"""Driveで呼ぶ — 確認ページ/確認ページ.py の 作る・貼り戻し・出し直す・新しい問いを書く・管理表の行 と 月次/問いの取り下げ.py の取り下げ・差し替え を、
Drive の正本から読む入力を足して呼ぶ 1 つの命令（殻が Drive を読んで入力を手で組まない）。

使い方:
  python3 確認ページ/Driveで呼ぶ.py {作る|貼り戻し|出し直す|新しい問いを書く|管理表の行|取り下げ|差し替え} [--担当の組 <組>] [--html <file>] [--html の置き場 <dir>]
      [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]  < 入力.json

- 標準入力の JSON は 確認ページ.py の同じ口の入力。ただし Drive の正本から読む物は渡さない（渡せば止める）:
  - 貼り戻し の 格子たち＝事務所の根の 質問と回答 の全部のタブ。
  - 管理表の行 の 会社の一覧＝管理表の 会社 のタブ。
  - 作る の 表＝事務所の根の 質問と回答 の全部のタブ（N7・2026-12-04）。入力の 顧客ID（必須）の会社のまだ答えの無い問い
    （決まらない答え〔その他・分からない・相談します〕で開いたままの問いを含む）を、芯が前提から組み直して次の 1 枚の前へ
    自動で載せる（窓が 出し直す を呼び忘れても落ちない）。
  - 作る の 会社＝管理表「会社」の 顧客ID の行の 会社（ページの名の <会社>・担当の照らしの後に入れる）。
  - 出し直す・新しい問いを書く の 表＝事務所の根の 質問と回答 の全部のタブ。入力の 顧客ID は必須。新しい問いを 1_問い へ書く道
    （`python3 初期設定/設問をDriveで呼ぶ.py まとめる` → 出し直す → 新しい問いを書く → `python3 月次/書く手順を当てる.py`）を
    窓がパックの命令だけで通す（窓が 表 を手で組まない）。新しい問いを書く の返す 手順 は 書く手順を当てる の標準入力へそのまま渡す。
  - 取り下げ（月次/問いの取り下げ.py の 取り下げの手順）の 格子たち＝事務所の根の 質問と回答 の全部のタブと、入力の 顧客ID（必須）の
    会社の マスタの変更の記録 の 11_調べの記録（答えた問いを下げずに赤にする元＝質問と回答 だけでは答えたが見えない）。
    入力の 確認ページ（配った版の URL）が在れば 確認ページの行たち＝管理表の 確認ページ のタブ（その顧客ID の行だけ）も足す。
    入力は {顧客ID, 問いの鍵たち, 訳, 今日[, 版][, 確認ページ][, オーナーの言葉]}。下げる問いはみな 顧客ID の会社の問い
    （違えば止める）。戻す（入力の 口）はここで受けない。返す 手順 は 書く手順を当てる の標準入力へそのまま渡す。
  - 差し替え（月次/問いの取り下げ.py の 差し替えの問いの手順＝配った確認ページを新しい版に差し替える）の 格子たち＝取り下げと同じ
    （質問と回答 の全部のタブ＋顧客ID の会社の 11_調べの記録）。入力は {顧客ID, 前の確認ページ, 新しい確認ページ, 載せた鍵たち, 今日
    [, 訳][, 版][, オーナーの言葉]}。見る問いは 顧客ID の会社の問いだけ（同じリンクを持つほかの会社の問いは下げも張り替えもしない）。
    載せた鍵がほかの会社の問いなら止める。返す 手順 は 書く手順を当てる の標準入力へそのまま渡す。
- --担当の組（1 つの組だけを受け持つ窓が渡す）: Drive から読んだ物を、芯（確認ページ.py）へ渡す前にその組の会社の物だけに絞る
  （芯はほかの組の会社の物を見ない・書く手順を出せない）。
  - 貼り戻し: 質問と回答 の格子をその組の会社の行だけにする（`質問と回答.会社たちの行だけ`）。渡した問いの鍵がその中に
    全部無ければ答えずに止める（exit 3）。答えの中のほかの組の問いの鍵は、絞った表に無い鍵として芯が赤にする（exit 2）。
  - 管理表の行: 渡した 会社 がその組の会社でなければ答えずに止め（exit 3）、会社の一覧をその組の会社の行だけにして渡す。
  - 作る: 入力の 組 が違えば Drive を開かずに止める（exit 3）。顧客ID がその組の会社でなければ答えずに止め（exit 3）、
    質問と回答 の格子をその組の会社の行だけにする。
  - 取り下げ・差し替え: 顧客ID がその組の会社でなければ答えずに止め（exit 3）、質問と回答 と 調べの記録 をその組の会社の行だけにする。
    渡した問いの鍵（差し替えは 載せた鍵たち）がその中に全部無ければ答えずに止める（exit 3）。
  - 出し直す・新しい問いを書く: 顧客ID がその組の会社でなければ答えずに止め（exit 3）、質問と回答 の格子をその組の会社の行と、
    ほかの組の問いの鍵だけの行にする（`質問と回答.会社たちの行だけ(…, ほかの問いは鍵だけ=True)`＝ほかの組の名・文・答えは渡さない）。
    鍵を振る・照らす元の表がいつも事務所の全部の鍵を持つので、芯が振る鍵も、入力の 新しい問い の鍵の重なりの照らし（赤・exit 2）も、
    ほかの組の鍵と重ならない（鍵が空の行も、芯がほかの組の鍵を避けて振る）。
  Drive を読む所で止まった時（部品が無い・タブが無い など）は「合わない」と言わず、段と赤の型だけ（`drive口.訳`。中身＝
  名前・値は出さない）を言って exit 2（3 は組が合わない時だけ）。
- --html（作る だけ）: LLM が qa-html の型で書いた確認ページの file。中身を入力の html にして 作る へ渡す（作る は照らすだけ
  ＝字は書かない）。無ければ 作る は 問い・版の字・名を返し 足りない に「確認ページの html」を挙げる（1 段目の答え＝exit 0）。
  標準入力の JSON に html が在る時に渡せば止める（どちらか 1 つ）。
- --html の置き場（作る だけ）: 答えの html をその置き場の file（下書きの名 か 名 の末尾・無ければ
  確認ページ.html）に書き、答えの html を html_file（書いた道）に替える＝大きな html を標準出力に流さない。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
- 標準出力は 確認ページ.py の答えの JSON。Drive へは書かない（書くのは 出口/出す.py）。
exit: 64＝使い方の誤り／0＝答えた／2＝赤か止めた（入力の誤り・読めない）／3＝担当の組と合わない（答えを出さない）。
"""
from __future__ import annotations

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
from drive口 import 置き場 as 置  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as 問答  # noqa: E402
from 芯.字 import 会社の照らし字 as j  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本

口たち = ("作る", "貼り戻し", "出し直す", "新しい問いを書く", "管理表の行", "取り下げ", "差し替え")
足す物 = {"作る": ("表", "会社"), "貼り戻し": ("格子たち",), "出し直す": ("表",), "新しい問いを書く": ("表",), "管理表の行": ("会社の一覧",),
        "取り下げ": ("格子たち", "確認ページの行たち"), "差し替え": ("格子たち",)}   # ここが Drive の正本から読んで足す入力（窓は渡さない）
顧客IDが要る = ("作る", "出し直す", "新しい問いを書く", "取り下げ", "差し替え")
担当と合わない = 3


def _頁():
    名 = "確認ページ_Driveで呼ぶ_頁"
    if 名 not in sys.modules:
        spec = importlib.util.spec_from_file_location(名, ここ / "確認ページ.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[名] = m
        spec.loader.exec_module(m)
    return sys.modules[名]


class _断る(Exception):
    """担当の組と合わない（訳を出さない）。"""


class _入力の誤り(Exception):
    """読んだ物と入力が合わない（訳をそのまま出して止める・exit 2）。"""


def 足す(口, 根: str, 口名: str, 入力: dict, 担当: str | None = None) -> dict:
    """Drive の正本から読む物を入力へ足す → 入力。担当と合わなければ _断る。"""
    m = _頁()
    物 = 置.事務所の物(口, 根)
    if 口名 in ("作る", "出し直す", "新しい問いを書く"):   # 質問と回答 の全部のタブ（作る は芯がまだ答えの無い問いを次の 1 枚へ自動で載せる＝N7）
        if 問答.ファイル() not in 物:
            raise 置.引けない(f"事務所の根 に「{問答.ファイル()}」が無い")
        sid = 物[問答.ファイル()]
        名たち = 口.タブを並べる(sid)
        格子たち = dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち])))
        会社の格子 = _会社の格子(口, 物)
        if 担当 is not None:   # 担当の照らしが先＝ほかの組の 顧客ID には、在るかどうかも含めて何も答えない
            ids = 置.組の顧客IDたち(会社の格子, 担当)
            if j(入力.get("顧客ID")) not in ids:
                raise _断る()
            # 出し直す・新しい問いを書く は鍵を振る・照らす元の表＝ほかの組の問いも鍵だけ残す（芯が事務所の全部の鍵と照らして振る）
            格子たち = 問答.会社たちの行だけ(格子たち, ids, ほかの問いは鍵だけ=口名 != "作る")
        if 口名 == "作る":   # ページの名の <会社> は管理表「会社」の顧客ID の行の呼び名（出す物と同じ・窓は渡さない）
            入力["会社"] = _作るの会社(会社の格子, 入力)
        入力["表"] = 格子たち
    elif 口名 == "貼り戻し":
        if 問答.ファイル() not in 物:
            raise 置.引けない(f"事務所の根 に「{問答.ファイル()}」が無い")
        sid = 物[問答.ファイル()]
        名たち = 口.タブを並べる(sid)
        格子たち = dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち])))
        if 担当 is not None:   # 芯へはその組の会社の行だけを渡す（ほかの組の問いへ書く手順を芯が出せない）
            格子たち = 問答.会社たちの行だけ(格子たち, 置.組の顧客IDたち(_会社の格子(口, 物), 担当))
            鍵たち = {m._鍵(str(r.get("問いの鍵", ""))) for r in 入力.get("問い") or [] if isinstance(r, dict)}
            在る = {m._鍵(str(q.鍵)) for q in 問答.読む(格子たち).問いたち}
            if not 鍵たち or not 鍵たち <= 在る:
                raise _断る()
        入力["格子たち"] = 格子たち
    elif 口名 == "取り下げ":
        入力["格子たち"], 入力["確認ページの行たち"] = _取り下げの物(口, 根, 物, 入力, 担当)
        if 入力["確認ページの行たち"] is None:
            入力.pop("確認ページの行たち")
    elif 口名 == "差し替え":   # 確認ページの行たち は要らない（差し替えは 1_問い のリンクの張り替えと取り下げ）
        入力["格子たち"], _ = _取り下げの物(口, 根, 物, 入力, 担当, 鍵の名="載せた鍵たち")
    else:
        会社の格子 = _会社の格子(口, 物)
        if 担当 is not None:   # 芯へはその組の会社の行だけを渡す（ほかの組の会社は引けない）
            try:
                当たり = 置.会社たちを引く(会社の格子, str(入力.get("会社") or ""), 止めたも=True)
            except 置.引けない:
                raise _断る() from None
            ids = 置.組の顧客IDたち(会社の格子, 担当)
            if not 当たり or any(j(r["顧客ID"]) not in ids for r in 当たり):
                raise _断る()
            会社の格子 = _組の行だけ(会社の格子, ids)
        入力["会社の一覧"] = 会社の格子
    return 入力


def _取り下げ(入力: dict) -> dict:
    """月次/問いの取り下げ.py の _口（取り下げの手順）を呼ぶ → 答え（読み込みはここの 1 か所）。"""
    名 = "確認ページ_Driveで呼ぶ_取り下げ"
    if 名 not in sys.modules:
        spec = importlib.util.spec_from_file_location(名, 根の場所 / "月次" / "問いの取り下げ.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[名] = m
        spec.loader.exec_module(m)
    m = sys.modules[名]
    try:
        return m._口(入力)
    except m.取り下げの誤り as e:
        return {"手順": [], "管理表の行": [], "記録": [], "知らせ": [], "赤": [str(e)]}


def _取り下げの物(口, 根: str, 物: dict, 入力: dict, 担当: str | None, 鍵の名: str = "問いの鍵たち"):
    """取り下げの 格子たち（質問と回答 の全部のタブ＋顧客ID の会社の 11_調べの記録）と 確認ページの行たち（確認ページ を渡した時だけ・
    その顧客ID の行だけ・無ければ None）。担当と合わなければ _断る。下げる問い（差し替えは 鍵の名＝載せた鍵たち）がほかの会社の問いなら
    止める（調べの記録を読み違えない）。"""
    if 問答.ファイル() not in 物:
        raise 置.引けない(f"事務所の根 に「{問答.ファイル()}」が無い")
    顧客ID = j(入力.get("顧客ID"))
    ids = None
    if 担当 is not None:
        ids = 置.組の顧客IDたち(_会社の格子(口, 物), 担当)
        if 顧客ID not in ids:
            raise _断る()
    sid = 物[問答.ファイル()]
    名たち = 口.タブを並べる(sid)
    格子たち = dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち])))
    # 人の答えは会社の マスタの変更の記録 の 11_調べの記録（方法＝答え の行）＝出口/出す.py の _質問と回答を読む と同じ読み
    from 初期設定 import 答えの表 as 表の型
    置き場 = 置.会社の置き場(口, 根, str(入力.get("顧客ID")))
    記録の本 = 型の口.タブの本(型の口.名("マスタ"), "調べの記録")
    if not 置き場.get(記録の本):
        raise 置.引けない(f"会社の置き場 に「{記録の本}」が無い（答えた問いを見分けられない）")
    記録のタブ = 表の型.記録のタブ[0]
    格子たち[記録のタブ] = drive口.まとめて読む(口, 置き場[記録の本], [drive口.範囲(記録のタブ)])[0]
    if ids is not None:
        格子たち = 問答.会社たちの行だけ(格子たち, ids)
    m = _頁()
    鍵たち = {m._鍵(str(k)) for k in 入力.get(鍵の名) or [] if str(k).strip()}
    問いたち = {m._鍵(str(q.鍵)): q for q in 問答.読む(格子たち).問いたち}
    if ids is not None and (not 鍵たち or not 鍵たち <= set(問いたち)):
        raise _断る()
    ほか = sorted(k for k in 鍵たち if k in 問いたち and j(問いたち[k].顧客ID) != 顧客ID)
    if ほか:
        raise _入力の誤り(f"{鍵の名}: 顧客ID の会社の問いでない鍵が在る（{len(ほか)} 問・会社ごとに分けて渡す）: {', '.join(ほか)}")
    行たち = None
    if str(入力.get("確認ページ") or "").strip():
        行たち = _組の行だけ(置.タブを読む(口, 物[型の口.Driveの名(置.設定の役)], 型の口.名(置.設定の役), "確認ページ"), {顧客ID})
    return 格子たち, 行たち


def _作るの会社(会社の格子: list[list], 入力: dict) -> str:
    """作る のページの名に入る会社の呼び名＝管理表「会社」の 顧客ID の行の「会社」（組が 事務所 なら 事務所）。
    顧客ID の行が無い・その行の組が入力の 組 と違えば止める（ほかの組の置き場に会社の名を置かない）。"""
    if j(入力.get("組")) == "事務所":
        return "事務所"
    顧客ID = j(入力.get("顧客ID"))
    鍵 = 型の口.顧客IDの列()
    行 = [r for r in 置._一覧の行たち(会社の格子) if j(r.get(鍵)) == 顧客ID]
    if not 行:
        raise _入力の誤り(f"作る: 管理表「会社」に {鍵} {顧客ID} の行が無い（ページの名の会社を決められない）")
    if j(行[0].get("組", "")) != j(入力.get("組")):
        raise _入力の誤り(f"作る: 管理表「会社」の {鍵} {顧客ID} の組が 入力の 組 と違う")
    return str(行[0]["会社"])


def _会社の格子(口, 物: dict) -> list[list]:
    """管理表の 会社 のタブ（読んだまま・見出しつき）。"""
    return 置.タブを読む(口, 物[型の口.Driveの名(置.設定の役)], 型の口.名(置.設定の役), "会社")


def _組の行だけ(会社の格子: list[list], ids: set[str]) -> list[list]:
    """会社 のタブの格子 → 見出しまでの行と、顧客ID（会社の照らし字）が ids の行だけ（見出しが無ければ空）。"""
    鍵 = 型の口.顧客IDの列()
    for h, r in enumerate(会社の格子):
        見出し = [str(c).strip() for c in (r or [])]
        if 鍵 in 見出し:
            k = 見出し.index(鍵)
            return 会社の格子[:h + 1] + [x for x in 会社の格子[h + 1:] if k < len(x) and j(x[k]) in ids]
    return []


def html_を置く(答え: dict, 置き場: Path) -> dict:
    """作る の答えの html（1 回は 1 枚）を 置き場 の file に書き、html を html_file（書いた道）に替える → 答え。"""
    if not isinstance(答え.get("html"), str):
        return 答え
    名 = os.path.basename(str(答え.get("下書きの名") or 答え.get("名") or "")) or "確認ページ.html"
    置き場.mkdir(parents=True, exist_ok=True)
    p = 置き場 / 名
    p.write_text(答え.pop("html"), encoding="utf-8")
    答え["html_file"] = str(p)
    return 答え


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="確認ページ.py の 作る・貼り戻し・出し直す・新しい問いを書く・管理表の行 と 問いの取り下げ を Drive の正本を足して呼ぶ")
    ap.add_argument("口", choices=口たち)
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（合わなければ答えずに exit 3）")
    ap.add_argument("--html", dest="html_の_file", help="LLM が qa-html の型で書いた確認ページの file（作る だけ・中身を入力の html にする）")
    ap.add_argument("--html の置き場", dest="html", help="作る の答えの html を書く置き場（無ければ html を JSON のまま出す）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, default=str))
        return code

    def 止める(訳):
        return 出す(2, {"赤": 伏せる([訳])})

    def 断る():
        print("担当の組と合わない・引けない（答えを出さずに止めた）", file=sys.stderr)
        return 担当と合わない

    担当 = None if a.担当の組 is None else j(a.担当の組)
    if 担当 is not None and not 担当:
        return 止める("--担当の組 が空")
    if a.html and a.口 != "作る":
        return 止める("--html の置き場 は 作る だけ")
    if a.html_の_file and a.口 != "作る":
        return 止める("--html は 作る だけ")
    try:
        入力 = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 止める("標準入力が JSON で読めない")
    if not isinstance(入力, dict):
        return 止める("標準入力は JSON の物（{…}）で渡す")
    if a.html_の_file:
        if "html" in 入力:
            return 止める("html は --html か 標準入力の JSON のどちらか 1 つで渡す")
        try:
            入力["html"] = Path(a.html_の_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            return 止める(f"--html の file を読めない: {type(e).__name__}")
    for 名 in 足す物.get(a.口, ()):
        if 名 in 入力:
            return 止める(f"{名} は渡さない（ここが Drive の正本から読んで足す）")
    if a.口 in ("取り下げ", "差し替え") and "口" in 入力:
        return 止める(f"{a.口}: 入力に 口 は渡さない（命令の口で分ける・戻すはここで受けない）")
    if a.口 == "作る" and 担当 is not None and j(入力.get("組")) != 担当:
        return 断る()   # Drive を開く前に照らす
    if a.口 in 顧客IDが要る and not str(入力.get("顧客ID") or "").strip():
        return 止める(f"{a.口}: 顧客ID が要る（その会社の問いを 質問と回答 から読む）")
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 止める(f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る")
    段 = "Drive を開く"
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "Drive から読む"
        入力 = 足す(口, 根, a.口, 入力, 担当)
    except _断る:
        return 断る()
    except _入力の誤り as e:
        return 止める(str(e))
    except Exception as e:  # noqa: BLE001  読めない＝呼ばない（担当の窓には段と型だけ＝ほかの組の名と値を出さない）
        if 担当 is not None:
            return 止める(f"{段} で止まった: {drive口.訳(e)}")
        return 止める(f"Drive を読む所で止まった: {type(e).__name__}: {e}")
    try:
        if a.口 == "差し替え":
            入力["口"] = "差し替え"
        out = _取り下げ(入力) if a.口 in ("取り下げ", "差し替え") else _頁()._口(a.口, 入力)
    except (KeyError, TypeError, ValueError) as e:
        return 止める(f"入力が 確認ページ.py の {a.口} の形でない: {type(e).__name__}: {e}")
    赤 = isinstance(out, dict) and bool(out.get("赤"))
    if a.html and isinstance(out, dict) and not 赤:
        out = html_を置く(out, Path(a.html))
    return 出す(2 if 赤 else 0, out)


if __name__ == "__main__":
    sys.exit(main())
