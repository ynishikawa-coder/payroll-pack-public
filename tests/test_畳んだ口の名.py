"""畳んだ口と消した関数の名が、repo の中の生きた文（コード・コメント・docstring・文書・表）に残っていない事の見張り。

口を畳んでも、訳や使い方・設計の文に名が残ると、窓はその文どおりに打って「知らない口」で止まる（v0.65 J で 2 回出た）。
消した関数の名が docstring や設計に残ると、読む人が無い道を正本と思う。過去の記録（CHANGELOG.d の断片）と試験は見ない。"""
from __future__ import annotations

import ast
import pathlib
import re

_根 = pathlib.Path(__file__).resolve().parents[1]
畳んだ口たち = ("問いを足す",   # 1 問ずつ足す口は畳んだ（書く口は 確認ページ の 新しい問いを書く 1 本）
          # 答えの表の 2 つの口（原本を受ける・答えを書く）にして消した口（docs/設計/答えの表.md §3）
          "振り分けを書く", "答えを振り分ける", "答えたちを振り分ける", "チャットの答えを原本へ入れる",
          "答えを原本へ入れる")   # 2_答え へ書く古い口（答えは 11_調べの記録 の行＝答えを書く 1 本）
# 口だけ畳み中の関数が残る名（問いを足す ほか）は、窓へ返る文（訳・使い方・口の一覧・README）だけを見る。
# 消した関数の名＝答えを書き先へ書き戻す道（#470 段 2 の H で畳んだ・答えはマスタと確定した勤怠へ書いてから効く）。
# 関数ごと無いので、コード・コメント・docstring・文書・表の全部を見る。
消した名たち = ("答えの表を書き戻す", "書き戻して当てる", "書ける書き先", "_ルールの行へ", "_人ごとの行へ", "_項目の行へ",
          "_社員の事実へ", "_答えの格子を読む", "_答えの表の口", "マスタへ書く行か",
          "パックに無い単価の形",   # 芯/軸 の旧い名（今は 式の無い単価の形・止まる字は 軸.式がまだ無い の 1 か所）
          # 3 タブ（3_振り分け）の道で誰も呼ばなくなった関数（2026-12-10 に関数ごと消した）
          "採用を解く", "振り分けを取り消す", "振り分けを書き直す", "確認範囲を使う人",
          # 11 と 1_問い から答え済み・閉じたを組んで判断していた道（2026-12-11 に畳んだ・答え済みかは網の空だけで決まる）
          "答え済みの同じ問い", "受けた答えたち", "答えた鍵たち", "答え済みの人日項目", "_断った", "_断ったを数える",
          "断った数", "問いの見張りの数", "出し直す問いたち", "振り分けの確認範囲", "_振り分けが月に効く",
          "振り分けの無い答えの鍵たち", "_マスタの枝", "型の名と項目を読む", "型の名と項目が無い", "何をと項目が違う",
          "_範囲の名", "_答えで解く", "_片ごとの答えの行", "閉じた頭", "閉じた答え", "_閉じた印か", "_開いた問いたち",
          "_答えを待つ問いの鍵", "答え済みの鍵", "閉じた鍵", "月の行たち", "_質問と回答を読む",
          "前の答えを渡す", "答え済みの行", "_字で答え済みの行", "決まり切らない行", "_止まりの先", "_答えの選択肢",
          "近さの線",
          "反映済みを照らして書く",   # 無い門の名（答えが書けたかは網の空で決まる）
          "遅れた出勤で止める人か",   # 呼び手の無かった芯の関数（芯は 引く と同じに数え人を止めない・R007）
          "型付きの値が決まり切らない",   # 前の答え.照らす が 11 の答えの行で答え済みを組まなくなって呼び手が無い
          "決まり切らない", "答えの芯", "止まった訳たち", "手順なら決まらない語尾", "選択肢たち",
          "月が混じる")   # 答えが決まったかを字で読む道（LLM が読んで網へ書く）
# 質問と回答 の 答えを書く（11 へ証拠の行を足す口）は 証拠を書く へ名を改めた。答えを書く の名は 月次/口.py（値をマスタ・
# 確定した勤怠へ書く口）が持つので、ここでは見張らない。
# 口の名として出た所だけを拾う（「次の問いを足す」のような動詞の文は口ではない）
_口の名 = {名: re.compile(rf"(?<!の){名}") for 名 in 畳んだ口たち}
_消した名 = {名: re.compile(rf"(?<![\w.]){re.escape(名)}(?![\w])") for 名 in 消した名たち}
_見ない = {"tests", ".git", "__pycache__", "CHANGELOG.d", "node_modules"}


def _見る所():
    for 形 in ("*.py", "*.md", "*.json", "*.yml", "*.sh"):
        for p in _根.rglob(形):
            rel = p.relative_to(_根)
            if _見ない & set(rel.parts):
                continue
            yield p


def _窓へ返る字たち(p: pathlib.Path):
    t = ast.parse(p.read_text(encoding="utf-8"))
    関数の説明 = {id(n.body[0].value) for n in ast.walk(t)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
               and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(t):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in 関数の説明:
            yield n.lineno, n.value


def test_畳んだ口の名を訳と使い方が指さない():
    外 = []
    for p in sorted(_根.rglob("*.py")):
        if {"tests", ".git", "__pycache__"} & set(p.relative_to(_根).parts):
            continue
        for 行, 字 in _窓へ返る字たち(p):
            外 += [f"{p.relative_to(_根)}:{行} {名}" for 名, r in _口の名.items() if r.search(字)]
    for p in [*(_根 / "plugins").rglob("*.md"), *_根.glob("*/README.md")]:
        for i, 行 in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            外 += [f"{p.relative_to(_根)}:{i} {名}" for 名, r in _口の名.items() if r.search(行)]
    assert 外 == [], f"畳んだ口の名が窓へ返る文に残っている: {外}"


def test_消した名を生きた文が指さない():
    外 = []
    for p in sorted(set(_見る所())):
        for i, 行 in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            外 += [f"{p.relative_to(_根)}:{i} {名}" for 名, r in _消した名.items() if r.search(行)]
    assert 外 == [], f"消した名が生きた文に残っている: {外}"
