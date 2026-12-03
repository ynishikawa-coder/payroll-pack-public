"""マスタの行を消す — マスタの要らなくなった行（支給控除の項目・人ごとの支給控除）を、控えを 9_履歴 に置いてから消す 1 命令。

消す行を選ぶ: --会社（顧客ID）の --タブ の行のうち、項目 が --項目 と同じ行（--社員ID を渡せば、その人の行だけ。人ごとの支給控除だけ）。
一緒に消す変更の記録の行: その会社の変更の記録（マスタの変更の記録）で、項目 が消す前は知っている名・消した後は知らない名になる行。
  知っている名は段の解決の正本（`段の解決.記録の知っている名` を 移しの点検 の `_記録の知っている名` で会社の行に絞る）を、
  消す行を除いたマスタで読み直す（写さない）。残すと段の解決がその人を「今の項目に無い名」の 仮＋問い にする＝その人が出せない。
  消さない記録: 値の変わり目でない記録（効く月の直し・人ごとの額）と、確かめ が 記録だけ・確認済 の行（段の解決が読み飛ばす＝仮にならない）。
  人の行だけを消して項目が 支給控除の項目 か他の人の行に残る時は、名は知っている名のまま＝記録は消さない。
  --項目 そのものを指す記録で、今のマスタで既に知らない名の行も消す（前に途中で止まった・手で先に消した等で、マスタの行だけが
  先に無い時の片付け。名指しの項目だけ＝ほかの知らない名の記録は消さない）。

既定は乾いた回し: 消す行の数をタブごとに並べるだけで、Drive へは書かない。`--当てる` の時だけ、次の順で当てる:
  1. 消す行を全部読み直し、乾いた回しで読んだ行と全部の列で照らす。1 つでも違えば何も書かずに止める。
  2. 消す行の読んだままの字の控えを、事務所の根/9_履歴/ に 1 つの file で置く（名の形は Drive の型.md §2 口の記録）。
  3. 置いた控えを読み戻し、置いた字と同じかを照らす。置けない・読めない・違う時は、何も消さずに止める（ゴミ箱は使わない）。
  4. 先に変更の記録の行、次にマスタの行を、タブごとに下の行から消す（上の行を先に消すと下の行の番号がずれる）。順は意味で決める
     （本の id に頼らない）: 記録が先なら、途中で止まってもマスタの行が残る＝回し直しで同じ記録を組み直せる。マスタの行だけが
     先に無い時も、上の「--項目 そのものを指す記録」で回し直しが片付ける。消す口（drive口 行を消す）も、今の行が読んだ行と
     全部の列で同じ時だけ消す。途中で止まった時は、控えの file に消した数を足さず、止まった訳と控えの名を出して止まる
     （控えに全部の行が在る＝消えた行は控えから戻せる）。
drive口 の口の消しは既定で閉じている。main が 消しを開けた口（表 drive口.消してよい命令 の 1 行）を 当てる へ渡す。

出す字に Drive の id・鍵・読んだ行の中身を入れない（タブの名・数だけ）。控えの file には読んだ行の中身が入る（事務所の Drive の中だけ）。

使い方: python 道具/マスタの行を消す.py --会社 <顧客ID> --タブ {支給控除の項目,人ごとの支給控除} --項目 <名> [--社員ID <id> ...]
                                    [--根 <事務所の根の id>] [--当てる] [--印 <乾いた回しの印>]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。代わりの人（委任）で開く時は --代理の人の変数名 <宛名を持つ環境の変数の名>。
  --印 を渡すと、乾いた回しで見た案と今の案が同じ時だけ当てる（違えば止める）。
  終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝済んだ（消す物が無い時も）・2＝読めない・3＝照らして違う／控えを置けない／消す途中で止まった。
"""
from __future__ import annotations

import hashlib
import importlib.util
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
from 初期設定 import 段の解決  # noqa: E402

_spec = importlib.util.spec_from_file_location("移しの点検_マスタの行", 根 / "道具" / "移しの点検.py")
点 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(点)

控えの頭 = "マスタの行の控え_"   # 名の形の正本は docs/設計/Drive の型.md §2「口の記録」の行
日本 = ZoneInfo("Asia/Tokyo")
鍵 = 型の口.顧客IDの列()
消せるタブ = ("支給控除の項目", "人ごとの支給控除")
読むタブ = ("社員", "支給控除の項目", "人ごとの支給控除", "変更の記録")


class 止める(RuntimeError):
    """照らして違う・控えを置けない・消す途中で落ちた・頼みが型の外。訳に id と行の中身を入れない。"""


def _読む(口, 根id: str) -> dict:
    """マスタのタブ → {タブ: (見出し, 行たち, シートid, Drive のタブ)}。本・タブが無ければ止める（無い物を空と読まない）。"""
    マスタ = 型の口.名("マスタ")
    物 = 置き場の口.事務所の物(口, 根id)
    並び: dict[str, list] = {}
    out = {}
    for タブ in 読むタブ:
        本 = 型の口.タブの本(マスタ, タブ)
        if 本 not in 物:
            raise 止める(f"「{本}」が事務所の根に無い")
        if 本 not in 並び:
            並び[本] = 口.タブを並べる(物[本])
        h, 行 = 点._行たち(置き場の口.タブを読む(口, 物[本], マスタ, タブ, 並び[本]))
        out[タブ] = (h, 行, 物[本], 型の口.タブの名(マスタ, タブ))
    return out


def _知っている名(会社: str, 表: dict, 除く: set) -> set:
    """消す行（除く＝(タブ, 行目)）を除いたマスタで、その会社の変更の記録の知っている名（正本は段の解決・読み方は移しの点検の 1 か所）。"""
    格子 = {t: (h, [x for x in 行 if (t, x["_行"]) not in 除く]) for t, (h, 行, _, _) in 表.items()}
    return 点._記録の知っている名(会社, 格子)


def 計画を組む(口, 根id: str, 会社: str, タブ: str, 項目: str, 社員ID=()) -> dict:
    """消す行と一緒に消す変更の記録の行 → {"会社", "タブ", "項目", "消す": [{"タブ", "行", "_当て"}]}。読むだけ。"""
    項目 = str(項目 or "").strip()
    社員ID = {str(x).strip() for x in 社員ID if str(x).strip()}
    if タブ not in 消せるタブ:
        raise 止める(f"消せるタブは {'・'.join(消せるタブ)} だけ（「{タブ}」は消さない）")
    if not 会社 or not 項目:
        raise 止める("会社（顧客ID）と項目を渡す")
    if 社員ID and タブ != "人ごとの支給控除":
        raise 止める("社員ID で絞れるのは 人ごとの支給控除 だけ")
    表 = _読む(口, 根id)
    _, 行, シート, D = 表[タブ]
    的 = [x for x in 行 if x.get(鍵) == 会社 and x.get("項目", "").strip() == 項目
          and (not 社員ID or x.get("社員ID", "").strip() in 社員ID)]
    消す = [{"タブ": タブ, "行": x["_行"], "_当て": {"シート": シート, "タブ": D, "行": x["_行"], "読んだ行": list(x["_生"])}}
          for x in 的]
    前, 後 = _知っている名(会社, 表, set()), _知っている名(会社, 表, {(タブ, x["_行"]) for x in 的})
    _, 記録, kシート, kD = 表["変更の記録"]
    for x in 記録:
        名 = 段の解決.記録の項目(x)
        if (x.get(鍵) != 会社 or not 名 or 段の解決.値の変わり目でない記録か(名)
                or x.get("確かめ", "").strip() in 段の解決.読み飛ばす確かめ):
            continue
        # 消すと知らない名になる記録と、名指しの項目を指して既に知らない名の記録（マスタの行だけが先に無い時の片付け）
        if 段の解決._知らない名か(名, 後) and (not 段の解決._知らない名か(名, 前) or 名.strip() == 項目):
            消す.append({"タブ": "変更の記録", "行": x["_行"],
                           "_当て": {"シート": kシート, "タブ": kD, "行": x["_行"], "読んだ行": list(x["_生"])}})
    return {"会社": 会社, "タブ": タブ, "項目": 項目, "社員ID": sorted(社員ID), "消す": 消す}


def 数(計画: dict) -> dict:
    out: dict[str, int] = {}
    for x in 計画["消す"]:
        out[x["タブ"]] = out.get(x["タブ"], 0) + 1
    return out


def 印(計画: dict) -> str:
    """案の全部（読んだ行の字を含む）の印。乾いた回しで見た案と当てる案が同じかを照らす。"""
    字 = json.dumps(計画, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(字.encode("utf-8")).hexdigest()[:16]


def 照らす(口, 計画: dict) -> list[str]:
    """当てる前に今の Drive を読み直し、乾いた回しの時と違う行を返す（空なら当ててよい）。タブは 1 度ずつ読む。"""
    読んだ: dict[tuple, list] = {}
    違い = []
    for x in 計画["消す"]:
        t = x["_当て"]
        k = (t["シート"], t["タブ"])
        if k not in 読んだ:
            読んだ[k] = 口.表を読む(t["シート"], drive口.範囲(t["タブ"]))
        g = 読んだ[k]
        今 = g[t["行"] - 1] if t["行"] <= len(g) else []
        if not drive口.同じ行(今, t["読んだ行"]):
            違い.append(f"「{t['タブ']}」の {t['行']} 行目が読んだ時と違う")
    return 違い


def _控えを置く(口, 根id: str, 計画: dict, 今: datetime) -> str:
    """消す行の読んだままの字を 9_履歴 に置き、読み戻して同じかを照らす。置けない・違う時は 止める（消さない）。"""
    控え = {"いつ": 今.isoformat(timespec="seconds"), "道具": "道具/マスタの行を消す.py", "印": 印(計画),
            "会社": 計画["会社"], "タブ": 計画["タブ"], "項目": 計画["項目"], "社員ID": 計画["社員ID"],
            "行": [{"タブ": x["_当て"]["タブ"], "行": x["行"], "読んだ行": x["_当て"]["読んだ行"]} for x in 計画["消す"]]}
    中身 = json.dumps(控え, ensure_ascii=False, indent=1).encode("utf-8")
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
    """照らす → 控えを置いて読み戻す → 下の行から消す。どこかで違えば、そこで 止める（控えより前なら何も消さない）。"""
    今 = 今 or datetime.now(日本)
    if not 計画["消す"]:
        return {"控え": None, "消した": {}}
    違い = 照らす(口, 計画)
    if 違い:
        raise 止める("乾いた回しの後に変わった行が在る＝何も消さずに止める（乾いた回しから回し直す）: " + "／".join(違い))
    名 = _控えを置く(口, 根id, 計画, 今)
    消した: dict[str, int] = {}
    順 = sorted(計画["消す"], key=lambda x: (x["タブ"] != "変更の記録", x["_当て"]["シート"], x["_当て"]["タブ"], -x["行"]))
    try:
        for x in 順:   # 記録が先・マスタが後（意味で決める）。タブごとに下の行から（上を先に消すと下の行の番号がずれる）
            t = x["_当て"]
            口.行を消す(t["シート"], t["タブ"], t["行"], list(t["読んだ行"]))
            消した[x["タブ"]] = 消した.get(x["タブ"], 0) + 1
    except Exception as e:  # noqa: BLE001 — 消した所までを言って止める（控えに全部の行が在る）
        raise 止める(f"消す途中で止まった（{_訳(e)}）。消した数 {消した}・消す前の行は 9_履歴/{名} に在る。乾いた回しから回し直す") from e
    return {"控え": 名, "消した": 消した}


def _訳(e: Exception) -> str:
    """出す訳。この道具と drive口 が組む訳（id を入れない決まり）はそのまま、ほかの物は型の名と状態の番号だけ（drive口.訳 の 1 か所）。"""
    return drive口.訳(e, (止める, 置き場の口.引けない))


def 消しを開けた口(口):
    """口の消しを、この命令の名で開けた口（表の命令が消しを開くのは、この file のここ 1 か所＝tests/test_骨.py が照らす）。"""
    return drive口.消しを開く(口, "道具/マスタの行を消す.py")


def main(argv=None, *, 口=None, 今: datetime | None = None) -> int:
    p = 口の引数.引数の読み(description="マスタの要らない行を、控えを 9_履歴 に置いてから消す（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--会社", required=True, help="顧客ID")
    p.add_argument("--タブ", required=True, choices=消せるタブ)
    p.add_argument("--項目", required=True, help="消す行の 項目")
    p.add_argument("--社員ID", action="append", default=[], help="人ごとの支給控除の、この人の行だけ（何度でも）")
    p.add_argument("--当てる", action="store_true", help="消す（無ければ並べるだけ）")
    p.add_argument("--印", default=None, help="乾いた回しで出た印（当てる時に案が同じかを照らす）")
    a = p.parse_args(argv)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        間 = 消しを開けた口(口 if 口 is not None else drive口.開く(代理の人の変数名=a.代理の人の変数名))
        計画 = 計画を組む(点.読む口(間), 根id, a.会社, a.タブ, a.項目, a.社員ID)
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない（型の名と訳だけ）
        print(f"読めない: {_訳(e)}", file=sys.stderr)
        return 2
    out = {"乾いた回し": not a.当てる, "印": 印(計画), "消す数": 数(計画)}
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
            print(f"止めた: 照らす途中で読めない（{_訳(e)}）。何も消していない。乾いた回しから回し直す", file=sys.stderr)
            return 3
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
