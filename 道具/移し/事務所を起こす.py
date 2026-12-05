"""事務所を起こす — 空の事務所の根（Drive の「給与計算」のフォルダ）に、事務所の物を型から起こす移しの部品（回すのは 道具/移しを当てる.py --部品 事務所を起こす）。

起こす物は 初期設定/型.json の 木.事務所の物 の役の並びから機械で分ける（名を写さない・型の正本は 1 つ）:
  - Drive の名が、事務所の根に置くシート（型.json の シート のうち置き場が空の物）か管理表（管理表/型.json）の本の名なら、
    シートとして起こす。タブはその本に在るタブの全部（型の並びのまま・Drive のタブの名）。
      表のタブ: 1 行目に見出し（型の口.Driveの見出し）だけを書く。行は書かない。
      見る のタブ（0_一覧 など式だけのタブ）: 型の式を A1 に置き、守りを付ける。
  - md の雛形の役なら、その雛形の字のまま .md の file で置く（事務所のルール.md。<事務所> の印は人が書く）。
  - どちらでもなければフォルダとして起こす（答えの原本・9_履歴・10_会社）。中身は起こさない。
会社ごとの物（10_会社/<組> の中・台帳・受け取り口）は起こさない。会社を足す時に 初期設定/始める.py の手順で起こす。
管理表の「既定」タブ（Drive の版の所）は見出しだけを書く＝起こした後に `道具/移しを当てる.py --Driveの版を書く` で版の行を足す。

既定は乾いた回し: 起こす物を並べるだけで、Drive へは書かない。`--当てる` の時だけ書く。
空の根でだけ回す: 事務所の根に何か 1 つでも在れば何も書かずに止める（在る物を上書きしない・混ぜない）。
書く順: フォルダ（9_履歴 を先＝書いた記録の置き場）→ シート → md。書いた後に根の子とタブの見出し・式を読み直して照らす。
途中で止まった時は、根に起きた物が残る（消さない）。人が根を空にしてから回し直す。

出す字に Drive の id・鍵を入れない（物の名・タブの名・数だけ）。

使い方: python 道具/移しを当てる.py --部品 事務所を起こす [--根 <事務所の根の id>] [--当てる] [--代理の人の変数名 <変数の名>]
  根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID（--当てる は --根 があっても環境の変数が要る＝書く窓の札の置き場。無ければ書かずに止まる）。鍵は drive口.開く が環境から読む（値は出さない）。
終わりの値: 0 済んだ（乾いた回しは並べ終えた）・2 止めた（根が空でない・読めない）・3 書く途中で止まった・64 使い方の誤り。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402

式のタブの守り = "式だけのタブ（パックが置く・人は書かない）"
mdのmime = "text/markdown"
フォルダを先に = "履歴"   # 書いた記録の置き場（drive口 の書いた記録の口が 9_履歴 を名で引く）を最初に起こす


class 止める(Exception):
    """根が空でない・起こした物が型と違う。訳に id を入れない。"""


def _事務所の本たち() -> dict[str, list[dict]]:
    """事務所の根に置く本の名 → タブたち [{"名", "見出し"} か {"名", "式"}]（型の並びのまま）。"""
    本たち: dict[str, list[dict]] = {}
    シートたち = [(s["シート"], s["タブ"]) for s in 型の口.型()["シート"] if not s.get("置き場")]
    シートたち.append((型の口.管理表の役, 型の口._管理表の型()["タブ"]))
    for シート, タブたち in シートたち:
        for t in タブたち:
            名 = 型の口.タブの名(シート, t["タブ"])
            if t.get("形") == "見る":
                タブ = {"名": 名, "式": t["式"]}
            else:
                タブ = {"名": 名, "見出し": 型の口.Driveの見出し(シート, t["タブ"])}
            本たち.setdefault(型の口.タブの本(シート, t["タブ"]), []).append(タブ)
    return 本たち


def 起こす物() -> list[dict]:
    """木.事務所の物 の役ごとに [{"役", "名", "種類": フォルダ|シート|md, ("タブ" | "中身")}]（書く順）。"""
    本たち = _事務所の本たち()
    md = {m["役"]: m for m in 型の口.型()["md の雛形"] if not m["置き場"]}
    out = []
    for 役 in 型の口.木()["事務所の物"]:
        名 = 型の口.Driveの名(役)
        if 名 in 本たち:
            out.append({"役": 役, "名": 名, "種類": "シート", "タブ": 本たち.pop(名)})
        elif 役 in md:
            out.append({"役": 役, "名": 名, "種類": "md", "中身": 型の口.雛形(md[役]["名"])})
        else:
            out.append({"役": 役, "名": 名, "種類": "フォルダ"})
    if 本たち:   # 事務所の根に置く本なのに 木.事務所の物 に役が無い＝型の食い違い（起こさずに止める）
        raise 止める(f"事務所の根に置く本が 木.事務所の物 に無い: {sorted(本たち)}")
    順 = {"フォルダ": 0, "シート": 1, "md": 2}
    return sorted(out, key=lambda x: (順[x["種類"]], x["役"] != フォルダを先に))


def 見せる(物たち: list[dict]) -> list[dict]:
    """出す字（名・種類・タブの名と列の数）。中身の字は出さない。"""
    out = []
    for x in 物たち:
        y = {"名": x["名"], "種類": x["種類"]}
        if x["種類"] == "シート":
            y["タブ"] = [t["名"] + ("（式）" if "式" in t else f"（見出し {len(t['見出し'])} 列）") for t in x["タブ"]]
        out.append(y)
    return out


def 根の子(口, 根id: str) -> list[str]:
    return sorted(x["name"] for x in 口.子を並べる(根id))


def 当てる(口, 根id: str, 物たち: list[dict]) -> dict:
    """物たちを根へ起こし、読み直して照らす。返りは数だけ。"""
    数 = {"フォルダ": 0, "シート": 0, "タブ": 0, "md": 0}
    ids: dict[str, str] = {}
    for x in 物たち:
        if x["種類"] == "フォルダ":
            ids[x["名"]] = 口.フォルダを作る(根id, x["名"])
        elif x["種類"] == "md":
            ids[x["名"]] = 口.ファイルを置く(根id, x["名"], x["中身"].encode("utf-8"), mdのmime)
        else:
            sid = 口.シートを作る(根id, x["名"], [t["名"] for t in x["タブ"]])
            ids[x["名"]] = sid
            for t in x["タブ"]:
                if "式" in t:
                    口.式を書く(sid, t["名"], t["式"])
                    口.タブを守る(sid, t["名"], 式のタブの守り)
                else:
                    if len(t["見出し"]) > drive口.新しいタブの格子[1]:
                        口.格子を広げる(sid, t["名"], 1, len(t["見出し"]))
                    口.表へ書く(sid, drive口.範囲(t["名"], "A1"), [list(t["見出し"])])
                数["タブ"] += 1
        数[x["種類"]] += 1
    _照らす(口, 根id, 物たち, ids)
    return 数


def _照らす(口, 根id: str, 物たち: list[dict], ids: dict[str, str]) -> None:
    """根の子が起こした物ちょうどで、シートのタブ・見出し・式が型どおりか読み直す（違えば 止める＝済んだにしない）。"""
    if 根の子(口, 根id) != sorted(x["名"] for x in 物たち):
        raise 止める("読み直した根の子が起こした物と違う")
    for x in 物たち:
        if x["種類"] != "シート":
            continue
        sid = ids[x["名"]]
        if 口.タブを並べる(sid) != [t["名"] for t in x["タブ"]]:
            raise 止める(f"{x['名']} のタブの並びが型と違う")
        for t in x["タブ"]:
            読み = 口.表を読む(sid, drive口.範囲(t["名"], "A1:ZZ"), 式で="式" in t)
            期待 = [[t["式"]]] if "式" in t else [list(t["見出し"])]
            if 読み != 期待:
                raise 止める(f"{x['名']} の {t['名']} が型と違う")


def 回す(argv, *, 開く) -> int:
    """道具/移しを当てる.py --部品 事務所を起こす の中身（開く＝移しを当てる が開いた口を返す・空の根は版の行が無い＝版を照らさない）。"""
    p = 口の引数.引数の読み(description="空の事務所の根に事務所の物を型から起こす（既定は乾いた回し）")
    p.add_argument("--根", default=None, help="事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    p.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    p.add_argument("--当てる", action="store_true", help="書く（無ければ並べるだけ）")
    a = p.parse_args(argv)
    try:
        根id = 置き場の口.根を受け取る(a.根)
        口 = 開く(a.代理の人の変数名)
        物たち = 起こす物()
        在る = 根の子(口, 根id)
    except (止める, 置き場の口.引けない) as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 — 訳に id・鍵を入れない
        print(f"読めない: {drive口.訳(e, (止める, 置き場の口.引けない))}", file=sys.stderr)
        return 2
    out = {"乾いた回し": not a.当てる, "起こす物": 見せる(物たち)}
    if 在る:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        print(f"止めた: 事務所の根が空でない（在る物: {'、'.join(在る)}）。空のフォルダでだけ起こす（何も書いていない）",
              file=sys.stderr)
        return 2
    if a.当てる:
        drive口.記録の根を決める(口, 根id)
        try:
            out["起こした"] = 当てる(口, 根id, 物たち)
        except Exception as e:  # noqa: BLE001 — 書く途中・照らしで止まった（訳に id を入れない）
            print(json.dumps(out, ensure_ascii=False, indent=1))
            print(f"止めた: 起こす途中で止まった（{drive口.訳(e, (止める,))}）。根に起きた物は残る＝根を空にしてから回し直す",
                  file=sys.stderr)
            return 3
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("起こした。次に道具の 移しを当てる を `--Driveの版を書く --当てる` で回して Drive の版を書く（手順は docs/設計/Drive の型.md §4）" if a.当てる
          else f"起こす物 {len(物たち)} つ（書いていない。書く時は --当てる）", file=sys.stderr)
    return 0

