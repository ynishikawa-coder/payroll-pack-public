"""書いた記録の点検 — Drive の版の履歴と、パックが残した書いた記録（9_履歴/書いた記録_<YYYY-MM>）を突き合わせ、
記録の無い書き込み（パックの書く口を通らずに書かれた版）を出す 1 命令（読むだけ・台帳 K21）。

書いた記録は drive口.開く が返す口（drive口.記録する口）が、書く面の全部の書き込みで 1 行ずつ残す（いつ・命令・パックの版・
commit・窓・操作・file・範囲）。この点検は、見る file の版の履歴（Drive の revisions）のうち、その月の版ごとに、同じ file の
記録が前後 許す分 の内に在るかを照らす。無い版が「記録の無い書き込み」（人の手・Sheets の接続・ほかの道具が書いた物）。
シートは Google が近い書き込みを 1 つの版にまとめる＝1 つの版に記録が何行当たってもよい（版ごとに 1 つでも当たれば記録あり）。

見る file: 事務所の物（根の直下・フォルダの外）と管理表「置き場」の物と、その月の記録に出る file（書いた記録の本そのものは見ない）。
版の履歴を持たない物（フォルダ）・読めない物は数だけ出す。

使い方: python 道具/書いた記録の点検.py [--根 <事務所の根の id>] [--月 YYYY-MM] [--許す分 10]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。版の照らし（事務所の物）を通る。
  出す字: 数と、記録の無い書き込みごとの いつ・誰・物の名（名の分からない物は「名の分からない file」）。id・鍵は出さない。
  終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝記録の無い書き込みは無い・1＝在る・2＝点検できない（根・鍵が無い・版が違う・読めない）。
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[1]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402

日本 = ZoneInfo("Asia/Tokyo")
フォルダのmime = "application/vnd.google-apps.folder"


def _時(字: str) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(字).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=日本)


def 記録を読む(口, 根id: str, 月: str) -> list[dict]:
    """9_履歴/書いた記録_<月> の行たち（{見出し: 値}）。本が無ければ []。"""
    履歴 = 口.名で引く(根id, 型の口.名("履歴"))
    if 履歴 is None:
        return []
    本 = 口.名で引く(履歴["id"], drive口.書いた記録の頭 + 月)
    if 本 is None:
        return []
    格子 = 口.表を読む(本["id"], drive口.範囲(drive口.書いた記録のタブ))
    頭 = [str(x).strip() for x in (格子[0] if 格子 else [])]
    return [dict(zip(頭, [str(c) for c in 行])) for 行 in 格子[1:] if any(str(c).strip() for c in 行)]


def 見る物(口, 根id: str, 記録: list[dict]) -> dict[str, str]:
    """見る file → 名（名が分からなければ空）。事務所の物（フォルダの外）・置き場の物・記録に出る file。"""
    out: dict[str, str] = {}
    子 = {x["id"]: x for x in 口.子を並べる(根id)}
    for 名, i in 置き場の口.事務所の物(口, 根id).items():
        if 子.get(i, {}).get("mimeType") != フォルダのmime:
            out[i] = 名
    for 鍵, i in 置き場の口.置き場を引く(口, 根id).items():
        out.setdefault(i, 鍵)
    for r in 記録:
        if r.get("file"):
            out.setdefault(r["file"], "")
    return out


def _前後の月(月: str) -> list[str]:
    年, m = int(月[:4]), int(月[5:7])
    前 = f"{年 - 1}-12" if m == 1 else f"{年}-{m - 1:02d}"
    後 = f"{年 + 1}-01" if m == 12 else f"{年}-{m + 1:02d}"
    return [前, 月, 後]


def 突き合わせる(口, 根id: str, 月: str, *, 許す分: int = 10) -> dict:
    """→ {"月", "見たfile", "版", "記録の行", "版の履歴の無いfile", "記録の無い書き込み": [{いつ, 誰, 物}]}。読むだけ。
    記録は前後の月の本も読む（月の境の前後 許す分 の版を、隣の月の記録で照らす）。記録の行の数はその月の物だけ。"""
    記録たち = {m: 記録を読む(口, 根id, m) for m in _前後の月(月)}
    記録 = [r for rs in 記録たち.values() for r in rs]
    記録の時: dict[str, list[datetime]] = {}
    for r in 記録:
        t = _時(r.get("いつ", ""))
        if t is not None and r.get("file"):
            記録の時.setdefault(r["file"], []).append(t)
    許す = timedelta(minutes=許す分)
    無い: list[dict] = []
    数 = {"見たfile": 0, "版": 0, "版の履歴の無いfile": 0}
    for i, 名 in 見る物(口, 根id, 記録).items():
        if 名.startswith(drive口.書いた記録の頭):
            continue
        try:
            履歴 = 口.版の履歴を読む(i)
        except Exception:  # noqa: BLE001 — フォルダ・読めない物は数だけ（訳に id を出さない）
            数["版の履歴の無いfile"] += 1
            continue
        数["見たfile"] += 1
        for v in 履歴:
            t = _時(v.get("いつ", ""))
            if t is None or f"{t.astimezone(日本):%Y-%m}" != 月:
                continue
            数["版"] += 1
            if not any(abs(t - x) <= 許す for x in 記録の時.get(i, [])):
                無い.append({"いつ": t.astimezone(日本).isoformat(timespec="seconds"), "誰": v.get("誰", ""),
                           "物": 名 or "名の分からない file"})
    return {"月": 月, **数, "記録の行": len(記録たち[月]), "記録の無い書き込み": sorted(無い, key=lambda x: x["いつ"])}


def main(argv: list[str] | None = None, *, 口=None) -> int:
    ap = 口の引数.引数の読み(description="Drive の版の履歴と書いた記録を突き合わせ、記録の無い書き込みを出す（読むだけ）")
    ap.add_argument("--根", help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    ap.add_argument("--月", default=None, help="YYYY-MM（既定は今の月・日本の時刻）")
    ap.add_argument("--許す分", type=int, default=10, help="版の時刻と記録の時刻の許すずれ（分）")
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）で開く時の、宛名を持つ環境の変数の名")
    a = ap.parse_args(argv)
    月 = a.月 or f"{datetime.now(日本):%Y-%m}"
    if _時(月 + "-01") is None or len(月) != 7:
        print(f"止めた: --月 は YYYY-MM（{月!r}）", file=sys.stderr)
        return 2
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名)
        結果 = 突き合わせる(間, 根id, 月, 許す分=a.許す分)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        print(f"止めた: {drive口.訳(e, (置き場の口.引けない,))}", file=sys.stderr)
        return 2
    print(json.dumps(結果, ensure_ascii=False, indent=1))
    return 1 if 結果["記録の無い書き込み"] else 0


if __name__ == "__main__":
    sys.exit(main())
