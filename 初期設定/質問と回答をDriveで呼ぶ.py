#!/usr/bin/env python3
"""質問と回答をDriveで呼ぶ — `python3 -m 初期設定.質問と回答 <口>` の口を、入力の "表"（質問と回答 の全部のタブ）を
事務所の Drive から読んで足して呼ぶ 1 つの命令（窓が表を読むために python を組まない・Drive の口を直に打たない）。

使い方:
  python3 初期設定/質問と回答をDriveで呼ぶ.py <口> [--担当の組 <組>] [--根 <id>]
      [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]  < 入力.json
  python3 初期設定/質問と回答をDriveで呼ぶ.py 型の列を足す [--根 <id>]      （古い列を数える も同じ・標準入力を読まない）

- 口は 質問と回答.口たち のどれか（読む・原本を受ける・古い列を数える〔前の版で外した列を数えて 列を消す の書く手順を組む〕・型の列を足す〔後の版で型に足したタブと列を在る本へ足す書く手順を組む＝本に無いタブは タブを足す＋1 行目へ型の見出しだけの 値を書く・在るタブに無い列は見出しの終わりへ 列を足す〕。答えは 月次/口.py の 答えの行を組む が並びにし、月次/流し込む.py で流し込む。新しい問いは 確認ページ の 新しい問いを書く が書く）。標準入力の JSON は
  その口の入力から "表" を抜いた物（"表" を渡せば止める＝ここが Drive の正本から読んで足す）。古い列を数える・型の列を足す は
  入力が Drive から読む物だけなので標準入力を読まない。ほかの口を流し込み無しに端末から打つと、待たずに使い方を言って止める。
- 読むのは事務所の根の 質問と回答 の全部のタブを 1 回のまとめ読み（`drive口.まとめて読む`）で。古い列を数える・型の列を足す の口だけは
  マスタ の全部のタブも全社の行のまま読んで "マスタ" に足す（マスタの列も数える・足す）。
- --担当の組（1 つの組だけを受け持つ窓が渡す）: 読んだ表をその組の会社の行だけにしてから口へ渡す（`質問と回答.会社たちの行だけ`
  ＝ほかの組の問いへ書く手順を口が出せない）。読む所で止まった時は段と赤の型だけ（`drive口.訳`）を言う。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。訳から id の形は伏せる。
- 標準出力は 質問と回答 の口の答えの JSON（返った 書く手順 は 月次/書く手順を当てる.py の標準入力へそのまま渡す）。
  Drive へは書かない（書くのは 月次/書く手順を当てる.py）。
exit: 64＝使い方の誤り／0＝答えた／2＝赤か止めた（入力の誤り・読めない）。
"""
from __future__ import annotations

import json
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


def 表を読む(口, 根: str, 担当: str | None = None) -> dict:
    """事務所の根の 質問と回答 の全部のタブ → {タブの名: 格子}（1 回のまとめ読み）。担当 を渡せばその組の会社の行だけ。"""
    物 = 置.事務所の物(口, 根)
    if 問答.ファイル() not in 物:
        raise 置.引けない(f"事務所の根 に「{問答.ファイル()}」が無い")
    sid = 物[問答.ファイル()]
    名たち = 口.タブを並べる(sid)
    格子たち = dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち])))
    if 担当 is not None:
        会社の格子 = 置.タブを読む(口, 物[型の口.Driveの名(置.設定の役)], 型の口.名(置.設定の役), "会社")
        格子たち = 問答.会社たちの行だけ(格子たち, 置.組の顧客IDたち(会社の格子, 担当))
    return 格子たち


def マスタを読む(口, 根: str) -> dict:
    """事務所の根の マスタ の全部のタブ → {タブの名: 格子}（1 回のまとめ読み・全社の行のまま＝列を消す は全社の列を消すので絞らない）。
    古い列を数える・型の列を足す の口だけが読む（マスタの畳んだ列の移した先を数える・型の列を足す）。"""
    物 = 置.事務所の物(口, 根)
    名 = 型の口.Driveの名("マスタ")
    if 名 not in 物:
        raise 置.引けない(f"事務所の根 に「{名}」が無い")
    sid = 物[名]
    名たち = 口.タブを並べる(sid)
    return dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち])))


入力の要らない口 = ("古い列を数える", "型の列を足す")   # 入力が Drive から読む 表・マスタ だけの口＝標準入力を読まない


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="質問と回答 の口を、質問と回答 の全部のタブを Drive から読んで足して呼ぶ")
    ap.add_argument("口", choices=問答.口たち)
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（読んだ表をその組の会社の行だけにする）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, default=str))
        return code

    def 止める(訳):
        return 出す(2, {"赤": 伏せる([訳])})

    担当 = None if a.担当の組 is None else j(a.担当の組)
    if 担当 is not None and not 担当:
        return 止める("--担当の組 が空")
    if a.口 in 入力の要らない口:   # 入力は Drive から読む表とマスタだけ＝標準入力を読まない（何も流さずに打っても待たない）
        入力 = {}
    elif sys.stdin.isatty():   # 流し込みの無い端末から打った＝待たずに使い方を言って止める
        return 止める(f"{a.口} は標準入力へ入力の JSON を流して打つ（例 … {a.口} < 入力.json）")
    else:
        try:
            入力 = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            return 止める("標準入力が JSON で読めない")
    if not isinstance(入力, dict):
        return 止める("標準入力は JSON の物（{…}）で渡す")
    if "表" in 入力 or "マスタ" in 入力:
        return 止める("表・マスタ は渡さない（ここが Drive の正本＝質問と回答・マスタ の全部のタブから読んで足す）")
    try:
        根 = 置.根を受け取る(a.根)
    except 置.引けない as e:
        return 止める(f"根: {e}")
    段 = "Drive を開く"
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "Drive から読む"
        入力["表"] = 表を読む(口, 根, 担当)
        if a.口 in 入力の要らない口:
            入力["マスタ"] = マスタを読む(口, 根)
    except Exception as e:  # noqa: BLE001  読めない＝呼ばない（段と型だけ＝ほかの組の名と値を出さない）
        if 担当 is not None:
            return 止める(f"{段} で止まった: {drive口.訳(e)}")
        return 止める(f"{段} で止まった: {type(e).__name__}: {e}")
    try:
        out = 問答.呼ぶ(a.口, 入力)
    except (ValueError, KeyError, TypeError) as e:
        return 止める(f"{a.口}: {e}")
    return 出す(0, 問答._JSONへ(out))


if __name__ == "__main__":
    sys.exit(main())
