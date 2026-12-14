#!/usr/bin/env python3
"""前の答えを照らす口（給与の問い）: 事務所の担当者へ配る問いが配ってよい形か（取り下げていない・範囲と会社が在る）を照らす。

なぜ在るか（根治・2026-11-17）: ある顧問先の月で、窓が答え済みの問いを新しい番号で事務所の担当者へ出しかけた。確認ページの型の検査
（土台の qa-html の check.mjs）は「前の答えを照らす口」を持つが、給与の値の表にその命令が無く、給与の問いでは一度も照らして
いなかった。照らしの芯はパックのここ 1 か所に置き、値の表 `config/skill-values.json` の `docs-kit.qa-html.prior_check_cmd`
がこれを指す（どちらのアカウントの窓でも同じ照らし）。命令の約束は qa-html の §前の答えを照らす口（形 qa-prior/1）。

照らし方（2026-12-11 畳んだ）: 答え済みかは 11_調べの記録 の答えの行で決めない（11 は証拠の記録）。答えたかはマスタ・
確定した勤怠の網の空で決まり、問いと出し直しを組むのは `設問.まとめる` の 1 か所（網に空の無い範囲は問いにならない）。
ここは照らした問いを checked で返し（answered は返さない＝答え済みを組まない）、配る問いが取り下げ済み・範囲か会社が特定できない時だけ止める（2）。
同じ文を新しい番号で聞き直す事は、問いの行を手で組まない（`設問.まとめる` を通す）事で入らない。

止める形（照らしが黙って空回りしない）: パックは今の型だけを読む（前の形の読み替えはパックの外＝`docs/設計/入れてよい物.md`）。
読みは 1_問い が `初期設定/質問と回答.読む` の 1 か所（タブ 1_問い）。前の 1 枚の表（タブ 質問・get_values の形）は
読まずに止める（2026-11-29 型 46 で古い道を畳んだ）。問いのタブが無い時も止める（前の形のタブ 質問 は知らないタブ＝見ない）。

パックは Drive を開かない。質問と回答（タブ 1_問い・{タブの名: 格子}）は窓が読んで JSON の file に置き、その path を渡す:
  確認ページ（check.mjs --run-prior が呼ぶ・標準入力に qa-prior/1）:
      環境 PAYROLL_QA_ROWS=<質問と回答の JSON の path>・PAYROLL_QA_COMPANY=<顧客ID>（任意）
      （命令は値の表の repo の根＝パックの根で走る＝check.mjs の約束。道具の場所を環境や今の dir から引かない）
  文面の問い（各社の窓の〔口: 問いの関所〕が呼ぶ）も、標準入力の qa-prior/1 に正本の問いの鍵か範囲（`種.範囲の字` の形）・顧客IDを渡す。
      --questions <1 行 1 問の file> の本文だけは範囲を特定できないため 2。内部で範囲と会社を補ってから照らし直す。
  この口を呼ぶのは窓だけ（窓は質問と回答のシートを自分で読んで表の file を置く）。窓が組んだ表で直に回した結果は〔口: 問いの関所〕を
  通った事にならない（配る口と文面の関所は窓を回す）。
出力: {"checked": {鍵: "照らした: …"}}（qa-prior/1 の answered は持たない＝上の 照らし方）。
exit: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）／0＝照らした／2＝照らせない（表が無い・読めない・入力の形が違う・範囲と会社が特定できない・
  渡した顧客ID の問いが無くほかの顧客ID の問いがある＝名の打ち違い・上の 止める形）。支給月は受けない（答え済みを
  組まないので照らしに使う値が無い＝2026-12-11 畳んだ）。
照らせない時は何も出さず 2 で終わる＝check.mjs が赤にする（黙って全部 checked にしない）。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # パックの根（check.mjs が file を直に呼ぶ）
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

形の名 = "qa-prior/1"


def 鍵(no: str) -> str:
    """問いの番号 → 確認ページの問いの鍵（英数字と _ だけ）。"""
    return re.sub(r"[^0-9A-Za-z_]", "_", str(no).strip())


def 表の行たち(表) -> list[dict]:
    """質問と回答（格子たち {タブの名: 格子} か 質問と回答.読む の表）→ 問い 1 つに 1 行（問いの番号・会社・質問・取り下げ・
    聞いた支給月・月ごと・範囲〔種.範囲の字〕）。11_調べの記録 の答えの行は読まない（証拠の記録＝答え済みかは網の空で決まる）。
    取り下げた問いも行に残す（配る問いが取り下げ済みかを照らす）。"""
    qa = _質問と回答()
    読んだ = qa.読む(表) if isinstance(表, dict) else 表
    return [{"問いの番号": q.鍵, "会社": q.顧客ID, "質問": q.文, "取り下げ": qa.取り下げか(q),
             "聞いた支給月": q.聞いた支給月, "月ごと": getattr(q, "月ごと", ""), "範囲": q.範囲, "_問い": q}
            for q in 読んだ.問いたち]


def 知らない会社(行たち: list[dict], 会社: str | None) -> bool:
    """会社を渡したのに、その会社の行が 1 つも無く、ほかの会社の行がある＝名の打ち違い・略した名（照らす行が 0 で全部
    checked になり黙って緑になる）。会社の欄が全部空の表（1 社だけの表）と、会社を渡さない時は False。"""
    if not 会社:
        return False
    名たち = {str(r.get("会社", "")).strip() for r in 行たち} - {""}
    return bool(名たち) and 会社 not in 名たち


def 照らす(問いたち: list[dict], 行たち: list[dict], 会社: str | None = None) -> dict:
    """配る問いを照らす（qa-prior/1）。答え済みかは 11_調べの記録 の答えの行で決めない＝answered は返さない。

    答えたかはマスタ・確定した勤怠の網の空で決まる: 問いと出し直しを組むのは `設問.まとめる` の 1 か所で、網に空の無い
    範囲は問いにならず、答えが届いていても網が空の範囲は同じ鍵で出し直す（答えの表 §2）。答えの行から answered を
    組むと、まとめた出し直しを配る段で赤にして窓を行き止まらせる。照らすのは配ってよい形かだけ:
    配る問いが取り下げ済み・範囲（`種.範囲を読む`）か会社が特定できなければ ValueError（未確認を checked にして配布を通さない）。
    """
    from 初期設定 import 種
    問い: dict[str, dict] = {}
    for r in 行たち:
        if r.get("_問い") is not None:
            問い.setdefault(r["問いの番号"], r)
    checked, 未確認 = {}, []
    for q in 問いたち:
        k = q["key"]
        頭 = next((r for no, r in 問い.items() if 鍵(no) == k), None)
        mine = 頭["_問い"] if 頭 else None
        字 = q.get("範囲") or (mine.範囲 if mine else "")
        範囲 = 種.範囲を読む(字 if isinstance(字, str) else json.dumps(字, ensure_ascii=False))
        社 = 会社 or (mine.顧客ID if mine else str(q.get("顧客ID") or ""))
        if 頭 is not None and 頭["取り下げ"]:
            未確認.append(f"問い {k}: 取り下げた問いは配れない（有効な問いの範囲と会社を内部で確認する）")
            continue
        if not 範囲 or not 社:
            未確認.append(f"問い {k}: 範囲・会社を特定できる構造化記録がない"
                         "（内部で範囲と会社を補って照らし直す。回答者へ再質問しない）")
            continue
        checked[k] = "照らした: 取り下げていない・範囲と会社が在る（答え済みかは網の空で決まり、設問.まとめる が問いを組む）"
    if 未確認:
        raise ValueError("／".join(未確認))
    return {"checked": checked}


def _質問と回答():
    """初期設定/質問と回答.py（1_問い の読みの正本）。"""
    from 初期設定 import 質問と回答
    return 質問と回答


def main(argv: list[str], stdin=None) -> int:
    ap = 口の引数.引数の読み(description="給与の問いが配ってよい形かを照らす（qa-prior/1・答え済みは網の空で決まる）")
    ap.add_argument("--rows", default=os.environ.get("PAYROLL_QA_ROWS"),
                    help="質問と回答のタブ（1_問い）の JSON（{タブの名: 格子}）の path。既定は環境 PAYROLL_QA_ROWS")
    ap.add_argument("--company", default=os.environ.get("PAYROLL_QA_COMPANY") or None,
                    help="この顧客ID の問いだけで照らす。既定は環境 PAYROLL_QA_COMPANY")
    ap.add_argument("--questions", help="文面の問い（1 行 1 問の file）。無ければ標準入力の qa-prior/1")
    a = ap.parse_args(argv)
    if not a.rows:
        print("質問と回答が渡されない（窓が `確認ページ/前の答えの表を置く.py` で タブ 1_問い を読んで {タブの名: 格子} の JSON を file に置き、"
              "環境 PAYROLL_QA_ROWS か --rows で渡す）＝照らせない", file=sys.stderr)
        return 2
    try:
        格子たち = json.loads(Path(a.rows).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"質問と回答が読めない: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if not isinstance(格子たち, dict) or "values" in 格子たち or not all(isinstance(v, list) for v in 格子たち.values()):
        print("質問と回答の JSON が {タブの名: 格子} でない（前の 1 枚の表〔タブ 質問 の get_values の形〕は読まない＝"
              "タブ 1_問い を渡す）＝照らせない", file=sys.stderr)
        return 2
    try:
        行たち = 表の行たち(格子たち)
    except ValueError as e:
        print(f"質問と回答が読めない: {e}＝照らせない", file=sys.stderr)
        return 2
    if not any(_質問と回答()._タブの役(k) == "問い" for k in 格子たち):
        print("質問と回答に 問い のタブ（1_問い）が無い＝照らせない（問いの鍵は 問い の行が正本）", file=sys.stderr)
        return 2
    if 知らない会社(行たち, a.company):
        名たち = sorted({str(r.get("会社", "")).strip() for r in 行たち} - {""})
        print(f"会社 {a.company!r} の行が質問と回答に 1 つも無い（在る会社: {'・'.join(名たち)}）＝照らせない"
              "（名を表の 顧客ID の欄と同じ字で渡す）", file=sys.stderr)
        return 2
    if a.questions:
        lines = [x.strip() for x in Path(a.questions).read_text(encoding="utf-8").splitlines() if x.strip()]
        qs = [{"key": f"L{i + 1}", "question": t} for i, t in enumerate(lines)]
    else:
        try:
            data = json.load(stdin or sys.stdin)
        except ValueError as e:
            print(f"標準入力が JSON でない: {e}", file=sys.stderr)
            return 2
        if not isinstance(data, dict) or data.get("format") != 形の名 or not isinstance(data.get("questions"), list) \
                or not all(isinstance(q, dict) and q.get("key") for q in data["questions"]):
            print(f"標準入力が {形の名} でない（check.mjs <page> --prior-input の出力を渡す）", file=sys.stderr)
            return 2
        qs = data["questions"]
    try:
        res = 照らす(qs, 行たち, a.company)
    except ValueError as e:
        print(f"前の答えを照らせない: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
