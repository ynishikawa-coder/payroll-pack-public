"""答えの先の形（ast で照らす・作り物のデータを持たない）。

止める人は「マスタ・確定した勤怠に足りない値があるか」だけで決まる＝調べの記録（11）は値の出所にしない。
- 月次 の 要る値を集める・_調べに戻す は 調べの記録の行を受けない（引数に 記録 を持たない）。
- 設問 は 調べの記録の 決まった値 を読まない（11 の答えの行で閉じない＝マスタ・確定した勤怠へ書くまで止まる）。
- 入口/調べの記録.py の 決まった値・次に調べる方法 は 方法＝答え の行の値を採らない（答えの行 は印・書き戻しで当てるだけ）。
- 答えを書く口（台帳へ書く.答えを書く手順）はマスタと確定した勤怠へだけ書き、11 へ書かない。
"""
import ast
from pathlib import Path

根 = Path(__file__).resolve().parents[2]


def _関数(path: str, 名: str) -> ast.FunctionDef:
    木 = ast.parse((根 / path).read_text(encoding="utf-8"))
    return next(n for n in ast.walk(木) if isinstance(n, ast.FunctionDef) and n.name == 名)


def _名たち(n: ast.AST) -> set[str]:
    return {x.id for x in ast.walk(n) if isinstance(x, ast.Name)} | {x.attr for x in ast.walk(n) if isinstance(x, ast.Attribute)}


def _本体の字(f: ast.FunctionDef) -> set[str]:
    本体 = f.body[1:] if f.body and isinstance(f.body[0], ast.Expr) and isinstance(f.body[0].value, ast.Constant) else f.body
    return {x.value for s in 本体 for x in ast.walk(s) if isinstance(x, ast.Constant) and isinstance(x.value, str)}


def test_止める人は調べの記録を読まずに決まる():
    for 名 in ("要る値を集める", "_調べに戻す"):
        f = _関数("月次/__init__.py", 名)
        assert "記録" not in [a.arg for a in f.args.args], 名


def test_設問は決まった値を読まない():
    木 = ast.parse((根 / "初期設定/設問.py").read_text(encoding="utf-8"))
    assert "決まった値" not in _名たち(木)


def test_答えを書く口はマスタと確定した勤怠へだけ書く():
    f = _関数("月次/台帳へ書く.py", "答えを書く手順")
    名 = _名たち(f)
    assert {"段の反映先", "マスタへ書く行の外の訳", "勤怠"} <= 名
    assert not any("調べの記録" in s for s in _本体の字(f))


