"""版の印は main の commit にだけ、1 つの commit に 1 度だけ打つ（.github/workflows/tag.yml）。

CI は使わない（CONTRIBUTING.md §2）＝印は main への合流（push）で打つ。file の名は CI の緑を条件にしていた時の物。
ここは 2 つを見る: (1) tag.yml の口が「main への push」と「手で打つ口」だけで、main 以外では回らない。
(2) 印を打つ段の本文を、土台の next_tag.py・版の口・git を作り物に替えて回し、合流の commit に next_tag.py が決めた印を打ち、
main の祖先でない commit・既に印の在る commit には打たない。
pyyaml は要る物に入れないので、tag.yml は字で読む。
公開の写しは tag.yml を持っていかない（scripts/public_mirror.py の OMIT）＝在る repo でだけ見る。
"""
import os
import re
import stat
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
TAG = 根 / ".github" / "workflows" / "tag.yml"
if not TAG.exists():
    pytest.skip("tag.yml の無い公開の写し（印を打たない）", allow_module_level=True)


def _on(text: str) -> str:
    """`on:` の段（次の頭の鍵まで）。"""
    m = re.search(r"^on:\n(.*?)(?=^\S)", text, re.M | re.S)
    return m.group(1) if m else ""


def 口の外れ(text: str) -> list[str]:
    on = _on(text)
    out = []
    if not re.search(r"^  push:\n    branches: \[main\]\n(?=  \S|\Z)", on, re.M):
        out.append("main だけの push で回らない")
    keys = set(re.findall(r"^  (\w+):", on, re.M))
    if keys - {"push", "workflow_dispatch"}:
        out.append(f"知らない口: {sorted(keys - {'push', 'workflow_dispatch'})}")
    if not re.search(r"^    if: github\.ref == 'refs/heads/main'$", text, re.M):
        out.append("job が main だけに絞られていない")
    if "ref: ${{ github.sha }}" not in text or "PUSH_SHA: ${{ github.sha }}" not in text:
        out.append("合流の commit を取っていない")
    return out


def 打つ段(text: str) -> str:
    行s = text.splitlines()
    i = next(i for i, l in enumerate(行s) if l.strip() == "- name: まだ無い版の印を打つ")
    j = next(j for j in range(i, len(行s)) if 行s[j].strip() == "run: |")
    本文 = []
    for l in 行s[j + 1:]:
        if l.strip() and not l.startswith(" " * 10):
            break
        本文.append(l[10:])
    return "\n".join(本文) + "\n"


def test_tag_ymlはmainへの合流と手で打つ口だけで回る():
    assert 口の外れ(TAG.read_text(encoding="utf-8")) == []


def test_注入_main以外で回る形を拒む():
    今 = TAG.read_text(encoding="utf-8")
    どの枝でも = 今.replace("  push:\n    branches: [main]\n", "  push:\n")
    assert "main だけの push で回らない" in 口の外れ(どの枝でも)
    PRでも = 今.replace("  workflow_dispatch:\n", "  pull_request:\n  workflow_dispatch:\n", 1)
    assert any("pull_request" in x for x in 口の外れ(PRでも))
    絞らない = 今.replace("    if: github.ref == 'refs/heads/main'\n", "")
    assert "job が main だけに絞られていない" in 口の外れ(絞らない)
    先端を取る = 今.replace("ref: ${{ github.sha }}", "ref: main")
    assert "合流の commit を取っていない" in 口の外れ(先端を取る)


A = "a" * 40
B = "b" * 40
C = "c" * 40


def _回す(tmp: Path, env: dict, *, 既の印: list[str] = ("v0.63.2",), 印の在る: set[str] = frozenset(),
         main: str = B,
         祖先でない: set[str] = frozenset()) -> tuple[subprocess.CompletedProcess, list[str]]:
    """打つ段を作り物で回す。作り物の next_tag.py は --version が在ればそれを、無ければ一番新しい印の小を 1 上げた版を出す（先に印が在れば何も出さない）。
    返す: (結果, 打った印 [版 sha])。"""
    bin_ = tmp / "bin"
    bin_.mkdir()
    記録 = tmp / "tags.log"

    def 置く(名, 中身):
        q = bin_ / 名
        q.write_text("#!/bin/bash\n" + 中身, encoding="utf-8")
        q.chmod(q.stat().st_mode | stat.S_IEXEC)

    (tmp / "既の印").write_text("".join(f"{t}\n" for t in 既の印), encoding="utf-8")
    (tmp / "印の在る").write_text("".join(f"{s}\n" for s in 印の在る), encoding="utf-8")
    (tmp / "祖先でない").write_text("".join(f"{s}\n" for s in 祖先でない), encoding="utf-8")
    置く("git", f'case "$1" in\n'
              f'  tag) if [ "$2" = -a ]; then echo "$3 $4" >> "{記録}";\n'
              f'       elif [ "$2" = --points-at ]; then grep -qx "$3" "{tmp}/印の在る" && echo v0.63.2; true;\n'
              f'       elif [ "$2" = -l ]; then cat "{tmp}/既の印"; fi;;\n'
              f'  rev-parse) echo {main};;\n'
              f'  merge-base) grep -qx "$3" "{tmp}/祖先でない" && exit 1;;\n'
              f'esac\nexit 0\n')
    # 作り物の版の口（足した行は無い）
    口 = tmp / "出口"
    口.mkdir()
    (口 / "版の口.py").write_text("", encoding="utf-8")
    道具 = tmp / ".agent-foundation-public" / "scripts" / "release"
    道具.mkdir(parents=True)
    (道具 / "next_tag.py").write_text(
        "import argparse, re\n"
        "a = argparse.ArgumentParser(); a.add_argument('--repo'); a.add_argument('--ref'); a.add_argument('--version', default='')\n"
        "a = a.parse_args()\n"
        f"at = set(open({str(tmp / '印の在る')!r}).read().split())\n"
        f"tags = open({str(tmp / '既の印')!r}).read().split()\n"
        "if a.version.strip():\n    print(a.version.strip(), a.ref)\n"
        "elif a.ref not in at:\n"
        "    x, y, z = max(tuple(map(int, re.findall(r'\\d+', t))) for t in tags)\n"
        "    print(f'v{x}.{y}.{z + 1}', a.ref)\n", encoding="utf-8")
    summary = tmp / "summary.md"
    r = subprocess.run(["bash", "-c", 打つ段(TAG.read_text(encoding="utf-8"))], cwd=tmp, capture_output=True, text=True,
                       env={**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "GITHUB_STEP_SUMMARY": str(summary),
                            "RUNNER_TEMP": str(tmp), "GITHUB_REPOSITORY": "作り物/パック", "GITHUB_EVENT_NAME": "push",
                            "IN_VERSION": "", "IN_SHA": "", "PUSH_SHA": "", **env})
    打った = 記録.read_text(encoding="utf-8").split("\n")[:-1] if 記録.exists() else []
    return r, 打った


def test_合流のcommitに道具が決めた次の印を打つ(tmp_path):
    r, 打った = _回す(tmp_path, {"PUSH_SHA": B})
    assert r.returncode == 0, r.stderr
    assert 打った == [f"v0.63.3 {B}"]                     # 小を 1 上げる


def test_注入_mainの祖先でないcommitには打たず止める(tmp_path):
    (tmp_path / "自動").mkdir()
    r, 打った = _回す(tmp_path / "自動", {"PUSH_SHA": C}, 祖先でない={C})
    assert r.returncode != 0 and 打った == []
    (tmp_path / "手").mkdir()
    r, 打った = _回す(tmp_path / "手", {"IN_VERSION": "v0.70.0", "IN_SHA": C}, 祖先でない={C})
    assert r.returncode != 0 and 打った == []


def test_手で打つ口は渡した版を渡したcommitに打つ(tmp_path):
    r, 打った = _回す(tmp_path, {"IN_VERSION": "v0.70.0", "IN_SHA": A})
    assert r.returncode == 0 and 打った == [f"v0.70.0 {A}"]


def test_既に印の在るcommitには打たない(tmp_path):
    r, 打った = _回す(tmp_path, {"PUSH_SHA": B}, 印の在る={B})
    assert r.returncode == 0 and 打った == []
    (tmp_path / "手").mkdir()                             # 手で版を渡しても同じ commit を 2 度数えない
    r, 打った = _回す(tmp_path / "手", {"IN_VERSION": "v0.70.0", "IN_SHA": B}, 印の在る={B})
    assert r.returncode == 0 and 打った == []


def test_手で回す口は入力なしでもmainの先端に打つ(tmp_path):
    """前は入力なしの手で回す口が自動の口の枝へ入り、空の commit で道具を呼んで落ちた。"""
    r, 打った = _回す(tmp_path, {"GITHUB_EVENT_NAME": "workflow_dispatch"}, main=B)
    assert r.returncode == 0, r.stderr
    assert 打った == [f"v0.63.3 {B}"]


def test_注入_自動の口で合流のcommitが空なら打たずに止める(tmp_path):
    r, 打った = _回す(tmp_path, {"PUSH_SHA": ""})
    assert r.returncode != 0 and 打った == [] and "空" in r.stderr
