#!/usr/bin/env python3
"""設問をDriveで呼ぶ — `python3 初期設定/設問.py まとめる` を、入力の 既にある（質問と回答 の今の表）を事務所の Drive の正本から
読んで足して呼ぶ 1 つの命令（窓が 既にある を読むために python を組まない・Drive の口を直に打たない）。

使い方:
  python3 初期設定/設問をDriveで呼ぶ.py まとめる [--担当の組 <組>] [--根 <id>]
      [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]  < 入力.json

- 標準入力の JSON は 設問.まとめる の入力から 既にある（と 網 の 既にある）を抜いた物（渡せば止める＝ここが Drive の正本から読んで
  足す）。読むのは事務所の根の 質問と回答 の全部のタブを 1 回のまとめ読み（`drive口.まとめて読む`）で、網 が在れば 網 の 既にある
  にも同じ表を足す。返った 問い の行は `python3 確認ページ/Driveで呼ぶ.py 出し直す` → `新しい問いを書く` へ渡す
  （1_問い へ書く道＝その 手順 を `python3 月次/書く手順を当てる.py`）。
- 問いの鍵は まとめる が 既にある の鍵と重ねずに振る。だから 既にある は事務所の 1_問い の全部の鍵を持つ。
- --担当の組（1 つの組だけを受け持つ窓が渡す）: 入力の 顧客ID（必須）がその組の会社でなければ答えずに止める（exit 3）。
  既にある は `質問と回答.ほかの組は鍵だけ`＝その組の会社の物と、ほかの組の問いを鍵だけの空の行にした表（鍵はほかの組の
  使った鍵と重ならない・ほかの組の会社の名と問いの文と答えは渡さない）。読む所で止まった時は段と赤の型だけ（`drive口.訳`）を言う。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。訳から id の形は伏せる。
- 標準出力は まとめる の答えの JSON。Drive へは書かない。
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

口たち = ("まとめる",)
担当と合わない = 3


def _設問():
    名 = "設問_Driveで呼ぶ"
    if 名 not in sys.modules:
        spec = importlib.util.spec_from_file_location(名, ここ / "設問.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[名] = m
        spec.loader.exec_module(m)
    return sys.modules[名]


class _断る(Exception):
    """担当の組と合わない（訳を出さない）。"""


def 既にあるを読む(口, 根: str, 顧客ID: str = "", 担当: str | None = None):
    """事務所の根の 質問と回答 の全部のタブ → 今の表（質問と回答.読む の戻り・本が無ければ空の表）。
    担当 を渡せば 顧客ID がその組の会社でなければ _断る、その組の物とほかの組の鍵だけの表にする。"""
    物 = 置.事務所の物(口, 根)
    if 担当 is not None:
        ids = 置.組の顧客IDたち(
            置.タブを読む(口, 物[型の口.Driveの名(置.設定の役)], 型の口.名(置.設定の役), "会社"), 担当)
        if j(顧客ID) not in ids:
            raise _断る()
    if 問答.ファイル() not in 物:
        raise 置.引けない(f"事務所の根 に「{問答.ファイル()}」が無い")
    sid = 物[問答.ファイル()]
    名たち = 口.タブを並べる(sid)
    表 = 問答.読む(dict(zip(名たち, drive口.まとめて読む(口, sid, [drive口.範囲(n) for n in 名たち]))))
    return 表 if 担当 is None else 問答.ほかの組は鍵だけ(表, ids)


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="設問.まとめる を、質問と回答 の今の表（既にある）を Drive から読んで足して呼ぶ")
    ap.add_argument("口", choices=口たち)
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（合わなければ答えずに exit 3）")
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
    try:
        入力 = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 止める("標準入力が JSON で読めない")
    if not isinstance(入力, dict):
        return 止める("標準入力は JSON の物（{…}）で渡す")
    網 = 入力.get("網")
    if "既にある" in 入力 or (isinstance(網, dict) and "既にある" in 網):
        return 止める("既にある は渡さない（ここが Drive の正本＝質問と回答 の全部のタブから読んで足す）")
    if 担当 is not None and not str(入力.get("顧客ID") or "").strip():
        return 止める("まとめる: --担当の組 を渡す時は 顧客ID が要る（その組の会社か照らす）")
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 止める(f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る")
    段 = "Drive を開く"
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "Drive から読む"
        既にある = 既にあるを読む(口, 根, str(入力.get("顧客ID") or ""), 担当)
    except _断る:
        return 断る()
    except Exception as e:  # noqa: BLE001  読めない＝呼ばない（担当の窓には段と型だけ＝ほかの組の名と値を出さない）
        if 担当 is not None:
            return 止める(f"{段} で止まった: {drive口.訳(e)}")
        return 止める(f"{段} で止まった: {type(e).__name__}: {e}")
    入力["既にある"] = 既にある
    if isinstance(網, dict):
        入力["網"] = {**網, "既にある": 既にある}
    try:
        out = _設問()._口(a.口, 入力)
    except (KeyError, TypeError, ValueError) as e:
        return 止める(f"入力が 設問.py の {a.口} の形でない: {type(e).__name__}: {e}")
    return 出す(2 if isinstance(out, dict) and out.get("赤") else 0, out)


if __name__ == "__main__":
    sys.exit(main())
