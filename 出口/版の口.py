"""パックの版を読む 1 つの口（読む所はみなここを通る・版の字を写さない）。

正本は git の版の印（tag vX.Y.Z）。印は main の CI が緑に終わった後に .github/workflows/tag.yml が合流ごとに打つ
（人は版の見出しを書かない・決め方は土台 agent-foundation-public の scripts/release/next_tag.py）。
  - 今の commit に印が付いている → その印 vX.Y.Z
  - 印より先へ進んでいる（作業中・合流してまだ印の無い commit） → vX.Y.Z+未リリース（版の印の中身でない）
  - 印が手元に無い（印を取らずに作った clone） → origin から印を 1 回取ってから読む（止めない）
  - git の無い写し（git archive・GitHub の tarball で取り出した出した版の写し） → 取り出す時に git が 出口/版の印.txt へ
    刻んだ印（.gitattributes の export-subst・印は git がその commit から引いた describe＝手で写した版の字でない）
  - git が無く刻んだ印も無い・取っても印が読めない（origin に届かない） → 空（版を読めないとして読む所が止める・ほかの所から版を読み足さない）

  python3 -m 出口.版の口 版                    # パックの版
  python3 -m 出口.版の口 足した行 [--先 SHA]   # 前の印から先までに断片（CHANGELOG.d/）へ足した行（commit・file・行をタブで）
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

_根 = Path(__file__).resolve().parent.parent
版の印の形 = re.compile(r"v(\d+)\.(\d+)\.(\d+)")   # 版の字 vX.Y.Z の形の 1 か所（ほかの読む所はこれを呼ぶ・写さない）
_印を探す = "v[0-9]*.[0-9]*.[0-9]*"   # git の --match の形（版の印 vX.Y.Z）
版の印の刻み = "出口/版の印.txt"   # git の無い写しへ git が取り出す時に印を刻む file（.gitattributes の export-subst）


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


def 刻んだ印() -> tuple[str, str]:
    """git の無い写しに、取り出す時の git が 版の印の刻み へ刻んだ (describe, 短い commit)。
    describe は印の上なら vX.Y.Z、印より先なら vX.Y.Z-N-g<commit>、印が辿れなければ空。git の木の中（刻む前の
    $Format の字のまま）・file が無い・行が足りない時は ("", "")＝読めない（ほかの所から読み足さない）。"""
    try:
        行 = (_根 / 版の印の刻み).read_text(encoding="utf-8").splitlines()
    except OSError:
        return "", ""
    if len(行) < 2 or any(l.startswith("$Format:") for l in 行[:2]):
        return "", ""
    return 行[0].strip(), 行[1].strip()


def _長いdescribe() -> str:
    """版の印の describe を --long の形（vX.Y.Z-N-g<commit>）で。git の木では git から、git の無い写しでは刻んだ印から。"""
    if (_根 / ".git").exists():
        return _describe("--tags", "--long", "--match", _印を探す)
    d, c = 刻んだ印()
    if 出した版か(d) and c:
        return f"{d}-0-g{c}"
    return d


def 出した版か(字) -> bool:
    """字が出した版の印（vX.Y.Z だけ）か。`+未リリース` 付き・空・形の違う字は False。"""
    return isinstance(字, str) and 版の印の形.fullmatch(字.strip()) is not None


def 版の芯(字) -> str:
    """字の頭の vX.Y.Z（`+未リリース` などの後ろを除く）。頭が版の形でなければ空。"""
    m = 版の印の形.match(字) if isinstance(字, str) else None
    return m.group(0) if m else ""


def 版の順(字: str) -> tuple[int, int, int]:
    """出した版の印 vX.Y.Z の並びの鍵（数で比べる）。"""
    return tuple(int(x) for x in 版の印の形.fullmatch(字).groups())


def 前の版の印(先: str = "HEAD") -> str:
    """先（commit）から辿れる一番新しい版の印 vX.Y.Z。印が無い・git が読めない（浅い clone・公開の写し）は空。"""
    d = _describe("--tags", "--abbrev=0", "--match", _印を探す, 先)
    return d if 出した版か(d) else ""


def パックの版() -> str:
    """パックの版（モジュールの頭の訳）。読めなければ空。"""
    d = _長いdescribe()
    m = re.fullmatch(r"(.+)-(\d+)-g[0-9a-f]+", d)
    if m and 出した版か(m.group(1)):
        return m.group(1) + ("" if m.group(2) == "0" else "+未リリース")
    return ""


def 足した断片の行(先: str = "HEAD", 基: str | None = None) -> list[tuple[str, str, str]]:
    """前の版の印（基・既定は 前の版の印(先)）から先までに CHANGELOG.d/ の断片（README.md の外）へ足した `- ` の行。
    返す: [(足した commit, file, 行)]。消した行は数えない。足した commit は その file を範囲の中で最後に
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
    """つなぎ（初期設定/型の口 が呼ぶのを外すまで）: 足した断片の行のうち、頭が 初期設定/型の口.形が変わる印 の行。"""
    from 初期設定 import 型の口
    return [x for x in 足した断片の行(先, 基) if x[2].startswith(型の口.形が変わる印)]


def main(argv: list[str]) -> int:
    import 口の引数   # 使い方の誤りは終わりの値 64
    ap = 口の引数.引数の読み(prog="出口.版の口")
    ap.add_argument("する", choices=("版", "足した行"))
    ap.add_argument("--先", default="HEAD")
    a = ap.parse_args(argv)
    if a.する == "版":
        print(パックの版())
        return 0
    for x in 足した断片の行(a.先):
        print("\t".join(x))
    return 0


if __name__ == "__main__":
    if str(_根) not in sys.path:
        sys.path.insert(0, str(_根))
    sys.exit(main(sys.argv[1:]))
