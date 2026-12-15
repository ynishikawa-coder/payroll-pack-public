#!/usr/bin/env python3
"""検品する — 流し込んだ後の会社のマスタを Drive から読み、検品（月次/検品.マスタの検品）を 1 つの命令で回す。
書かない・計算しない・1 つ目の不合格で止めない（docs/設計/流し込みと検品.md §2・§4）。

使い方:
  python3 月次/検品する.py --会社 <顧客ID> [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]

- 読むのは 月を回す と同じ 1 本（出口.出す.マスタのタブを読む＝会社の行だけ・事務所の既定つき）。
- 返り: {"会社", "数", "不合格": [{人, タブ, 行の ID, 列, 値, 段, 訳, 書き方}, …]}。段は 字・中身・ID。
  LLM は不合格の行を 書き方 に合わせて直し、流し込みへ戻す（不合格が 0 になるまで）。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。サービスアカウントの認証情報は環境の変数の名で受ける（値は受けない・出さない）。

exit: 64＝使い方の誤り／0＝検品した（不合格が在っても 0。数を見る）／2＝読めないタブが在る・置き場が引けない（検品していない）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402
import drive口  # noqa: E402
from drive口.根を伏せる import idの形を伏せる as 伏せる  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="会社のマスタを Drive から読んで検品する（書かない）")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    from drive口 import 置き場 as 置
    from 出口 import 出す as 出す口
    from 月次 import 検品
    段 = "根を受け取る"
    try:
        根 = 置.根を受け取る(a.根)
        段 = "Drive を開く"
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "会社を引く"
        会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        段 = "マスタを読む"
        赤: list[str] = []
        マスタ = 出す口.マスタのタブを読む(口, 会社の置き場, 赤)
    except Exception as e:  # noqa: BLE001  読めない＝検品していない（不合格と混ぜない）
        return 出す(2, {"検品した": False, "赤": 伏せる([f"{段} で止まった: {type(e).__name__}: {e}"])})
    from 初期設定 import 型の口
    要る = [t for t in 型の口.マスタのタブたち() if t != "調べの記録"] + ["事務所"]
    欠け = [t for t in 要る if t not in マスタ]
    if 欠け:   # マスタのタブを読む は置き場に無い本のタブを黙って抜く＝読まずに 0 件の合格に見せない
        赤.append(f"置き場: 会社 {a.会社} の置き場から {'・'.join(欠け)} のタブを引けない（drive口.置き場.会社の置き場）＝検品する元が欠ける")
    if 赤:
        return 出す(2, {"検品した": False, "赤": 伏せる(赤)})
    不合格 = 検品.マスタの検品(マスタ)   # 行は会社の行だけ（マスタのタブを読む が顧客ID で絞った）
    return 出す(0, {"検品した": True, "会社": 会社の置き場.get("会社"), "数": len(不合格), "不合格": 不合格})


if __name__ == "__main__":
    sys.exit(main())
