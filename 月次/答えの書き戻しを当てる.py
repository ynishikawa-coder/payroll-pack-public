#!/usr/bin/env python3
"""答えの書き戻しを当てる — 月の表の ③回答 の段を進める 1 つの命令（段の関所を通し、管理表の月の状態を同期する）。

答えは書き先（ルールのタブ・確定した勤怠の日・その月だけの指示・マスタ/社員）へ書き戻さない（#470 段 2 の H で畳んだ）。
人の答えは 11_調べの記録 の 方法＝答え の行で、値は 入口/調べの記録 の 決まった値／人に効く行たち が決める。
ここは 2_答え もマスタも読まず、何も書き戻さない。段の関所（段 3）に入り、出口.出す の同期で工程「回答・設定反映」を残すだけ。

使い方（月次 の下のこの命令）: --会社 <顧客ID> --支給年月 YYYYMM [--回 月|賞与] [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON]
                              [--代理の人の変数名 <変数名>] [--今日 YYYY-MM-DD]
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。stdout の訳から Drive の id の形は伏せる。
exit: 64＝使い方の誤り／0＝段を同期した（か飛ばした）／2＝止めた。
"""
from __future__ import annotations

import datetime as _dt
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
from 出口.出す import 伏せる  # noqa: E402


_日本 = _dt.timezone(_dt.timedelta(hours=9))


def 段まで当てる(口, 置き場: dict, 支給月: str, 今日: str, 回: str = "月") -> tuple[int, dict]:
    """段の関所（段 3）に入り、現在の月の状態を同期する（書き戻しはしない）。

    命令を回しただけ・一部の回答が届いたことから、回答全体の完了は作らない。対象月に有効な問いは共通の評価口が確かめる。
    """
    from 月次 import 段の関所 as 関, 月の表 as 月
    from 出口.出す import _結果と管理表を返す
    try:
        関.入る(口, 置き場, 支給月, 回, "3")
    except 関.飛ばした as e:
        return 0, {"飛ばした": str(e)}
    except (関.止めた, 月.表.拒む) as e:
        return _結果と管理表を返す(口, 置き場, 支給月, 回, 2, {"赤": 伏せる([str(e)])}, 工程="回答・設定反映")
    return _結果と管理表を返す(口, 置き場, 支給月, 回, 0, {"赤": [], "結果保存": "完了"}, 工程="回答・設定反映")


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="月の表の ③回答 の段を進める（段の関所を通し月の状態を同期する・書き戻しはしない）")
    ap.add_argument("--会社", required=True)
    from 月次 import 月の表 as _月の表
    _月の表.支給年月の引数(ap)   # 段を進める支給月（6 桁の YYYYMM）
    ap.add_argument("--回", default="月", help="月の表の回（月|賞与・既定 月）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    ap.add_argument("--今日", help="今日（YYYY-MM-DD・無ければ日本時間の今日）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    from 芯 import 支給月の字 as _字
    try:
        支給月 = _字.そろえる(_月の表.引数の支給年月(a.支給年月), "中")   # 中の字 YYYY-MM
    except Exception as e:  # noqa: BLE001 — 読めない月の字
        return 出す(2, {"赤": [f"形: {e}"]})
    今日 = a.今日 or _dt.datetime.now(_日本).date().isoformat()
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {"赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*段まで当てる(口, 置き場, 支給月, 今日, a.回))
    except Exception as e:  # noqa: BLE001  読む所の誤り＝訳の id を伏せる
        return 出す(2, {"赤": 伏せる([f"Drive を読む所で止まった: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
