#!/usr/bin/env python3
"""前の答えの表を置く — 確認ページの前の答えの照らし（確認ページ/前の答え.py）が読む 質問と回答 の表を、事務所の Drive から読んで置く命令
（殻が Drive を読んで表を手で組まない）。

使い方:
  python3 確認ページ/前の答えの表を置く.py --会社 <顧客ID か呼び名> --置く所 <dir> [--担当の組 <組>]
      [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]

- 会社は 置き場.会社の置き場 が 顧客ID か呼び名で 1 社に引く（引けなければ止める）。
- 事務所の根の 質問と回答 の 1_問い と 本 マスタの変更の記録 の 11_調べの記録（答えの行）を読み、照らしの芯が読む形（{Drive のタブの名: 格子}）で
  <置く所>/質問と回答__照らし.json に書く（照らさない・当たりを読まない。照らしの芯は 確認ページ/前の答え.py の 1 か所）。
- 標準出力: {"values": "<パックの config/skill-values.json>", "env": {"PAYROLL_QA_ROWS": "<書いた file>", "PAYROLL_QA_COMPANY": "<顧客ID>"}}
  （値の表の docs-kit.qa-html.prior_check_cmd が照らしの命令を指す。check.mjs --run-prior がパックの根で呼ぶ）。
- --担当の組（1 つの組だけを受け持つ窓が渡す）: 引いた会社の組が違えば 質問と回答 を読まずに止める（exit 3・訳を出さない）。
  合えば、書く表はその組の会社の行だけ（ほかの組の会社の行は空の行に替える＝`質問と回答.会社たちの行だけ`）。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
  会社の名は file にだけ書き、標準出力・標準エラーに出さない。
exit: 64＝使い方の誤り／0＝置いた／2＝読めない・変数が無い／3＝担当の組と合わない。
"""
from __future__ import annotations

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
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯.字 import 会社の照らし字 as j  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本

表の名 = "質問と回答__照らし.json"
値の表 = 根の場所 / "config" / "skill-values.json"
担当と合わない = 3


class _断る(Exception):
    """担当の組と合わない（訳を出さない）。"""


def 読む(口, 根: str, 会社: str, 担当: str | None = None) -> tuple[str, dict]:
    """会社 → (顧客ID, {Drive のタブの名: 格子})。担当と合わなければ 質問と回答 を読まずに _断る。
    担当を渡せば格子はその組の会社の行だけ。"""
    置き場 = 置.会社の置き場(口, 根, 会社)
    if 担当 is not None and j(置き場.get("組")) != 担当:
        raise _断る()
    sid = 置き場.get(qa.ファイル())
    if not sid:
        raise 置.引けない(f"事務所の根 に「{qa.ファイル()}」が無い")
    タブたち = 口.タブを並べる(sid)
    格子たち = {qa.Driveのタブ(t): 置.タブを読む(口, sid, qa.シート, t, タブたち) for t in qa.タブたち if t == "問い"}
    # 人の答えは 11_調べの記録 の 方法＝答え の行（本 マスタの変更の記録・型の口.タブの本 で引く）
    マスタ = 型の口.名("マスタ")
    記録の本 = 型の口.タブの本(マスタ, "調べの記録")
    記録のid = 置き場.get(記録の本)
    if not 記録のid:
        raise 置.引けない(f"置き場 に「{記録の本}」が無い（答えの行を読めない）")
    格子たち[型の口.タブの名(マスタ, "調べの記録")] = 置.タブを読む(口, 記録のid, マスタ, "調べの記録")
    if 担当 is not None:   # 担当の窓へは担当の組の会社の行だけを渡す（ほかの組の会社の問い・答えを file に書かない）
        格子たち = qa.会社たちの行だけ(格子たち, 置.組の顧客IDたち(置き場["会社の一覧の格子"], 担当))
    return 置き場["顧客ID"], 格子たち


def 置く(置く所: Path, 顧客ID: str, 格子たち: dict) -> dict:
    """表を 置く所 に書く → 標準出力に出す物。"""
    置く所.mkdir(parents=True, exist_ok=True)
    p = 置く所 / 表の名
    p.write_text(json.dumps(格子たち, ensure_ascii=False), encoding="utf-8")
    return {"values": str(値の表), "env": {"PAYROLL_QA_ROWS": str(p), "PAYROLL_QA_COMPANY": 顧客ID}}


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="前の答えの照らしが読む 質問と回答 の表を Drive から読んで置く")
    ap.add_argument("--会社", required=True, help="顧客ID か会社の呼び名（1 社）")
    ap.add_argument("--置く所", required=True, help="表の file を書く dir")
    ap.add_argument("--担当の組", help="この組だけを受け持つ窓が渡す（合わなければ読まずに exit 3）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 止める(訳):
        print(伏せる([f"前の答えの表を置く: {訳}"])[0], file=sys.stderr)
        return 2

    会社 = a.会社.strip()
    if not 会社:
        return 止める("--会社 が空")
    担当 = None if a.担当の組 is None else j(a.担当の組)
    if 担当 is not None and not 担当:
        return 止める("--担当の組 が空")
    if not 値の表.is_file():
        return 止める("パックの値の表（config/skill-values.json）が無い")
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 止める(f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る")
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        顧客ID, 格子たち = 読む(口, 根, 会社, 担当)
    except _断る:
        print("担当の組と合わない（読まずに止めた）", file=sys.stderr)
        return 担当と合わない
    except Exception as e:  # noqa: BLE001  読めない＝置かない（訳は名を入れずに伏せて出す）
        if 担当 is not None:
            print("担当の組と合わない・引けない（読まずに止めた）", file=sys.stderr)
            return 担当と合わない
        return 止める(f"質問と回答 が読めない: {type(e).__name__}: {e}")
    print(json.dumps(置く(Path(a.置く所), 顧客ID, 格子たち), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
