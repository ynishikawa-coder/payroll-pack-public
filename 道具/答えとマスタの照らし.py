#!/usr/bin/env python3
"""答えとマスタの照らし — 締め直しの前に、① 答え済み（3_振り分け の 反映済み=済）なのに今のマスタに値が無い・違う行と、
② 前の形（1_会社の事実・3_社員・2_勤務の型）の値が新しい形（7_締めのルール・8_計算のルール）へ移る時に落ちた・変わった値を、
1 枚の表に出す。Drive へは何も書かない（読むだけ）。① のうちルールのタブに値が無い 落ち は、直す 書く手順（JSON）を
--書く手順の出し先 の file に出す（当てるのは 月次/書く手順を当てる.py＝書く道は 1 本）。変わり は人が表を見て直す。

使い方:
  python3 道具/答えとマスタの照らし.py --会社 <顧客ID> [--前のマスタ <前の形のマスタの控えのシート>] [--根 <id>]
      [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>] [--書く手順の出し先 <file>]

差の分け方（項目の 選べる値 は 芯/設定の表.json が正本＝ここで写さない）:
- 言い換え: 前の字を寄せの表（道具/寄せ/直し/*-字の寄せ.json・道具/移し/マスタの形.py の 字を寄せる＝正本）で寄せた字が今の値。
  訳＝寄せの表の決まり（file の名と訳）。人が寄せの表で認めた言い換えだけ＝差として並べ、止めない。
- 落ち: 今の値が無い（移す先の行が無い・値が空）。答え済みなのにマスタに値が無い行もここ。
- 同じ: 字が同じか、意味の同じ字の揺れ（芯/設定の表.json の 揺れ・端数の語＝時間給＝時給・切上げ＝切り上げ）を
  道具/移し/_ルールの値.値の字 でそろえて同じ字（移す側と同じ 1 か所）。差に数えない。
- 変わり: 上のどれでもない（選べる値の外・2 つ以上の選べる値に読める・選べる値の無い項目で字が違う）。揺れに無く、
  前の値が選べる値のちょうど 1 つに読める（値を分ける の 言い換え）が寄せの表に無い字も 変わり＝人が寄せの表に足すまで黙って通さない。
落ち・変わり が 1 つでも在れば終わりの値 2（締め直しを止める）。言い換えだけなら 0。
移しの後の照らし（道具/移しを当てる.py --Driveの版を書く）も同じ 前の形を照らす を呼ぶ（照らしは 1 本）。

- 答え済みの行のうち、ルールのタブへ移った項目（会社に残す 締め日・支給日・会社の名・製品の行と、社員に残す列を除く）は、
  ルールのタブの 顧客ID・段・対象・項目 の行を引き、効く月 に効く行（適用開始 が効く月 以前で一番新しい・効く月 が空なら一番新しい）
  の値と比べる（移した行の 出所 は「〜から移した」＝問いの鍵でないので、反映済みの門 `質問と回答.照らす` は通らない）。
  ほかの反映先（1_会社の事実 に残る項目・3_社員 の列・台帳・決まりの md）は門 `質問と回答.照らす` に任せ、合わなければ 変わり に出す。
- 出す字に 社員ID・人の値（選べる値の無い人の段の値）・Drive の id を入れない（行の番号・項目・「（値）」だけ）。
exit: 64＝使い方の誤り／0＝差が無い／2＝差が在る・読めずに止めた。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

根の場所 = Path(__file__).resolve().parents[1]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

from 初期設定 import 型の口, 段の解決  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 芯 import 設定  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402

マスタ = 型の口.名("マスタ")
ルールのタブたち = {仕: 型の口.ルールのタブ[仕] for 仕 in ("締め", "計算")}   # 仕事 → 型のタブの名
会社に残す = frozenset({"支払.締め日", "支払.支給日"})   # 道具/移し/ルールのタブ.py が 1_会社の事実 に残す項目
残す人の列 = frozenset({"人.区分", "人.性別", *段の解決.年度つきの名})   # 同じく 3_社員 に残す列
伏せた値 = "（値）"


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def _仕事(名: str) -> str | None:
    try:
        v = 型の口.仕事(名)
    except KeyError:
        return None
    return v if v in ("締め", "計算") else None


def _格子(格子たち: dict, タブ: str):
    """型のタブの名（例 会社）か Drive のタブの名（例 1_会社の事実）のどちらの鍵でも引く。"""
    名 = 型の口.タブの名(マスタ, タブ)
    for k in (タブ, 名):
        if k in (格子たち or {}):
            return 格子たち[k]
    return None


def _行たち(格子) -> tuple[list[dict], str | None, str | None]:
    """格子 → (行たち〔_行＝シートの行の番号〕, 会社の列, 人の列)。"""
    if not 格子:
        return [], None, None
    頭 = [_字(c) for c in 格子[0]]
    会社の列, 人の列 = qa._鍵の列("マスタ", 頭)
    行たち = []
    for n, r in enumerate(格子[1:], start=2):
        if not any(_字(c) for c in (r or [])):
            continue
        d = {k: (_字(r[i]) if i < len(r) else "") for i, k in enumerate(頭) if k}
        d["_行"] = n
        行たち.append(d)
    return 行たち, 会社の列, 人の列


def _月(v) -> str:
    return qa.月の形(v)


def 選べる値(項目: str) -> list[str]:
    return list((設定.表().get(項目) or {}).get("選べる値") or ())


def 値を分ける(項目: str, 前, 今) -> str:
    """前の値 → 今の値 の差の種: 同じ・言い換え・落ち・変わり。意味の同じ字の揺れ（時間給＝時給・切上げ＝切り上げ）は
    移す側と同じ 道具/移し/_ルールの値.値の字 でそろえて 同じ と読む。"""
    from 道具.移し._ルールの値 import 値の字
    if 設定.揃える(前) == 設定.揃える(今) or (_字(今) and 値の字(項目, 前) == 値の字(項目, 今)):
        return "同じ"
    if not _字(今):
        return "落ち"
    e = 設定.表().get(項目) or {}
    選べる = list(e.get("選べる値") or ())
    if not 選べる:
        return "変わり"
    当たり = 設定._選ぶ(e, 前)
    if 当たり is not None:
        候補 = [当たり]
    else:
        s = 設定.揃える(前)
        候補 = [v for v in 選べる if 設定.揃える(v) and 設定.揃える(v) in s]
    今の字 = 設定.揃える(今)
    if len(候補) == 1 and 設定.揃える(候補[0]) == 今の字 and 今の字 in {設定.揃える(v) for v in 選べる}:
        return "言い換え"
    return "変わり"


寄せに無い言い換え = "選べる値の 1 つに読めるが寄せの表（道具/寄せ/直し/*-字の寄せ.json）に無い（寄せの表に足すか値を直す）"


def 寄せの表() -> dict:
    from 道具.移し.マスタの形 import 字の寄せの表
    return 字の寄せの表()


def 差を分ける(項目: str, 前, 今, 寄せ: dict | None = None) -> tuple[str, str]:
    """(種, 訳)。寄せの表で前の字を寄せた字が今の値なら ("言い換え", 寄せの表の決まり)。値を分ける の 言い換え で
    寄せの表に無い物は ("変わり", 寄せに無い言い換え)。ほかは (値を分ける の種, "")。"""
    from 道具.移し.マスタの形 import 字を寄せる
    種 = 値を分ける(項目, 前, 今)
    if 種 in ("同じ", "落ち"):
        return 種, ""
    寄 = 字を寄せる(項目, 前, 寄せの表() if 寄せ is None else 寄せ)
    if 寄 and "値" in 寄 and 設定.揃える(寄["値"]) == 設定.揃える(今):
        return "言い換え", 寄["決まり"]
    return "変わり", (寄せに無い言い換え if 種 == "言い換え" else "")


def _ルールの格子たち(今のマスタ: dict) -> list[tuple[str, list[dict], str | None, str | None]]:
    out = []
    for 仕, タブ in ルールのタブたち.items():
        行, 会社の列, 人の列 = _行たち(_格子(今のマスタ, タブ))
        out.append((仕, 行, 会社の列, 人の列))
    return out


def _ルールの行(今のマスタ: dict, 顧客ID: str, 段: str, 対象: str, 項目: str, 月: str = "") -> tuple[list[dict], str]:
    """ルールのタブ（項目の仕事のタブ）から、効く行たちと訳を返す。月が在ればその月に効く行（適用開始 ≦ 月 で一番新しい）、
    無ければ一番新しい行。適用開始 が空の行は一番古いと読む。同じ適用開始の行が 2 つ以上なら全部を返す（どちらかを選ばない）。"""
    仕 = _仕事(項目)
    if 仕 is None:
        return [], "締めか計算か決まらない項目"
    行, 会社の列, _ = _行たち(_格子(今のマスタ, ルールのタブたち[仕]))
    if 会社の列 is None:
        return [], f"{型の口.タブの名(マスタ, ルールのタブたち[仕])} が読めない"
    当たる = [r for r in 行 if _社字(r.get(会社の列, "")) == _社字(顧客ID) and r.get("段") == 段
            and r.get("対象", "") == 対象 and r.get("項目") == 項目]
    if 月:
        当たる = [r for r in 当たる if not _月(r.get("適用開始")) or _月(r.get("適用開始")) <= 月]
    if not 当たる:
        return [], ""
    頭 = max(_月(r.get("適用開始")) for r in 当たる)
    return [r for r in 当たる if _月(r.get("適用開始")) == 頭], ""


def _見せる値(段: str, 項目: str, v: str) -> str:
    if 段 != "会社" and not 選べる値(項目) and _字(v):
        return 伏せた値   # 人・勤務の型の段の自由な値（額・時刻など）は出さない
    return _字(v)


def _差(元, 会社, 段, 項目, 前, 今, 種, 訳, 行) -> dict:
    return {"元": 元, "会社": 会社, "段": 段, "項目": 項目, "前": _見せる値(段, 項目, 前), "今": _見せる値(段, 項目, 今),
            "種": 種, "訳": 訳, "行": 行}


def _ルールへ移った項目か(名: str, 対象: str) -> bool:
    if _仕事(名) is None:
        return False
    if 対象 in ("", qa.段の会社):
        return 名 not in 会社に残す and not 名.startswith("会社.名")
    return 名 not in 残す人の列


def _落ちの手順(今のマスタ: dict, f, 段: str, 対象: str, 名: str, 行たち: list[dict]) -> dict | None:
    """答え済みなのにルールのタブに値が無い 1 行 → 書く手順 1 つ（月次/書く手順を当てる.py が当てる・形は 月次/答えの書き戻し.py と同じ）。
    行が在って値が空 → その行の 値 と 出所（問いの鍵）を書く。行が無い → 顧客ID・段・対象・項目・値・適用開始（効く月の支給）・出所 の行を足す。
    効く月が無い・見出しが足りない時は出さない（None＝人が直す）。"""
    from 月次 import 答えの書き戻し as 書
    タブ = ルールのタブたち[_仕事(名)]
    g = _格子(今のマスタ, タブ)
    頭 = [_字(c) for c in (g or [[]])[0]]
    会社の列, _ = qa._鍵の列("マスタ", 頭)
    月 = _月(f.効く月)
    if 会社の列 is None or not {"段", "対象", "項目", "値", "適用開始", "出所"} <= set(頭) or not 月 or not _字(f.鍵):
        return None
    if 行たち:
        行 = list(g[行たち[0]["_行"] - 1]) + [""] * len(頭)
        行 = 行[:len(頭)]
        行[頭.index("値")], 行[頭.index("出所")] = _字(f.値), _字(f.鍵)
        return 書._値を書く(書._マスタ, タブ, 行たち[0]["_行"], 行)
    d = {会社の列: f.顧客ID, "段": 段, "対象": 対象, "項目": 名, "値": _字(f.値), "適用開始": 月.replace("-", ".") + "支給",
         "出所": _字(f.鍵)}
    return 書._行を足す(書._マスタ, タブ, {c: d.get(c, "") for c in 頭 if c})


def 答えを照らす(表: qa.表, 今のマスタ: dict, 会社: str | None = None, 寄せ: dict | None = None,
               手順: list | None = None) -> list[dict]:
    """答え済み（反映済み=済）の振り分けの行ごとに、今のマスタの値と照らした差の行たち。反映しない・待ち・見出しの無い答えは見ない。
    手順（list）を渡すと、ルールのタブで 落ち の行（答え済みなのにマスタに値が無い）を直す書く手順をそこへ足す（変わり は人が決める）。"""
    out = []
    寄せ = 寄せの表() if 寄せ is None else 寄せ
    for f in 表.振り分けたち:
        if not f.反映済み or 会社 is not None and _社字(f.顧客ID) != _社字(会社):
            continue
        先 = _字(f.反映先)
        if 先 == qa.反映しない or qa.待ちか(f) or _字(f.値) in qa.開いたままの見出し:
            continue
        名, 対 = _字(f.何を), _字(f.対象)
        場所 = f"{qa.Driveのタブ('振り分け')} の {f.行} 行目" if f.行 else f"{qa.Driveのタブ('振り分け')} の行（問い {f.鍵}）"
        段 = "会社" if 対 in ("", qa.段の会社) else "人"
        マスタの先 = "/" in 先 and 先.split("/")[0].strip() in (マスタ, 型の口.Driveの名("マスタ"))
        if マスタの先 and _ルールへ移った項目か(名, 対):   # 前の形の 1_会社の事実・3_社員 を指す答えも、移った先のルールのタブで照らす
            行たち, 訳 = _ルールの行(今のマスタ, f.顧客ID, 段, "" if 段 == "会社" else 対, 名, _月(f.効く月))
            if 訳:
                out.append(_差("答え", f.顧客ID, 段, 名, f.値, "", "変わり", 訳, 場所))
                continue
            値たち = sorted({r.get("値", "") for r in 行たち})
            if len(行たち) > 1:
                out.append(_差("答え", f.顧客ID, 段, 名, f.値, "", "変わり",
                              "ルールのタブに同じ適用開始の行が 2 つ以上（どちらかを選ばない）", 場所))
                continue
            今 = 値たち[0] if 値たち else ""
            種, 訳 = 差を分ける(名, f.値, 今, 寄せ)
            if 種 == "同じ":
                continue
            訳 = 訳 or ("答え済みなのにマスタに値が無い" if 種 == "落ち" else "答えとマスタの値が違う")
            d = _差("答え", f.顧客ID, 段, 名, f.値, 今, 種, 訳, 場所)
            if 種 == "落ち" and 手順 is not None:
                x = _落ちの手順(今のマスタ, f, 段, "" if 段 == "会社" else 対, 名, 行たち)
                d["書く手順"] = x is not None
                if x is not None:
                    手順.append(x)
            out.append(d)
            continue
        if not qa.照らす(f, {"マスタ": 今のマスタ}):
            out.append(_差("答え", f.顧客ID, 段, 名, f.値, "", "変わり", f"反映先 {先} と合わない", 場所))
    return out


def 前の形を照らす(前のマスタ: dict, 今のマスタ: dict, 会社: str | None = None, 寄せ: dict | None = None) -> list[dict]:
    """前の形のマスタ（移す前の控え）のルールの値ごとに、今のルールのタブの値と照らした差の行たち。
    前の形の 1_会社の事実 の行（締め日・支給日・会社の名・製品の行を除く）・3_社員 の項目の列（残す列を除く）・2_勤務の型 の項目の列。"""
    out = []
    表 = {x["項目"] for x in 型の口.項目たち()}
    寄せ = 寄せの表() if 寄せ is None else 寄せ

    def 照らす一つ(元の場所, 顧客ID, 段, 対象, 名, 前, 適用開始=""):
        if 会社 is not None and _社字(顧客ID) != _社字(会社):
            return
        if _仕事(名) is None:
            out.append(_差("前の形", 顧客ID, 段, 名, 前, "", "変わり", "締めか計算か決まらない項目", 元の場所))
            return
        行たち, 訳 = _ルールの行(今のマスタ, 顧客ID, 段, 対象, 名, _月(適用開始))
        if 訳:
            out.append(_差("前の形", 顧客ID, 段, 名, 前, "", "変わり", 訳, 元の場所))
            return
        if 適用開始:
            同じ月 = [r for r in 行たち if _月(r.get("適用開始")) == _月(適用開始)]
            行たち = 同じ月 or 行たち
        if len({r.get("値", "") for r in 行たち}) > 1:
            out.append(_差("前の形", 顧客ID, 段, 名, 前, "", "変わり",
                          "ルールのタブに同じ適用開始の違う値が 2 つ以上（どちらかを選ばない）", 元の場所))
            return
        今 = 行たち[0].get("値", "") if 行たち else ""
        種, 訳 = 差を分ける(名, 前, 今, 寄せ)
        if 種 != "同じ":
            out.append(_差("前の形", 顧客ID, 段, 名, 前, 今, 種, 訳 or ("移す先に値が無い" if 種 == "落ち" else "移した値が違う"), 元の場所))

    行, 会社の列, _ = _行たち(_格子(前のマスタ, "会社"))
    D = 型の口.タブの名(マスタ, "会社")
    for x in 行:
        名 = _字(x.get("項目"))
        if not 名 or 名 not in 表 or not _字(x.get("今の値")) or 名 in 会社に残す or 名.startswith("会社.名") or 型の口.製品の行か(x):
            continue
        照らす一つ(f"{D} の {x['_行']} 行目", x.get(会社の列 or "", ""), "会社", "", 名, x.get("今の値"), _字(x.get("適用開始")))

    行, 会社の列, 人の列 = _行たち(_格子(前のマスタ, "社員"))
    D = 型の口.タブの名(マスタ, "社員")
    for x in 行:
        for 名 in [c for c in x if c in 表 and c not in 残す人の列]:
            if _字(x.get(名)):
                照らす一つ(f"{D} の {x['_行']} 行目 列 {名}", x.get(会社の列 or "", ""), "人", x.get(人の列 or "", ""), 名, x.get(名))

    行, 会社の列, _ = _行たち(_格子(前のマスタ, "勤務の型"))
    D = 型の口.タブの名(マスタ, "勤務の型")
    for x in 行:
        for 名 in [c for c in x if c in 表]:
            if _字(x.get(名)):
                照らす一つ(f"{D} の {x['_行']} 行目 列 {名}", x.get(会社の列 or "", ""), "勤務の型", _字(x.get("型の名")), 名, x.get(名))
    return out


def 差をまとめる(差たち: list[dict]) -> dict:
    """差の行たち → {言い換え, 落ち・変わり, 件数}。"""
    out = {"言い換え": [d for d in 差たち if d["種"] == "言い換え"],
           "落ち・変わり": [d for d in 差たち if d["種"] != "言い換え"]}
    out["件数"] = {"言い換え": len(out["言い換え"]), "落ち": sum(d["種"] == "落ち" for d in 差たち),
                 "変わり": sum(d["種"] == "変わり" for d in 差たち)}
    return out


def 表を出す(表: qa.表 | None, 今のマスタ: dict, 前のマスタ: dict | None = None, 会社: str | None = None,
          手順: list | None = None) -> tuple[int, dict]:
    """(終わりの値, {言い換え, 落ち・変わり, 件数})。落ち・変わり が 1 つでも在れば 2（寄せの表の言い換えだけなら 0）。
    手順（list）を渡すと、答え済みなのにマスタに値が無い行を直す書く手順をそこへ足す（答えを照らす）。"""
    寄せ = 寄せの表()
    差たち = (答えを照らす(表, 今のマスタ, 会社, 寄せ, 手順) if 表 is not None else []) + \
        (前の形を照らす(前のマスタ, 今のマスタ, 会社, 寄せ) if 前のマスタ else [])
    out = 差をまとめる(差たち)
    return (2 if out["落ち・変わり"] else 0), out


def _読む(口, シートid: str, タブたち: list[str]) -> dict[str, list[list[str]]]:
    import drive口
    在る = set(口.タブを並べる(シートid))
    名たち = [t for t in dict.fromkeys(タブたち) if t in 在る]
    if not 名たち:
        return {}
    return dict(zip(名たち, drive口.まとめて読む(口, シートid, [drive口.範囲(t) for t in 名たち])))


def _マスタを読む(口, 置き場: dict | None, シートid: str | None = None, 足すタブ=()) -> dict:
    """マスタの本ごとに要るタブ（会社・社員・勤務の型・締めのルール・計算のルール＋門が要るタブ）を読む。シートid を渡せば全部をその 1 冊から読む。"""
    タブたち = list(dict.fromkeys(["会社", "社員", "勤務の型", *ルールのタブたち.values(), *足すタブ]))
    本ごと: dict[str, list[str]] = {}
    for t in タブたち:
        本 = シートid or (置き場 or {}).get(型の口.タブの本(マスタ, t))
        if 本:
            本ごと.setdefault(本, []).append(型の口.タブの名(マスタ, t))
    out = {}
    for 本, 名たち in 本ごと.items():
        out.update(_読む(口, 本, 名たち))
    return out


def main(argv: list[str] | None = None) -> int:
    import drive口
    ap = 口の引数.引数の読み(description="答え済みの行・前の形の値と今のマスタの差を表に出す（読むだけ・差が在れば 2）")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--前のマスタ", help="前の形のマスタの控えのシート（無ければ答えだけ照らす）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    ap.add_argument("--書く手順の出し先", help="答え済みなのにマスタに値が無い行を直す書く手順（JSON）を置くこの機械の file"
                    "（Drive へは書かない・当てるのは 月次/書く手順を当てる.py）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(伏せる(out), ensure_ascii=False, indent=1))
        return code

    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
        名 = qa.ファイル()
        if not 置き場.get(名):
            return 出す(2, {"赤": [f"置き場: 事務所の根 に {名} が無い"]})
        表 = qa.読む(_読む(口, 置き場[名], [qa.Driveのタブ(t) for t in ("問い", "答え", "振り分け")]))
        門のタブ = [t for f in 表.振り分けたち if f.反映済み for t in qa.照らしに要るマスタのタブ(f)]
        今 = _マスタを読む(口, 置き場, 足すタブ=門のタブ)
        前 = _マスタを読む(口, None, a.前のマスタ) if a.前のマスタ else None
    except Exception as e:  # noqa: BLE001  読めない＝照らさずに止める（何も書かない）
        return 出す(2, {"赤": [f"Drive: {type(e).__name__}: {e}"]})
    if not any(_格子(今, t) for t in ルールのタブたち.values()):
        return 出す(2, {"赤": ["今のマスタに 締めのルール・計算のルール が無い（移しの前＝照らす先が無い）"]})
    手順: list = []
    code, out = 表を出す(表, 今, 前, 置き場.get("顧客ID") or a.会社, 手順)
    if a.書く手順の出し先:
        Path(a.書く手順の出し先).write_text(json.dumps(手順, ensure_ascii=False, indent=1), encoding="utf-8")
        out["書く手順"] = {"出し先": a.書く手順の出し先, "数": len(手順)}
    return 出す(code, out)


if __name__ == "__main__":
    sys.exit(main())
