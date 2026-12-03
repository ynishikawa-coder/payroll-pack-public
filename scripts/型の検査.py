"""型の検査: repo の */型.json が「版」の鍵を持てば赤。契約の中身が比べる相手と違うのに、この枝が足した断片に `- 互換が切れる: ` の行が無ければ赤。

型の版はパックの版の印 vX.Y.Z の 1 つだけ（初期設定/型の口.版()・docs/版の出し方.md）。型.json は自分の版を持たず、番号も数えない
（並んだ PR が番号を取り合わない）。型を変える PR は、殻・Drive の形が変わる事を断片の `- 互換が切れる: ` の行で書く。

比べる相手: PR（GITHUB_EVENT_NAME=pull_request）と手元では merge-base(origin/main, HEAD)、main への push（GITHUB_EVENT_NAME=push）では HEAD^。
相手が取れない時（浅い clone・origin/main が無い等）・相手の木が読めない時は黙って通さず赤。相手に無いと確かめた新しい 型.json は比べない。
正本は各 型.json 1 つ＝列の名・並びをここに写さない。消費口が使わないと確認した場所の文字列「説明」だけを除いて比べる。
「意味」・列・選べる値・参照先と、未知の場所の同名の鍵は除かない。説明だけで値の意味を変える直しはレビューで契約の変更として扱う。
終わりの値 0 緑・1 赤。最後の行は「緑: …」か「赤: …」。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

互換の印 = "- 互換が切れる: "


# 初期設定/型の口.py・管理表/管理表.py・有給/有給.py の読取で使わない文字説明。
# None は配列の要素。木の「名」や種類の対応表など、同名の値を持てる所へは広げない。
説明の場所 = {
    "初期設定/型.json": {
        ("説明",), ("Drive の版", "説明"), ("木", "説明"), ("名の形", "説明"),
        ("原本の種別", "説明"), ("シート", None, "説明"),
        ("シート", None, "字の形", "説明"), ("シート", None, "タブ", None, "説明"),
        ("シート", None, "タブ", None, "製品の項目", "説明"), ("問いの行", "説明"),
    },
    "管理表/型.json": {("説明",), ("タブ", None, "説明")},
    "有給/型.json": {("説明",)},
}


def _契約の中身(道: str, 値: object, 場所: tuple = ()) -> object:
    """確認した場所の文字説明だけを除く。新しい型・未知の鍵・文字以外の値はそのまま比べる。"""
    if 道 not in 説明の場所:
        return 値
    if isinstance(値, dict):
        return {k: _契約の中身(道, v, (*場所, k)) for k, v in 値.items()
                if not (isinstance(v, str) and (*場所, k) in 説明の場所[道])}
    if isinstance(値, list):
        return [_契約の中身(道, v, (*場所, None)) for v in 値]
    return 値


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


def _互換の行が在る(根: Path, 相手: str) -> bool:
    """この枝が足した断片（相手に無い CHANGELOG.d/*.txt）か、この枝が版の節へ書いた行に `- 互換が切れる: ` の行が在るか。
    相手に在った断片（ほかの PR の物）は数えない。相手の断片が読めない時は、どれがこの枝の物か分からない＝無し（既定で赤の側）。"""
    相手の断片 = _相手の名たち(根, 相手, "CHANGELOG.d")
    if 相手の断片 is None:
        return False
    for f in sorted((根 / "CHANGELOG.d").glob("*.txt")):
        if f.name in 相手の断片:
            continue
        if any(l.startswith(互換の印) for l in f.read_text(encoding="utf-8").splitlines()):
            return True
    return bool(_版の節で足した互換の行(根, 相手, 相手の断片))


def _版の節で足した互換の行(根: Path, 相手: str, 相手の断片: set[str]) -> set[str]:
    """版を出す PR は断片を CHANGELOG.md の版の節へ束ねて消す＝この枝の行は断片でなく節に在る。
    CHANGELOG.md の `- 互換が切れる: ` の行のうち、相手の CHANGELOG.md にも相手の断片にも無い物（この枝が書いた行）。
    相手の断片から束ねた行（ほかの PR の物）は数えない。"""
    今の道 = 根 / "CHANGELOG.md"
    if not 今の道.is_file():
        return set()
    今 = {l for l in 今の道.read_text(encoding="utf-8").splitlines() if l.startswith(互換の印)}
    if not 今:
        return set()
    p = _git(根, "show", f"{相手}:CHANGELOG.md")
    前 = set(p.stdout.splitlines()) if p.returncode == 0 else set()
    for 名 in 相手の断片:
        q = _git(根, "show", f"{相手}:CHANGELOG.d/{名}")
        if q.returncode != 0:
            return set()  # 相手の断片が読めない＝どれがこの枝の物か分からない（既定で赤の側）
        前 |= set(q.stdout.splitlines())
    return 今 - 前


def 照らす(根: Path) -> list[str]:
    """赤の文の並び（空なら緑）。照らす 型.json が 1 つも無ければ比べる物が無い＝緑（相手を取りに行かない）。"""
    型たち = sorted(根.glob("*/型.json"))
    if not 型たち:
        return []
    赤, 今たち = [], {}
    for f in 型たち:
        道 = f.relative_to(根).as_posix()
        try:
            今 = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            赤.append(f"{道}: JSON が読めない（{e}）")
            continue
        if not isinstance(今, dict):
            赤.append(f"{道}: 中身が JSON の表（{{…}}）でない（{type(今).__name__}）")
            continue
        if "版" in 今:
            赤.append(f"{道}: 「版」の鍵を持つ。型の版はパックの版の印 1 つ（初期設定/型の口.版()）＝型.json から「版」を外す")
            continue
        今たち[道] = 今
    if not 今たち:
        return 赤
    相手, 訳 = 比べる相手(根)
    if 相手 is None:
        return 赤 + [f"比べる相手が取れない: {訳}。fetch-depth: 0 で履歴を取り、origin/main を取ってから回す"]
    互換 = _互換の行が在る(根, 相手)
    for 道, 今 in 今たち.items():
        在る = _相手の名たち(根, 相手, Path(道).parent.name)
        if 在る is None:
            赤.append(f"{道}: 比べる相手（{訳}）の木が読めず、前の 型.json が在るか分からない。"
                      "fetch-depth: 0 で履歴を取り、origin/main を取ってから回す")
            continue
        if "型.json" not in 在る:
            continue  # 相手に無い新しい 型.json は比べずに通す（無いと確かめた時だけ）
        p = _git(根, "show", f"{相手}:{道}")
        if p.returncode != 0:
            赤.append(f"{道}: 比べる相手（{訳}）に在るのに中身が読めない（{p.stderr.strip()}）。fetch-depth: 0 で履歴を取ってから回す")
            continue
        try:
            前 = json.loads(p.stdout)
        except ValueError as e:
            赤.append(f"{道}: 比べる相手（{訳}）の中身が JSON で読めない（{e}）")
            continue
        前 = {k: v for k, v in 前.items() if k != "版"} if isinstance(前, dict) else 前   # 前の形（版を持った型）とも中身で比べる
        if _契約の中身(道, 今) != _契約の中身(道, 前) and not 互換:
            赤.append(f"{道}: 契約の中身が変わったのに、この枝の断片に `{互換の印.strip()}` の行が無い。列・意味・選べる値・参照先などの"
                      f"変更は、断片に `{互換の印}…` と何が変わったかを 1 行書く（docs/版の出し方.md）")
    return 赤


def main() -> int:
    根 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    赤 = 照らす(根)
    for 文 in 赤:
        print(f"型の検査: {文}")
    if 赤:
        print("赤: 型の検査が通らない（上の各行の直し方で直す）")
        return 1
    print("緑: 型の検査（*/型.json は「版」を持たず、契約が変われば断片に「互換が切れる」の行が在る）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
