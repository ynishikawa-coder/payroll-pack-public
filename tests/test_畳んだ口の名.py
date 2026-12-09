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
# 消した関数の名＝答えを書き先へ書き戻す道（#470 段 2 の H で畳んだ・答えは 入口/調べの記録 の 決まった値 だけで効く）。
# 関数ごと無いので、コード・コメント・docstring・文書・表の全部を見る。
消した名たち = ("答えの表を書き戻す", "書き戻して当てる", "書ける書き先", "_ルールの行へ", "_人ごとの行へ", "_項目の行へ",
          "_社員の事実へ", "_答えの格子を読む", "_答えの表の口", "マスタへ書く行か",
          "パックに無い単価の形")   # 芯/軸 の旧い名（今は 式の無い単価の形・止まる字は 軸.式がまだ無い の 1 か所）
# 採用を解く は 3 タブ（3_振り分け）の道が全社の移しで要らなくなった時に関数ごと消し、ここへ足す。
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
