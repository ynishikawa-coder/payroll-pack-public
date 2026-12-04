"""版の印は main の CI がその commit で緑に終わった後にだけ打つ（.github/workflows/tag.yml）。

前は main への push で CI の結果を待たずに印を打ち、CI が赤の commit に版の印が付きえた（原因の台帳 81c4a180）。
ここは 2 つを見る: (1) tag.yml の口が「ci の workflow_run の緑」と「手で打つ口」だけで、main への push で直に回らない。
(2) 印を打つ段の本文を、土台の next_tag.py・版の口・gh・git を作り物に替えて回し、CI の緑の commit にだけ next_tag.py が
決めた印を打ち、CI の緑が無い commit には打たない。
(3) 中の位は「- Drive の形が変わる: 」の行を足した PR の全部に札「形の日」が在る時だけ上がる。札が無ければ印を打たずに止まり、
行が無ければ札が在っても中は上がらない（人は版の見出しを書かない・決め 2026-12-04 案A）。
(4) 札が無くて止まる赤は札の無い PR の番号と回し直し方を言う（2026-12-04 #729・#740 は commit の番だけで探し回った）。
pyyaml は CI に入れないので、tag.yml は字で読む。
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
    if re.search(r"^  push:", on, re.M):
        out.append("main への push で直に回る（CI を待たない）")
    if not re.search(r"^  workflow_run:\n    workflows: \[ci\]\n    types: \[completed\]\n    branches: \[main\]", on, re.M):
        out.append("ci の workflow_run（completed・main）で回らない")
    keys = set(re.findall(r"^  (\w+):", on, re.M))
    if keys - {"workflow_run", "workflow_dispatch"}:
        out.append(f"知らない口: {sorted(keys - {'workflow_run', 'workflow_dispatch'})}")
    for 要る in ("github.event.workflow_run.conclusion == 'success'", "github.event.workflow_run.event == 'push'",
                "github.ref == 'refs/heads/main'"):
        if 要る not in text:
            out.append(f"job の if に {要る} が無い")
    if "ref: ${{ github.event.workflow_run.head_sha || github.sha }}" not in text:
        out.append("CI が見た commit を取っていない")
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


def test_tag_ymlはCIの緑の後にだけ回る():
    assert 口の外れ(TAG.read_text(encoding="utf-8")) == []


def test_注入_pushで直に回る形を拒む():
    今 = TAG.read_text(encoding="utf-8")
    前の形 = re.sub(r"^on:\n.*?(?=^\S)", "on:\n  push:\n    branches: [main]\n  workflow_dispatch:\n", 今, flags=re.M | re.S)
    assert "main への push で直に回る（CI を待たない）" in 口の外れ(前の形)
    結果を見ない = 今.replace("github.event.workflow_run.conclusion == 'success' &&", "")
    assert any("conclusion" in x for x in 口の外れ(結果を見ない))
    先端を取る = 今.replace("ref: ${{ github.event.workflow_run.head_sha || github.sha }}", "ref: main")
    assert "CI が見た commit を取っていない" in 口の外れ(先端を取る)


def _札の名() -> str:
    """札の名は tag.yml の env の 1 か所（試験も写さず読む）。"""
    m = re.search(r"^  KATACHI_FUDA: (\S+)", TAG.read_text(encoding="utf-8"), re.M)
    assert m, "tag.yml の env に KATACHI_FUDA が無い"
    return m.group(1)


A = "a" * 40
B = "b" * 40
C = "c" * 40


def _回す(tmp: Path, 緑: set[str], env: dict, *, 既の印: list[str] = ("v0.63.2",), 印の在る: set[str] = frozenset(),
         形の行: list[tuple[str, str]] = (), 札: dict[str, list[str]] | None = None,
         main: str = B) -> tuple[subprocess.CompletedProcess, list[str]]:
    """打つ段を作り物で回す。形の行＝(commit, 行) の「- Drive の形が変わる: 」の行・札＝commit ごとの PR の札。
    作り物の next_tag.py は --version が在ればそれを、無ければ一番新しい印の小を 1 上げた版を出す（先に印が在れば何も出さない）。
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
    置く("git", f'case "$1" in\n'
              f'  tag) if [ "$2" = -a ]; then echo "$3 $4" >> "{記録}";\n'
              f'       elif [ "$2" = --points-at ]; then grep -qx "$3" "{tmp}/印の在る" && echo v0.63.2; true;\n'
              f'       elif [ "$2" = -l ]; then cat "{tmp}/既の印"; fi;;\n'
              f'  rev-parse) echo {main};;\n'
              f'esac\nexit 0\n')
    for c, ns in (札 or {}).items():
        # gh の --jq が出す形: PR ごとに 1 行「#番号<TAB>札<TAB>札…」
        (tmp / f"札-{c}").write_text("#7\t" + "\t".join(ns) + "\n", encoding="utf-8")
    緑の式 = " ".join(緑)
    置く("gh", f'case "$2" in\n'
             f'  */actions/workflows/*) for s in {緑の式}; do case "$2" in *head_sha=$s*) echo 1; exit 0;; esac; done; echo 0;;\n'
             f'  */commits/*/pulls) c="${{2#*/commits/}}"; c="${{c%%/*}}"; cat "{tmp}/札-$c" 2>/dev/null; true;;\n'
             f'esac\n')
    # 作り物の版の口（形の行・足した行は 3 列: commit・file・行）
    口 = tmp / "出口"
    口.mkdir()
    行たち = "".join(f"{c}\tCHANGELOG.d/x.txt\t{l}\n" for c, l in 形の行)
    (口 / "版の口.py").write_text(f"import sys\nsys.stdout.write({行たち!r})\n", encoding="utf-8")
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
                            "RUNNER_TEMP": str(tmp), "GITHUB_REPOSITORY": "作り物/パック", "GITHUB_EVENT_NAME": "workflow_run",
                            "IN_VERSION": "", "IN_SHA": "", "CI_SHA": "", "KATACHI_FUDA": _札の名(), **env})
    打った = 記録.read_text(encoding="utf-8").split("\n")[:-1] if 記録.exists() else []
    return r, 打った


def test_CIの緑のcommitに道具が決めた次の印を打つ(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": B})
    assert r.returncode == 0, r.stderr
    assert 打った == [f"v0.63.3 {B}"]                     # 中を上げる行が無い＝小を 1 上げる


def test_注入_CIの緑が無い先には印を打たず止める(tmp_path):
    r, 打った = _回す(tmp_path, set(), {"CI_SHA": B})
    assert r.returncode != 0 and 打った == []


def test_注入_手で打つ口も先のCIの緑を照らす(tmp_path):
    r, 打った = _回す(tmp_path, set(), {"IN_VERSION": "v0.70.0", "IN_SHA": A})
    assert r.returncode != 0 and 打った == []
    (tmp_path / "緑").mkdir()
    r, 打った = _回す(tmp_path / "緑", {A}, {"IN_VERSION": "v0.70.0", "IN_SHA": A})
    assert r.returncode == 0 and 打った == [f"v0.70.0 {A}"]


def test_既に印の在るcommitには打たない(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": B}, 印の在る={B})
    assert r.returncode == 0 and 打った == []
    (tmp_path / "手").mkdir()                             # 手で版を渡しても同じ commit を 2 度数えない
    r, 打った = _回す(tmp_path / "手", {B}, {"IN_VERSION": "v0.70.0", "IN_SHA": B}, 印の在る={B})
    assert r.returncode == 0 and 打った == []


def test_手で回す口は入力なしでもmainの先端の緑を照らして打つ(tmp_path):
    """前は入力なしの手で回す口が自動の口の枝へ入り、空の CI_SHA で道具を呼んで落ちた。"""
    r, 打った = _回す(tmp_path, {B}, {"GITHUB_EVENT_NAME": "workflow_dispatch"}, main=B)
    assert r.returncode == 0, r.stderr
    assert 打った == [f"v0.63.3 {B}"]
    (tmp_path / "赤").mkdir()
    r, 打った = _回す(tmp_path / "赤", {A}, {"GITHUB_EVENT_NAME": "workflow_dispatch"}, main=B)
    assert r.returncode != 0 and 打った == []


def test_注入_自動の口でCIのcommitが空なら打たずに止める(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": ""})
    assert r.returncode != 0 and 打った == [] and "空" in r.stderr


# ---- 中の位: 「- Drive の形が変わる: 」の行を足した PR の全部に札「形の日」が在る時だけ上がる ----
_形 = "- Drive の形が変わる: 作り物の列を足した"


def test_形の行と札が在れば中を上げる(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": B}, 形の行=[(C, _形)], 札={C: ["直し", "形の日"]})
    assert r.returncode == 0, r.stderr
    assert 打った == [f"v0.64.0 {B}"]


def test_注入_形の行に札が無ければ中を上げず印も打たずに止める(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": B}, 形の行=[(C, _形), (A, _形)], 札={C: ["形の日"], A: ["直し"]})
    assert r.returncode != 0 and 打った == []
    assert "形の日" in r.stdout and A in r.stdout and _形 in r.stdout
    assert "#7" in r.stdout                               # 札を付ける先の PR の番号を言う
    assert C not in r.stdout                              # 札の在る PR の commit は挙げない


def test_札の名は1か所で形の日():
    assert _札の名() == "形の日"


def test_札が在っても形の行が無ければ中を上げない(tmp_path):
    r, 打った = _回す(tmp_path, {B}, {"CI_SHA": B}, 札={B: ["形の日"]})
    assert r.returncode == 0 and 打った == [f"v0.63.3 {B}"]


def test_古い道の作り物が残らない():
    """CHANGELOG の版の節から印を打つ道（tags_from_changelog）は畳んだ。"""
    今 = TAG.read_text(encoding="utf-8")
    assert "tags_from_changelog" not in 今 and "版の印を打つ道具" not in 今
    assert "scripts/release/next_tag.py" in 今

