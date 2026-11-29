"""型の版の検査: repo の */型.json の中身（「版」の鍵を除いた物）が比べる相手と違うのに、版を上げる道が無ければ赤で止める。

版を上げる道は 2 つ（docs/版の出し方.md「型の版の番号は PR で取らない」）: この枝が足した断片（相手に無い物）（CHANGELOG.d/*.txt）に
`<型の dir の名>の型の版 次` が在る（番号は版を出す PR が付ける）か、版を出す PR が「版」を上げた。どちらも無ければ赤。

比べる相手: PR（GITHUB_EVENT_NAME=pull_request）と手元では merge-base(origin/main, HEAD)、main への push（GITHUB_EVENT_NAME=push）では HEAD^。
今の「版」は新しい・在るどちらの 型.json でも 1 以上の整数でなければ赤（相手と比べる前に見る）。相手に無い新しい 型.json は比べる相手が無い事を理由には止めない。版が下がった時も赤。相手が取れない時（浅い clone・origin/main が無い等）は黙って通さず赤。
比べられない時は既定で赤（相手の木が読めない・相手の 型.json が JSON の表でない・相手の「版」が数でない）。通すのは相手に無いと確かめた 型.json だけ。
正本は各 型.json 1 つ＝列の名・並びをここに写さない（JSON を読んで比べるだけ）。
終わりの値 0 緑・1 赤。最後の行は「緑: …」か「赤: …」。
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def _git(根: Path, *引数: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(根), *引数], capture_output=True, text=True)


def 比べる相手(根: Path) -> tuple[str | None, str]:
    """(相手の commit, 相手の訳)。取れなければ (None, 取れない訳)。"""
    if os.environ.get("GITHUB_EVENT_NAME") == "push":
        p = _git(根, "rev-parse", "--verify", "-q", "HEAD^")
        return (p.stdout.strip(), "HEAD^") if p.returncode == 0 else (None, "HEAD^ が無い（浅い clone か最初の commit）")
    p = _git(根, "merge-base", "origin/main", "HEAD")
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip(), "merge-base(origin/main, HEAD)"
    return None, "merge-base(origin/main, HEAD) が取れない（origin/main が無いか浅い clone）"


def _相手の名たち(根: Path, 相手: str, dir: str) -> set[str] | None:
    """相手の commit で dir の直下に在る名の集まり。dir が無ければ空。相手の木が読めなければ None（在る・無いが分からない）。"""
    p = _git(根, "ls-tree", "-z", "--name-only", 相手, "--", f"{dir}/")  # -z＝日本語の名を引用符で包まない
    if p.returncode != 0:
        return None
    return {Path(名).name for 名 in p.stdout.split("\0") if 名}


def _次を書いた型(根: Path, 相手: str) -> set[str]:
    """この枝が足した断片（相手に無い CHANGELOG.d/*.txt）が `<名>の型の版 次` と名指しした型の名（dir の名と完全一致）。

    相手に在った断片（ほかの PR の物）は、中身を書き換えても印にしない。名の無い `型の版 次` や、名の前に字が続く物
    （`大管理表の型の版 次` 等）は数えない。相手の断片が読めない時は、どれがこの枝の物か分からない＝印は無し（既定で赤の側）。"""
    名たち = {d.name for d in 根.iterdir() if d.is_dir()}
    相手の断片 = _相手の名たち(根, 相手, "CHANGELOG.d")
    if 相手の断片 is None:
        return set()
    印 = set()
    for f in sorted((根 / "CHANGELOG.d").glob("*.txt")):
        if f.name in 相手の断片:
            continue  # 相手に在った断片＝この枝が足した物でない
        for m in re.finditer(r"(?<!\w)(\w+)の型の版 次", f.read_text(encoding="utf-8")):
            if m.group(1) in 名たち:
                印.add(m.group(1))
    return 印


def _版を外す(中身: dict) -> dict:
    return {k: v for k, v in 中身.items() if k != "版"}


def 照らす(根: Path) -> list[str]:
    """赤の文の並び（空なら緑）。照らす 型.json が 1 つも無ければ比べる物が無い＝緑（相手を取りに行かない）。"""
    型たち = sorted(根.glob("*/型.json"))
    if not 型たち:
        return []
    相手, 訳 = 比べる相手(根)
    if 相手 is None:
        return [f"比べる相手が取れない: {訳}。fetch-depth: 0 で履歴を取り、origin/main を取ってから回す"]
    赤 = []
    次 = _次を書いた型(根, 相手)
    for f in 型たち:
        道 = f.relative_to(根).as_posix()
        try:
            今 = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            赤.append(f"{道}: JSON が読めない（{e}）")
            continue
        if not isinstance(今, dict):
            赤.append(f"{道}: 中身が JSON の表（{{…}}）でない（{type(今).__name__}）。表にして「版」を数で持たせる")
            continue
        今の版 = 今.get("版")
        if not isinstance(今の版, int) or isinstance(今の版, bool) or 今の版 < 1:
            赤.append(f"{道}: 「版」が 1 以上の整数でない（今の版 {今の版!r}）。型.json の「版」を 1 以上の整数にする")
            continue
        在る = _相手の名たち(根, 相手, f.parent.name)
        if 在る is None:
            赤.append(f"{道}: 比べる相手（{訳}）の木が読めず、前の 型.json が在るか分からない。"
                      "fetch-depth: 0 で履歴を取り、origin/main を取ってから回す")
            continue
        if "型.json" not in 在る:
            continue  # 相手に無い新しい 型.json は比べずに通す（無いと確かめた時だけ・版の形は上で見た）
        p = _git(根, "show", f"{相手}:{道}")
        if p.returncode != 0:
            赤.append(f"{道}: 比べる相手（{訳}）に在るのに中身が読めない（{p.stderr.strip()}）。"
                      "fetch-depth: 0 で履歴を取ってから回す")
            continue
        try:
            前 = json.loads(p.stdout)
        except ValueError as e:
            赤.append(f"{道}: 比べる相手（{訳}）の中身が JSON で読めない（{e}）")
            continue
        if not isinstance(前, dict):
            赤.append(f"{道}: 比べる相手（{訳}）の中身が JSON の表（{{…}}）でない（{type(前).__name__}）。"
                      "比べる元の 型.json を確かめる")
            continue
        前の版 = 前.get("版")
        if not isinstance(前の版, int) or isinstance(前の版, bool):
            赤.append(f"{道}: 比べる相手（{訳}）の「版」が数でなく比べられない（前の版 {前の版!r} → 今の版 {今の版}）。"
                      "比べる元の 型.json の「版」を数にする（main で直す）か、比べる元の版（origin/main・HEAD^）が正しいかを確かめる")
            continue
        if 今の版 < 前の版:
            赤.append(f"{道}: 版が下がった（前の版 {前の版} → 今の版 {今の版}）。版を上げる（前の版より大きくする）")
        elif _版を外す(今) != _版を外す(前) and 今の版 == 前の版 and f.parent.name not in 次:
            赤.append(f"{道}: 中身が変わったのに版がそのまま（前の版 {前の版} → 今の版 {今の版}）で、この枝の断片に"
                      f" `{f.parent.name}の型の版 次` も無い。型.json の文（説明の字など）だけの直しも中身の変わりに入る。版を上げる（断片に `- 互換が切れる: {f.parent.name}の型の版 次: …` と書き、"
                      "番号は版を出す PR が付ける＝docs/版の出し方.md）")
    return 赤


def main() -> int:
    根 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    赤 = 照らす(根)
    for 文 in 赤:
        print(f"型の版の検査: {文}")
    if 赤:
        print("赤: 型の版の検査が通らない（上の各行の直し方で直す。中身を変えたなら断片に「<型の名>の型の版 次」を書く）")
        return 1
    print("緑: 型の版の検査（*/型.json の中身が変われば、断片の「型の版 次」か版の上げが在る）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
