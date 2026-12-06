"""パックの版を読む 1 つの口（読む所はみなここを通る・版の字を写さない）。

正本は git の版の印（tag vX.Y.Z）。印は main の CI が緑に終わった後に .github/workflows/tag.yml が合流ごとに打つ
（人は版の見出しを書かない・決め方は土台 agent-foundation-public の scripts/release/next_tag.py）。
  - 今の commit に印が付いている → その印 vX.Y.Z
  - 印より先へ進んでいる（作業中・合流してまだ印の無い commit） → vX.Y.Z+未リリース（版の印の中身でない）
  - 印が手元に無い（印を取らずに作った clone） → origin から印を 1 回取ってから読む（止めない）
  - 版上げは Drive の版の印から後に変わった手順だけを当てる（形の版から変わった物）
  - git が無い・取っても印が読めない（git の無い写し・origin に届かない） → 空（版を読めないとして読む所が止める・CHANGELOG.md へは戻らない）

  python3 -m 出口.版の口 版                    # パックの版
  python3 -m 出口.版の口 足した行 [--先 SHA]   # 前の印から先までに断片（CHANGELOG.d/）へ足した行（commit・file・行をタブで）
  python3 -m 出口.版の口 形の行 [--先 SHA]     # その中の「Drive の形が変わる」の行（初期設定/型の口.形が変わる印）
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

_根 = Path(__file__).resolve().parent.parent
_印の形 = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_印を探す = "v[0-9]*.[0-9]*.[0-9]*"   # git の --match の形（版の印 vX.Y.Z）


def _git(*引数: str, 秒: int = 20) -> str | None:
    """この repo の git を読む（git が無い・読めない・時間切れは None）。"""
    if not (_根 / ".git").exists():
        return None
    try:
        return subprocess.run(["git", "-C", str(_根), *引数], capture_output=True, text=True, timeout=秒,
                              check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None


_取った根: set[str] = set()


def _印を取る() -> bool:
    """origin から印を 1 回だけ取る（浅い clone は履歴も）。取れた時 True（2 度目からは取らずに False）。"""
    if str(_根) in _取った根:
        return False
    _取った根.add(str(_根))
    浅い = (_git("rev-parse", "--is-shallow-repository") or "").strip() == "true"
    return _git("fetch", "-q", "--tags", *(["--unshallow"] if 浅い else []), "origin", 秒=120) is not None


def _describe(*引数: str) -> str:
    """git describe（版の印）。手元に印が無ければ origin から印を 1 回だけ取って読み直す。"""
    d = (_git("describe", *引数) or "").strip()
    if d or not _印を取る():
        return d
    return (_git("describe", *引数) or "").strip()


def 形の版から変わった物(形の版: str, *置き場: str) -> set[str] | None:
    """形の版 vX.Y を最初に出した印（vX.Y.* の一番前）から今の手元（書きかけ・まだ git に無い file も）までに、置き場（根からの道・いくつでも・無ければ repo の全部）
    の下で変わった file の道。印が手元に無ければ origin から 1 回取って読む。形の版でない・印も git も読めなければ None
    （呼ぶ側は全部を変わった物として読む）。版上げが Drive の版より後の手順だけを当てる元（道具/移しの点検.当てる段）。"""
    if not re.fullmatch(r"v\d+\.\d+", str(形の版)):
        return None
    def 印():
        t = [x for x in (_git("tag", "-l", f"{形の版}.*", "--sort=v:refname") or "").split() if _印の形.match(x)]
        return t[0] if t else ""
    基 = 印() or (_印を取る() and 印())
    if not 基:
        return None
    差 = _git("-c", "core.quotePath=false", "diff", "--name-only", "--no-renames", 基, "--", *置き場)
    新 = _git("-c", "core.quotePath=false", "ls-files", "--others", "--exclude-standard", "--", *置き場)
    if 差 is None or 新 is None:
        return None
    return {x for x in (差 + 新).splitlines() if x.strip()}


def 前の版の印(先: str = "HEAD") -> str:
    """先（commit）から辿れる一番新しい版の印 vX.Y.Z。印が無い・git が読めない（浅い clone・公開の写し）は空。"""
    d = _describe("--tags", "--abbrev=0", "--match", _印を探す, 先)
    return d if _印の形.match(d) else ""


def パックの版() -> str:
    """パックの版（モジュールの頭の訳）。読めなければ空。"""
    d = _describe("--tags", "--long", "--match", _印を探す)
    m = re.fullmatch(r"(v\d+\.\d+\.\d+)-(\d+)-g[0-9a-f]+", d)
    if m:
        return m.group(1) + ("" if m.group(2) == "0" else "+未リリース")
    return ""


def 足した断片の行(先: str = "HEAD", 基: str | None = None) -> list[tuple[str, str, str]]:
    """前の版の印（基・既定は 前の版の印(先)）から先までに CHANGELOG.d/ の断片（README.md の外）へ足した `- ` の行。
    返す: [(足した commit, file, 行)]。消した行・CHANGELOG.md は数えない。足した commit は その file を範囲の中で最後に
    触った commit（印を打つ口がその PR の札を引く）。印が無い・git が読めない時は今の断片の全部の行（commit は空）。"""
    基 = 前の版の印(先) if 基 is None else 基
    if not 基:
        断片 = _根 / "CHANGELOG.d"
        files = sorted(f for f in 断片.glob("*") if f.is_file() and f.name != "README.md") if 断片.is_dir() else []
        return [("", f"CHANGELOG.d/{f.name}", l) for f in files
                for l in f.read_text(encoding="utf-8").splitlines() if l.startswith("- ")]
    差 = _git("-c", "core.quotePath=false", "diff", "--unified=0", "--no-renames", 基, 先, "--", "CHANGELOG.d/")
    if 差 is None:
        return []
    出: list[tuple[str, str]] = []
    名 = None
    for l in 差.splitlines():
        if l.startswith("+++ "):
            名 = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("+") and 名 and not 名.endswith("/README.md") and l[1:].startswith("- "):
            出.append((名, l[1:]))
    commit = {n: (_git("log", "-1", "--format=%H", f"{基}..{先}", "--", n) or "").strip() for n in {n for n, _ in 出}}
    return [(commit[n], n, 行) for n, 行 in 出]


def 足した形の行(先: str = "HEAD", 基: str | None = None) -> list[tuple[str, str, str]]:
    """足した断片の行のうち、頭が「Drive の形が変わる」の印（初期設定/型の口.形が変わる印）の行。"""
    from 初期設定 import 型の口
    return [x for x in 足した断片の行(先, 基) if x[2].startswith(型の口.形が変わる印)]


def main(argv: list[str]) -> int:
    import 口の引数   # 使い方の誤りは終わりの値 64
    ap = 口の引数.引数の読み(prog="出口.版の口")
    ap.add_argument("する", choices=("版", "足した行", "形の行"))
    ap.add_argument("--先", default="HEAD")
    a = ap.parse_args(argv)
    if a.する == "版":
        print(パックの版())
        return 0
    for x in (足した形の行 if a.する == "形の行" else 足した断片の行)(a.先):
        print("\t".join(x))
    return 0


if __name__ == "__main__":
    if str(_根) not in sys.path:
        sys.path.insert(0, str(_根))
    sys.exit(main(sys.argv[1:]))
