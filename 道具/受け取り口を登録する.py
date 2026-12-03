"""受け取り口を登録する — 管理表「置き場」へ 1 つの会社の (顧客ID, 受け取り口) の 1 行を足す 1 命令（事務所の段）。

既定は乾いた回し: 管理表の「置き場」「会社」を読み、足す行の数と問いを出すだけで、Drive へは書かない。
`--当てる --印 <乾いた回しの印>` の時だけ書く（印が今の案と違えば何も書かずに止める）。
足す行を組むのは `管理表.受け取り口を登録する` の 1 か所で（会社・組は会社の一覧から写す・同じ ID で在れば何もしない・
違う ID で在れば書き換えず問い）、ここは組み直さない。問いが 1 つでも在れば書かずに止める。書くのは 月次/書く手順を当てる.py の
`当てる`。当てる前に 事務所の根/9_履歴/ へ数だけの記録を 当て中 で置き、終わりに 済んだ／止まった へ書き換える
（名の形は Drive の型.md §2 口の記録・置き方は 道具/移し/_記録の口.py）。

出す字・記録に ID（フォルダの id）・Drive の id・鍵を入れない（顧客ID・数・訳だけ）。

使い方: python 道具/受け取り口を登録する.py --顧客ID <顧客ID> --ID <受け取り口のフォルダの id> [--根 <事務所の根の id>] [--当てる] [--印 <乾いた回しの印>]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。代わりの人（委任）で開く時は --代理の人の変数名 <宛名を持つ環境の変数の名>。
  終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝済んだ（足す物が無い時も）・2＝読めない・
  3＝問いが在る／印が違う／照らして違う／当てる途中で止まった。
"""
from __future__ import annotations

import hashlib
import json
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
from 管理表 import 管理表  # noqa: E402
from 月次 import 書く手順を当てる  # noqa: E402
from 道具.移し import _記録の口 as 記  # noqa: E402

記録の頭 = "受け取り口を登録した記録_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行
日本 = ZoneInfo("Asia/Tokyo")


class 止める(RuntimeError):
    """読めない・問いが在る・照らして違う・当てる途中で止まった。訳に id を入れない。"""


def 案を組む(口, 根id: str, 顧客ID: str, ID: str) -> dict:
    """事務所の根 → {物: 事務所の物, 顧客ID, 手順, 問い}。読むだけ。"""
    物 = 置き場の口.事務所の物(口, 根id)
    本 = 型の口.Driveの名(型の口.管理表の役)
    if 本 not in 物:
        raise 止める(f"事務所の根に「{本}」が無い")
    i = 物[本]
    タブたち = 口.タブを並べる(i)
    格子 = {タブ: 置き場の口.タブを読む(口, i, 型の口.名(型の口.管理表の役), タブ, タブたち) for タブ in ("置き場", "会社")}
    r = 管理表.受け取り口を登録する({"置き場": 格子["置き場"], "会社の一覧": 格子["会社"], "顧客ID": 顧客ID, "ID": ID})
    return {"物": 物, "顧客ID": 顧客ID, "手順": r["手順"], "問い": r["問い"]}


def 印(案: dict) -> str:
    字 = json.dumps(案["手順"], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def _足す行の数(案: dict) -> int:
    return sum(len(x.get("値") or []) for x in 案["手順"])


def 見せる(案: dict) -> dict:
    return {"顧客ID": 案["顧客ID"], "足す行の数": _足す行の数(案),
            "問い": [{"所": q["所"], "訳": q["訳"]} for q in 案["問い"]]}


def 当てる(口, 根id: str, 案: dict, *, 今: datetime | None = None) -> dict:
    """数の記録を 9_履歴 に 当て中 で置く → 手順を 書く手順を当てる.当てる で当てる → 記録を 済んだ／止まった に書き換える。"""
    今 = 今 or datetime.now(日本)
    if 案["問い"]:
        raise 止める("問いが在る＝書かない: " + "／".join(q["訳"] for q in 案["問い"]))
    if not 案["手順"]:
        return {"記録": None, "足した行の数": 0}
    記録 = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/受け取り口を登録する.py", "印": 印(案),
            "顧客ID": 案["顧客ID"], "手順の数": len(案["手順"]), "足した行の数": None, "当てた手順の数": None}
    名, fid = 記.始める(口, 根id, 記録の頭, 記録, 今)   # 置けなければ何も書かない
    try:
        code, out = 書く手順を当てる.当てる(口, 案["物"], {"手順": 案["手順"]})
    except BaseException as e:
        記.終える(口, fid, {**記録, "止まった": f"書く手順を当てる が {type(e).__name__} で落ちた（当てた数は数えていない）"}, 記.止まった)
        raise
    当てた = len(out.get("当てた") or [])
    記録 = {**記録, "足した行の数": _足す行の数(案) if code == 0 else None, "当てた手順の数": 当てた}
    if code != 0:
        記録["止まった"] = f"書く手順を当てる が {code} で止まった（赤 {len(out.get('赤') or [])} 件）"
        記.終える(口, fid, 記録, 記.止まった)
        if 当てた == 0:
            raise 止める("照らして違う＝何も書かずに止めた（乾いた回しから回し直す）: " + "／".join(map(str, out.get("赤") or [])))
        raise 止める(f"当てる途中で止まった（{記録['止まった']}）。9_履歴/{名} に置いた。乾いた回しから回し直す")
    記.終える(口, fid, 記録, 記.済んだ)
    return {"記録": 名, "足した行の数": 記録["足した行の数"]}


def _訳(e: Exception) -> str:
    return drive口.訳(e, (止める, 置き場の口.引けない, 管理表.拒む))


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="管理表「置き場」へ 1 社の受け取り口の行を足す（既定は乾いた回し）")
    p.add_argument("--顧客ID", required=True, help="受け取り口を登録する会社の顧客ID")
    p.add_argument("--ID", required=True, help="受け取り口のフォルダの id（出す字・記録には入れない）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--当てる", action="store_true", help="書く（無ければ並べるだけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印（当てる時に案が同じかを照らす）")
    a = p.parse_args(argv)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名)
        案 = 案を組む(間, 根id, a.顧客ID, a.ID)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    今の印 = 印(案)
    out = {"乾いた回し": not a.当てる, "印": 今の印, **見せる(案)}
    if 案["問い"]:
        out["Google へ打った頼みの数"] = getattr(間, "打った数", None)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        print("止めた: 問いが在る＝書かない（事務所で直してから回し直す）", file=sys.stderr)
        return 3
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
    print(f"{a.顧客ID}: 足す行 {_足す行の数(案)}" if 案["手順"] else f"{a.顧客ID}: 受け取り口は登録済み（足す行は無い）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
