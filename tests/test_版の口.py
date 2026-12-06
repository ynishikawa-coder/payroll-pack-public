"""パックの版を読む 1 つの口（出口/版の口.py）: 正本は git の版の印・印が読めなければ空（CHANGELOG へ戻らない）。

作り物の小さな git の repo を tmp に作り、口の根をそこへ向けて回す（本物の repo の印に頼らない）。
読む所（drive口・出す・移しを当てる・型の口）が版の字を写さず口を通る事も見る。
"""
import re
import subprocess
from pathlib import Path

import pytest

from 出口 import 版の口

根 = Path(__file__).resolve().parents[1]


def _git(r: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    r = tmp_path / "repo"
    (r / "CHANGELOG.d").mkdir(parents=True)
    _git(r, "init", "-q")
    _git(r, "config", "user.name", "作り物")
    _git(r, "config", "user.email", "tsukurimono" + "@" + "example.invalid")
    (r / "CHANGELOG.d" / "README.md").write_text("- 断片の書き方\n", encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "始め")
    _git(r, "tag", "-a", "v0.1.0", "-m", "v0.1.0")
    monkeypatch.setattr(版の口, "_根", r)
    return r


def _足す(r: Path, 名: str, 行: str) -> str:
    f = r / "CHANGELOG.d" / 名
    f.write_text((f.read_text(encoding="utf-8") if f.exists() else "") + 行 + "\n", encoding="utf-8")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", 名)
    return _git(r, "rev-parse", "HEAD")


def test_印の上ならその印を読む(repo):
    assert 版の口.パックの版() == "v0.1.0"
    assert 版の口.前の版の印() == "v0.1.0"


def test_印より先へ進めば未リリースの印を付けて読む(repo):
    _足す(repo, "20261204-作り物.txt", "- 作り物の直し")
    assert 版の口.パックの版() == "v0.1.0+未リリース"
    _git(repo, "tag", "-a", "v0.1.1", "-m", "v0.1.1")
    assert 版の口.パックの版() == "v0.1.1"


def test_印が無ければ空でCHANGELOGへ戻らない(tmp_path, monkeypatch):
    (tmp_path / "CHANGELOG.md").write_text("## [v9.9.9] - 作り物\n- 作り物\n", encoding="utf-8")
    monkeypatch.setattr(版の口, "_根", tmp_path)                # .git の無い所（git の無い写し・浅い取り出し）
    assert 版の口.前の版の印() == ""
    assert 版の口.パックの版() == ""


def test_印が手元に無ければoriginから取って読む(repo, tmp_path, monkeypatch):
    写し = tmp_path / "写し"
    _git(tmp_path, "clone", "-q", "--no-tags", str(repo), str(写し))   # 印を取らずに作った clone（窓の取り出し）
    assert _git(写し, "tag", "-l") == ""
    monkeypatch.setattr(版の口, "_根", 写し)
    monkeypatch.setattr(版の口, "_取った根", set())
    assert 版の口.パックの版() == "v0.1.0"                     # 止めずに印を取って読む
    assert _git(写し, "tag", "-l") == "v0.1.0"


def test_前の印から足した行と形の行を読む(repo):
    from 初期設定 import 型の口
    c1 = _足す(repo, "20261204-甲.txt", "- 作り物の直し")
    c2 = _足す(repo, "20261204-乙.txt", f"{型の口.形が変わる印}作り物の列を足した")
    _足す(repo, "README.md", "- README の行は数えない")
    assert sorted(版の口.足した断片の行()) == sorted([(c1, "CHANGELOG.d/20261204-甲.txt", "- 作り物の直し"),
                                   (c2, "CHANGELOG.d/20261204-乙.txt", f"{型の口.形が変わる印}作り物の列を足した")])
    assert 版の口.足した形の行() == [(c2, "CHANGELOG.d/20261204-乙.txt", f"{型の口.形が変わる印}作り物の列を足した")]
    _git(repo, "tag", "-a", "v0.2.0", "-m", "v0.2.0")           # 印を打てば前の印から先は空
    assert 版の口.足した断片の行() == [] and 版の口.足した形の行() == []


def test_読む所は口を通り版の字を写さない():
    """読む所は 版の口 を通り、CHANGELOG の版を読む 名と版.パックの版（どこからも呼ばない古い道）を呼ばない。"""
    読む所 = ["drive口/__init__.py", "drive口/置き場.py", "道具/移しを当てる.py", "出口/出す.py", "初期設定/型の口.py",
            "月次/段の関所.py"]
    for 名 in 読む所:
        字 = (根 / 名).read_text(encoding="utf-8")
        assert not re.search(r"名と版\.パックの版|from 出口\.名と版 import パックの版", 字), f"{名} が CHANGELOG の版を直に読む"
        # 道具/移しを当てる.py は型の検査が file を丸ごと Drive の形の契約として比べる＝止める文の字だけの直しも形の変わりに
        # 数える。文の古い字はそちらの範囲の直しと一緒に直す（PR の「残り」）
        if 名 != "道具/移しを当てる.py":
            assert "CHANGELOG.md の版の節" not in 字, f"{名} が版の正本を CHANGELOG と言う"
