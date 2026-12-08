"""畳んだ口の名を、窓へ返る文（訳・使い方・口の一覧・README）が指していない事の見張り。

口を畳んでも、手で書いた訳や使い方に名が残ると、窓はその訳どおりに打って「知らない口」で止まる（v0.65 J で 2 回出た）。
関数の docstring とコメントは内の関数を指してよい（口ではない）ので見ない。"""
from __future__ import annotations

import ast
import pathlib
import re

_根 = pathlib.Path(__file__).resolve().parents[1]
畳んだ口たち = ("問いを足す",   # 1 問ずつ足す口は畳んだ（書く口は 確認ページ の 新しい問いを書く 1 本）
          # 答えの表の 2 つの口（原本を受ける・答えを書く）にして消した口（docs/設計/答えの表.md §3）
          "振り分けを書く", "答えを振り分ける", "答えたちを振り分ける", "チャットの答えを原本へ入れる")
# 答えを原本へ入れる・採用を解く は 3 タブの道が全社の移しで要らなくなった時に関数ごと消し、ここへ足す。
# 口の名として出た所だけを拾う（「次の問いを足す」のような動詞の文は口ではない）
_口の名 = {名: re.compile(rf"(?<!の){名}") for 名 in 畳んだ口たち}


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
