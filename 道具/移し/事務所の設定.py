"""前の本（既定・会社・置き場を持っていた本）の中身を、管理表の「既定」「会社」「置き場」へ写す 1 度きりの移し。

前の本の名はこの file の 前の本の名 の 1 か所だけが持つ（ほかの道・型は知らない）。前の本は消さない（消すのはオーナー）。
読む物: 事務所の根の直下の前の本のタブ 1_既定・2_会社の一覧・3_置き場、管理表のタブ（Drive の名は 型の口.タブの名）。
写し方:
  - 既定 → 管理表「既定」: 項目（前の本に適用開始の列が在れば 項目＋適用開始）で合わせる。
  - 会社 → 管理表「会社」: 顧客ID で合わせる。管理表に無い列（担当・状態 など型に在る列）は見出しへ足し、
    管理表に無い会社は行を足す。管理表に在る列・値は残す（空のセルだけ埋める・違う値は「違い」に並べて書かない）。
  - 置き場 → 管理表「置き場」: (顧客ID, 物) で合わせる。
既定は乾いた回し（読むだけ・案を JSON で出す・Drive の id と値は出さない）。
`--当てる --印 <乾いた回しの印>` の両方がある時だけ書く: 読み直した案の印が同じ時だけ、管理表を 9_履歴 へ控えてから
（drive口/置き場.py 事務所の物を控える）写し、事務所の根の 9_履歴 へ記録を置く（記録の名の形は 道具/移しを当てる.py と同じ）。
移しの点検の部品の口 照らす(場) も持つ（写す物が残る・管理表と値が違うを誤りに出すだけ・書かない・_当て を付けない）。

使い方: python3 道具/移し/<この file> [--根 <事務所の根の id>] [--代理の人の変数名 <変数名>] [--当てる --印 <印>]
終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝済んだ・2＝読めない／止めた・3＝印が違う／書く途中で落ちた。
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 芯.字 import 列の字 as 列字  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯 import 字 as 芯の字  # noqa: E402
from 道具.移し import _記録の口 as 記  # noqa: E402

前の本の名 = "事務所の設定"   # 58.5 で畳んだ前の本の名・この移しだけが読む
前のタブ = {"既定": "1_既定", "会社": "2_会社の一覧", "置き場": "3_置き場"}   # 前の本の Drive のタブの名 → 管理表の役の名
合わせる列 = {"既定": ("項目",), "会社": ("顧客ID",), "置き場": ("顧客ID", "物")}   # 要る鍵（空の行は飛ばす）
任せる鍵 = {"既定": ("適用開始",)}   # 前の本に列が在れば鍵に足す（空でもよい）
管理表 = "管理表"
日本 = ZoneInfo("Asia/Tokyo")

記録の頭 = "移しを当てた記録_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行（道具/移しを当てる.py と同じ形）


class 止める(RuntimeError):
    """前の本・管理表が無い・印が違う。訳に id と値を入れない。"""

def _終わりまで(書く: list) -> list:
    """[(範囲, 値)] の頭のセルだけの範囲に終わりを付ける（'タ'!A5 → 'タ'!A5:F7）。まとめ書きの前の値の照らしと読み返しは
    渡した範囲だけを読む＝頭のセルだけでは 1 つのセルしか照らさない（Sheets の batchGet と同じ）。"""
    out = []
    for r, v in 書く:
        頭, _, セル = r.rpartition("!")
        if ":" not in セル:
            行, 列 = drive口.要る格子(セル, v)
            r = f"{頭}!{セル}:{列字(列)}{行}"
        out.append((r, v))
    return out



def _字(v) -> str:
    return "" if v is None else str(v).strip()


def _生で読む(口, シートid: str, タブ: str, タブたち: list[str]) -> list[list[str]] | None:
    """読んだままの字（空白を落とさない）。まとめ書きの前の値はこの字で照らす（照らしは空白を落とさずに比べる）。"""
    if タブ not in タブたち:
        return None
    return [["" if c is None else str(c) for c in r] for r in 口.表を読む(シートid, drive口.範囲(タブ))]


def _削る(格子: list[list[str]] | None) -> list[list[str]] | None:
    return None if 格子 is None else [[_字(c) for c in r] for r in 格子]


def _読む(口, シートid: str, タブ: str, タブたち: list[str]) -> list[list[str]] | None:
    return _削る(_生で読む(口, シートid, タブ, タブたち))


def _寄せる(役: str, 前: list[list[str]], 今: list[list[str]] | None) -> dict:
    """1 つのタブの案: 足す列・埋めるセル（行は 1 から）・足す行・違い。"""
    型の頭 = list(型の口.見出し(管理表, 役))
    頭 = list(今[0]) if 今 else list(型の頭)
    前の頭 = 前[0] if 前 else []
    足す列 = [c for c in 前の頭 if c and c not in 頭 and c in 型の頭]
    頭 += 足す列
    要る鍵 = 合わせる列[役]
    if any(k not in 前の頭 for k in 要る鍵):
        raise 止める(f"前の本の「{前のタブ[役]}」に {'・'.join(要る鍵)} の列が無い")
    # 既定は適用開始ごとに行が在る＝前の本に適用開始の列が在れば 項目＋適用開始 で重ねる（空の適用開始も 1 つの鍵）
    鍵の列 = 要る鍵 + tuple(c for c in 任せる鍵.get(役, ()) if c in 前の頭 and c in 頭)

    def 鍵(r, h):
        return tuple(r[h.index(k)] if h.index(k) < len(r) else "" for k in 鍵の列)

    今の行 = {}
    for i, r in enumerate((今 or [])[1:], start=2):
        if any(r):
            今の行.setdefault(鍵(r, 頭), (i, r))
    セル, 足す行, 違い, 足した, 飛ばした = [], [], [], {}, 0
    for r in 前[1:]:
        if not any(r):
            continue
        if not all(鍵(r, 前の頭)[:len(要る鍵)]):   # 鍵の無い行は写さず数を見せる（黙って落とさない）
            飛ばした += 1
            continue
        値 = {c: r[j] for j, c in enumerate(前の頭) if c in 頭 and j < len(r)}
        k = 鍵(r, 前の頭)
        if k in 足した:   # 前の本に同じ鍵の行が 2 つ: 1 つ目だけ足し、値が違えば「違い」に並べる
            違い += [{"鍵": "・".join(k), "列": c} for c, v in 値.items() if v != 足した[k].get(c, "")]
        elif k in 今の行:
            i, 今r = 今の行[k]
            for c, v in 値.items():
                j = 頭.index(c)
                今v = 今r[j] if j < len(今r) else ""
                if v and not 今v:
                    セル.append([i, j + 1, v])
                elif v and 今v != v:
                    違い.append({"鍵": "・".join(k), "列": c})
        else:
            足す行.append([値.get(c, "") for c in 頭])
            足した[k] = 値
    return {"頭": 頭, "足す列": 足す列, "タブが無い": 今 is None, "頭が無い": not 今, "セル": セル, "足す行": 足す行, "違い": 違い, "鍵の無い行": 飛ばした,
            "次の行": max(len(今 or []), 1) + 1}   # 足す行を書く所＝読んだ行の次（見出しだけ・空のタブは 2 行目）


def 案を組む(口, 根id: str) -> dict:
    前 = 口.名で引く(根id, 前の本の名)
    if 前 is None:
        raise 止める("事務所の根 に前の本が無い（移す物が無い）")
    物 = 置き場の口.事務所の物(口, 根id)
    管id = 物[型の口.Driveの名(管理表)]
    前のタブたち, 管のタブたち = 口.タブを並べる(前["id"]), 口.タブを並べる(管id)
    案 = {}
    for 役, 前の名 in 前のタブ.items():
        前の格子 = _読む(口, 前["id"], 前の名, 前のタブたち)
        if not 前の格子:
            continue
        名 = 型の口.タブの名(管理表, 役)
        生 = _生で読む(口, 管id, 名, 管のタブたち)
        案[名] = {"役": 役, **_寄せる(役, 前の格子, _削る(生)), "生": 生 or []}
    return {"前id": 前["id"], "管id": 管id, "タブ": 案}


def 印(案: dict) -> str:
    return hashlib.sha256(json.dumps(案["タブ"], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def 見せる(案: dict) -> dict:
    """出す字（値と id を出さない＝列の名・数・違いの鍵と列だけ）。"""
    return {名: {"足す列": t["足す列"], "タブを足す": t["タブが無い"], "埋めるセル": len(t["セル"]),
                "足す行": len(t["足す行"]), "違い（書かない）": t["違い"],
                "鍵の無い行（写さない）": t["鍵の無い行"]} for 名, t in 案["タブ"].items()}


def 照らす(場) -> None:
    """移しの点検の部品の口（道具/移しの点検.py 部品の順の 1 番目）。前の本が在り写す物（足す列・埋めるセル・足す行）が
    残っていれば「事務所の設定 から写す物が残る」を、管理表と値が違う所があれば「事務所の設定 と管理表の値が違う」を
    誤りに出す。案は 案を組む の 1 か所を使う（写さない）。当てるのはこの命令（--当てる --印）だけ＝_当て を付けない。
    前の本が無い事務所（移し済みで前の本をオーナーが消した・初めから無い）は何もしない。訳に id と値を入れない。"""
    r = 場.結果
    事務所 = 場.点.事務所
    try:
        if 場.口.名で引く(場.根id, 前の本の名) is None:
            return
        案 = 案を組む(場.口, 場.根id)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        r.誤り(事務所, "事務所の設定 の移しが読めない", drive口.訳(e, (止める, 置き場の口.引けない)))
        return
    for 名, t in 案["タブ"].items():
        数 = len(t["足す列"]) + len(t["セル"]) + len(t["足す行"])
        if 数:
            r.誤り(事務所, "事務所の設定 から写す物が残る",
                   f"管理表「{名}」へ {数} 件・道具/移し/事務所の設定.py で写す（既定は乾いた回し）")
        if t["違い"]:
            r.誤り(事務所, "事務所の設定 と管理表の値が違う",
                   f"管理表「{名}」の {len(t['違い'])} か所（列: {'・'.join(sorted({x['列'] for x in t['違い']}))}）・どちらが正か決めて管理表を直す")


def _生のセル(t: dict, i: int, j: int) -> str:
    """案を組む が読んだままの管理表の (i 行, j 列) の字（1 始まり・無ければ空）。前の値は空白を落とす前の字で渡す。"""
    生 = t.get("生") or []
    行 = 生[i - 1] if i - 1 < len(生) else []
    return 行[j - 1] if j - 1 < len(行) else ""


def 写す(口, 根id: str, 案: dict, *, 今: datetime | None = None) -> dict:
    """管理表を控え → 控えの名つきの記録を 9_履歴 に 当て中 で置く → 写す → 記録を 済んだ／止まった に書き換える。
    控えか記録が置けなければ何も書かない（記録の置き方は _記録の口）。"""
    今 = 今 or datetime.now(日本)
    控え = 置き場の口.事務所の物を控える(口, 根id, 型の口.Driveの名(管理表), 今)
    管id = 案["管id"]
    数 = {}
    記録 = {"道具": "道具/移し/" + Path(__file__).name, "いつ": 今.isoformat(), "控え": 控え, "写した": 数}
    名, fid = 記.始める(口, 根id, 記録の頭, 記録, 今)
    try:
        無いタブ = [名前 for 名前, t in 案["タブ"].items() if t["タブが無い"]]
        if 無いタブ:
            口.タブを足す(管id, 無いタブ)
        格子 = 口.格子を読む(管id)
        書く, 前の値 = [], []   # 管理表の全部のタブを 1 回で書く（書く前の値の照らしと読み返しは束ごとに 1 回）
        for 名前, t in 案["タブ"].items():
            行の数, 列の数 = 格子.get(名前, drive口.新しいタブの格子)
            要る行 = t["次の行"] + len(t["足す行"]) - 1 if t["足す行"] else 1
            if len(t["頭"]) > 列の数 or 要る行 > 行の数:
                口.格子を広げる(管id, 名前, max(要る行, 行の数), max(len(t["頭"]), 列の数))
            if t["足す列"] or t["頭が無い"]:   # タブが在っても空なら見出しから書く
                在る = 0 if t["頭が無い"] else len(t["頭"]) - len(t["足す列"])
                生の頭 = [_生のセル(t, 1, n) for n in range(1, 在る + 1)]   # 在る見出しは読んだままの字で書き直さない
                書く.append((drive口.範囲(名前, "A1"), [生の頭 + list(t["頭"][在る:])]))
                前の値.append([生の頭] if 在る else [])
            for i, j, v in t["セル"]:   # 埋めるのは空のセルだけ（案を組む）
                書く.append((drive口.範囲(名前, f"{芯の字.列の字(j)}{i}"), [[v]]))
                前の値.append([[_生のセル(t, i, j)]])
            if t["足す行"]:
                書く.append((drive口.範囲(名前, f"A{t['次の行']}"), t["足す行"]))
                前の値.append([])
            数[名前] = {"足した列": len(t["足す列"]), "埋めたセル": len(t["セル"]), "足した行": len(t["足す行"])}
        if 書く:
            口.表へまとめて書く(管id, _終わりまで(書く), 前の値=前の値)
    except Exception as e:  # noqa: BLE001 — 写した所までを記録に書き換えてから止める（訳は型の名だけ）
        記.終える(口, fid, {**記録, "止まった": type(e).__name__}, 記.止まった)
        raise
    記.終える(口, fid, 記録, 記.済んだ)
    return {"控え": 控え, "記録": 名, "写した": 数}


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="前の本の既定・会社・置き場を管理表へ写す（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--当てる", action="store_true", help="書く（--印 と一緒の時だけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印")
    a = p.parse_args(argv)
    if a.当てる and not a.印:
        print("止めた: --当てる は --印（乾いた回しで出た印）と一緒に渡す", file=sys.stderr)
        return 2
    try:
        根id = 置き場の口.根を受け取る(a.根)
        口 = drive口.移しを開く(口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名),
                             "道具/移し/事務所の設定.py")
        案 = 案を組む(口, 根id)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        print(f"止めた: {drive口.訳(e, (止める, 置き場の口.引けない))}", file=sys.stderr)
        return 2
    今の印 = 印(案)
    out = {"乾いた回し": not a.当てる, "印": 今の印, "管理表へ": 見せる(案)}
    if a.当てる:
        if a.印 != 今の印:
            print("止めた: 印が違う（乾いた回しの後に中身が変わった）。乾いた回しから回し直す", file=sys.stderr)
            return 3
        try:
            out["写した"] = 写す(口, 根id, 案, 今=今)
        except Exception as e:  # noqa: BLE001
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: 写す途中で書けない（{drive口.訳(e, (止める, 置き場の口.引けない))}）", file=sys.stderr)
            return 3
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
