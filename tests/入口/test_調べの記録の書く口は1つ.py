"""11_調べの記録 へ行を足す書く手順を組む所は 入口/調べの記録.足す手順 の 1 か所だけ（方法＝書類 も 方法＝答え も同じ口・写しを作らない）。
規律の試験（データを使わない）: 本筋の .py の関数のうち、字 "行を足す" と字 "調べの記録" を両方持つ関数を数える。"""
import ast
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_外 = {"tests", "道具", ".git", "plugins"}


def _字たち(node) -> set[str]:
    return {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def test_調べの記録へ行を足す手順を組むのは足す手順の1か所():
    在る = []
    for p in sorted(根.rglob("*.py")):
        if _外 & set(p.relative_to(根).parts):
            continue
        for f in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and {"行を足す", "調べの記録"} <= _字たち(f):
                在る.append(f"{p.relative_to(根)}:{f.name}")
    assert 在る == ["入口/調べの記録.py:足す手順"]
