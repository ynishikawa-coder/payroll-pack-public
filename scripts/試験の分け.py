"""CI の検査を job（形・試験 1〜6・変異 1〜4）に分けて並べて回す時の分け方の正本（ここ 1 か所）。

- 形: 公開の検査・型の検査と、合流で履歴・出来事が変わる所の試験（main でも毎回回す）。文書だけの直しは、変えた文書の名を本文に持つ試験も足す。
- 試験 1〜6: 残りの tests の全部を file の時間の見込み（測った秒・無ければ大きさから）で 6 つに分ける（重い順に軽い部へ・新しい試験の file もどれかへ必ず入る）。
- 変異 1〜4: 段の解決の突然変異の試験（1 つの file で 1 つが 20 秒前後の試験が 26 個）を、pytest が集めた試験の id で 4 つに配る。
  それが守る物（`変異が守る物`）に触る変更だけ回す。変異の試験の file 自身がこの一覧を読み、自分が読む物が一覧に在るかを照らす。
- PR も main への push も同じ決め方: 変えた file（PR は merge-base(origin/main, HEAD)..HEAD・push は push の前の先端..HEAD）を読み、
  文書だけの直し（`文書か`）は 形 だけを回し、試験・変異 は回さない（訳を出力に残して緑で終わる）。差が読めない時と、
  push の前の先端に main の ci の緑が無い時（赤だった部を次の push が回さずに緑にしない）は全部を回す。

  python3 scripts/試験の分け.py 部            → 部の名を 1 行ずつ（CI の matrix と手元の並べ回しが同じ並び）
  python3 scripts/試験の分け.py 試験 <部>     → その部の pytest に渡す試験（file か試験の id）を 1 行ずつ（分けに漏れ・重なりがあれば赤）
  python3 scripts/試験の分け.py 回すか <部>   → 回す訳・回さない訳を 1 行。回すなら 0、回さないなら 1
"""
from __future__ import annotations

import ast
import fnmatch
import functools
import json
import os
import re
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
試験の部 = ("1", "2", "3", "4", "5", "6")
変異の部 = ("変異1", "変異2", "変異3", "変異4")
部の名 = ("形", *試験の部, *変異の部)

# 合流で履歴・出来事が変わる所は、同じ木でも main の文脈で毎回確かめる（形 は PR でも main への push でも毎回回す）。
形の試験 = ("tests/test_骨.py", "tests/test_型の検査.py", "tests/test_検査の入口.py", "tests/test_版の印はCIの緑の後.py")

変異の試験 = "tests/作り物/test_作り物_段の解決の鍵の名.py"
# 変異の試験が守る物の根＝段の解決の本体（解く・表の段の直し）と、その試験が読む表・作り物。
# 守る物（`守る物`）はこの根から repo の中の import を辿って広げる（根が import する 芯 の部品も入る）。ここに触る変更だけ変異を回す。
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


# 測った重い試験の file（.py を除いた名）と秒（手元で試験の部を全部回した pytest --durations=0 の file ごとの和・3 秒以上だけ）。
# 部の釣り合いにだけ使う＝ここに無い file（新しい試験も）は大きさから秒を見込んでどれかの部へ必ず入る・消えた名は読まれないだけ。
# 大きさや別の process の数からの見込みは重い file を 1 つの部へ寄せた（6 つに分けても一番重い部が 174 秒・測った秒なら 109 秒）。
# 部の時間がずれてきたら測り直して書き直す（各部を python3 -m pytest -q --durations=0 で回し、file ごとに秒を足す）。
測った秒 = {
    "tests/test_公開版へ出す": 106,
    "tests/月次/test_月次": 56,
    "tests/作り物/test_作り物_字と値の正本": 38,
    "tests/初期設定/test_初期設定_決まりを集める": 33,
    "tests/出す/test_出す_頭から終わりまで": 24,
    "tests/作り物/test_作り物_初期設定の答え合わせと仕分け": 21,
    "tests/作り物/test_作り物_前任の台帳の入力と読み": 21,
    "tests/月次/test_勤怠を使わない固定月給": 21,
    "tests/作り物/test_作り物_Driveの版": 19,
    "tests/初期設定/test_初期設定_始める_月の名": 19,
    "tests/出す/test_出す_月の表の段": 15,
    "tests/作り物/test_作り物_移しを当てる": 12,
    "tests/移し/test_作り物_移しの点検": 12,
    "tests/確認ページ/test_確認ページ": 11,
    "tests/作り物/test_作り物_初期設定の網": 10,
    "tests/作り物/test_作り物_始めるで台帳を当てはめる": 10,
    "tests/作り物/test_作り物_質問と回答の移し": 10,
    "tests/月次/test_答えを確定した勤怠へ書く": 9,
    "tests/作り物/test_作り物_置いた物を親で読み直す": 8,
    "tests/移し/test_作り物_月の状態の移し": 8,
    "tests/初期設定/test_初期設定_設問": 7,
    "tests/月次/test_日の出勤の回答": 7,
    "tests/月次/test_移行の入口": 7,
    "tests/test_使い方の誤り": 5,
    "tests/作り物/test_作り物_除いた人は有給休暇管理表にも出ない": 5,
    "tests/初期設定/test_Driveから組む": 5,
    "tests/作り物/test_作り物_会社の照らし字を1つに": 4,
    "tests/作り物/test_作り物_出すの従った決まり": 4,
    "tests/月次/test_口": 4,
    "tests/月次/test_月の変動": 4,
    "tests/管理表/test_管理表_顧客ID": 4,
    "tests/作り物/test_作り物_始める集めるの口": 3,
    "tests/作り物/test_作り物_月次から明細と支払いの照らし": 3,
    "tests/出す/test_出す_月の数字の口": 3,
    "tests/出す/test_出す_置き場": 3,
}
# 測った秒の無い file の見込み＝1 秒あたりの大きさ（同じ測りで、測った秒の無い file の大きさの和 ÷ 時間の和）。
_1秒の大きさ = 36000


def fileの重さ(根: Path, f: str) -> float:
    """試験の file の時間の見込み（秒）＝測った秒、無ければ大きさ ÷ 1 秒の大きさ。"""
    if f.removesuffix(".py") in 測った秒:
        return float(測った秒[f.removesuffix(".py")])
    return (根 / f).stat().st_size / _1秒の大きさ


def 分ける(根: Path = 根) -> dict[str, list[str]]:
    """全部の試験 → file の分け（形・試験の部・"変異"）。形・変異は名で、残りは重い順に軽い方の部へ入れる（同じ木なら毎回同じ分け）。
    変異の file は `変異の分け` が試験の id で 変異の部 へ配る。"""
    全部 = 全部の試験(根)
    分け: dict[str, list[str]] = {部: [] for 部 in ("形", *試験の部, "変異")}
    分け["形"] = [f for f in 形の試験 if f in 全部]
    分け["変異"] = [f for f in (変異の試験,) if f in 全部]
    重 = {f: fileの重さ(根, f) for f in set(全部) - set(分け["形"]) - set(分け["変異"])}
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


def 変異の分け(根: Path = 根) -> dict[str, list[str]]:
    """変異の試験の file の試験の id（pytest が集めた順）を 変異の部 へ順に 1 つずつ配る（重い試験が並ぶ所も散る）。"""
    p = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", 変異の試験],
                       cwd=根, capture_output=True, text=True, timeout=300)
    ids = [l.strip() for l in p.stdout.splitlines() if l.startswith(変異の試験 + "::")]
    if p.returncode != 0 or not ids:
        raise ValueError(f"変異の試験を集められない（pytest の終わりの値 {p.returncode}）: {p.stdout[-500:]}{p.stderr[-500:]}")
    return {部: ids[i::len(変異の部)] for i, 部 in enumerate(変異の部)}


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


def _pushの前の先端(env, 根: Path) -> str | None:
    """push の出来事の before（push の前の main の先端）。40 字の 16 進でない・全部 0（枝を作った push）・
    HEAD の祖先でない（強制 push）・main の ci の緑が無い（赤・走り中・聞けない）・読めない時は None。"""
    try:
        before = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")).get("before")
    except (KeyError, OSError, ValueError, AttributeError):
        return None
    if not isinstance(before, str) or not re.fullmatch(r"[0-9a-f]{40}", before) or set(before) == {"0"}:
        return None
    try:
        祖先 = subprocess.run(["git", "merge-base", "--is-ancestor", before, "HEAD"], cwd=根, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if 祖先.returncode != 0:
        return None
    return before if _mainのCIが緑(before, env) else None


def _mainのCIが緑(sha: str, env) -> bool:
    """sha に main への push の ci の緑が在るか（tag.yml が版の印を打つ前に照らすのと同じ問い）。
    差は前の先端が緑の時だけ信じる＝赤・走り中・読めない時は False（全部を回す）。差だけ回すと、前の先端で赤だった部を
    次の文書だけの push が回さずに緑にし、版の印まで打たれる。"""
    repo = env.get("GITHUB_REPOSITORY")
    if not repo:
        return False
    q = f"repos/{repo}/actions/workflows/ci.yml/runs?head_sha={sha}&event=push&branch=main&status=success"
    try:
        r = subprocess.run(["gh", "api", q, "--jq", ".total_count"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and r.stdout.strip().isdigit() and int(r.stdout.strip()) > 0


def 変わった物(env=os.environ, 根: Path = 根) -> list[str] | None:
    """この変更が変えた file。PR は merge-base(origin/main, HEAD)..HEAD、main への push は push の前の先端..HEAD。
    CI の外・ほかの出来事・読めない時は None（全部を回す）。"""
    if env.get("GITHUB_ACTIONS") != "true":
        return None
    try:
        if env.get("GITHUB_EVENT_NAME") == "pull_request":
            base = _git("merge-base", "origin/main", "HEAD", cwd=根)
        elif env.get("GITHUB_EVENT_NAME") == "push":
            base = _pushの前の先端(env, 根)
            if base is None:
                return None
        else:
            return None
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
    if 部 == "形":
        return True, "検査（形）: 公開の検査・型の検査・合流の文脈の試験" + ("・変えた文書を読む試験" if 文書だけ(変わった) else "")
    if 変わった is None:
        return True, f"検査（{部}）: 変えた file が読めないので回す"
    if 文書だけ(変わった):
        return False, f"検査（{部}）: 回さない — 文書だけの直し（{len(変わった)} 件・形 が変えた文書を読む試験を回す）"
    if 部 in 変異の部:
        当たり = [f for f in 変わった if 守る物か(f)]
        if not 当たり:
            return False, f"検査（{部}）: 回さない — 変異の試験が守る物（scripts/試験の分け.py の 変異が守る物）に触れない変更"
        return True, f"検査（{部}）: 守る物に触れる（{', '.join(当たり[:5])}{' ほか' if len(当たり) > 5 else ''}）"
    return True, f"検査（{部}）: 回す"


def 試験(部: str, 変わった: list[str] | None, 根: Path = 根) -> list[str]:
    分け = 分ける(根)
    漏れ, 重なり = 漏れと重なり(分け, 全部の試験(根))
    if 漏れ or 重なり:
        raise ValueError(f"試験の分けが崩れた: どの部にも無い {漏れ}・重なる {重なり}")
    if 部 == "形" and 文書だけ(変わった):
        return sorted(set(分け["形"]) | set(文書を読む試験(変わった, 根)))
    if 部 in 変異の部:
        return 変異の分け(根)[部] if 分け["変異"] else []
    return 分け[部]


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(根))
    import 口の引数  # 使い方の誤りは終わりの値 64

    p = 口の引数.引数の読み(description=__doc__)
    p.add_argument("action", choices=("部", "試験", "回すか"))
    p.add_argument("部", choices=部の名, nargs="?")
    a = p.parse_args(argv)
    if a.action == "部":
        print("\n".join(部の名))
        return 0
    if a.部 is None:
        p.error("試験・回すか には部の名が要る")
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
