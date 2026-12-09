"""確定した勤怠へ書く道は 月次/台帳へ書く.勤怠 の 1 つ（規律の照らし・作り物のデータ無し）。

- 台帳へ書く.py の外（tests を除く .py）で、書く手順の `"タブ":` に 確定した勤怠・日のタブ・区間のタブ を置く所が無い。
  名を変えて渡す形（`"タブ": タブ` のように字でない値）も、その書く手順（"する" を持つ dict）を組む関数が
  確定した勤怠・日のタブ・区間のタブ に触れ、名の元（代入・回す物）がそれらか元が知れない（引数・外の名）なら外で書く道と見る。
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
    for rel, s in _外のpy():
        for i, line in enumerate(s.splitlines(), 1):
            外 += [f"{rel}:{i}" for v in _タブの値.findall(line) if _日の名.search(v)]
    assert not 外, f"確定した勤怠へ書く手順を 月次/台帳へ書く.勤怠 の外で組んでいる: {外}"


def _外のpy():
    for p in 根.rglob("*.py"):
        rel = p.relative_to(根)
        if rel.parts[0] in ("tests", ".git") or p == 口:
            continue
        yield rel, p.read_text(encoding="utf-8")


def _名の元(s, f, 木):
    """関数の中と file の頭で名に入る値の字（代入の右・for の回す物。引数は None＝元が知れない）。"""
    元 = {a.arg: [None] for a in [*f.args.posonlyargs, *f.args.args, *f.args.kwonlyargs]}
    for n in 木.body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    元.setdefault(t.id, []).append(ast.get_source_segment(s, n.value) or "")
    for n in ast.walk(f):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                for m in ast.walk(t):
                    if isinstance(m, ast.Name):
                        元.setdefault(m.id, []).append(ast.get_source_segment(s, n.value) or "")
        elif isinstance(n, (ast.For, ast.comprehension)):
            for m in ast.walk(n.target):
                if isinstance(m, ast.Name):
                    元.setdefault(m.id, []).append(ast.get_source_segment(s, n.iter) or "")
    return 元


def test_台帳へ書くの外で名を変えたタブで確定した勤怠へ書く手順が無い():
    外 = []
    for rel, s in _外のpy():
        if "タブ" not in s:
            continue
        木 = ast.parse(s)
        for f in ast.walk(木):
            if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not _日の名.search(ast.get_source_segment(s, f) or ""):
                continue
            元 = _名の元(s, f, 木)
            for d in ast.walk(f):
                if not isinstance(d, ast.Dict):
                    continue
                鍵 = {k.value: v for k, v in zip(d.keys, d.values) if isinstance(k, ast.Constant) and isinstance(k.value, str)}
                v = 鍵.get("タブ")
                if "する" not in 鍵 or v is None or (isinstance(v, ast.Constant) and isinstance(v.value, str)):
                    continue
                字たち = [ast.get_source_segment(s, v) or ""]
                for m in ast.walk(v):
                    if isinstance(m, ast.Name):
                        字たち += 元.get(m.id, [None])
                if any(x is None or _日の名.search(x) for x in 字たち):
                    外.append(f"{rel}:{d.lineno}（{f.name}）")
    assert not 外, f"確定した勤怠へ書きうる手順（タブが字でない）を 月次/台帳へ書く.勤怠 の外で組んでいる: {sorted(set(外))}"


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


def test_書いた口は変更を返し当てるが工程へ渡す():
    """勤怠・指示・マスタを書く口が、変えた人の工程を戻す `変更` をその場で渡す（後の同期に任せない）。"""
    台帳 = 口.read_text(encoding="utf-8")
    当てる = (根 / "月次" / "書く手順を当てる.py").read_text(encoding="utf-8")
    表 = (根 / "月次" / "月の表.py").read_text(encoding="utf-8")
    assert '"種": "勤怠"' in 台帳 and "_指示の変更" in 台帳
    assert "_マスタの変更" in 当てる and "変更=" in 当てる
    assert "変更を反映する" in 表
