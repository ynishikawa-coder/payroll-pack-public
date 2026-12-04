"""CI の検査を 4 つの job（形・試験 1・試験 2・変異）に分けて並べて回す時の分け方の正本（ここ 1 か所）。

- 形: 公開の検査・型の検査と、合流で履歴・出来事が変わる所の試験（main でも毎回回す）。文書だけの直しの PR は、変えた文書の名を本文に持つ試験も足す。
- 試験 1・2: 残りの tests の全部を file の重さ（大きさ×別の process を立てる所の数）で 2 つに分ける（file の名の一覧を持たない＝新しい試験の file はどちらかへ必ず入る）。
- 変異: 段の解決の突然変異の試験（1 つで全体の半分近くの時間）。それが守る物（`変異が守る物`）に触る PR と main への push だけ回す。
  変異の試験の file 自身がこの一覧を読み、自分が読む物が一覧に在るかを照らす。
- 文書だけの直し（`文書か`）の PR は 形 だけを回し、試験 1・2・変異 は回さない（訳を出力に残して緑で終わる）。

  python3 scripts/試験の分け.py 試験 <部>     → その部の pytest に渡す試験の file を 1 行ずつ（分けに漏れ・重なりがあれば赤）
  python3 scripts/試験の分け.py 回すか <部>   → 回す訳・回さない訳を 1 行。回すなら 0、回さないなら 1
"""
from __future__ import annotations

import ast
import fnmatch
import functools
import os
import re
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
部の名 = ("形", "1", "2", "変異")
試験の部 = ("1", "2")

# 合流で履歴・出来事が変わる所は、同じ木でも main の文脈で毎回確かめる（PR の証拠を使う時も回す）。
形の試験 = ("tests/test_骨.py", "tests/test_型の検査.py", "tests/test_検査の入口.py", "tests/test_版の印はCIの緑の後.py")

変異の試験 = "tests/作り物/test_作り物_段の解決の鍵の名.py"
# 変異の試験が守る物の根＝段の解決の本体（解く・表の段の直し）と、その試験が読む表・作り物。
# 守る物（`守る物`）はこの根から repo の中の import を辿って広げる（根が import する 芯 の部品も入る）。ここに触る PR だけ変異を回す。
変異が守る物 = (
    "初期設定/段の解決.py",
    "初期設定/入口の文脈.py",      # 月次.段（段の解決を読み込む口）
    "初期設定/項目.json",
    "初期設定/丸めの根拠.py",
    "芯/設定の表.json",
    "芯/設定.py",
    "月次/__init__.py",
    "tests/初期設定/test_初期設定_給与の関所.py",   # 変異の試験の作り物の会社
    "tests/初期設定/作る_ルール.py",
    "tests/conftest.py",
    変異の試験,
    "scripts/試験の分け.py",
)

# 文書＝回す物の振る舞いを変えない字。根の md・docs/ の下・CHANGELOG の断片・.github の md だけ。
# 製品の置き場（入口/・芯/・出口/・初期設定/・plugins/ など）の md は製品が読むので文書に数えない。
文書の形 = ("*.md", "docs/*", "CHANGELOG.d/*.txt", ".github/*.md")


def 全部の試験(根: Path = 根) -> list[str]:
    """pytest が集める試験の file の全部（tests の下の test_*.py・*_test.py）。"""
    out = set()
    for 形 in ("test_*.py", "*_test.py"):
        out |= {p.relative_to(根).as_posix() for p in (根 / "tests").rglob(形) if "__pycache__" not in p.parts}
    return sorted(out)


# 別の process（python・git・check_all）を立てる試験は 1 つが重い。その所の数で大きさを重くする。
_別の_process = re.compile(r"subprocess|Popen|sys\.executable|python3|check_all|\.run\(")


def fileの重さ(path: Path) -> int:
    """試験の file の時間の見込み＝大きさ ×（1 ＋ 別の process を立てる所の数）。名の一覧を持たず中身だけで決まる。"""
    字 = path.read_text(encoding="utf-8")
    return len(字.encode()) * (1 + len(_別の_process.findall(字)))


def 分ける(根: Path = 根) -> dict[str, list[str]]:
    """全部の試験 → 部ごとの file。形・変異は名で、残りは重い順に軽い方の部へ入れる（同じ木なら毎回同じ分け）。"""
    全部 = 全部の試験(根)
    分け: dict[str, list[str]] = {部: [] for 部 in 部の名}
    分け["形"] = [f for f in 形の試験 if f in 全部]
    分け["変異"] = [f for f in (変異の試験,) if f in 全部]
    重 = {f: fileの重さ(根 / f) for f in set(全部) - set(分け["形"]) - set(分け["変異"])}
    重さ = {部: 0 for 部 in 試験の部}
    for f in sorted(重, key=lambda f: (-重[f], f)):
        部 = min(試験の部, key=lambda k: (重さ[k], k))
        分け[部].append(f)
        重さ[部] += 重[f]
    return {部: sorted(v) for 部, v in 分け.items()}


def 漏れと重なり(分け: dict[str, list[str]], 全部: list[str]) -> tuple[list[str], list[str]]:
    """どの部にも入らない試験の file と、2 つ以上の部に入る file。"""
    数: dict[str, int] = {}
    for v in 分け.values():
        for f in v:
            数[f] = 数.get(f, 0) + 1
    return sorted(set(全部) - set(数)), sorted(f for f, n in 数.items() if n > 1)


def 文書か(path: str) -> bool:
    if path.startswith("docs/"):
        return True
    if "/" in path and not path.startswith(("CHANGELOG.d/", ".github/")):
        return False      # 根・docs/・CHANGELOG.d/・.github/ の外は製品の置き場
    return any(fnmatch.fnmatch(path, 形) for 形 in 文書の形)


# 守る物の .py が import を探す所（repo の根と、変異の試験が sys.path に足す所）。
_探す所 = ("", "tests/計算", "tests/集計", "tests/初期設定")


def _import先(根: Path, f: str) -> set[str]:
    try:
        木 = ast.parse((根 / f).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return set()
    名たち: list[str] = []
    for n in ast.walk(木):
        if isinstance(n, ast.Import):
            名たち += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            名たち += [n.module] + [f"{n.module}.{a.name}" for a in n.names]
    out = set()
    for 名 in 名たち:
        部 = 名.split(".")
        for 所 in _探す所:
            for 候補 in ("/".join(部) + ".py", "/".join(部) + "/__init__.py"):
                path = (Path(所) / 候補).as_posix()
                if (根 / path).is_file():
                    out.add(path)
    return out


@functools.lru_cache(maxsize=None)
def 守る物(根: Path = 根) -> frozenset[str]:
    """変異が守る物（根）と、そこから repo の中の import を辿った .py の全部。"""
    out = set(変異が守る物)
    todo = [f for f in out if f.endswith(".py")]
    while todo:
        for g in _import先(根, todo.pop()) - out:
            out.add(g)
            todo.append(g)
    return frozenset(out)


def 守る物か(path: str, 根: Path = 根) -> bool:
    return path in 守る物(根)


def 文書を読む試験(変わった: list[str], 根: Path = 根) -> list[str]:
    """変えた文書の file の名（CHANGELOG の断片は "CHANGELOG"）を本文に持つ試験。"""
    名 = {"CHANGELOG" if f.startswith("CHANGELOG.d/") else Path(f).name for f in 変わった}
    return [f for f in 全部の試験(根) if any(n in (根 / f).read_text(encoding="utf-8") for n in 名)]


def _git(*args: str, cwd: Path = 根) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def 変わった物(env=os.environ, 根: Path = 根) -> list[str] | None:
    """PR が変えた file（merge-base(origin/main, HEAD)..HEAD）。PR の CI でない・読めない時は None（全部を回す）。"""
    if env.get("GITHUB_ACTIONS") != "true" or env.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    try:
        base = _git("merge-base", "origin/main", "HEAD", cwd=根)
        # -z: 日本語の path を引用符と 8 進の字にせずそのまま読む（core.quotepath の既定に頼らない）。
        return [l for l in _git("diff", "-z", "--name-only", "--no-renames", base, "HEAD", cwd=根).split("\0") if l]
    except (OSError, subprocess.SubprocessError):
        return None


def 文書だけ(変わった: list[str] | None) -> bool:
    return bool(変わった) and all(文書か(f) for f in 変わった)


def 回すか(部: str, 変わった: list[str] | None, env=os.environ) -> tuple[bool, str]:
    if 部 not in 部の名:
        raise ValueError(f"知らない部: {部}")
    if env.get("GITHUB_ACTIONS") != "true":
        return True, f"検査（{部}）: CI の外は全部を回す"
    if env.get("GITHUB_EVENT_NAME") != "pull_request":
        return True, f"検査（{部}）: main への push は全部を回す（同じ木の PR の証拠が在ればそれを使う）"
    if 部 == "形":
        return True, "検査（形）: 公開の検査・型の検査・合流の文脈の試験" + ("・変えた文書を読む試験" if 文書だけ(変わった) else "")
    if 変わった is None:
        return True, f"検査（{部}）: PR の差が読めないので回す"
    if 文書だけ(変わった):
        return False, f"検査（{部}）: 回さない — 文書だけの直し（{len(変わった)} 件・形 が変えた文書を読む試験を回す）"
    if 部 == "変異":
        当たり = [f for f in 変わった if 守る物か(f)]
        if not 当たり:
            return False, "検査（変異）: 回さない — 変異の試験が守る物（scripts/試験の分け.py の 変異が守る物）に触れない PR"
        return True, f"検査（変異）: 守る物に触れる（{', '.join(当たり[:5])}{' ほか' if len(当たり) > 5 else ''}）"
    return True, f"検査（{部}）: 回す"


def 試験(部: str, 変わった: list[str] | None, 根: Path = 根) -> list[str]:
    分け = 分ける(根)
    漏れ, 重なり = 漏れと重なり(分け, 全部の試験(根))
    if 漏れ or 重なり:
        raise ValueError(f"試験の分けが崩れた: どの部にも無い {漏れ}・重なる {重なり}")
    if 部 == "形" and 文書だけ(変わった):
        return sorted(set(分け["形"]) | set(文書を読む試験(変わった, 根)))
    return 分け[部]


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(根))
    import 口の引数  # 使い方の誤りは終わりの値 64

    p = 口の引数.引数の読み(description=__doc__)
    p.add_argument("action", choices=("試験", "回すか"))
    p.add_argument("部", choices=部の名)
    a = p.parse_args(argv)
    変わった = 変わった物()
    if a.action == "回すか":
        回す, 訳 = 回すか(a.部, 変わった)
        print(訳)
        return 0 if 回す else 1
    try:
        files = 試験(a.部, 変わった)
    except ValueError as e:
        print(f"赤: {e}", file=sys.stderr)
        return 1
    if not files:
        print(f"赤: 部 {a.部} に試験が無い", file=sys.stderr)
        return 1
    print("\n".join(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
