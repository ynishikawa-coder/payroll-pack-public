#!/usr/bin/env python3
"""変更の記録の断片（CHANGELOG.d/）を照らす・見せる。決まりの正本は CHANGELOG.d/README.md。

変更の記録の正本は版の印 vX.Y.Z の注釈（.github/workflows/tag.yml が main の CI の緑の後に打ち、前の印から足した
断片の行 `python3 -m 出口.版の口 足した行` を注釈に書く）。CHANGELOG.md は置かない（同じ記録を 2 か所に写さない）。
PR ごとに CHANGELOG.d/<YYYYMMDD>-<話題>.txt を 1 つ足し（枝の名と同じ＝2 本の PR が同じ file を作らない）、断片は消さずに
積む（どの版に入ったかは印の注釈が持つ）。

  python3 scripts/changelog.py check     # 断片の形を照らす（赤なら 1）
  python3 scripts/changelog.py           # 断片の行の全部を、main に入った順（新しい物が上）で見せる
                                         # 次の版に入る行だけは `python3 -m 出口.版の口 足した行`

型の版の番号は無い（版の関所）: 型の版はパックの版の印 vX.Y.Z の 1 つだけ（出口/版の口.py の パックの版）。型.json は `版` を
持たず、断片も型の版を数えない（並んだ PR が番号を取り合わない）。型を変える PR は断片に `- 互換が切れる: ` の行を書く。
前の形の `<型>の型の版 次` の行は赤。

終わりの値: 0 緑／1 赤（形が赤）／2 道具が壊れた／64 使い方の誤り（知らない口＝人に聞かず命令を直す）。
2 と 64 は結果ではない（1 と混ぜない）。
"""
from __future__ import annotations

import re
import subprocess
import sys

使い方の誤り = 64   # パックの命令の使い方の誤りと同じ終わりの値（この道具は写しの木でも単独で回る＝パックの根を import しない）
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR_NAME = "CHANGELOG.d"
# 断片の名: <YYYYMMDD>-<話題>.txt。話題は枝の名の日付の後と同じ字（日本語の枝の名もある＝空白と / だけを拒む）。
NAME_RE = re.compile(r"^\d{8}-[^\s/\\]+\.txt$")
# 型の版の番号は無い（上の「型の版の番号は無い」）。前の形の行は赤にする。
前の次_RE = re.compile(r"型の版 次")


def fragments(root: Path = ROOT) -> list[Path]:
    d = root / DIR_NAME
    return sorted(p for p in d.iterdir() if p.name != "README.md") if d.is_dir() else []


def check(root: Path = ROOT) -> list[str]:
    """断片の形の誤りを全部返す（空なら緑）。"""
    errs: list[str] = []
    d = root / DIR_NAME
    if not (d / "README.md").is_file():
        errs.append(f"{DIR_NAME}/README.md が無い")
    for p in fragments(root):
        if p.is_dir() or not NAME_RE.match(p.name):
            errs.append(f"{DIR_NAME}/{p.name}: 名は <YYYYMMDD>-<話題>.txt（枝 claude/<日付>-<話題> と同じ・空白と / は使わない）")
            continue
        lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not lines:
            errs.append(f"{DIR_NAME}/{p.name}: 中身が無い")
        for n, line in enumerate(lines, 1):
            if not re.match(r"^- \S", line):
                errs.append(f"{DIR_NAME}/{p.name}:{n}: 1 項を 1 行で `- ` から書く（続きの行・見出し・空白で始まる行は書かない）")
    errs += 前の番号の形(root)
    return errs


def 前の番号の形(root: Path = ROOT) -> list[str]:
    """型の版の番号を数えた前の形が残れば赤（`<型>の型の版 次` の行）。"""
    errs = []
    for p in fragments(root):
        if not NAME_RE.match(p.name):
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if 前の次_RE.search(line):
                errs.append(f"{DIR_NAME}/{p.name}: 型の版は数えない（パックの版の印 1 つ）＝`型の版 次` を書かず、"
                            f"`- 互換が切れる: ` の行で何が変わったかを書く: {line[:40]}")
    return errs


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *args], capture_output=True, text=True)


def ordered(root: Path = ROOT, ref: str = "HEAD") -> list[Path]:
    """断片を main に入った順の新しい物が上で並べる（ref の first-parent でその file が足された commit の時刻。
    まだ commit していない断片は一番上・同じ時は名の逆順）。git が無い・読めない時は名の逆順。"""
    rows = []
    for p in fragments(root):
        r = _git(root, "log", "--first-parent", "--diff-merges=first-parent", "--no-patch", "--diff-filter=A", "--format=%ct",
                 ref, "--", str(p.relative_to(root)))
        ts = r.stdout.split()
        key = int(ts[-1]) if r.returncode == 0 and ts else float("inf")
        rows.append((key, p.name, p))
    rows.sort(key=lambda r: (r[0], r[1]), reverse=True)
    return [p for _, _, p in rows]


def gathered_lines(root: Path = ROOT, ref: str = "HEAD") -> list[str]:
    """断片の行の全部（新しい断片が上・断片の中の並びはそのまま）。"""
    out: list[str] = []
    for p in ordered(root, ref):
        out += [l.rstrip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


USAGE = "使い方: changelog.py ／ changelog.py check"


def main(argv: list[str]) -> int:
    a = argv[1:]
    if a == []:
        for line in gathered_lines():
            print(line)
        return 0
    if a == ["check"]:
        errs = check()
        for e in errs:
            print(e)
        print("changelog: 赤" if errs else "changelog: 緑")
        return 1 if errs else 0
    print(USAGE, file=sys.stderr)  # 知らない口は既定で止める（一覧へ落として緑で返さない）＝使い方の誤り
    return 使い方の誤り


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as e:  # 道具そのものが壊れた＝終わりの値 2（1 の「見つかった・赤」と混ぜない）
        import traceback
        traceback.print_exc()
        print(f"✗ 道具が壊れた（版の記録の道具 changelog.py・終わりの値 2＝結果ではない）: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
