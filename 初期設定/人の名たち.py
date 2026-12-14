#!/usr/bin/env python3
"""人の名たち — 組の会社の社員の名前（氏名・勤怠の表記と、在れば カナ・別名 の列）を事務所の Drive から読み、
1 行 1 語で出す命令。公開の検査（土台の public-guard）が置かない語の表（AF_DENY_WORDS_FILE・1 行 1 語・# の行は読まない）として読む。

使い方:
  python3 初期設定/人の名たち.py <組> [<組> …] [--根 <id> | --根の変数名 <変数名> …] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]

- 組は管理表「会社」の 組 の字。止めた会社も読む（名は残る）。管理表に無い組は何も足さない（数には入れる）。
- 読む所（どれも事務所の根から・置き場の道は型の口が決める）:
  - マスタ の 社員 と マスタの変更の記録 の 変更の記録（顧客ID が組の会社の行だけ）。
  - 会社たち/<組>/9_履歴 の 前の形_<マスタの名>_<YYYYMMDD>（シートか xlsx・タブ 社員 と 変更の記録）。マスタの名は型の名と前の型の名（03_マスタ）。
- 足す名: 社員の 名の列 の値（別名は「、」「,」で割る）と、変更の記録の 項目 が名の列の行の 前の値・新しい値。
  異体字を寄せた形（髙→高 など）も足す。
- 標準出力: 名を 1 行 1 つ（並べて重ねない）、最後に `#済 <読んだ組の数>`（公開の検査は # の行を読まない＝読み切った印）。
- 止める（exit 1・名を出さない・訳から id を伏せる）: 読めない・見出しに要る列が無い・
  立ち上げでない組（置き場に台帳の行が在るか、状態が全部 立ち上げ でない）なのに氏名が 0 件。
- 根の id は --根 か、根の id が入った環境の変数の名を --根の変数名 で（幾つでも・今の根と移る先の根が並ぶ間は両方を渡す＝
  名は全部の根から足し合わせる。どれか 1 つでも読めなければ止める）、どちらも無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID。
  鍵と代理の人も環境の変数の名で受ける（値は受けない・出さない）。UTC の鍵（drive の範囲の委任）でそのまま開く。
exit: 64＝使い方の誤り／0＝出した／1＝止めた。
"""
from __future__ import annotations

import io
import os
import re
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置  # noqa: E402
from drive口 import 根を伏せる  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯.字 import 会社の照らし字 as j  # noqa: E402
from 出口.出す import 伏せる, フォルダのmime  # noqa: E402  訳から id を伏せる正本・フォルダの形

名の列 = ("氏名", "勤怠の表記", "氏名（カナ）", "別名")   # 社員の名前の列（型に無い列は在れば読む）
割る列 = ("別名",)                                                       # 「、」「,」で割って複数持つ列
異体字 = {"髙": "高", "眞": "真", "𣘺": "橋"}                            # 寄せた形も足す
前の型のマスタの名 = "03_マスタ"                                         # 型へ寄せる前のパックの名（9_履歴 の前の形に残る）
前の形 = re.compile(r"前の形_(.+)_\d{8}$")                              # 9_履歴 へ置いた前の物の名
前の形のタブ = {"社員": "氏名", "変更の記録": "項目"}                     # 前の形で読むタブと在るはずの列
立ち上げ = "立ち上げ"                                                    # 管理表「会社」の 状態 の字
済の印 = "#済"
xlsxのmime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class 止める(Exception):
    """名を出さずに止める（訳に名を入れない）。"""


def _足す(out: set, 列: str, 値) -> None:
    v = str(値 if 値 is not None else "").strip()
    for 片 in (v.replace(",", "、").split("、") if 列 in 割る列 else [v]):
        片 = 片.strip()
        if 片:
            out.add(片)
            out.add("".join(異体字.get(c, c) for c in 片))


def 名を読む(out: set, 社員: list[dict], 変更: list[dict]) -> bool:
    """社員の行と変更の記録の行の名を out へ足す → 社員に氏名が在ったか。"""
    for r in 社員:
        for c in 名の列:
            _足す(out, c, r.get(c))
    for r in 変更:
        c = str(r.get("項目") or "").strip()
        if c in 名の列:
            for k in ("新しい値", "前の値"):
                _足す(out, c, r.get(k))
    return any(str(r.get("氏名") or "").strip() for r in 社員)


def _行たち(格子, 要る列, どこ) -> list[dict]:
    格子 = 格子 or [[]]
    頭 = [str(h if h is not None else "").strip() for h in 格子[0]]
    無い = [c for c in 要る列 if c not in 頭]
    if 無い:
        raise 止める(f"{どこ} の見出しに {'・'.join(無い)} が無い")
    return [{h: ("" if v is None else str(v)) for h, v in zip(頭, r)} for r in 格子[1:]]


def マスタを読む(口, 物: dict) -> tuple[list[dict], list[dict], str]:
    """事務所の マスタ の 社員 と変更の記録（全社の行・Drive の列のまま）→ (社員, 変更, 顧客ID の列)。
    組の会社の行は呼ぶ側が顧客ID で絞る（会社ごとに 置き場.マスタを読む と同じ鍵・同じ口・0 行は 0 行のまま）。"""
    シート = 型の口.名("マスタ")
    鍵 = 型の口.Driveの列の読み替え(シート).get("会社", 型の口.顧客IDの列())
    out = []
    for t, 列 in (("社員", (鍵, "氏名")), ("変更の記録", (鍵, "項目", "前の値", "新しい値"))):
        本 = 型の口.タブの本(シート, t)
        if 本 not in 物:
            raise 止める(f"事務所の根 に「{本}」が無い")
        out.append(_行たち(置.タブを読む(口, 物[本], シート, t), 列, f"{本} の「{型の口.タブの名(シート, t)}」"))
    return out[0], out[1], 鍵


def _前の形を読む(口, x: dict) -> tuple[list[dict], list[dict]]:
    """9_履歴 の前の形の 1 つ（シートか xlsx）→ (社員, 変更の記録)。"""
    どこ = f"9_履歴 の {x['name']}"
    if x.get("mimeType") == xlsxのmime or x["name"].endswith(".xlsx"):
        import openpyxl  # 前の形が xlsx の時だけ要る
        wb = openpyxl.load_workbook(io.BytesIO(口.ファイルを読む(x["id"])), read_only=True, data_only=True)
        格子たち = {}
        for t in 前の形のタブ:
            if t not in wb.sheetnames:
                raise 止める(f"{どこ} にタブ「{t}」が無い")
            格子たち[t] = [list(r) for r in wb[t].iter_rows(values_only=True)]
    else:
        タブたち = 口.タブを並べる(x["id"])
        for t in 前の形のタブ:
            if t not in タブたち:
                raise 止める(f"{どこ} にタブ「{t}」が無い")
        格子たち = {t: 口.表を読む(x["id"], drive口.範囲(t)) for t in 前の形のタブ}
    社員, 変更 = (_行たち(格子たち[t], (c,), f"{どこ} の「{t}」") for t, c in 前の形のタブ.items())
    return 社員, 変更


def 履歴を読む(口, 物: dict, 組: str, out: set) -> bool:
    """会社たち/<組>/9_履歴 の前の形のマスタの名を out へ → 氏名が在ったか。組のフォルダか 9_履歴 が無ければ何もしない。"""
    親 = 物.get(型の口.名("会社たち"))
    if not 親:
        return False
    当たり = [x for x in 口.子を並べる(親) if x.get("mimeType") == フォルダのmime and j(x["name"]) == 組]
    if len(当たり) > 1:
        raise 止める(f"{型の口.名('会社たち')} の下に組のフォルダが {len(当たり)} 個（1 個のはず）")
    if not 当たり:
        return False
    履歴 = [x for x in 口.子を並べる(当たり[0]["id"]) if x["name"] == 型の口.名("履歴")]
    if not 履歴:
        return False
    マスタの名たち = {型の口.名("マスタ"), 前の型のマスタの名}
    氏名 = False
    for x in 口.子を並べる(履歴[0]["id"]):
        m = 前の形.match(x["name"].rsplit(".xlsx", 1)[0])
        if m and m.group(1) in マスタの名たち and x.get("mimeType") != フォルダのmime:
            氏名 = 名を読む(out, *_前の形を読む(口, x)) or 氏名
    return 氏名


def _登録を読む(口, 根: str) -> tuple[dict, list[dict], list[dict]]:
    """事務所の根 → (事務所の物, 管理表の置き場の行たち, 会社の行たち)。写しの印の照らしは 置.事務所の物 が持つ（作業中のパックが本番を指せば 引けない で止まる）。"""
    物 = 置.事務所の物(口, 根)
    設定 = 型の口.名(置.設定の役)
    sid = 物[型の口.Driveの名(置.設定の役)]
    タブたち = 口.タブを並べる(sid)
    格子 = {t: 置.タブを読む(口, sid, 設定, t, タブたち) for t in ("置き場", "会社")}
    赤 = 型の口.置き場の登録の赤(格子["置き場"], 格子["会社"])
    if 赤:
        raise 止める("管理表の置き場の表が決まり（Drive の型 §8）に合わない")
    return 物, 型の口.登録の表を読む(格子["置き場"], "置き場")[0], 型の口.登録の表を読む(格子["会社"], "会社")[0]


def 名たちを読む(口, 根: str, 組たち: list[str]) -> list[str]:
    """組たち → 名の並び（重ねない）。止める時は 止める（訳に名を入れない・組は何番目かで指す）。"""
    鍵 = 型の口.顧客IDの列()
    物, 置き場, 一覧 = _登録を読む(口, 根)
    マスタ = None
    out: set = set()
    for i, 呼び in enumerate(組たち, 1):
        組 = j(呼び)
        行たち = [r for r in 一覧 if j(r.get("組")) == 組]
        if not 行たち:
            continue
        ids = {j(r.get(鍵)) for r in 行たち}
        回る = any(j(r.get(鍵)) in ids and 型の口.台帳の名か(str(r.get("物") or "")) for r in 置き場)
        立ち = not 回る and all(str(r.get("状態") or "").strip() == 立ち上げ for r in 行たち)
        try:
            if マスタ is None:
                マスタ = マスタを読む(口, 物)
            社員, 変更, 列 = マスタ
            氏名 = 名を読む(out, [r for r in 社員 if j(r.get(列)) in ids], [r for r in 変更 if j(r.get(列)) in ids])
            氏名 = 履歴を読む(口, 物, 組, out) or 氏名
        except 止める as e:
            raise 止める(f"{e}（組 {i} つ目）") from None
        if not 氏名 and not 立ち:
            raise 止める(f"{'回っている（置き場に台帳の行が在る）' if 回る else '立ち上げでない'}組なのに"
                       f"マスタ・9_履歴 の社員に氏名が 0 件（組 {i} つ目）")
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="組の会社の社員の名を Drive から読み 1 行 1 語で出す（公開の検査の置かない語の表）")
    ap.add_argument("組", nargs="+", help="管理表「会社」の 組 の字（1 つ以上）")
    ap.add_argument("--根")
    ap.add_argument("--根の変数名", action="append", default=[], help="根の id が入った環境の変数の名（幾つでも・値は渡さない）")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 止まる(訳):
        print(伏せる([f"人の名たち: {訳}"])[0], file=sys.stderr)
        return 1

    if any(not j(c) for c in a.組):
        return 止まる("組が空")
    if a.根 and a.根の変数名:
        return 止まる("根: --根 と --根の変数名 は一緒に渡さない")
    if a.根の変数名:
        空 = [v for v in a.根の変数名 if not (os.environ.get(v) or "").strip()]
        if 空:
            return 止まる(f"根: 環境の変数 {'・'.join(空)} が空")
        根たち = list(dict.fromkeys(os.environ[v].strip() for v in a.根の変数名))
        for 根 in 根たち:   # 既定の変数の名でない根も出す字から伏せる（伏せる正本は drive口/根を伏せる.py）
            根を伏せる.覚える(根)
    else:
        根たち = [r for r in [a.根 or os.environ.get(drive口.根の変数名の既定)] if r]
    if not 根たち:
        return 止まる(f"根: --根 か --根の変数名 か 環境の変数 {drive口.根の変数名の既定} が要る")
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        名たち = sorted({n for 根 in 根たち for n in 名たちを読む(口, 根, a.組)})
    except 止める as e:
        return 止まる(str(e))
    except Exception as e:  # noqa: BLE001  読めない＝出さない（訳に名を入れない型の名だけ）
        return 止まる(f"読めない: {type(e).__name__}")
    sys.stdout.write("".join(n + "\n" for n in 名たち) + f"{済の印} {len(a.組)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
