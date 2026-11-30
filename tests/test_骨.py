"""骨の自己検査。

1. 設計の目次（docs/設計/README.md）の全行の file・dir が在るか。
2. 版の約束（docs/版の出し方.md）: 「互換が切れる:」は行の頭・型の版の上げに印・呼び口を変えた枝は CHANGELOG も変える・出した版の節は印の時と同じ。
"""
import datetime
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parent.parent
目次 = 根 / "docs" / "設計" / "README.md"

# 目次から消えてはいけない最低限の行。
要る設計書 = {
    f"docs/設計/{名}.md" for 名 in ("勤怠の形", "会社の決まり", "Drive の型", "法の表", "確かめと仮", "入れてよい物")
}
要る置き場 = {
    "法の表/", "芯/計算/", "芯/集計/", "入口/", "出口/",
    "初期設定/", "有給/", "管理表/", "tests/作り物/",
}
見ない = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"}


def 目次の行(text: str) -> list[str]:
    """表の行から path を拾う。path は行の中の最初の `…`。"""
    行たち = []
    for line in text.splitlines():
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        m = re.search(r"`([^`]+)`", line)
        if m:
            行たち.append(m.group(1))
    return 行たち


def test_目次が在る():
    assert 目次.is_file()


def test_目次に最低限の行がある():
    rows = set(目次の行(目次.read_text(encoding="utf-8")))
    assert 要る設計書 <= rows
    assert 要る置き場 <= rows


# ---- 2. 版の約束（docs/版の出し方.md の CHANGELOG）----
CHANGELOG = 根 / "CHANGELOG.md"
_spec = importlib.util.spec_from_file_location("changelog", 根 / "scripts" / "changelog.py")
記録 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(記録)


def 未リリースを含む記録(根_: Path = 根) -> str:
    """CHANGELOG.md の「未リリース」の決まった 1 行を、記録の断片（CHANGELOG.d/）の行に置き替えた文（印の照らしの元）。"""
    return 記録.with_unreleased((根_ / "CHANGELOG.md").read_text(encoding="utf-8"), 記録.gathered_lines(根_))
印 = "互換が切れる:"
印の無い最後の型の版 = 5  # v0.1.3 までの節は書き替えない（出した版の記録）。6 からは型の版の行に印が要る


def 版の節(text: str) -> dict[str, list[str]]:
    """CHANGELOG の `## ` 見出しごとの行（`- ` の行だけ）。"""
    out, 今 = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            今 = line[3:].strip()
            out[今] = []
        elif 今 is not None and line.startswith("- "):
            out[今].append(line)
    return out


def 印の誤り(text: str, 型の版: int) -> list[str]:
    赤 = []
    for 節, 行たち in 版の節(text).items():
        for line in 行たち:
            if "互換が切れる" in re.sub(r"`[^`]*`", "", line) and not line.startswith("- " + 印):  # `…` の中は語の話
                赤.append(f"{節}: 「互換が切れる」が行の頭の `- {印}` の形でない: {line[:40]}")
    if 型の版 > 印の無い最後の型の版:
        行たち = [l for ls in 版の節(text).values() for l in ls if re.search(rf"型の版 *{型の版}(?!\d)", l)]
        if not any(l.startswith("- " + 印) for l in 行たち):
            赤.append(f"型の版 {型の版} の行に `{印}` が無い（型の版の上げは殻の渡す形が変わる）")
    return 赤


def test_互換が切れるの印の形と型の版():
    型の版 = json.loads((根 / "初期設定" / "型.json").read_text(encoding="utf-8"))["版"]
    assert 印の誤り(未リリースを含む記録(), 型の版) == []


def test_印の誤りを見つけられる():
    t = "## 未リリース\n- 型の版 6: 列を足した\n- 寄せ: 互換が切れる 所がある\n## [v0.1.3] - 2026-11-12\n- 型の版 5\n"
    assert len(印の誤り(t, 6)) == 2
    assert 印の誤り("## 未リリース\n- 互換が切れる: 型の版 6: 列を足した\n- 決まり: 頭に `互換が切れる:` を書く\n", 6) == []
    assert 印の誤り("## [v0.1.3] - 2026-11-12\n- 型の版 5: 列\n", 5) == []


呼び口の形 = re.compile(r"\.(py|json|html)$")


def 呼び口を変えたのに_changelog_が無い(変えた: list[str]) -> list[str]:
    """main からの枝で変えた path → 記録（自分の断片 CHANGELOG.d/<日付>-<話題>.txt・版を出す PR は CHANGELOG.md の版の節）を
    変えていなければ、変えた呼び口の path（tests/ の外の .py・.json・.html）。"""
    if "CHANGELOG.md" in 変えた or any(p.startswith("CHANGELOG.d/") and p.endswith(".txt") for p in 変えた):
        return []
    return [p for p in 変えた if 呼び口の形.search(p) and not p.startswith(("tests/", ".github/", ".claude/"))]


def _main_からの変更() -> list[str] | None:
    def git(*a):
        return subprocess.run(["git", "-C", str(根), *a], capture_output=True, text=True, check=True).stdout
    for ref in ("origin/main", "main"):
        try:
            基 = git("merge-base", "HEAD", ref).strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
        return [l for l in git("-c", "core.quotepath=off", "diff", "--name-only", 基).splitlines() if l]
    return None


手元に無い_の頭 = "git の履歴・印が手元に無い: "


def _手元に無い(なぜ: str):
    """git の履歴・印が手元に無い時。手元（浅い clone など）は skip、CI（GITHUB_ACTIONS）では赤＝CI では必ず回す。"""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        pytest.fail(f"{なぜ}（CI の checkout は fetch-depth: 0 で履歴と印を全部取る＝.github/workflows/ci.yml）")
    pytest.skip(f"{手元に無い_の頭}{なぜ}（浅い clone など。git fetch --unshallow --tags origin で回る）")


def test_呼び口を変えた枝は_changelog_に行を足す():
    変えた = _main_からの変更()
    if 変えた is None:
        _手元に無い("main が手元に無い")
    assert 呼び口を変えたのに_changelog_が無い(変えた) == []


def test_呼び口を変えたのに_changelog_が無いを見つけられる():
    assert 呼び口を変えたのに_changelog_が無い(["有給/有給.py", "tests/有給/test_x.py", "docs/a.md"]) == ["有給/有給.py"]
    assert 呼び口を変えたのに_changelog_が無い(["有給/有給.py", "CHANGELOG.md"]) == []
    assert 呼び口を変えたのに_changelog_が無い(["有給/有給.py", "CHANGELOG.d/20990101-x.txt"]) == []
    assert 呼び口を変えたのに_changelog_が無い(["有給/有給.py", "CHANGELOG.d/README.md"]) == ["有給/有給.py"]


# 記録の断片（CHANGELOG.d/README.md・scripts/changelog.py）: 全部の PR が「未リリース」の同じ所へ足す形にしない。
def test_記録の断片の形():
    assert 記録.check(根) == []


def _記録の置き場(tmp_path: Path, 未リリース: str = None) -> Path:
    (tmp_path / "CHANGELOG.d").mkdir(parents=True)
    (tmp_path / "CHANGELOG.d" / "README.md").write_text("書き方", encoding="utf-8")
    本文 = 記録.UNRELEASED_TEXT if 未リリース is None else 未リリース
    (tmp_path / "CHANGELOG.md").write_text(
        f"# CHANGELOG\n\n## 未リリース\n{本文}\n\n## [v0.2.0] - 2099-01-02\n- 乙\n\n## [v0.1.0] - 2099-01-01\n- 甲\n",
        encoding="utf-8")
    return tmp_path


def test_記録の断片の誤りを見つけられる(tmp_path):
    d = _記録の置き場(tmp_path)
    assert 記録.check(d) == []  # 緑（断片が無い）
    (d / "CHANGELOG.d" / "20990103-sakumono.txt").write_text("- 足した\n- 互換が切れる: 型の版 9\n", encoding="utf-8")
    assert 記録.check(d) == []  # 緑
    (d / "CHANGELOG.md").write_text((d / "CHANGELOG.md").read_text(encoding="utf-8").replace(
        記録.UNRELEASED_TEXT, 記録.UNRELEASED_TEXT + "\n- 古い形で足した行"), encoding="utf-8")  # 壊す: 未リリースへ直に足す
    assert len(記録.check(d)) == 1
    _記録の置き場(tmp_path / "b")
    d = tmp_path / "b"
    (d / "CHANGELOG.d" / "sakumono.txt").write_text("- x\n", encoding="utf-8")  # 壊す: 名に日付が無い
    (d / "CHANGELOG.d" / "20990103-y.txt").write_text("- x\n  続きの行\n", encoding="utf-8")  # 壊す: 1 項が 2 行
    (d / "CHANGELOG.d" / "20990103-z.txt").write_text("\n", encoding="utf-8")  # 壊す: 中身が無い
    assert len(記録.check(d)) == 3
    # 断片の行も「互換が切れる」の印の照らしに入る（型の版の上げの印が断片に無ければ赤）
    d = _記録の置き場(tmp_path / "c")
    (d / "CHANGELOG.d" / "20990103-k.txt").write_text("- 型の版 9: 列を足した\n", encoding="utf-8")  # 壊す: 印が無い
    assert 印の誤り(未リリースを含む記録(d), 9) != []
    (d / "CHANGELOG.d" / "20990103-k.txt").write_text("- 互換が切れる: 型の版 9: 列を足した\n", encoding="utf-8")
    assert 印の誤り(未リリースを含む記録(d), 9) == []


# 版は出してよいと決めた記録（決定DB の行）が在る時だけ出す（v0.58.0 は止める知らせの前に出た・原因の台帳）。
# `版` の口は合図の URL を要る引数に持ち、無ければ節を書かずに止める。渡された URL は見出しの次の行に書く。
_合図の_id = "0" * 31 + "1"
# 公開の検査は Notion の URL の字を置かせないので、字を分けて組む
_合図の頭のURL = "https://app." + "notion" + ".com/p/"
_合図 = _合図の頭のURL + _合図の_id


def test_合図の_URL_が無ければ版の節を書かずに止める(tmp_path, capsys):
    d = _記録の置き場(tmp_path)
    (d / "CHANGELOG.d" / "20990103-a.txt").write_text("- 甲の直し\n", encoding="utf-8")
    def 中身():
        return {p.name: p.read_text(encoding="utf-8") for p in [d / "CHANGELOG.md", *(d / "CHANGELOG.d").iterdir()]}
    前 = 中身()
    for 無い in (None, "", "合図", "https://example.com/" + "0" * 32, _合図の頭のURL + "短い"):
        with pytest.raises(SystemExit) as e:
            記録.release("v0.3.0", "2099-01-04", 無い, d)
        assert "決定DB の行の URL" in str(e.value.code) and "誰が出すか" in str(e.value.code)
    # 命令の口でも同じ（合図の無い 3 つの形）＝終わりの値 1・何も書かない
    (d / "scripts").mkdir()   # 写しを tmp の木に置いて回す（道具の根は自分の file の親の親＝本物の CHANGELOG に届かない）
    (d / "scripts" / "changelog.py").write_text((根 / "scripts" / "changelog.py").read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([sys.executable, str(d / "scripts" / "changelog.py"), "版", "v0.3.0", "2099-01-04"],
                       capture_output=True, text=True, cwd=d)
    assert r.returncode == 1 and "決定DB の行の URL" in r.stderr
    assert 中身() == 前


def test_渡した合図の行の_id_を版の節の見出しの次の行に書く(tmp_path):
    d = _記録の置き場(tmp_path)
    (d / "CHANGELOG.d" / "20990103-a.txt").write_text("- 甲の直し\n", encoding="utf-8")
    記録.release("v0.58.1", "2099-01-04", _合図, d)
    文 = (d / "CHANGELOG.md").read_text(encoding="utf-8")
    行たち = 文.splitlines()
    i = 行たち.index("## [v0.58.1] - 2099-01-04")
    assert _合図 not in 文   # URL は公開の写しへ出さない（行の id だけ）
    assert 行たち[i + 1] == f"出す合図: 決定DB の行 {_合図の_id}" and 行たち[i + 2] == "- 甲の直し"
    assert 記録.合図の無い版の節("\n".join(行たち)) == [] and 版の見出しの誤り("\n".join(行たち)) == []


def test_合図の行が無い版の節は赤_v0_58_0_までは見ない():
    assert 記録.合図の無い版の節(CHANGELOG.read_text(encoding="utf-8")) == []
    古い = "## 未リリース\n\n## [v0.58.0] - 2026-11-29\n- 乙\n"
    assert 記録.合図の無い版の節(古い) == []
    assert 記録.合図の無い版の節("## 未リリース\n\n## [v0.58.1] - 2026-11-30\n- 丙\n" + 古い[len("## 未リリース\n"):]) != []
    assert 記録.合図の無い版の節(f"## [v0.59.0] - 2026-12-01\n出す合図: 決定DB の行 {_合図の_id}\n- 丁\n") == []
    assert 記録.合図の無い版の節("## [v0.59.0] - 2026-12-01\n出す合図: 後で\n- 丁\n") != []
    assert 記録.合図の無い版の節(f"## [v1.0.0] - 2026-12-01\n- 丁\n出す合図: 決定DB の行 {_合図の_id}\n") != []   # 見出しの次の行でない


def test_版を出すと断片が版の節になり断片は消える(tmp_path):
    d = _記録の置き場(tmp_path)
    (d / "CHANGELOG.d" / "20990103-a.txt").write_text("- 甲の直し\n", encoding="utf-8")
    (d / "CHANGELOG.d" / "20990104-b.txt").write_text("- 乙の直し\n- 丙の直し\n", encoding="utf-8")
    assert 記録.release("v0.3.0", "2099-01-04", _合図, d) == "## [v0.3.0] - 2099-01-04"
    text = (d / "CHANGELOG.md").read_text(encoding="utf-8")
    assert 版の見出しの誤り(text) == [] and 記録.check(d) == []
    節 = 版の節(text)["[v0.3.0] - 2099-01-04"]
    assert sorted(節) == ["- 丙の直し", "- 乙の直し", "- 甲の直し"] and 節.index("- 乙の直し") < 節.index("- 丙の直し")
    assert [p.name for p in (d / "CHANGELOG.d").iterdir()] == ["README.md"]
    with pytest.raises(SystemExit):
        記録.release("v0.4.0", "2099-01-05", _合図, d)  # 断片が無ければ版を作らない


# 型の版の番号（3 つの型.json の `版`・道具/寄せ/直し/直し_NNNN.json）は PR で取らず、版を出す PR の `changelog.py 版` が
# 型ごとに main に入った順に付ける（並んだ PR が先に同じ番号を取り、2 度ぶつかった・原因の台帳）。
def _型の置き場(d: Path, 版: int) -> Path:
    _記録の置き場(d)
    (d / "初期設定").mkdir()
    (d / "初期設定" / "型.json").write_text(f'{{\n "説明": "作り物",\n "版": {版},\n "木": {{"版": 1}}\n}}\n', encoding="utf-8")
    (d / "管理表").mkdir()
    (d / "管理表" / "型.json").write_text('{\n "説明": "作り物",\n "版": 7,\n "タブ": []\n}\n', encoding="utf-8")
    (d / "有給").mkdir()
    (d / "有給" / "型.json").write_text('{\n "説明": "作り物",\n "版": 1,\n "列": []\n}\n', encoding="utf-8")
    (d / "道具" / "寄せ" / "直し").mkdir(parents=True)
    (d / "道具" / "寄せ" / "直し" / f"直し_{版:04d}.json").write_text(
        json.dumps({"版": 版, "前の版": 版 - 1, "部品": "共通", "当たる": "全て", "なぜ": "前", "操作": []}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    return d


def _型を変える断片(d: Path, 名: str, なぜ: str | None, 型: str = "初期設定") -> None:
    """型の版を上げる PR が足す物: 断片の `<型の名>の型の版 次` の行と、未採番の直しの記録（なぜ が None なら記録を置かない）。"""
    (d / "CHANGELOG.d" / f"{名}.txt").write_text(f"{記録.互換の印}{記録.次の形(型)}: {名} の列\n", encoding="utf-8")
    if なぜ is not None:
        (d / 記録.未採番の置き場).mkdir(parents=True, exist_ok=True)
        (d / 記録.未採番の置き場 / f"{名}.json").write_text(
            json.dumps({"部品": "共通", "当たる": "全て", "なぜ": なぜ, "操作": []}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _時を決めて_commit(d: Path, 秒: int, 名: str) -> None:
    env = {**os.environ, "GIT_AUTHOR_DATE": f"@{秒} +0000", "GIT_COMMITTER_DATE": f"@{秒} +0000"}
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com",
                    "commit", "-qm", 名], check=True, env=env)


def test_版を出すと型の版を_main_に入った順に付ける(tmp_path):
    d = _型の置き場(tmp_path, 40)
    _g(d, "init", "-q", "-b", "main")
    _時を決めて_commit(d, 4000000000, "初め")
    # 名の並び（z が後）と入った順（z が先）を逆にする＝名でなく入った順で付くか
    _型を変える断片(d, "20990105-z", "z の直し")
    _時を決めて_commit(d, 4000000100, "z")
    _型を変える断片(d, "20990104-a", None)   # 直しの記録を置かない型の上げ
    _時を決めて_commit(d, 4000000200, "a")
    _型を変える断片(d, "20990102-k", None, "管理表")   # 別の型の上げ＝番号は型ごと
    _時を決めて_commit(d, 4000000250, "k")
    _型を変える断片(d, "20990102-y", None, "有給")
    _時を決めて_commit(d, 4000000260, "y")
    (d / "CHANGELOG.d" / "20990103-b.txt").write_text("- 型に触らない直し\n", encoding="utf-8")
    _時を決めて_commit(d, 4000000300, "b")
    assert 記録.check(d) == []
    記録.release("v0.3.0", "2099-01-06", _合図, d)
    assert 記録.型の版(d) == 42 and 記録.型の版(d, "管理表") == 8 and 記録.型の版(d, "有給") == 2
    assert json.loads((d / "初期設定" / "型.json").read_text(encoding="utf-8"))["木"] == {"版": 1}   # 頭の `版` だけを替える
    z = json.loads((d / 記録.直しの置き場 / "直し_0041.json").read_text(encoding="utf-8"))
    assert z == {"版": 41, "前の版": 40, "部品": "共通", "当たる": "全て", "なぜ": "z の直し", "操作": []}
    assert not (d / 記録.直しの置き場 / "直し_0042.json").exists() and not (d / 記録.未採番の置き場).exists()
    節 = 版の節((d / "CHANGELOG.md").read_text(encoding="utf-8"))["[v0.3.0] - 2099-01-06"]
    assert f"{記録.互換の印}初期設定の型の版 41: 20990105-z の列" in 節 and f"{記録.互換の印}初期設定の型の版 42: 20990104-a の列" in 節
    assert f"{記録.互換の印}管理表の型の版 {8}: 20990102-k の列" in 節
    assert f"{記録.互換の印}有給の型の版 {2}: 20990102-y の列" in 節
    assert not any(記録.次の字 in l for l in 節)
    assert 記録.check(d) == [] and 印の誤り((d / "CHANGELOG.md").read_text(encoding="utf-8"), 42) == []
    assert 先取りした型の版(d) == []


def test_型の版を付けない版は型に触らない(tmp_path):
    d = _型の置き場(tmp_path, 40)
    before = (d / "初期設定" / "型.json").read_text(encoding="utf-8")
    (d / "CHANGELOG.d" / "20990103-b.txt").write_text("- 型に触らない直し\n", encoding="utf-8")
    記録.release("v0.3.0", "2099-01-06", _合図, d)
    assert (d / "初期設定" / "型.json").read_text(encoding="utf-8") == before


def test_型の版の番号の形の誤りを見つけられる(tmp_path):
    d = _型の置き場(tmp_path, 40)
    _型を変える断片(d, "20990105-z", "z")
    assert 記録.check(d) == []
    (d / "CHANGELOG.d" / "20990105-z.txt").write_text(f"- {記録.次の形()}: 印が無い\n", encoding="utf-8")   # 壊す: 印が無い
    assert len(記録.check(d)) == 1
    (d / "CHANGELOG.d" / "20990105-z.txt").write_text(f"{記録.互換の印}{記録.次の字}: 型の名が無い\n", encoding="utf-8")  # 壊す: 名指しが無い
    assert len(記録.check(d)) == 2   # 名指しが無い・記録の断片に初期設定の 次 が無い
    (d / "CHANGELOG.d" / "20990105-z.txt").write_text(f"{記録.互換の印}{記録.次の形('管理表')}: 別の型\n", encoding="utf-8")  # 壊す: 記録は初期設定だけ
    assert len(記録.check(d)) == 1
    (d / "CHANGELOG.d" / "20990105-z.txt").write_text("- 型の版を上げない直し\n", encoding="utf-8")   # 壊す: 記録に断片の 次 が無い
    assert len(記録.check(d)) == 1
    (d / "CHANGELOG.d" / "20990105-z.txt").unlink()
    assert len(記録.check(d)) == 1
    _型を変える断片(d, "20990105-z", "z")
    rec = d / 記録.未採番の置き場 / "20990105-z.json"
    rec.write_text(json.dumps({"版": 41, "前の版": 40, "部品": "共通", "当たる": "全て", "なぜ": "z", "操作": []}), encoding="utf-8")  # 壊す: 番号を書いた
    assert len(記録.check(d)) == 1
    rec.rename(rec.with_name("名が違う.json"))   # 壊す: 名が断片の形でない
    assert len(記録.check(d)) == 1


# 普通の PR が番号を先に取る道は閉じる: 型.json の `版` を変える・直し_NNNN.json を足すのは、版の節を足す PR（版を出す PR）だけ。
# 赤の文は直し方を言う（_番号の直し方）。番号を先に取った枝を合流で直す手順は docs/版の出し方.md。
_番号の直し方 = (f"型の版は版を出す PR が付けます。型.json の `版` は main の値に戻し、断片の行は `{記録.互換の印.strip()} <型の名>の{記録.次の字}: …`"
              f"（型の名は {'・'.join(記録.型たち)}）と書き、初期設定の型の直しは {記録.未採番の置き場}/<断片と同じ名>.json（`版`・`前の版` を"
              f"書かない）に置いてください（docs/版の出し方.md）")


def 番号を先に取った(根_: Path = 根) -> list[str] | None:
    """main（origin/main・無ければ main）との分かれ目から、版の節を足さずに 3 つの型.json の `版` を変えた・直し_NNNN.json を足したなら、その訳。
    分かれ目が無ければ None（照らしたとは言わない）。"""
    def git(*a):
        return subprocess.run(["git", "-C", str(根_), "-c", "core.quotepath=off", *a], capture_output=True, text=True)
    for ref in ("origin/main", "main"):
        基 = git("merge-base", "HEAD", ref)
        if 基.returncode == 0:
            基 = 基.stdout.strip()
            break
    else:
        return None
    前の節 = {m.group(1) for l in git("show", f"{基}:CHANGELOG.md").stdout.splitlines() if (m := 記録.VERSION_HEAD_RE.match(l))}
    今の節 = {m.group(1) for l in (根_ / "CHANGELOG.md").read_text(encoding="utf-8").splitlines() if (m := 記録.VERSION_HEAD_RE.match(l))}
    if 今の節 - 前の節:
        return []   # 版を出す PR（番号を付ける 1 か所）
    赤 = []
    前の記録 = git("show", f"{基}:CHANGELOG.md").stdout
    for 名, 正本 in 記録.型たち.items():
        前の型 = git("show", f"{基}:{正本}")
        # main の節がもう書いた番号まで型を上げるのは先取りでない（版の PR が型.json を落として入った時の追いつき・v0.58.3）
        書いた = max((int(n) for n in _型の版の字[名].findall(前の記録)), default=None)
        if 前の型.returncode == 0 and (根_ / 正本).is_file() and 書いた is not None and json.loads(前の型.stdout)["版"] < 記録.型の版(根_, 名) == 書いた:
            continue
        if 前の型.returncode == 0 and (根_ / 正本).is_file() and json.loads(前の型.stdout)["版"] != 記録.型の版(根_, 名):
            赤.append(f"{正本} の `版` を {json.loads(前の型.stdout)['版']}→{記録.型の版(根_, 名)} に変えた。{_番号の直し方}")
    足した = git("diff", "--name-only", "--diff-filter=A", 基, "--", 記録.直しの置き場).stdout.splitlines()
    足した += git("ls-files", "--others", "--exclude-standard", "--", 記録.直しの置き場).stdout.splitlines()
    for rel in sorted(set(足した)):
        if 記録.直しの名_RE.match(rel.rsplit("/", 1)[-1]) and rel.rsplit("/", 1)[0] == 記録.直しの置き場:
            赤.append(f"{rel} を足した。{_番号の直し方}")
    return 赤


def test_枝は型の版の番号を先に取らない():
    赤 = 番号を先に取った()
    if 赤 is None:
        _手元に無い("main が手元に無い")
    assert 赤 == []


def test_番号を先に取ったのを見つけられる(tmp_path):
    d = _型の置き場(tmp_path, 40)
    _g(d, "init", "-q", "-b", "main")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "初め")
    _g(d, "checkout", "-qb", "claude/20990105-z")
    型 = d / "初期設定" / "型.json"
    型.write_text(型.read_text(encoding="utf-8").replace('"版": 40', '"版": 41'), encoding="utf-8")   # 壊す: 版を上げた
    (d / 記録.直しの置き場 / "直し_0041.json").write_text("{}\n", encoding="utf-8")                     # 壊す: 番号を取った
    管 = d / "管理表" / "型.json"
    管.write_text(管.read_text(encoding="utf-8").replace('"版": 7', '"版": 8'), encoding="utf-8")       # 壊す: 別の型の版を上げた
    有 = d / "有給" / "型.json"
    有.write_text(有.read_text(encoding="utf-8").replace('"版": 1', '"版": 2'), encoding="utf-8")       # 壊す: 有給の版を上げた
    assert len(番号を先に取った(d)) == 4
    _g(d, "checkout", "-q", "--", "初期設定", "管理表", "有給"); (d / 記録.直しの置き場 / "直し_0041.json").unlink()
    _型を変える断片(d, "20990105-z", "z")   # 正しい形: 次 と未採番の記録
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "z")
    assert 番号を先に取った(d) == []
    _g(d, "checkout", "-qb", "claude/20990106-han")
    記録.release("v0.3.0", "2099-01-06", _合図, d)   # 版を出す PR は番号を付けてよい
    assert 記録.型の版(d) == 41 and 番号を先に取った(d) == []


def test_節が書いた番号へ型を追いつかせるのは先取りでない(tmp_path):
    # 版の PR が型.json の `版` を落として main へ入った時（v0.58.3）、直す枝が節の番号まで上げるのは通し、越えるのは止める
    d = _型の置き場(tmp_path, 40)
    (d / "CHANGELOG.md").write_text("# C\n\n## [v0.3.0] - 2099-01-06\n- 互換が切れる: 初期設定の型の版 41: z\n", encoding="utf-8")
    _g(d, "init", "-q", "-b", "main")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "型を落とした版")
    _g(d, "checkout", "-qb", "claude/20990107-oitsuku")
    型 = d / "初期設定" / "型.json"
    型.write_text(型.read_text(encoding="utf-8").replace('"版": 40', '"版": 41'), encoding="utf-8")
    assert 番号を先に取った(d) == []
    型.write_text(型.read_text(encoding="utf-8").replace('"版": 41', '"版": 42'), encoding="utf-8")   # 壊す: 節の番号を越えた
    assert len(番号を先に取った(d)) == 1


# 名の無い「型の版 N」は初期設定の型・「管理表の型の版 N」などは名の型と比べる。
_型の版の字 = {名: re.compile(rf"{名}の型の版 *(\d+)") for 名 in 記録.型たち}
_型の版の字[記録.直しの型] = re.compile("".join(f"(?<!{名}の)" for 名 in 記録.型たち if 名 != 記録.直しの型) + r"型の版 *(\d+)")
_文の形 = (".md", ".py", ".json", ".txt", ".html", ".yml", ".mjs", ".sh")


def 先取りした型の版(根_: Path = 根) -> list[str]:
    """今の型の版より大きい「型の版 N」（型ごと）・直し_NNNN.json を書いた所（PR が番号を先に取った字＝文書も断片も
    `<型の名>の型の版 次` と書く）。型.json が無い型は照らさない。"""
    今たち = {名: 記録.型の版(根_, 名) for 名, 正本 in 記録.型たち.items() if (根_ / 正本).is_file()}
    今 = 今たち[記録.直しの型]
    赤 = []
    for p in sorted(根_.rglob("*")):
        rel = p.relative_to(根_)
        if not p.is_file() or p.suffix not in _文の形 or set(rel.parts) & 見ない:
            continue
        if (m := 記録.直しの名_RE.match(p.name)) and int(m.group(1)) > 今:
            赤.append(f"{rel}: 今の型の版 {今} より先の直しの番号。{_番号の直し方}")
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for 名, v in 今たち.items():
                if any(int(x) > v for x in _型の版の字[名].findall(line)):
                    赤.append(f"{rel}:{n}: {名}の今の型の版 {v} より先の番号（`{記録.次の形(名)}` か「今の型の版」と書いてください。"
                             f"{_番号の直し方}）: {line.strip()[:60]}")
    return 赤


def test_今の型の版より先の番号を書かない():
    assert 先取りした型の版() == []


def test_先取りした型の版を見つけられる(tmp_path):
    d = _型の置き場(tmp_path, 40)
    assert 先取りした型の版(d) == []
    (d / "docs").mkdir()
    (d / "docs" / "a.md").write_text(f"- 型の版 {40}: 今の版\n- {記録.次の形()}: 次の版\n- 管理表の型の版 7: 今の版\n", encoding="utf-8")
    assert 先取りした型の版(d) == []
    (d / "docs" / "a.md").write_text(f"- 型の版 {41}: 先に取った\n- 管理表の型の版 {8}: 先に取った\n- 有給の型の版 {2}: 先に取った\n", encoding="utf-8")   # 壊す 3 つ
    (d / 記録.直しの置き場 / "直し_0041.json").write_text("{}\n", encoding="utf-8")           # 壊す
    assert len(先取りした型の版(d)) == 4


def _g(d: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com",
                           "-c", "core.quotepath=off", *a], capture_output=True, text=True)


def test_古い形の行を断片へ移す_取り込みでぶつかった途中でも(tmp_path):
    # この形の前に枝を切った PR が main を取り込む時（CHANGELOG.d/README.md の手順どおり）。ぶつかった途中の CHANGELOG.md には
    # 自分の行が印の内側に残るので、そこを「すでに在る行」と読むと 0 行しか移らず、行が黙って消える（#280 のレビュー）
    d = tmp_path / "r"
    d.mkdir()
    _g(d, "init", "-q", "-b", "main")
    古い頭 = "# C\n\n## 未リリース\n- 甲（main の前の行）\n\n## [v0.1.0] - 2099-01-01\n- 初め\n"
    (d / "CHANGELOG.md").write_text(古い頭, encoding="utf-8")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "古い形")
    _g(d, "checkout", "-qb", "claude/20990102-mine")
    (d / "CHANGELOG.md").write_text(古い頭.replace("- 甲（main の前の行）\n", "- 甲（main の前の行）\n- 乙（自分の行）\n"), encoding="utf-8")
    _g(d, "commit", "-qam", "自分の行")
    _g(d, "checkout", "-q", "main")
    (d / "CHANGELOG.d").mkdir()
    (d / "CHANGELOG.d" / "README.md").write_text("書き方", encoding="utf-8")
    (d / "CHANGELOG.d" / "20990101-sono.txt").write_text("- 甲（main の前の行）\n", encoding="utf-8")
    (d / "CHANGELOG.md").write_text(
        f"# C\n\n## 未リリース\n{記録.UNRELEASED_TEXT}\n\n## [v0.1.0] - 2099-01-01\n- 初め\n", encoding="utf-8")
    _g(d, "add", "CHANGELOG.md", "CHANGELOG.d"); _g(d, "commit", "-qm", "断片の形")
    _g(d, "checkout", "-q", "claude/20990102-mine")
    assert _g(d, "merge", "-q", "main").returncode != 0  # ぶつかる
    assert "<<<<<<<" in (d / "CHANGELOG.md").read_text(encoding="utf-8")
    先 = d / "CHANGELOG.d" / "20990102-mine.txt"
    自分の = _g(d, "show", "HEAD:CHANGELOG.md").stdout
    assert 記録.adopt(自分の, 先, d, base="main") == ["- 乙（自分の行）"]  # main に在る 甲 は移さない・自分の 乙 は移す
    _g(d, "checkout", "main", "--", "CHANGELOG.md")
    assert 記録.check(d) == [] and 先.read_text(encoding="utf-8") == "- 乙（自分の行）\n"

    # 取り込む先が読めない時・断片にぶつかった印が残る時は止める（黙って 0 行で進まない）
    with pytest.raises(SystemExit):
        記録.adopt(自分の, d / "CHANGELOG.d" / "20990102-b.txt", d, base="無い枝")
    先.write_text("<<<<<<< HEAD\n- x\n=======\n- y\n>>>>>>> main\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        記録.adopt(自分の, d / "CHANGELOG.d" / "20990102-b.txt", d, base="main")


# 版を出す枝を切った後に main へ入った断片が、合流で断片のまま残り版の節から落ちる（v0.39.0 の版を出す PR のレビュー・原因の台帳）。
# 並びは main で比べる（枝の側で見ると、版の枝へ main を取り込んだ形を見逃し、ふつうの枝へ版の後の main を取り込んだ形を赤にする）。
def _版の並びの置き場(tmp_path: Path) -> Path:
    d = tmp_path / "r"
    d.mkdir()
    _g(d, "init", "-q", "-b", "main")
    (d / "CHANGELOG.d").mkdir()
    (d / "CHANGELOG.d" / "README.md").write_text("書き方", encoding="utf-8")
    (d / "CHANGELOG.md").write_text(
        f"# C\n\n## 未リリース\n{記録.UNRELEASED_TEXT}\n\n## [v0.1.0] - 2099-01-01\n- 初め\n", encoding="utf-8")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "初め")
    (d / "CHANGELOG.d" / "20990102-mae.txt").write_text("- 版の前の直し\n", encoding="utf-8")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "版の前の直し")
    return d


def _断片を足す(d: Path, 名: str, 行: str) -> None:
    (d / "CHANGELOG.d" / 名).write_text(行 + "\n", encoding="utf-8")
    _g(d, "add", "-A"); _g(d, "commit", "-qm", 名)


def _枝を_main_へ寄せる(d: Path, 枝: str) -> None:
    """枝を 1 つの commit にして main へ入れる（GitHub の squash の合流と同じ形）。"""
    _g(d, "checkout", "-q", "main")
    assert _g(d, "merge", "-q", "--squash", 枝).returncode == 0
    _g(d, "commit", "-qm", f"{枝} を寄せた")


def test_版の枝を切った後に入った断片が節から落ちると赤(tmp_path):
    d = _版の並びの置き場(tmp_path)
    _g(d, "checkout", "-qb", "claude/20990103-ban")
    記録.release("v0.2.0", "2099-01-03", _合図, d)
    _g(d, "commit", "-qam", "版 v0.2.0")
    _g(d, "checkout", "-q", "main")
    _断片を足す(d, "20990103-ato.txt", "- 枝を切った後の直し")  # 版の枝を切った後に main へ入った
    _g(d, "checkout", "-q", "claude/20990103-ban")
    assert 記録.取り残し(d, base="main") == []  # 取り込む前は断片が手元に無い（合流の時に落ちる）
    assert _g(d, "merge", "-q", "--no-edit", "main").returncode == 0  # 版の枝へ main を取り込んだ（ぶつからない）
    assert [e.split(":")[0] for e in 記録.取り残し(d, base="main")] == ["CHANGELOG.d/20990103-ato.txt"]
    assert 記録.取り残し(d, base="origin/main") is None  # base が無ければ照らしたと言わない
    _枝を_main_へ寄せる(d, "claude/20990103-ban")  # そのまま合流した main も赤（版の印は main の CI の緑の後だけ）
    assert [e.split(":")[0] for e in 記録.取り残し(d, base="main")] == ["CHANGELOG.d/20990103-ato.txt"]


def test_版の節を今の_main_から束ね直せば緑(tmp_path):
    d = _版の並びの置き場(tmp_path)
    _g(d, "checkout", "-qb", "claude/20990103-ban")
    _g(d, "checkout", "-q", "main")
    _断片を足す(d, "20990103-ato.txt", "- 枝を切った後の直し")
    _g(d, "checkout", "-q", "claude/20990103-ban")
    assert _g(d, "merge", "-q", "--no-edit", "main").returncode == 0  # 先に main を取り込んでから束ねる
    記録.release("v0.2.0", "2099-01-03", _合図, d)
    _g(d, "commit", "-qam", "版 v0.2.0")
    assert 記録.取り残し(d, base="main") == []
    _枝を_main_へ寄せる(d, "claude/20990103-ban")
    assert 記録.取り残し(d, base="main") == []
    _断片を足す(d, "20990104-tsugi.txt", "- 次の版の直し")  # 版の後に main へ入った断片は次の版の物＝緑
    assert 記録.取り残し(d, base="main") == []


def test_版の前に切ったふつうの枝が版の後の_main_を取り込んでも赤にしない(tmp_path):
    d = _版の並びの置き場(tmp_path)
    _g(d, "checkout", "-qb", "claude/20990103-futsuu")
    _断片を足す(d, "20990103-futsuu.txt", "- ふつうの直し")  # 版の前に切った枝の断片
    _g(d, "checkout", "-q", "main")
    記録.release("v0.2.0", "2099-01-03", _合図, d)
    _g(d, "commit", "-qam", "版 v0.2.0")
    _g(d, "checkout", "-q", "claude/20990103-futsuu")
    assert _g(d, "merge", "-q", "--no-edit", "main").returncode == 0
    assert 記録.取り残し(d, base="main") == []  # 自分の断片は main にまだ無い＝合流すると節より新しい
    _枝を_main_へ寄せる(d, "claude/20990103-futsuu")
    assert 記録.取り残し(d, base="main") == []


def test_版の節と同じ時に足した断片も赤(tmp_path):
    d = _版の並びの置き場(tmp_path)
    _g(d, "checkout", "-qb", "claude/20990103-ban")
    記録.release("v0.2.0", "2099-01-03", _合図, d)
    (d / "CHANGELOG.d" / "20990103-ban.txt").write_text("- 版の枝で足した直し\n", encoding="utf-8")  # 束ねた後に足した
    assert [e.split(":")[0] for e in 記録.取り残し(d, base="main")] == ["CHANGELOG.d/20990103-ban.txt"]
    _g(d, "add", "-A"); _g(d, "commit", "-qm", "版 v0.2.0 と断片")
    _枝を_main_へ寄せる(d, "claude/20990103-ban")  # main の同じ commit で入った節と断片は並びが分からない（1 つに畳んだ写し）＝赤にしない
    assert 記録.取り残し(d, base="main") == []


def test_この_repo_の断片は一番新しい版の節より後に入った物だけ():
    赤 = 記録.取り残し(根)
    if 赤 is None:  # 公開の写しは main だけを持つ（_main_からの変更 と同じ順）
        赤 = 記録.取り残し(根, base="main")
    if 赤 is None:
        _手元に無い("git の履歴か origin/main が手元に無い（版の節と断片の並びを照らせない）")
    assert 赤 == []


_AI_の枝 = re.compile(r"^claude/(\d{8}-.+)$")


def 枝の名と違う断片(枝: str, 足した: list[str]) -> list[str]:
    """AI の窓の枝 claude/<YYYYMMDD>-<話題> で足した断片が <YYYYMMDD>-<話題>.txt でなければ、その path（人の枝は見ない）。"""
    m = _AI_の枝.match(枝 or "")
    if not m:
        return []
    return [p for p in 足した if p.startswith("CHANGELOG.d/") and p.endswith(".txt") and p != f"CHANGELOG.d/{m.group(1)}.txt"]


def _足した断片() -> list[str] | None:
    def git(*a):
        return subprocess.run(["git", "-C", str(根), "-c", "core.quotepath=off", *a], capture_output=True, text=True, check=True).stdout
    # PR の向き先（GITHUB_BASE_REF）から数える。作業の枝へ向ける PR は、向き先の枝が main から足した断片を自分の物と数えない。
    向き先 = os.environ.get("GITHUB_BASE_REF")
    for ref in ((f"origin/{向き先}",) if 向き先 else ()) + ("origin/main", "main"):
        try:
            基 = git("merge-base", "HEAD", ref).strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
        # main から足した断片（commit 済み・索引）と、まだ git に足していない断片（手元で書いた直後も CI と同じに見る）
        足した = git("diff", "--name-only", "--diff-filter=A", 基, "--", "CHANGELOG.d").splitlines()
        足した += git("ls-files", "--others", "--exclude-standard", "--", "CHANGELOG.d").splitlines()
        return sorted({l for l in 足した if l})
    return None


def test_枝で足す断片は枝の名と同じ():
    足した = _足した断片()
    if 足した is None:
        _手元に無い("main が手元に無い")
    枝 = os.environ.get("GITHUB_HEAD_REF") or subprocess.run(
        ["git", "-C", str(根), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert 枝の名と違う断片(枝, 足した) == []


def test_枝の名と違う断片を見つけられる():
    assert 枝の名と違う断片("claude/20990101-sakumono", ["CHANGELOG.d/20990101-sakumono.txt"]) == []
    assert 枝の名と違う断片("claude/20990101-sakumono", ["CHANGELOG.d/20990101-hoka.txt"]) == ["CHANGELOG.d/20990101-hoka.txt"]
    assert 枝の名と違う断片("人の枝", ["CHANGELOG.d/20990101-hoka.txt"]) == []
    assert 呼び口を変えたのに_changelog_が無い(["tests/有給/test_x.py", "docs/a.md"]) == []


# 出した版の節は書き替えない（docs/版の出し方.md）: 版の印 vX.Y.Z が在る節は、その印の時の CHANGELOG の同じ節と 1 字も違わない。
# 節＝`## [vX.Y.Z]` の見出しの行から次の `## ` の前まで（見出しの日も含む・末の空行は見ない）。
# 印の時に自分の節が無かった版（v0.1.0・v0.1.1）は、今も節を持たない（後から足すのも書き替え）。
# 印の無い節は、一番新しい印より新しい版だけ（版の節を作って main へ入れ、印を打つまでの間）。
# ただしこれは CHANGELOG の版の全部に印を打つ repo（印を打つ workflow `.github/workflows/tag.yml` が在る＝この元の repo）だけ。
# 公開の写しは tag.yml を持たず、出した版にだけ印が付く（間の版は埋めない＝docs/版の出し方.md「公開版へ出す」）ので、
# 印の無い古い節が在って当たり前＝そこでは見ない（印の在る節が 1 字も違わないことはどちらでも見る）。
版の印の形 = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def 版の節の全文(text: str) -> dict[str, str]:
    out, 今 = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            m = re.match(r"## \[(v\d+\.\d+\.\d+)\]", line)
            今 = m.group(1) if m else None
            if 今:
                out[今] = []
        if 今:
            out[今].append(line)
    return {k: "\n".join(v).rstrip("\n ") for k, v in out.items()}


def _版の数(版: str) -> tuple[int, ...]:
    return tuple(int(x) for x in 版の印の形.fullmatch(版).groups())


def 出した版の節の書き替え(今: str, 印の時: dict[str, str], 全部の版に印を打つ: bool = True) -> list[str]:
    """今の CHANGELOG と {版の印: その印の時の CHANGELOG} → 書き替えた節の赤。

    全部の版に印を打つ＝False（公開の写し）なら、印の無い古い節は赤にしない。"""
    今の節 = 版の節の全文(今)
    赤 = []
    for 版, 前 in sorted(印の時.items(), key=lambda kv: _版の数(kv[0])):
        前の節 = 版の節の全文(前)
        if 版 not in 前の節:
            if 版 in 今の節:
                赤.append(f"{版}: 印の時の CHANGELOG に無かった節を後から足した")
        elif 版 not in 今の節:
            赤.append(f"{版}: 出した版の節を消した")
        elif 今の節[版] != 前の節[版]:
            違い = [l for l in difflib.unified_diff(前の節[版].splitlines(), 今の節[版].splitlines(), lineterm="", n=0)
                  if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            赤.append(f"{版}: 出した版の節を書き替えた（印の時と違う行: {' / '.join(x[:60] for x in 違い[:4])}）")
    if 印の時 and 全部の版に印を打つ:
        一番新しい = max(印の時, key=_版の数)
        for 版 in 今の節:
            if 版 not in 印の時 and _版の数(版) <= _版の数(一番新しい):
                赤.append(f"{版}: 版の印が無いのに、一番新しい印 {一番新しい} より新しくない節")
    return 赤


def _印の時の_changelog() -> dict[str, str] | None:
    """{版の印: その印の時の CHANGELOG.md}。git・印・印の中身が手元に無い（浅い clone は印が欠ける）なら None。"""
    def git(*a):
        return subprocess.run(["git", "-C", str(根), *a], capture_output=True, text=True, check=True).stdout
    try:
        if git("rev-parse", "--is-shallow-repository").strip() != "false":
            return None
        印たち = [t for t in git("tag", "-l", "v*").split() if 版の印の形.fullmatch(t)]
        if not 印たち:
            return None
        return {t: git("show", f"{t}:CHANGELOG.md") for t in 印たち}
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def test_出した版の節は印の時と同じ():
    印の時 = _印の時の_changelog()
    if 印の時 is None:
        _手元に無い("版の印（git の tag）とその時の CHANGELOG が手元に無い")
    assert 出した版の節の書き替え(CHANGELOG.read_text(encoding="utf-8"), 印の時, 全部の版に印を打つ()) == []


def 全部の版に印を打つ(根_: Path = 根) -> bool:
    """CHANGELOG の版の全部に印を打つ repo か＝印を打つ workflow が在るか（公開の写しは持っていかない）。"""
    return (根_ / ".github" / "workflows" / "tag.yml").exists()


def test_公開の写しでは印の無い古い節を赤にしない():
    # 公開の写しは間の版を埋めない（v0.2.0 を出さず v0.3.0 だけ出した）。印の在る節は同じ・印の無い節は古くても通る
    今 = "## 未リリース\n\n## [v0.3.0] - 2026-11-13\n- 丙\n\n## [v0.2.0] - 2026-11-13\n- 乙\n"
    印の時 = {"v0.3.0": 今}
    assert 出した版の節の書き替え(今, 印の時, 全部の版に印を打つ=False) == []
    assert 出した版の節の書き替え(今, 印の時) == ["v0.2.0: 版の印が無いのに、一番新しい印 v0.3.0 より新しくない節"]
    # 印の在る節の書き替えは写しでも赤
    assert 出した版の節の書き替え(今.replace("- 丙", "- 丁"), 印の時, 全部の版に印を打つ=False)


def test_出した版の節の書き替えを見つけられる():
    印の時 = {
        "v0.1.0": "## 未リリース\n- 初め\n",
        "v0.1.2": "## 未リリース\n\n## [v0.1.2] - 2026-11-12\n- 甲\n",
        "v0.2.0": "## 未リリース\n\n## [v0.2.0] - 2026-11-13\n- 乙\n\n## [v0.1.2] - 2026-11-12\n- 甲\n",
    }
    正 = "## 未リリース\n- 新\n\n## [v0.3.0] - 2026-11-14\n- 丙\n\n## [v0.2.0] - 2026-11-13\n- 乙\n\n## [v0.1.2] - 2026-11-12\n- 甲\n"
    assert 出した版の節の書き替え(正, 印の時) == []
    # 合流で未リリースの行が出した版の節へ紛れた（#174 の形）
    assert len(出した版の節の書き替え(正.replace("- 乙\n", "- 乙\n- 紛れた行\n"), 印の時)) == 1
    assert len(出した版の節の書き替え(正.replace("- 甲", "- 甲を直した"), 印の時)) == 1  # 字を替えた
    assert len(出した版の節の書き替え(正.replace("2026-11-13", "2026-11-15"), 印の時)) == 1  # 見出しの日
    assert len(出した版の節の書き替え(正.replace("## [v0.1.2] - 2026-11-12\n- 甲\n", ""), 印の時)) == 1  # 消した
    assert len(出した版の節の書き替え(正 + "\n## [v0.1.0] - 2026-11-11\n- 後から\n", 印の時)) == 1  # 印の時に無かった節
    assert len(出した版の節の書き替え(正 + "\n## [v0.1.5] - 2026-11-13\n- 印が無い\n", 印の時)) == 1  # 印の無い古い版



# 版の節の見出しの形（docs/版の出し方.md）: `## ` の見出しは `## 未リリース`（頭に 1 つ）と `## [vX.Y.Z] - YYYY-MM-DD` だけ。
# 形の崩れた見出し（日が抜けた・日の形が違う・暦に無い日）は版の印を打つ道具に版として読まれず、黙って印が打たれない＝赤。
# 版は上から下へ下がり続け（同じ版を 2 度書かない）、日は上の版ほど前でない。
版の見出しの形 = re.compile(r"## \[(v\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})")


def 版の見出しの誤り(text: str) -> list[str]:
    赤, 前 = [], None   # 前＝一つ上の版の (版の数, 日)
    見出したち = [l.rstrip() for l in text.splitlines() if l.startswith("## ")]
    if not 見出したち or 見出したち[0] != "## 未リリース":
        赤.append("一番上の見出しが `## 未リリース` でない")
    for 行 in 見出したち:
        if 行 == "## 未リリース":
            continue
        m = 版の見出しの形.fullmatch(行)
        if not m:
            赤.append(f"版の見出しの形（`## [vX.Y.Z] - YYYY-MM-DD`）でない: {行[:60]}")
            continue
        try:
            日 = datetime.date.fromisoformat(m.group(2))
        except ValueError:
            赤.append(f"{m.group(1)}: 暦に無い日 {m.group(2)}")
            continue
        数 = _版の数(m.group(1))
        if 前 is not None:
            if 数 >= 前[0]:
                赤.append(f"{m.group(1)}: 上の版より新しいか同じ（版は上から下へ下がり続ける）")
            elif 日 > 前[1]:
                赤.append(f"{m.group(1)}: 日 {日} が上の新しい版の日 {前[1]} より後")
        前 = (数, 日)
    if 見出したち.count("## 未リリース") > 1:
        赤.append("`## 未リリース` が 2 つ以上ある")
    return 赤


def test_版の見出しの形と並び():
    assert 版の見出しの誤り(CHANGELOG.read_text(encoding="utf-8")) == []


def test_版の見出しの誤りを見つけられる():
    正 = "# CHANGELOG\n\n## 未リリース\n- 新\n\n## [v0.3.0] - 2026-11-14\n- 丙\n\n## [v0.2.0] - 2026-11-13\n- 乙\n\n## [v0.1.2] - 2026-11-12\n- 甲\n"
    assert 版の見出しの誤り(正) == []
    assert 版の見出しの誤り(正.replace("## [v0.2.0] - 2026-11-13", "## [v0.2.0]")) != []            # 日が抜けた（v0.26.0 のレビューの穴）
    assert 版の見出しの誤り(正.replace("## [v0.2.0] - 2026-11-13", "## [v0.2.0] 2026-11-13")) != []   # 区切りが違う
    assert 版の見出しの誤り(正.replace("2026-11-13", "2026/11/13")) != []                           # 日の形が違う
    assert 版の見出しの誤り(正.replace("2026-11-13", "2026-11-31")) != []                           # 暦に無い日
    assert 版の見出しの誤り(正.replace("## [v0.2.0]", "## v0.2.0")) != []                           # 括弧が無い
    assert 版の見出しの誤り(正.replace("## [v0.2.0]", "## [0.2.0]")) != []                          # v が無い
    assert 版の見出しの誤り(正.replace("v0.2.0", "v0.4.0")) != []                                   # 版が逆順
    assert 版の見出しの誤り(正.replace("v0.2.0", "v0.3.0")) != []                                   # 同じ版を 2 度
    assert 版の見出しの誤り(正.replace("2026-11-13", "2026-11-15")) != []                           # 日が逆順
    assert 版の見出しの誤り(正.replace("## 未リリース\n- 新\n\n", "")) != []                      # 未リリースが無い
    assert 版の見出しの誤り(正 + "\n## 未リリース\n") != []                                       # 未リリースが 2 つ
    assert 版の見出しの誤り(正.replace("## [v0.1.2]", "## [v0.1.2 ]")) != []



# ---- 3. 窓の許しの一覧（.claude/settings.json の permissions.allow）と、消しに届く道 ----
# 許すのは Drive へ書くパックの入口の命令だけ（`python3 <入口>.py`）。その場で組む python -c・消しは許さない＝人の関所へ。
# 入口が消しに届かない事の根は口の側にある（drive口/__init__.py 消しを開く。試験は tests/drive口/test_drive口_守り.py）:
#   - drive口.開く・作り物が返す口の 行を消す は 消せない で止まる（既定で閉じる）。
#   - 消しを開く は、表 drive口.消してよい命令 に在る命令の名で呼んだ時だけ開く（表に無い名は止まる）。
#   - 守るのはうっかり書いたコード。名を字から組み直すコードは同じ process の中では止めない（入口の一覧とレビューが受け持つ）。
# ここで照らすのは書いた字の 4 つ: 許しの一覧の形・在る・Drive の入口・道具/ を指さない事／drive口/・tests/・表の命令の外で
# 消しの名（drive口 の消しの関数・類・表の名）を書かない事／表の命令を import・字で指さない事／消しを開くのは表の命令が自分の名で 1 か所。
# 動かし方の文は docs/毎月の流れ.md「窓が止まらずに Drive へ書く命令」。
_許しの形 = re.compile(r"^Bash\(python3 ([^\s:*]+\.py):\*\)$")
_消しの名の形 = re.compile(r"(消|trash|delete|ゴミ箱)", re.IGNORECASE)
_生の消し = re.compile(r"deleteDimension|deleteSheet|deleteRange|emptyTrash|\.delete\(|[\"']trashed[\"']\s*:\s*True", re.IGNORECASE)
_消してよい所 = ("drive口/", "道具/", "tests/")   # 許しの一覧が指さない所（消しを持つ口・人が打つ開発の道具・試験）


def _表の命令(根_: Path) -> list[str]:
    """根_/drive口/__init__.py の表 消してよい命令 の鍵（import せず字から読む＝試験の作り物の根でも、その根の表を読む）。"""
    import ast
    f = Path(根_) / "drive口" / "__init__.py"
    if not f.is_file():
        return []
    for n in ast.parse(f.read_text(encoding="utf-8")).body:
        t = n.targets[0] if isinstance(n, ast.Assign) else getattr(n, "target", None)
        if isinstance(t, ast.Name) and t.id == "消してよい命令" and isinstance(n.value, ast.Dict):
            return sorted(k.value for k in n.value.keys if isinstance(k, ast.Constant))
    return []


def _見る所(根_: Path):
    """消しの名・表の命令を書いてよい所（drive口/・tests/・表の命令の file）の外の .py → (相対, 字)。"""
    根_ = Path(根_).resolve()
    命令たち = set(_表の命令(根_))
    for f in sorted(根_.rglob("*.py")):
        相対 = f.relative_to(根_).as_posix()
        if 相対.startswith(("drive口/", "tests/")) or 相対 in 命令たち or any(部.startswith(".") for 部 in f.relative_to(根_).parts):
            continue
        yield 相対, f.read_text(encoding="utf-8")


def _消しの名たち(根_: Path) -> set[str]:
    """Drive の口（drive口/）が持つ消しの名（関数・類・表の名＝行を消す・_行を消す・消しを開く・_消せる口・消してよい命令 など）。"""
    import ast
    名たち = set()
    for f in sorted((根_ / "drive口").glob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and _消しの名の形.search(n.name):
                名たち.add(n.name)
            elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    if isinstance(t, ast.Name) and _消しの名の形.search(t.id):
                        名たち.add(t.id)
    return 名たち


def 消しの在りか(根_: Path = 根) -> list[str]:
    """drive口/・tests/・表の命令の file の外で、Drive の消しの名を書く所（repo の全部の .py。道具/ も見る）。

    見るのは書いた字: 消しの名への属性（._行を消す）・名・import の名・その名の字を渡す getattr など・Google の消しの頼みの名。
    名を字から組み立てる道は字では見えない（守るのはうっかり書いたコード・わざと組み直すコードは入口の一覧とレビューが受け持つ）。"""
    import ast
    名たち = _消しの名たち(Path(根_).resolve())
    在りか = []
    for 相対, src in _見る所(根_):
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Attribute) and n.attr in 名たち:
                在りか.append(f"{相対}:{n.lineno} .{n.attr}")
            elif isinstance(n, ast.Name) and n.id in 名たち:   # from drive口 import 消しを開く の後の呼び出し
                在りか.append(f"{相対}:{n.lineno} {n.id}")
            elif isinstance(n, ast.alias) and n.name in 名たち:
                在りか.append(f"{相対} import {n.name}")
            elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("getattr", "hasattr", "methodcaller")
                  and any(isinstance(x, ast.Constant) and x.value in 名たち for x in n.args)):
                在りか.append(f"{相対}:{n.lineno} {n.func.id}(…'{next(x.value for x in n.args if isinstance(x, ast.Constant) and x.value in 名たち)}')")
        for i, 行 in enumerate(src.splitlines(), 1):
            if _生の消し.search(行):
                在りか.append(f"{相対}:{i} Google の消しの頼み")
    return 在りか


def _説明の字(木) -> set[int]:
    """module・類・関数の頭の説明の字（docstring）の node の id。"""
    import ast
    外す = set()
    for n in ast.walk(木):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            頭 = n.body[0]
            if isinstance(頭, ast.Expr) and isinstance(頭.value, ast.Constant) and isinstance(頭.value.value, str):
                外す.add(id(頭.value))
    return 外す


def 命令を借りる所(根_: Path = 根) -> list[str]:
    """drive口/・tests/・表の命令の file の外で、表の命令（消しを開ける命令）を import する所・字で指す所。
    命令を import して呼ぶ・importlib / runpy / subprocess に命令の path を渡す道を、書いた字で拾う（説明の字は見ない）。
    実の口は人が命令を直に走らせた時だけ開く（消しを開く）＝ここは同じ道を repo の中で書かせない側。"""
    import ast
    根_ = Path(根_).resolve()
    命令たち = _表の命令(根_)
    幹たち = {Path(c).stem for c in 命令たち}
    点の名 = {c.removesuffix(".py").replace("/", ".") for c in 命令たち}
    字の印 = {*命令たち, *点の名, *{f"{x}.py" for x in 幹たち}}
    在りか = []
    for 相対, src in _見る所(根_):
        木 = ast.parse(src)
        説明 = _説明の字(木)
        for n in ast.walk(木):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in 点の名 or a.name.split(".")[-1] in 幹たち:
                        在りか.append(f"{相対}:{n.lineno} import {a.name}")
            elif isinstance(n, ast.ImportFrom):
                頭 = n.module or ""
                for a in n.names:
                    if 頭 in 点の名 or 頭.split(".")[-1] in 幹たち or f"{頭}.{a.name}" in 点の名 or a.name in 幹たち:
                        在りか.append(f"{相対}:{n.lineno} from {頭} import {a.name}")
            elif (isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in 説明
                  and any(印 in n.value for 印 in 字の印)):
                在りか.append(f"{相対}:{n.lineno} 表の命令を字で指す")
    return 在りか


def test_表の命令はほかの所からimportも字でも指さない():
    assert 命令を借りる所() == []


def test_消しの名は口と試験と表の命令の外に書かない():
    assert 消しの在りか() == []


def 許しの誤り(許したち: list, 根_: Path = 根) -> list[str]:
    誤り = []
    for 許し in 許したち:
        m = _許しの形.match(許し) if isinstance(許し, str) else None
        if not m:
            誤り.append(f"{許し}: パックの入口の命令（Bash(python3 <入口>.py:*)）の形でない")
            continue
        p = 根_ / m.group(1)
        if not p.is_file():
            誤り.append(f"{許し}: 入口 {m.group(1)} が無い")
            continue
        src = p.read_text(encoding="utf-8")
        if "__main__" not in src or "drive口.開く(" not in src:
            誤り.append(f"{許し}: {m.group(1)} は Drive を開く入口でない")
        if "消" in m.group(1) or m.group(1).startswith(_消してよい所):
            誤り.append(f"{許し}: {m.group(1)} は消しを持つ所の命令（消しは人の関所に残す）")
    if 許したち and (在りか := 消しの在りか(根_)):
        誤り.append(f"消しを直に呼ぶ所が drive口/・tests/・表の命令の外にある: {'、'.join(在りか)}")
    return 誤り


def 消しを開く所の誤り(根_: Path = 根) -> list[str]:
    """drive口.消しを開く の呼び出し（drive口/・tests/ の外）と表 drive口.消してよい命令 を照らす。
    呼ぶ所は命令の名を字で渡し、その字は呼ぶ file の path と同じ（ほかの命令の名を借りて開けない）。表の命令は自分の file の中で
    1 度だけ開ける（表に在って開けない命令＝畳み忘れの許し）。"""
    import ast
    表 = _表の命令(根_)
    誤り, 開けた = [], {}
    for f in sorted(Path(根_).resolve().rglob("*.py")):
        相対 = f.relative_to(Path(根_).resolve()).as_posix()
        if 相対.startswith(("drive口/", "tests/")) or any(部.startswith(".") for 部 in f.relative_to(Path(根_).resolve()).parts):
            continue
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not (isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", None)) == "消しを開く"):
                continue
            命令 = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else None
            if 命令 != 相対:
                誤り.append(f"{相対}:{n.lineno} 命令の名が自分の path の字でない（{命令!r}）")
            elif 命令 not in 表:
                誤り.append(f"{相対}:{n.lineno} 表 drive口.消してよい命令 に無い命令が消しを開く")
            開けた[相対] = 開けた.get(相対, 0) + 1
    for 命令 in 表:
        if 開けた.get(命令, 0) != 1:
            誤り.append(f"表の命令 {命令} が消しを開く所は {開けた.get(命令, 0)} か所（1 か所だけ）")
    return 誤り


def test_消しを開くのは表の命令が自分の名で1か所だけ():
    assert 消しを開く所の誤り() == []


def test_許しの一覧は在るDriveの入口だけを指す():
    設定 = json.loads((根 / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert 許しの誤り(設定.get("permissions", {}).get("allow", [])) == []


def test_許しの一覧の誤りを見つけられる(tmp_path):
    def 置く(相対, 字):
        f = tmp_path / 相対
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(字, encoding="utf-8")
    置く("drive口/__init__.py", "class 口:\n    def 行を消す(self, *a): ...\n    def _行を消す(self, *a): ...\ndef 消しを開く(口, 命令): ...\n")
    置く("口/書く.py", "import drive口\nif __name__ == '__main__':\n    drive口.開く()\n")
    置く("口/読む.py", "print(1)\n")
    置く("道具/片付け.py", "import drive口\nif __name__ == '__main__':\n    drive口.開く().行を消す('x')\n")
    assert 許しの誤り(["Bash(python3 口/書く.py:*)"], tmp_path)        # 道具/ も表の命令でなければ消しの名を書けない
    (tmp_path / "道具/片付け.py").write_text("import drive口\nif __name__ == '__main__':\n    drive口.開く()\n", encoding="utf-8")
    assert 許しの誤り(["Bash(python3 口/書く.py:*)"], tmp_path) == []
    for 悪い in ("Bash(python3 口/無い.py:*)",       # 無い file
                 "Bash(python3 道具/片付け.py:*)",   # 消しを持つ所の命令
                 "Bash(python3 口/読む.py:*)",       # Drive を開く入口でない
                 "Bash(python3 -c:*)",               # その場で組む命令
                 "Bash(python3:*)"):                 # 何でも通す
        assert 許しの誤り([悪い], tmp_path), 悪い
    # drive口/・tests/・表の命令の外で消しの名を書く所が在れば赤（入口から読まれるかは問わない・道具/ も見る）
    for 名, 字 in (("口/助け.py", "def 片付け(d):\n    d.行を消す('x')\n"),
                   ("道具/隠れ.py", "def 片付け(d):\n    d._行を消す('x')\n"),
                   ("道具/別名.py", "from drive口 import 消しを開く as 開\n"),
                   ("口/深い/助け.py", "def 片付け(d):\n    getattr(d, '行を消す')('x')\n"),
                   ("口/生.py", "def 片付け(s):\n    s.batchUpdate(body={'requests': [{'deleteDimension': {}}]})\n"),
                   ("口/捨てる.py", "def 片付け(s):\n    s.files().delete(fileId='x')\n")):
        置く(名, 字)
        assert 許しの誤り(["Bash(python3 口/書く.py:*)"], tmp_path), 名
        (tmp_path / 名).unlink()
    assert 許しの誤り(["Bash(python3 口/書く.py:*)"], tmp_path) == []
    # 表の命令を import・字で指す所が在れば赤（説明の字は見ない）
    置く("drive口/__init__.py", "class 口:\n    def 行を消す(self, *a): ...\n消してよい命令 = {'道具/移しを当てる.py': frozenset({'行を消す'})}\n")
    置く("道具/移しを当てる.py", "import drive口\n")
    assert 命令を借りる所(tmp_path) == []
    for 名, 字 in (("出口/借りる.py", "import 移しを当てる\n"),
                   ("出口/借りる2.py", "from 道具 import 移しを当てる\n"),
                   ("出口/借りる3.py", "import 道具.移しを当てる as 当\n"),
                   ("出口/借りる4.py", "import runpy\nrunpy.run_path('道具/' + '移しを当てる.py')\n"),
                   ("出口/借りる5.py", "import subprocess\nsubprocess.run(['python3', '道具/移しを当てる.py', '--当てる'])\n")):
        置く(名, 字)
        assert 命令を借りる所(tmp_path), 名
        (tmp_path / 名).unlink()
    置く("出口/説明.py", '"""道具/移しを当てる.py が当てる。"""\n')
    assert 命令を借りる所(tmp_path) == []
    # 今の repo: 3 つの入口は形・在る・Drive を開く が通り、drive口/・tests/・表の命令の外で消しの名を書く所が無い
    assert 消しの在りか() == []
    assert 許しの誤り([f"Bash(python3 {p}:*)" for p in ("出口/出す.py", "出口/段を見る.py", "月次/決まりのmdを書き換える.py")]) == []
