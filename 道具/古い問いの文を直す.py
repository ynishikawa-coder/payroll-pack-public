"""古い問いの文を直す — 前の版で問いの文に資料の URL を入れた問い（取り下げでない）を、事務所の質問と回答「問い」で
`質問と回答.文のURLを外す` の形（聞き直す が次の問いの文を組むのと同じ 1 か所）へ直す 1 命令。

既定は乾いた回し: 直す問いの数を会社（顧客ID）ごとに並べ、直せない問いの鍵と印を出すだけで、Drive へは書かない。
`--当てる --印 <乾いた回しの印>` の時だけ書く（印が今の案と違えば何も書かずに止める）。
書く字を組むのは `質問と回答.問いの文を直す手順` の 1 か所で、ここは組み直さない。書くのは 月次/書く手順を当てる.py の
`当てる`（書く前に行が読んだままかを `前の行` で照らす・書いた後の姿を `書いた後の表の外の訳` で照らし、この手順の印が
在る時だけ 問いの文・確認ページへのリンク の書き換えを通す）。当てた回ごとに 1 つ、事務所の根/9_履歴/ へ数だけの記録を書く前に
当て中 で置き、終わりに 済んだ／止まった へ書き換える（名の形は Drive の型.md §2 口の記録・置き方は 道具/移し/_記録の口.py）。

出す字に問いの文・URL・Drive の id・鍵を入れない（顧客ID・問いの鍵・数・訳だけ）。

使い方: python 道具/古い問いの文を直す.py [--根 <事務所の根の id>] [--当てる] [--印 <乾いた回しの印>]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。代わりの人（委任）で開く時は --代理の人の変数名 <宛名を持つ環境の変数の名>。
  終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝済んだ（直す物が無い時も）・2＝読めない・3＝印が違う／照らして違う／当てる途中で止まった。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答  # noqa: E402
from 月次 import 書く手順を当てる  # noqa: E402
from 道具.移し import _記録の口 as 記  # noqa: E402

記録の頭 = "古い問いの文を直した記録_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行
日本 = ZoneInfo("Asia/Tokyo")
事務所 = "事務所"


class 止める(RuntimeError):
    """読めない・照らして違う・当てる途中で止まった。訳に id と行の中身を入れない。"""


def 案を組む(口, 根id: str) -> dict:
    """事務所の根 → {物: 事務所の物, 手順, 直せない: [(鍵, 訳)], 数: {顧客ID: 直す数}}。読むだけ。"""
    物 = 置き場の口.事務所の物(口, 根id)
    本 = 質問と回答.ファイル()
    if 本 not in 物:
        raise 止める(f"事務所の根に「{本}」が無い")
    i = 物[本]
    格子 = 置き場の口.タブを読む(口, i, 型の口.名("質問と回答"), "問い", 口.タブを並べる(i))
    表 = 質問と回答.読む({質問と回答.Driveのタブ("問い"): 格子})
    手順, 直せない = 質問と回答.問いの文を直す手順(表)
    行から = {q.行: q for q in 表.問いたち}
    数: dict[str, int] = {}
    for 行 in sorted({_行(x) for x in 手順}):
        c = 行から[行].顧客ID or 事務所
        数[c] = 数.get(c, 0) + 1
    return {"物": 物, "手順": 手順, "直せない": 直せない, "数": 数}


def _行(x: dict) -> int:
    return int(re.search(r"\d+", x["範囲"]).group(0))


def 印(案: dict) -> str:
    字 = json.dumps(案["手順"], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def 見せる(案: dict) -> dict:
    return {"直す問いの数": dict(sorted(案["数"].items())),
            "直せない": [{"問いの鍵": k, "訳": m} for k, m in 案["直せない"]]}


def 当てる(口, 根id: str, 案: dict, *, 今: datetime | None = None) -> dict:
    """数の記録を 9_履歴 に 当て中 で置く → 手順を 書く手順を当てる.当てる で当てる → 記録を 済んだ／止まった に書き換える
    （記録の置き方は _記録の口）。照らして違えば何も書かずに 止める（記録は 止まった・当てた手順の数 0 で残る）。"""
    今 = 今 or datetime.now(日本)
    if not 案["手順"]:
        return {"記録": None, "数": {}}
    記録 = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/古い問いの文を直す.py", "印": 印(案),
            "直した問いの数": None, "当てた手順の数": None, "手順の数": len(案["手順"]), "直せない問いの数": len(案["直せない"])}
    名, fid = 記.始める(口, 根id, 記録の頭, 記録, 今)   # 置けなければ何も書かない
    try:
        code, out = 書く手順を当てる.当てる(口, 案["物"], {"手順": 案["手順"]})
    except BaseException as e:
        記.終える(口, fid, {**記録, "止まった": f"書く手順を当てる が {type(e).__name__} で落ちた（当てた数は数えていない）"}, 記.止まった)
        raise
    当てた = len(out.get("当てた") or [])
    記録 = {**記録, "直した問いの数": dict(sorted(案["数"].items())) if code == 0 else None, "当てた手順の数": 当てた}
    if code != 0:
        記録["止まった"] = f"書く手順を当てる が {code} で止まった（赤 {len(out.get('赤') or [])} 件）"
        記.終える(口, fid, 記録, 記.止まった)
        if 当てた == 0:   # 何も書いていない（① の照らしで止まった）
            raise 止める("照らして違う＝何も書かずに止めた（乾いた回しから回し直す）: " + "／".join(map(str, out.get("赤") or [])))
        raise 止める(f"当てる途中で止まった（{記録['止まった']}）。当てた所までを 9_履歴/{名} に置いた。乾いた回しから回し直す")
    記.終える(口, fid, 記録, 記.済んだ)
    return {"記録": 名, "数": dict(sorted(案["数"].items()))}


def _訳(e: Exception) -> str:
    return drive口.訳(e, (止める, 置き場の口.引けない))


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="前の版で問いの文に入れた URL を外す（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--当てる", action="store_true", help="書く（無ければ並べるだけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印（当てる時に案が同じかを照らす）")
    a = p.parse_args(argv)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名)
        案 = 案を組む(間, 根id)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    今の印 = 印(案)
    out = {"乾いた回し": not a.当てる, "印": 今の印, **見せる(案)}
    if a.当てる:
        if a.印 != 今の印:
            print("止めた: 印が無いか違う（乾いた回しの印を --印 で渡す・乾いた回しの後に案が変わったなら回し直す）", file=sys.stderr)
            return 3
        try:
            out["当てた"] = 当てる(間, 根id, 案, 今=今)
        except Exception as e:  # noqa: BLE001
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: {_訳(e)}", file=sys.stderr)
            return 3
    out["Google へ打った頼みの数"] = getattr(間, "打った数", None)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("、".join(f"{c}: 直す {n}" for c, n in sorted(案["数"].items())) or "直す問いは無い", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
