"""古いタブを消す — 移し終えた前の形のタブ（管理表 1_月の状況・2_賞与の状況・7_段・8_既定、台帳 6_計算の結果（人ごと））を、
移し先を照らし、控えを 9_履歴 に置いて読み戻せた時だけ消す 1 命令（v0.65 の計画 V34・V35・V38）。

消してよいかの照らしは、移しの部品の案の 1 か所を使う（写さない）:
  - 管理表 1_月の状況・2_賞与の状況・7_段: 道具/移し/月の表.py の 組む（規則は --規則の日 の時だけ 9_履歴/月の表の規則_<日>.json）で
    月の表へ足す行が 0・当てない行が「既に在る」「本番開始支給月より前」だけ（移しの点検の照らしと同じ線）。
  - 管理表 8_既定: 道具/移し/既定のタブ.py の 移す案 で 作る・足す・問い が 0（残る行は全部が事務所の既定に在る）。
  - 台帳 6_計算の結果（人ごと）: 道具/移し/締まった勤怠.py の 畳む案 で 足す・問い・誤り が 0（残る行は全部が締めた勤怠に在る）。
  どれも移し先のタブが在る事も照らす。1 つでも済んでいないタブが在れば、何も消さずに止める（そのタブと訳を全部並べる）。
移し先は型の名（今のパックの名）で引く＝名の付け直し（道具/移し/名の付け直し.py）を当ててから回す。

既定は乾いた回し: 消すタブを本ごとに並べるだけで、Drive へは書かない。`--当てる` の時だけ、次の順で当てる:
  1. 消すタブを全部読み直し、乾いた回しで読んだ中身と照らす（違えば何も書かずに止める＝印が違う）。
  2. 消すタブの読んだままの中身の控えを、事務所の根/9_履歴/ に 1 つの file で置き、読み戻して同じかを照らす。
     置けない・読めない・違う時は、何も消さずに止める。
  3. タブを 1 つずつ消し、消した本・タブ・行の数と控えの名を 9_履歴/古いタブを消した_<日時>.json に置く。
     消す口（drive口 タブを消す）も、今の中身が読んだ中身と同じ時だけ消す。途中で止まった時は
     止まった訳と控えの名を出して止まる（控えに全部のタブが在る＝消えたタブは控えから戻せる）。
drive口 の口の消しは既定で閉じている。main が 消しを開けた口（表 drive口.消してよい命令 の 1 行）を 当てる へ渡す。

出す字に Drive の id・鍵・読んだ中身を入れない（本・タブの名・行の数だけ）。控えの file には中身が入る（事務所の Drive の中だけ）。

使い方: python 道具/古いタブを消す.py [--根 <事務所の根の id>] [--規則の日 <日>] [--当てる] [--印 <乾いた回しの印>]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。代わりの人（委任）で開く時は --代理の人の変数名 <宛名を持つ環境の変数の名>。
  終わりの値: 64＝使い方の誤り・0＝済んだ（消す物が無い時も）・2＝読めない・3＝移しが済んでいない／照らして違う／控えを置けない／消す途中で止まった。
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[1]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 道具.移し import _新しい形 as 形  # noqa: E402
from 道具.移し import 既定のタブ, 締まった勤怠, 月の表  # noqa: E402

日本 = ZoneInfo("Asia/Tokyo")
控えの頭 = "古いタブの控え_"   # 消す前の中身
記録の頭 = "古いタブを消した_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行
月の表の前のタブ = tuple(月の表.前のタブ.values())   # 1_月の状況・2_賞与の状況・7_段（前の形の名は 道具/移し/ だけに置く）


class 止める(RuntimeError):
    """移しが済んでいない・照らして違う・控えを置けない。訳に id を入れない。"""


def _行の数(格子) -> int:
    return sum(1 for r in (格子 or [])[1:] if any(str(c).strip() for c in r))


def _管理表のタブ(口, 根id: str, 物: dict, 規則の日: str | None) -> tuple[list[dict], list[str]]:
    名 = 型の口.Driveの名("管理表")
    if 名 not in 物:
        return [], []
    sid = 物[名]
    タブたち = 口.タブを並べる(sid)
    消す, 済まない = [], []
    前 = [t for t in 月の表の前のタブ if t in タブたち]
    if 前:
        格子たち, 一覧, 今の月の表, _ = 月の表._表たちを読む(口, 物)
        先 = 月の表.表.Driveのタブ(月の表.表.月の表)
        if 先 not in タブたち:
            済まない.append(f"{名} の {'・'.join(前)}: 移し先「{先}」が無い（先に 道具/移し/月の表.py を当てる）")
        else:
            規則 = 月の表.規則を読む(口, 根id, 規則の日)[0] if 規則の日 else None
            try:
                案 = 月の表.組む(格子たち, 一覧, 規則, 今の月の表, "")
            except 月の表.止める as e:
                案 = {"足す": [], "当てない": [{"訳": str(e)}]}
            残り = [x for x in 案["当てない"] if not x.get("済み")]  # 移し済み・対象外の印で見分ける（訳の字で見分けない）
            if 案["足す"] or 残り:
                済まない.append(f"{名} の {'・'.join(前)}: {先} へ足す行 {len(案['足す'])}・移せない行 {len(残り)}"
                             "（先に 道具/移し/月の表.py を当て、移せない行を片付ける）")
            else:
                消す += [{"本": 名, "シート": sid, "タブ": t, "中身": 格子たち.get(t) or []} for t in 前]
    D = 既定のタブ.前のタブを引く(タブたち)
    if D is not None:
        E = 既定のタブ.新しいタブ()
        格子 = 口.表を読む(sid, drive口.範囲(D))
        if E not in タブたち:
            済まない.append(f"{名} の {D}: 移し先「{E}」が無い（先に 道具/移しを当てる.py で移す）")
        else:
            案 = 既定のタブ.移す案(格子, 口.表を読む(sid, drive口.範囲(E)))
            if 案["作る"] is not None or 案["足す"] or 案["問い"]:
                済まない.append(f"{名} の {D}: {E} へ足す行 {len(案['足す'])}・問う行 {len(案['問い'])}"
                             "（先に 道具/移しを当てる.py で移す）")
            else:
                消す.append({"本": 名, "シート": sid, "タブ": D, "中身": 格子})
    return 消す, 済まない


def _台帳のタブ(口, 物: dict) -> tuple[list[dict], list[str]]:
    設定 = 型の口.名(置き場の口.設定の役)
    設定の名 = 型の口.Driveの名(置き場の口.設定の役)
    if 設定の名 not in 物:
        return [], []
    置き場, _ = 型の口.登録の表を読む(置き場の口.タブを読む(口, 物[設定の名], 設定, "置き場"), "置き場")
    消す, 済まない = [], []
    D, E = 形.前の形の人ごとのタブ, 形.締まった勤怠のタブ
    for p in 置き場:
        if not 型の口.台帳の名か(p["物"]):
            continue
        sid = p["ID"]
        タブたち = 口.タブを並べる(sid)
        if D not in タブたち:
            continue
        本 = f"{p[型の口.顧客IDの列()]} の {p['物']}"
        格子 = 口.表を読む(sid, drive口.範囲(D))
        if E not in タブたち:
            済まない.append(f"{本} の {D}: 移し先「{E}」が無い（先に 道具/移しを当てる.py で移す）")
            continue
        残り = [x for x in 締まった勤怠.畳む案(格子, 口.表を読む(sid, drive口.範囲(E)))
              if x["足す行"] is not None or x["問い"] or x["誤り"]]
        if 残り:
            済まない.append(f"{本} の {D}: {E} へ移していない組 {len(残り)}（先に 道具/移しを当てる.py で移し、問いを片付ける）")
        else:
            消す.append({"本": 本, "シート": sid, "タブ": D, "中身": 格子})
    return 消す, 済まない


def 計画を組む(口, 根id: str, 規則の日: str | None = None) -> dict:
    """読むだけ。返り: {"消す": [{本, シート, タブ, 中身}], "済まない": [訳]}。"""
    物 = 置き場の口.事務所の物(口, 根id)
    a, x = _管理表のタブ(口, 根id, 物, 規則の日)
    b, y = _台帳のタブ(口, 物)
    return {"消す": a + b, "済まない": x + y}


def 並べ(計画: dict) -> list[dict]:
    """出す字（id・中身を入れない）。"""
    return [{"本": x["本"], "タブ": x["タブ"], "行": _行の数(x["中身"])} for x in 計画["消す"]]


def 印(計画: dict) -> str:
    s = json.dumps([[x["シート"], x["タブ"], x["中身"]] for x in 計画["消す"]], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def _控えを置く(口, 根id: str, 計画: dict, 今: datetime) -> str:
    """消すタブの読んだままの中身を 9_履歴 に置き、読み戻して同じかを照らす。置けない・違う時は 止める（消さない）。"""
    控え = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/古いタブを消す.py", "印": 印(計画),
            "タブ": [{"本": x["本"], "タブ": x["タブ"], "中身": x["中身"]} for x in 計画["消す"]]}
    中身 = json.dumps(控え, ensure_ascii=False, indent=1, default=str).encode("utf-8")
    名 = f"{控えの頭}{今:%Y-%m-%d_%H%M%S}.json"
    try:
        履歴 = 型の口.名("履歴")
        在る = 口.名で引く(根id, 履歴)
        親 = 在る["id"] if 在る else 口.フォルダを作る(根id, 履歴)
        i = 口.ファイルを置く(親, 名, 中身, "application/json")
        戻り = 口.ファイルを読む(i)
    except Exception as e:  # noqa: BLE001 — 控えが無いまま消さない（訳に id を入れない）
        raise 止める(f"控えを 9_履歴 に置けない＝何も消さずに止める（{_訳(e)}）") from e
    if bytes(戻り) != 中身:
        raise 止める("9_履歴 に置いた控えを読み戻すと置いた字と違う＝何も消さずに止める")
    return 名


def 当てる(口, 根id: str, 計画: dict, *, 今: datetime | None = None) -> dict:
    """読み直して照らす → 控え → タブを 1 つずつ消す。返り: {控え, 消した数}。"""
    今 = 今 or datetime.now(日本)
    for x in 計画["消す"]:
        if not drive口.同じ中身(口.表を読む(x["シート"], drive口.範囲(x["タブ"])), x["中身"]):
            raise 止める(f"{x['本']} の {x['タブ']} が読んだ後に変わった＝何も消さずに止める。乾いた回しから回し直す")
    控え = _控えを置く(口, 根id, 計画, 今) if 計画["消す"] else None
    n = 0
    for x in 計画["消す"]:
        try:
            口.タブを消す(x["シート"], x["タブ"], x["中身"])
        except Exception as e:  # noqa: BLE001 — 途中で止まった（控えに全部が在る）
            raise 止める(f"{x['本']} の {x['タブ']} を消す途中で止まった（{n} 個消した・控え {控え}）: {_訳(e)}") from e
        n += 1
    記録 = None
    if n:
        記録 = f"{記録の頭}{今:%Y-%m-%d_%H%M%S}.json"
        中身 = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/古いタブを消す.py", "控え": 控え,
              "消した": [{"本": x["本"], "タブ": x["タブ"], "行": _行の数(x["中身"])} for x in 計画["消す"]]}
        try:
            親 = 口.名で引く(根id, 型の口.名("履歴"))["id"]
            口.ファイルを置く(親, 記録, json.dumps(中身, ensure_ascii=False, indent=1).encode("utf-8"), "application/json")
        except Exception as e:  # noqa: BLE001 — 消した後（控えは在る）
            raise 止める(f"{n} 個消した後、9_履歴 へ記録を置けない（控え {控え}）: {_訳(e)}") from e
    return {"控え": 控え, "記録": 記録, "消した数": n}


def _訳(e: Exception) -> str:
    """出す訳。この道具と drive口 が組む訳（id を入れない決まり）はそのまま、ほかの物は型の名と状態の番号だけ。"""
    return drive口.訳(e, (止める, 置き場の口.引けない, 月の表.止める))


def 消しを開けた口(口):
    """口の消しを、この命令の名で開けた口（表の命令が消しを開くのは、この file のここ 1 か所＝tests/test_骨.py が照らす）。"""
    return drive口.消しを開く(口, "道具/古いタブを消す.py")


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="移し終えた前の形のタブを、控えを 9_履歴 に置いてから消す（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--規則の日", default=None, help="9_履歴/月の表の規則_<日>.json の <日>（移しに規則を使った時に渡す）")
    p.add_argument("--当てる", action="store_true", help="消す（無ければ並べるだけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印（当てる時に案が同じかを照らす）")
    a = p.parse_args(argv)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 消しを開けた口(口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名))
        計画 = 計画を組む(間, 根id, a.規則の日)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない（型の名と訳だけ）
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    out = {"乾いた回し": not a.当てる, "印": 印(計画), "消す": 並べ(計画), "済まない": 計画["済まない"]}
    if 計画["済まない"]:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        print("止めた: 移しが済んでいないタブが在る＝何も消さない（済まない の訳を片付けてから回し直す）", file=sys.stderr)
        return 3
    if a.当てる:
        if a.印 is not None and a.印 != out["印"]:
            print("止めた: 印が違う（乾いた回しの後に案が変わった）。乾いた回しから回し直す", file=sys.stderr)
            return 3
        try:
            out["当てた"] = 当てる(間, 根id, 計画, 今=今)
        except 止める as e:
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: {e}", file=sys.stderr)
            return 3
        except Exception as e:  # noqa: BLE001 — 照らす途中で読めない（訳に id を入れない）
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: 照らす途中で読めない（{_訳(e)}）。乾いた回しから回し直す", file=sys.stderr)
            return 3
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
