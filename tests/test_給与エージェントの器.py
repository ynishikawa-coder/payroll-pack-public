"""給与エージェントの部分（plugins/payroll-agent/）の口と起動の試験。

1. 口: 手順と決まりが呼ぶ〔口: 名〕は口の一覧の名だけ・一覧の口は全部どこかで呼ばれる。
2. 起動: hooks.json は SessionStart の差し込みだけを登録し（PreToolUse の見張りを持たない）、差し込む口は決まり.md を起動時の形で返す。
壊すと赤・戻すと緑の自己検査は作り物の語だけを使う。
"""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

根 = Path(__file__).resolve().parent.parent
PLUGIN名 = "payroll-agent"
PLUGIN = 根 / "plugins" / PLUGIN名
口の書き方 = re.compile(r"〔口: ([^〕]+)〕")


def _files(base: Path):
    for f in sorted(base.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            yield f


def _読む(f: Path) -> str:
    try:
        return f.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


# ---- 1. 口 ----
def 一覧の口(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        if line.startswith("|") and not set(line) <= set("|- "):
            m = 口の書き方.search(line.split("|")[1])
            if m:
                out.append(m.group(1))
    return out


def 口の誤り(base: Path) -> list[str]:
    一覧 = base / "口の一覧.md"
    名たち = 一覧の口(一覧.read_text(encoding="utf-8"))
    誤り = [f"口の一覧に同じ口が 2 行: {n}" for n in sorted({n for n in 名たち if 名たち.count(n) > 1})]
    呼ばれた: set[str] = set()
    for f in _files(base):
        if f.suffix != ".md":
            continue
        name = f.relative_to(base).as_posix()
        for line in _読む(f).splitlines():
            if f == 一覧 and line.startswith("|"):
                cells = line.split("|")
                line = "|".join(cells[2:])  # 一覧の 1 列目（口の名の定め）は呼んだに数えない
            for n in 口の書き方.findall(line):
                if n not in 名たち and n != "寄せる":   # 寄せの一式は後片付けの PR で畳む（それまで一覧の中の言及を誤りに数えない）
                    誤り.append(f"{name}: 口の一覧に無い口「{n}」")
                if f != 一覧:
                    呼ばれた.add(n)
    for n in 名たち:
        if n not in 呼ばれた:
            誤り.append(f"口の一覧の「{n}」を手順と決まりのどこも呼ばない（使わない口を残さない）")
    return 誤り


def test_口は一覧の名だけ():
    assert 口の誤り(PLUGIN) == []


def test_口の誤りを見つけられる(tmp_path):
    (tmp_path / "口の一覧.md").write_text("| 口 | 渡す物 |\n|---|---|\n| 〔口: 作り物を読む〕 | x |\n", encoding="utf-8")
    (tmp_path / "手順.md").write_text("〔口: 作り物を読む〕で読む\n", encoding="utf-8")
    assert 口の誤り(tmp_path) == []  # 緑
    (tmp_path / "手順.md").write_text("〔口: 作り物の道具〕で読む\n", encoding="utf-8")  # 壊す: 一覧に無い口・一覧の口を呼ばない
    assert 口の誤り(tmp_path) == ["手順.md: 口の一覧に無い口「作り物の道具」",
                                 "口の一覧の「作り物を読む」を手順と決まりのどこも呼ばない（使わない口を残さない）"]


# ---- 2. 起動 ----
def _差し込む(*args):
    return subprocess.run([sys.executable, str(PLUGIN / "scripts" / "差し込む.py"), *args],
                          capture_output=True, text=True)


def test_hooksはSessionStartの差し込みだけ():
    """hooks.json が読め、SessionStart で差し込む口を呼び、PreToolUse（道具の呼び出しを止める見張り）を持たない。"""
    d = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    assert set(d["hooks"]) == {"SessionStart"}, d["hooks"].keys()
    cmds = [h["command"] for 組 in d["hooks"]["SessionStart"] for h in 組["hooks"]]
    assert cmds == ['python3 "${CLAUDE_PLUGIN_ROOT}/scripts/差し込む.py" inject']


def test_決まりを起動時の形で差し込む():
    r = _差し込む("inject")
    assert r.returncode == 0
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    assert out["additionalContext"].startswith("# 給与エージェントの決まり")
    assert "payroll-steps" in out["additionalContext"]


def test_決まりが読めなくても起動を止めない(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("差し込む", PLUGIN / "scripts" / "差し込む.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m, "決まり", tmp_path / "無い.md")
    assert m.inject() == 0


# ---- 3. 手順は管理表の今の列の名で書く ----
# 管理表の列の名を変えた時、前の名は 管理表/管理表.py の `前の列の名` の 1 か所に置く（事務所のタブを寄せる が今の名へ移す）。
# 手順・決まりがその前の名を書いたままだと、窓が無い列を探す（SKILL の 済み の 初回の確認の OK の日 が残った＝P1）。
def _前の列の名() -> dict:
    spec = importlib.util.spec_from_file_location("器_管理表", 根 / "管理表" / "管理表.py")
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(根))
    try:
        spec.loader.exec_module(m)
    finally:
        sys.path.remove(str(根))
    return m.前の列の名


def 前の列の名を書いた所(base: Path, 前: dict) -> list[str]:
    return [f"{f.relative_to(base).as_posix()}: {名}（今は {今}）" for f in _files(base)
            for タブ in 前.values() for 名, 今 in タブ.items() if 名 in _読む(f)]


def test_手順は管理表の前の列の名を書かない():
    前 = _前の列の名()
    assert 前, "管理表.py の 前の列の名 が読めない"
    assert not 前の列の名を書いた所(PLUGIN, 前)


def test_前の列の名を書くと見つけられる(tmp_path):
    (tmp_path / "SKILL.md").write_text("同じ行の 作り物の前の名 を書く\n", encoding="utf-8")
    assert 前の列の名を書いた所(tmp_path, {"会社": {"作り物の前の名": "作り物の今の名"}}) == ["SKILL.md: 作り物の前の名（今は 作り物の今の名）"]


# ---- 4. 窓を立てる頼みの雛形は必須の欄を持つ ----
# 頼みに job ID・置き場・確認ページの作り方・呼び方が無いと、立った窓が探して止まり親が代わりに書いた（K22）。
_頼みの要る欄 = ("job ID:", "会社:", "置き場:", "確認ページ:")


def 頼みの欠けた欄(skill: str) -> list[str]:
    節 = skill.partition("## 窓を立てる頼み")[2].partition("\n## ")[0]
    雛形 = 節.partition("```")[2].partition("```")[0]
    return [欄 for 欄 in _頼みの要る欄 if not re.search(rf"^{re.escape(欄)}", 雛形, re.M)] if 雛形 else ["雛形が無い"]


def test_窓を立てる頼みの雛形に要る欄が在る():
    skill = (PLUGIN / "skills" / "payroll-steps" / "SKILL.md").read_text(encoding="utf-8")
    assert not 頼みの欠けた欄(skill)
    assert "顧客ID で呼ばない" in skill and "設問.まとめる" in skill and "qa-html/2" in skill


def test_頼みの欄が欠けると見つけられる():
    assert 頼みの欠けた欄("## 窓を立てる頼み\n```\njob ID: x\n会社: y\n確認ページ: z\n```\n## 済み\n") == ["置き場:"]
    assert 頼みの欠けた欄("## 済み\n") == ["雛形が無い"]


# ---- 5. 手順と口の一覧に書いた命令の引数は、その命令が今受ける名 ----
# 手順の命令が動かない引数（--支給月 <YYYY-MM> --段 <0|1|2|3>）のまま残り、窓が打つと argparse で落ちた（H6）。
# 命令の名は argparse の --help から引く（命令を import しない・Drive を開かない）。前の名（別名で受けるだけの名）も赤＝今の名で書く。
_命令の書き方 = re.compile(r"`(?:python3? )?((?:[\w\-]+/)+[\w\-]+\.py)((?: [^`]*)?)`")
# 他の窓の直しが入るまで命令に無い名（入ったら消す）。（命令, 名）
_まだ無い引数: set[tuple[str, str]] = set()   # 他の窓の直しが入るまで無い引数（入ったら消す・残れば下の試験が赤）


_別の口の旗 = {"--写しを作る", "--受け取り口を登録する"}   # 出口/出す.py の main が頭で振り分ける口


def 文書の命令(base: Path) -> list[tuple[str, str, str | None, list[str]]]:
    """plugin の文書の `python3 <path>.py [口] --名 …` → [(文書, path, 口, [--名])]。path は repo の根からの命令の file。"""
    out = []
    for f in _files(base):
        if f.suffix != ".md":
            continue
        for m in _命令の書き方.finditer(_読む(f)):
            path, 残り = m.group(1), m.group(2)
            名たち = re.findall(r"(?<![\w-])--[^\s\[\]<>|`=]+", 残り)
            if not 名たち:
                continue
            頭 = 残り.split()
            口 = 頭[0] if 頭 and not 頭[0].startswith(("-", "<", "[", "|")) else None
            if 頭[:1] == ["--部品"] and len(頭) > 1:   # 移しの部品（移しを当てる --部品 <名>）は部品の口の引数で照らす
                口 = f"--部品 {頭[1]}"
                名たち = [n for n in 名たち if n != "--部品"]
            elif 頭[:1] and 頭[0] in _別の口の旗:   # 出口/出す.py の別の口（--写しを作る など）は別の口の引数で照らす
                口 = 頭[0]
                名たち = [n for n in 名たち if n != 頭[0]]
            out.append((f.relative_to(base).as_posix(), path, 口, 名たち))
    return out


def _命令の引数(path: str, 口: str | None) -> tuple[set[str], set[str]]:
    """命令の --help から (今の名, 別名)。各行の最初の --名 が今の名・同じ行の後の --名 が別名。"""
    args = [sys.executable, str(根 / path), *(口.split() if 口 else []), "--help"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=120, cwd=根)
    assert r.returncode == 0, f"{path} {口 or ''} --help が回らない: {r.stderr[-300:]}"
    今, 別 = set(), set()
    for 行 in r.stdout.split("options:", 1)[-1].splitlines():
        名 = [n.rstrip(",") for n in re.findall(r"(?<![\w-])--[^\s,]+", 行) if not 行.lstrip().startswith("usage")]
        if 名 and 行.lstrip().startswith("-"):
            今.add(名[0])
            別.update(名[1:])
    return 今, 別


# 他の窓の直しが入るまで無い命令（入ったら消す）。在れば --help で引数を照らす
_まだ無い命令: set[str] = set()


def 命令の引数の誤り(base: Path) -> list[str]:
    誤り, 引いた = [], {}
    for 文書, path, 口, 名たち in 文書の命令(base):
        if not (根 / path).is_file() and path in _まだ無い命令:
            continue
        if not (根 / path).is_file():
            誤り.append(f"{文書}: 命令 {path} が無い")
            continue
        今, 別 = 引いた.setdefault((path, 口), _命令の引数(path, 口))
        for 名 in 名たち:
            if 名 in 今 or (path, 名) in _まだ無い引数:
                continue
            誤り.append(f"{文書}: {path} {名}（" + ("前の名・今の名で書く" if 名 in 別 else "命令に無い") + "）")
    return 誤り


def test_手順と口の一覧の命令の引数は今の名():
    assert 文書の命令(PLUGIN), "手順と口の一覧に命令が 1 つも拾えない（拾い方が壊れた）"
    assert not 命令の引数の誤り(PLUGIN)
    # 外しの行は、もう在る引数を指したら消す（当たらなくなった外しを残さない）
    assert not [(p, n) for p, n in _まだ無い引数 if n in _命令の引数(p, None)[0]]


def test_命令に無い引数と前の名を見つけられる(tmp_path):
    (tmp_path / "SKILL.md").write_text(
        "`python3 月次/書く手順を当てる.py --会社 <顧客ID> [--支給年月 <YYYYMM> --段 <1-6>]`\n"
        "`python3 出口/出す.py --会社 <x> --支給月 <YYYY-MM> --回 <月|賞与>`\n"
        "`python3 月次/書く手順を当てる.py --会社 <x> --作り物の名 <y>`\n", encoding="utf-8")
    # 前の名 --支給月 は --help に出さず止める（月の表.支給年月の引数）＝命令に無い名として挙がる
    assert 命令の引数の誤り(tmp_path) == ["SKILL.md: 出口/出す.py --支給月（命令に無い）",
                                    "SKILL.md: 月次/書く手順を当てる.py --作り物の名（命令に無い）"]
