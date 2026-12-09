"""確定した勤怠へ書く道は 月次/台帳へ書く.勤怠 の 1 つ（規律の照らし・作り物のデータ無し）。

- 台帳へ書く.py の外（tests を除く .py）で、書く手順の `"タブ":` に 確定した勤怠・日のタブ・区間のタブ を置く所が無い。
- 台帳へ書く.py の中で、日と区間のタブに触れて `_タブの手順` を呼ぶ口は 勤怠 だけ。締めた人の当て直しは 勤怠 だけが呼ぶ。
"""
import ast
import re
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
口 = 根 / "月次" / "台帳へ書く.py"
_タブの値 = re.compile(r'"タブ":\s*([^,}\n]+)')
_日の名 = re.compile(r"確定した勤怠|日のタブ|区間のタブ")


def test_台帳へ書くの外に確定した勤怠へ書く手順が無い():
    外 = []
    for p in 根.rglob("*.py"):
        rel = p.relative_to(根)
        if rel.parts[0] in ("tests", ".git") or p == 口:
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            外 += [f"{rel}:{i}" for v in _タブの値.findall(line) if _日の名.search(v)]
    assert not 外, f"確定した勤怠へ書く手順を 月次/台帳へ書く.勤怠 の外で組んでいる: {外}"


def test_台帳へ書くの中で日のタブを書く口は勤怠だけ():
    s = 口.read_text(encoding="utf-8")
    木 = ast.parse(s)
    書く口, 呼び手 = set(), {}
    for f in 木.body:
        if not isinstance(f, ast.FunctionDef):
            continue
        呼ぶ = {n.func.id for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        for 名 in 呼ぶ:
            呼び手.setdefault(名, set()).add(f.name)
        if "_タブの手順" in 呼ぶ and _日の名.search(ast.get_source_segment(s, f) or ""):
            書く口.add(f.name)
    assert 書く口 == {"勤怠"}, 書く口
    assert 呼び手.get("_締めた人を当て直す") == {"勤怠"}, 呼び手.get("_締めた人を当て直す")
