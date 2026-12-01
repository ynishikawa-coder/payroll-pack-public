"""型の検査（scripts/型の検査.py）: 作り物の repo（tmp の git）で、型.json が「版」を持つ・中身が変わってこの枝が足した断片に「互換が切れる」の行が無い・
ほかの PR の断片の行を印にした・比べる相手が無い時は赤、中身が変わってこの枝の断片に「互換が切れる」の行が在る・新しい 型.json・型が 1 つも無い時は緑。

作り物の 型.json は列の名を持つだけの小さな形（repo の 型.json の中身を写さない）。
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
道具 = 根 / "scripts" / "型の検査.py"


def _git(d: Path, *引数: str) -> None:
    subprocess.run(["git", "-C", str(d), "-c", "user.name=作り物", "-c", "user.email=a" "@" "example.invalid", *引数],
                   check=True, capture_output=True)


def _書く(d: Path, 列: list[str], 名: str = "作り物", **外: object) -> None:
    (d / 名).mkdir(exist_ok=True)
    (d / 名 / "型.json").write_text(json.dumps({**外, "列": [{"名": n} for n in 列]}, ensure_ascii=False), encoding="utf-8")


def _断片(d: Path, 名: str, 行: str) -> None:
    (d / "CHANGELOG.d").mkdir(exist_ok=True)
    (d / "CHANGELOG.d" / f"{名}.txt").write_text(行 + "\n", encoding="utf-8")


def _commit(d: Path, 文: str) -> None:
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", 文)


@pytest.fixture
def 作り物の_repo(tmp_path):
    """origin（bare）の main に型を置き、枝を切った手元の repo。"""
    元 = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(元)], check=True)
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    _書く(d, ["会社", "支給月"])
    _commit(d, "最初")
    _git(d, "remote", "add", "origin", str(元))
    _git(d, "push", "-q", "origin", "main")
    _git(d, "fetch", "-q", "origin")
    _git(d, "checkout", "-q", "-b", "枝")
    return d


def _回す(d: Path, 出来事: str = "pull_request") -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    p = subprocess.run(["python3", str(道具), str(d)], capture_output=True, text=True, env={**env, "GITHUB_EVENT_NAME": 出来事})
    return p.returncode, p.stdout


def test_変えずに回せば緑(作り物の_repo):
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0 and 出.splitlines()[-1].startswith("緑: "), 出


def test_列を変えて断片が無ければ赤(作り物の_repo):
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "作り物/型.json" in 出 and "互換が切れる" in 出, 出
    assert 出.splitlines()[-1].startswith("赤: ")


def test_列を変えてこの枝の断片に互換が切れるが在れば緑(作り物の_repo):
    _書く(作り物の_repo, ["支給月", "会社"])
    _断片(作り物の_repo, "並び", "- 互換が切れる: 作り物の型の列の並びを替えた")
    _commit(作り物の_repo, "並びを替える")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出


def test_ほかのPRの断片の行は印にしない(作り物の_repo):
    """相手（main）に在った断片の「互換が切れる」は、この枝の型の変わりの印にしない。"""
    _断片(作り物の_repo, "ほか", "- 互換が切れる: ほかの PR の変わり")
    _commit(作り物の_repo, "ほかの PR")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出


def _版の節(d: Path, *行: str) -> None:
    (d / "CHANGELOG.md").write_text("# CHANGELOG\n\n## 未リリース\n\n## [v9.9.9] - 2099-01-02\n" + "".join(l + "\n" for l in 行), encoding="utf-8")


def test_版を出すPRは版の節に束ねたこの枝の行を印にする(作り物の_repo):
    """版を出す PR は断片を版の節へ束ねて消す＝この枝の「互換が切れる」は節に在る（PR でも main への push でも緑）。"""
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _版の節(作り物の_repo, "- 互換が切れる: 作り物の型に列 氏名 を足した")
    _commit(作り物の_repo, "列を足して版を出す")
    assert _回す(作り物の_repo)[0] == 0
    assert _回す(作り物の_repo, "push")[0] == 0


def test_版の節に束ねたほかのPRの行は印にしない(作り物の_repo):
    """相手（main）に在った断片を版の節へ束ねた行は、この枝の型の変わりの印にしない。"""
    _断片(作り物の_repo, "ほか", "- 互換が切れる: ほかの PR の変わり")
    _commit(作り物の_repo, "ほかの PR")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    (作り物の_repo / "CHANGELOG.d" / "ほか.txt").unlink()
    _版の節(作り物の_repo, "- 互換が切れる: ほかの PR の変わり")
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足して版を出す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出


def test_文だけの直しもpushで赤(作り物の_repo):
    """main への push は前の commit と比べる＝説明の字だけの直しも断片の行が要る。"""
    _書く(作り物の_repo, ["会社"], 説明="前の字")
    _断片(作り物の_repo, "説明", "- 互換が切れる: 説明を足した")
    _commit(作り物の_repo, "説明を足す")
    (作り物の_repo / "CHANGELOG.d" / "説明.txt").unlink()
    _書く(作り物の_repo, ["会社"], 説明="直した字")
    _commit(作り物の_repo, "説明の字だけ直す")
    rc, 出 = _回す(作り物の_repo, "push")
    assert rc == 1 and "文（説明の字など）だけの直しも" in 出, 出


def test_版の鍵を持てば赤(作り物の_repo):
    _書く(作り物の_repo, ["会社", "支給月"], 版=3)
    _断片(作り物の_repo, "版", "- 互換が切れる: 版を足した")
    _commit(作り物の_repo, "版を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "「版」の鍵を持つ" in 出, 出


def test_前の版つきの型から版を外すだけは緑(tmp_path):
    """前の形（版を持った型）から「版」を外しただけは中身の変わりに入れない。"""
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    _書く(d, ["会社"], 版=5)
    _commit(d, "前の形")
    _書く(d, ["会社"])
    _commit(d, "版を外す")
    rc, 出 = _回す(d, "push")
    assert rc == 0, 出


def test_新しい型は比べずに緑(作り物の_repo):
    _書く(作り物の_repo, ["人"], 名="新しい")
    _commit(作り物の_repo, "新しい型")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出


def test_比べる相手が無ければ赤(tmp_path):
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    _書く(d, ["会社"])
    _commit(d, "最初")
    rc, 出 = _回す(d)
    assert rc == 1 and "比べる相手が取れない" in 出, 出


def test_型が1つも無ければ緑(tmp_path):
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    rc, 出 = _回す(d)
    assert rc == 0, 出
