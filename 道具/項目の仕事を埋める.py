"""項目の仕事を埋める — 初期設定/項目.json（項目の 仕事・書く先・値の形の正本）の 仕事 の空の行を、その行の 書く先 から埋める 1 命令。

書く先の仕事は 質問と回答.反映先の仕事（仕事を持つ 4 つの先の正本＝その月だけの指示・計算のルール → 計算／確定した勤怠の日・
締めのルール → 締め）だけで引く（ここに写さない）。書く先の字（`2_マスタ/<タブ>` など）の終わりのタブの名で引く。
  - 仕事 が空で、書く先から引ける仕事がちょうど 1 つ → 埋める。
  - 仕事 が空で、書く先が無い・書く先から仕事を引けない・引ける仕事が 2 つ（食い違う） → 埋めずに問いに並べる（推さない）。
  - 仕事 が在る行は書き換えない。仕事 が選べる値（型.json の 1_問い の 仕事 の 選べる値）の外・書く先から引ける仕事と食い違う行も問いに並べる。
並べるのは行ごとの割り当ての表（項目・前・書く先から・後・どうしたか）と問い（項目・訳・書く先・問い）。項目の名と仕事だけを出す。

既定は乾いた回し（表と問いを出すだけ・書かない）。`--当てる` の時だけ 項目.json を書き直す（同じ形＝字下げ 1・字はそのまま）。
使い方: python 道具/項目の仕事を埋める.py [--当てる] [--項目 <項目.json の道>]
  終わりの値: 64＝使い方の誤り・0＝問いが無い・3＝問いが残る（埋められる行は --当てる で埋めた上で）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答  # noqa: E402

項目の道 = 根 / "初期設定" / "項目.json"
問いの文 = "この項目は締めと計算のどちらの決まりか（締め／計算）"

埋めた, 合う, 決まらない, 問い = "埋めた", "在る・書く先と合う", "在る・書く先から決まらない", "問い"


def 書く先からの仕事(書く先) -> set[str]:
    """書く先の並び → 引ける仕事の集まり（仕事を持たない先は数えない）。終わりのタブの名を 質問と回答.反映先の仕事 で引く。"""
    return {w for x in (書く先 or ()) if (w := 質問と回答.反映先の仕事.get(str(x).strip().split("/")[-1].strip(), ""))}


def 振り分ける(項目たち: list[dict]) -> tuple[list[dict], list[dict]]:
    """項目の行の並び → (行ごとの割り当て, 問い)。割り当て: {項目, 前, 書く先から, 後, どう}。問い: {項目, 訳, 書く先, 問い}。読むだけ。"""
    選べる = 型の口.仕事たち()
    表, 問いたち = [], []
    for it in 項目たち:
        名 = str(it.get("項目") or "")
        前 = str(it.get("仕事") or "").strip()
        先 = list(it.get("書く先") or ())
        引けた = 書く先からの仕事(先)
        訳 = ""
        if 前 and 前 not in 選べる:
            訳 = f"仕事「{前}」は {'・'.join(選べる)} のどれでもない"
        elif 前 and 引けた and 引けた != {前}:
            訳 = f"仕事「{前}」が書く先から引ける仕事（{'・'.join(sorted(引けた))}）と食い違う"
        elif not 前 and not 先:
            訳 = "書く先が無い"
        elif not 前 and not 引けた:
            訳 = "書く先から仕事が決まらない（仕事を持つ先が無い）"
        elif not 前 and len(引けた) > 1:
            訳 = f"書く先が食い違う（{'・'.join(sorted(引けた))}）"
        if 訳:
            問いたち.append({"項目": 名, "訳": 訳, "書く先": 先, "問い": 問いの文})
            後, どう = 前, 問い
        elif 前:
            後, どう = 前, (合う if 引けた else 決まらない)
        else:
            後, どう = next(iter(引けた)), 埋めた
        表.append({"項目": 名, "前": 前, "書く先から": "・".join(sorted(引けた)), "後": 後, "どう": どう})
    return 表, 問いたち


def 埋めた項目(元: dict, 表: list[dict]) -> dict:
    """項目.json の中身 → 埋めた行だけ 仕事 を書いた写し（ほかの行・鍵の並びは変えない）。"""
    後 = {r["項目"]: r["後"] for r in 表 if r["どう"] == 埋めた}
    return {**元, "項目": [({**it, "仕事": 後[it["項目"]]} if it.get("項目") in 後 else it) for it in 元["項目"]]}


def 書く(道: Path, 中身: dict) -> None:
    道.write_text(json.dumps(中身, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def 表の字(表: list[dict], 問いたち: list[dict]) -> str:
    数 = {k: sum(1 for r in 表 if r["どう"] == k) for k in (埋めた, 合う, 決まらない, 問い)}
    行 = ["| 項目 | 前 | 書く先から | 後 | どう |", "|---|---|---|---|---|"]
    行 += [f"| {r['項目']} | {r['前'] or '（空）'} | {r['書く先から'] or '—'} | {r['後'] or '（空）'} | {r['どう']} |" for r in 表]
    行 += ["", f"行 {len(表)}: " + "・".join(f"{k} {v}" for k, v in 数.items())]
    if 問いたち:
        行 += ["", f"問い {len(問いたち)}（{問いの文}）:"]
        行 += [f"- {q['項目']}: {q['訳']}（書く先: {'・'.join(q['書く先']) or '無い'}）" for q in 問いたち]
    return "\n".join(行)


def main(argv=None) -> int:
    p = 口の引数.引数の読み(description="項目.json の 仕事 の空の行を書く先から埋める（既定は乾いた回し）")
    p.add_argument("--当てる", action="store_true", help="項目.json を書き直す")
    p.add_argument("--項目", default=str(項目の道), help="項目.json の道（既定は 初期設定/項目.json）")
    a = p.parse_args(argv)
    道 = Path(a.項目)
    元 = json.loads(道.read_text(encoding="utf-8"))
    表, 問いたち = 振り分ける(元["項目"])
    print(表の字(表, 問いたち))
    if a.当てる and any(r["どう"] == 埋めた for r in 表):
        書く(道, 埋めた項目(元, 表))
        print(f"\n{道.name} を書き直した（埋めた {sum(1 for r in 表 if r['どう'] == 埋めた)} 行）")
    elif not a.当てる:
        print("\n乾いた回し（書いていない・--当てる で書く）")
    return 3 if 問いたち else 0


if __name__ == "__main__":
    sys.exit(main())
