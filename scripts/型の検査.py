"""型の検査（両向き）: Drive の形の契約が比べる相手と違うのに、この枝の断片に `- Drive の形が変わる: ` の行が無ければ赤。
その行が在るのに契約が何も変わっていなければ赤。repo の */型.json が「版」の鍵を持っても赤。

契約の範囲（設計「パックと Drive の版」§2.2）:
  1. */型.json（今の物差し＝確認した場所の文字説明だけを除いて比べる。相手に無い新しい 型.json は印を求めないが、印の行の当てにはなる）
  2. drive口/__init__.py の 書いた記録の見出し（file のほかの所は見ない）と 出口/名と版.py
  3. 道具/移し/・道具/移しの点検.py・道具/移しを当てる.py・道具/寄せ/直し/*-字の寄せ.json（字の寄せの表＝移しの部品 マスタの形 が読む）
版の中の位（形の版＝初期設定/型の口.形の版()）が Drive の形の印。小の位はパックだけの直し。型.json は自分の版を持たない。
「- 互換が切れる: 」は API・CLI の互換の知らせとして別に残る（この検査は見ない）。

比べる相手: PR（GITHUB_EVENT_NAME=pull_request）と手元では merge-base(origin/main, HEAD)、main への push（GITHUB_EVENT_NAME=push）では
push の前の先端（出来事の before・決め方の正本は scripts/試験の分け.py の _pushの前の先端＝1 度の push の commit の全部を見る）。
その先端が使えない時（枝を作った push・強制 push・main の ci の緑が無い）は前の版の印（印は ci の緑の commit にだけ付く）。
相手が取れない時（浅い clone・origin/main が無い等）・相手の木が読めない時は黙って通さず赤。
相手に契約の物が 1 つも無い時（初めて形を置く・前の版の main が空の公開の写し）は切れる前の形が無い＝印を求めない。
印の行は、この枝が足した断片（相手に無い CHANGELOG.d/*.txt）か、版を出す PR がこの枝で版の節へ書いた行だけを数える
（相手に在った断片・それを束ねた行＝ほかの PR の物は数えない）。
正本は各 型.json 1 つ＝列の名・並びをここに写さない。消費口が使わないと確認した場所の文字列「説明」だけを除いて比べる。
「意味」・列・選べる値・参照先と、未知の場所の同名の鍵は除かない。説明だけで値の意味を変える直しはレビューで契約の変更として扱う。
終わりの値 0 緑・1 赤。最後の行は「緑: …」か「赤: …」。
"""
import ast
import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

印 = "- Drive の形が変わる: "

見出しの道 = "drive口/__init__.py"
見出しの名 = "書いた記録の見出し"
# 丸ごと比べる契約の道（git の pathspec＝file・/ で終わる dir・* の型）。中身の 1 字の変わりも Drive の形の変わりとして扱う。
# 「道具/移し*.py」は移しの点検と移しを当てる命令の 2 つ（移しの道具の組）。消しを開ける命令の path を字で書かない（tests/test_骨.py の
# 「表の命令はほかの所から字でも指さない」）ので型で指す。この検査は git の差分を読むだけで命令を呼ばない。
丸ごとの道 = ("出口/名と版.py", "道具/移し/", "道具/移し*.py", "道具/寄せ/直し/*-字の寄せ.json")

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


def _試験の分け():
    """push の前の先端の決め方の正本（同じ scripts/ の 試験の分け.py）。file の場所から読む（呼ぶ側の sys.path に頼らない）。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("試験の分け", Path(__file__).resolve().parent / "試験の分け.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def 比べる相手(根: Path) -> tuple[str | None, str]:
    """(相手の commit, 相手の訳)。取れなければ (None, 取れない訳)。"""
    if os.environ.get("GITHUB_EVENT_NAME") == "push":
        # 1 度の push が足した commit の全部を見る（HEAD^ だと、複数の commit の push で前の commit の変わりを見落とす）。
        if (前 := _試験の分け()._pushの前の先端(os.environ, 根)):
            return 前, "push の前の先端"
        # 前の先端が使えない（赤だった先端と比べると、そこで赤だった変わりを次の push が緑で通す）＝ci の緑の後に付く前の版の印と比べる。
        p = _git(根, "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*.[0-9]*.[0-9]*", "HEAD")
        if p.returncode == 0 and (印 := p.stdout.strip()):
            c = _git(根, "rev-parse", "--verify", "-q", f"{印}^{{commit}}")
            if c.returncode == 0:
                return c.stdout.strip(), f"前の版の印 {印}（push の前の先端が使えない）"
        return None, "push の前の先端（main の ci の緑）も前の版の印も取れない"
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


def _印の行が在る(根: Path, 相手: str) -> bool:
    """この枝が足した断片（相手に無い CHANGELOG.d/*.txt）か、この枝が版の節へ書いた行に `- Drive の形が変わる: ` の行が在るか。
    相手に在った断片（ほかの PR の物）は数えない。相手の断片が読めない時は、どれがこの枝の物か分からない＝無し（既定で赤の側）。"""
    相手の断片 = _相手の名たち(根, 相手, "CHANGELOG.d")
    if 相手の断片 is None:
        return False
    for f in sorted((根 / "CHANGELOG.d").glob("*.txt")):
        if f.name in 相手の断片:
            continue
        if any(l.startswith(印) for l in f.read_text(encoding="utf-8").splitlines()):
            return True
    return bool(_版の節で足した印の行(根, 相手, 相手の断片))


def _版の節で足した印の行(根: Path, 相手: str, 相手の断片: set[str]) -> set[str]:
    """版を出す PR は断片を CHANGELOG.md の版の節へ束ねて消す＝この枝の行は断片でなく節に在る。
    CHANGELOG.md の `- Drive の形が変わる: ` の行のうち、相手の CHANGELOG.md にも相手の断片にも無い物（この枝が書いた行）。
    相手の断片から束ねた行（ほかの PR の物）は数えない。"""
    今の道 = 根 / "CHANGELOG.md"
    if not 今の道.is_file():
        return set()
    今 = {l for l in 今の道.read_text(encoding="utf-8").splitlines() if l.startswith(印)}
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


def _見出し(中身: str) -> tuple | None:
    """drive口/__init__.py の字から 書いた記録の見出し の値（字の並び）だけを取る。file のほかの所は見ない。
    読めない・見つからない・字の並びでない時は None（呼ぶ側で赤）。"""
    try:
        木 = ast.parse(中身)
    except SyntaxError:
        return None
    for 節 in 木.body:
        if isinstance(節, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 見出しの名 for t in 節.targets):
            try:
                値 = ast.literal_eval(節.value)
            except ValueError:
                return None
            return tuple(値) if isinstance(値, (tuple, list)) and all(isinstance(v, str) for v in 値) else None
    return None


def _在るか(根: Path, 相手: str, 道: str) -> bool | None:
    """相手の commit に道（file）が在るか。木が読めなければ None。"""
    名たち = _相手の名たち(根, 相手, str(Path(道).parent))
    return None if 名たち is None else Path(道).name in 名たち


def _見出しの変わり(根: Path, 相手: str, 訳: str) -> tuple[list[str], list[str]]:
    """(変わった物, 赤)。両方に無ければ変わり無し。"""
    今の道 = 根 / 見出しの道
    在る = _在るか(根, 相手, 見出しの道)
    if 在る is None:
        return [], [f"{見出しの道}: 比べる相手（{訳}）の木が読めず、前の見出しが在るか分からない。fetch-depth: 0 で履歴を取ってから回す"]
    今 = None
    if 今の道.is_file():
        今 = _見出し(今の道.read_text(encoding="utf-8"))
        if 今 is None:
            return [], [f"{見出しの道}: `{見出しの名} = (…)` が字の並びとして読めない（名を変えたなら、この検査の 見出しの名 も合わせる）"]
    if not 在る:
        return ([f"{見出しの道} の {見出しの名}（新しく足した）"] if 今 is not None else []), []
    p = _git(根, "show", f"{相手}:{見出しの道}")
    if p.returncode != 0:
        return [], [f"{見出しの道}: 比べる相手（{訳}）に在るのに中身が読めない（{p.stderr.strip()}）"]
    前 = _見出し(p.stdout)
    if 今 != 前:
        return [f"{見出しの道} の {見出しの名}"], []
    return [], []


def _丸ごとの変わり(根: Path, 相手: str) -> tuple[list[str], list[str]]:
    """(変わった道, 赤)。相手と今の作業の木（未 commit・git に無い新しい file を含む）の違い。"""
    p = _git(根, "diff", "--name-only", "-z", 相手, "--", *丸ごとの道)
    q = _git(根, "ls-files", "-z", "--others", "--exclude-standard", "--", *丸ごとの道)
    if p.returncode != 0 or q.returncode != 0:
        return [], [f"契約の file の違いが取れない（{(p.stderr or q.stderr).strip()}）"]
    return sorted({名 for 名 in (p.stdout + q.stdout).split("\0") if 名}), []


def _型の変わり(根: Path, 相手: str, 訳: str, 今たち: dict) -> tuple[list[str], list[str], list[str]]:
    """(変わった型, 新しい型, 赤)。相手に在って今は無い 型.json も変わり。"""
    変わり, 新しい, 赤 = [], [], []
    p = _git(根, "ls-tree", "-z", "--name-only", 相手)
    if p.returncode != 0:
        return [], [], [f"*/型.json: 比べる相手（{訳}）の木が読めない。fetch-depth: 0 で履歴を取り、origin/main を取ってから回す"]
    for dir in sorted(名 for 名 in p.stdout.split("\0") if 名):
        道 = f"{dir}/型.json"
        if 道 not in 今たち and not (根 / 道).exists() and _在るか(根, 相手, 道):
            変わり.append(f"{道}（消した）")
    for 道, 今 in 今たち.items():
        在る = _在るか(根, 相手, 道)
        if 在る is None:
            赤.append(f"{道}: 比べる相手（{訳}）の木が読めず、前の 型.json が在るか分からない。"
                      "fetch-depth: 0 で履歴を取り、origin/main を取ってから回す")
            continue
        if not 在る:
            新しい.append(道)  # 相手に無い新しい 型.json は印を求めない（無いと確かめた時だけ）
            continue
        q = _git(根, "show", f"{相手}:{道}")
        if q.returncode != 0:
            赤.append(f"{道}: 比べる相手（{訳}）に在るのに中身が読めない（{q.stderr.strip()}）。fetch-depth: 0 で履歴を取ってから回す")
            continue
        try:
            前 = json.loads(q.stdout)
        except ValueError as e:
            赤.append(f"{道}: 比べる相手（{訳}）の中身が JSON で読めない（{e}）")
            continue
        前 = {k: v for k, v in 前.items() if k != "版"} if isinstance(前, dict) else 前   # 前の形（版を持った型）とも中身で比べる
        if _契約の中身(道, 今) != _契約の中身(道, 前):
            変わり.append(道)
    return 変わり, 新しい, 赤


def _相手に形が在る(根: Path, 相手: str, 訳: str) -> tuple[bool, list[str]]:
    """(相手に Drive の形の契約の物が 1 つでも在るか, 赤)。*/型.json・見出しの file・丸ごとの道のどれか。"""
    p = _git(根, "ls-tree", "-r", "-z", "--name-only", 相手)   # ls-tree は * の型を読まない＝木の全部を取り、ここで当てる
    if p.returncode != 0:
        return False, [f"比べる相手（{訳}）の木が読めず、前の Drive の形が在るか分からない。fetch-depth: 0 で履歴を取ってから回す"]

    def 契約の物(名: str) -> bool:
        if 名 == 見出しの道 or fnmatch.fnmatchcase(名, "*/型.json") and 名.count("/") == 1:
            return True
        return any(名.startswith(道) if 道.endswith("/") else fnmatch.fnmatchcase(名, 道) and "/" not in 名[len(道.split("*")[0]):]
                   for 道 in 丸ごとの道)
    return any(契約の物(名) for 名 in p.stdout.split("\0") if 名), []


def _断片に印が在る(根: Path) -> bool:
    d = 根 / "CHANGELOG.d"
    return d.is_dir() and any(l.startswith(印) for f in d.glob("*.txt") for l in f.read_text(encoding="utf-8").splitlines())


def 照らす(根: Path) -> list[str]:
    """赤の文の並び（空なら緑）。今の木に契約の物が 1 つも無く断片に印も無い時は、相手が取れなければ比べる物が無い＝緑
    （相手が取れれば、相手に在った契約の物を消した変わりを照らす）。"""
    型たち = sorted(根.glob("*/型.json"))
    契約の物が在る = bool(型たち) or (根 / 見出しの道).is_file() or any(any(根.glob(道.rstrip("/"))) for 道 in 丸ごとの道)
    if not 契約の物が在る and not _断片に印が在る(根) and 比べる相手(根)[0] is None:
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
    if 赤:
        return 赤   # 読めない型・版を持つ型が在る時は、変わりの照らしまで行かない（直してから回す）
    相手, 訳 = 比べる相手(根)
    if 相手 is None:
        return [f"比べる相手が取れない: {訳}。fetch-depth: 0 で履歴を取り、origin/main を取ってから回す"]
    型の変わり, 新しい型, 赤1 = _型の変わり(根, 相手, 訳, 今たち)
    見出しの変わり, 赤2 = _見出しの変わり(根, 相手, 訳)
    丸ごとの変わり, 赤3 = _丸ごとの変わり(根, 相手)
    前の形, 赤4 = _相手に形が在る(根, 相手, 訳)
    赤 = 赤1 + 赤2 + 赤3 + 赤4
    if 赤:
        return 赤
    変わり = 型の変わり + 見出しの変わり + 丸ごとの変わり
    if not 前の形:
        # 相手に Drive の形の契約が 1 つも無い（初めて形を置く・前の版の main が空の公開の写し）＝切れる前の形が無い。
        # 相手に無い新しい 型.json と同じく印を求めない（印の行の当てにはなる）
        新しい型, 変わり = 新しい型 + 変わり, []
    在る = _印の行が在る(根, 相手)
    if 変わり and not 在る:
        赤.append(f"Drive の形の契約の中身が変わったのに、この枝の断片に `{印.strip()}` の行が無い: {', '.join(変わり)}。"
                  f"断片に `{印}…` と何が変わったかを 1 行書く（版の中の位が上がる＝docs/版の出し方.md）。"
                  "変える気が無かったなら直しを戻す")
    if 在る and not 変わり and not 新しい型:
        赤.append(f"この枝の断片に `{印.strip()}` の行が在るのに、Drive の形の契約（*/型.json・{見出しの道} の {見出しの名}・"
                  f"{'・'.join(丸ごとの道)}）が比べる相手（{訳}）から何も変わっていない。"
                  "形が変わらない直しなら断片からその行を外す（パックだけの直し＝版の小の位）")
    return 赤


def _形の版(根: Path) -> str:
    """形の版（初期設定/型の口.形の版()）。照らす repo に無い・読めない時は空（表示だけに使う）。"""
    for 道 in (根, 根 / "初期設定"):
        if str(道) not in sys.path:
            sys.path.insert(0, str(道))
    try:
        import 型の口  # noqa: PLC0415
        読む = getattr(型の口, "形の版", None)   # 形の版() を足す前の版では無い（表示を省く）
        return 読む() if 読む else ""
    except Exception:  # noqa: BLE001（表示だけ＝読めなくても照らしは変えない）
        return ""


def main() -> int:
    根 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    赤 = 照らす(根)
    for 文 in 赤:
        print(f"型の検査: {文}")
    if 赤:
        print("赤: 型の検査が通らない（上の各行の直し方で直す）")
        return 1
    if (形 := _形の版(根)):
        print(f"型の検査: 形の版 {形}（初期設定/型の口.形の版()）")
    print("緑: 型の検査（*/型.json は「版」を持たず、Drive の形の契約の変わりと断片の「Drive の形が変わる」の行が両向きに合う）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
