"""CI の検査の 4 つの部（scripts/試験の分け.py）の分けを照らす。
試験の file はどれか 1 つの部へ必ず入り（漏れ・重なりは赤）、文書だけの直し・変異の試験の回す条件は正本の一覧から決まる。
"""
import importlib.util
import re
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("試験の分け_照らし", 根 / "scripts" / "試験の分け.py")
分け = importlib.util.module_from_spec(_s)
_s.loader.exec_module(分け)

PR = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "pull_request"}
PUSH = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push"}


def test_試験の_file_は全部どれか1つの部へ入る():
    全部 = 分け.全部の試験()
    部ごと = 分け.分ける()
    assert set(部ごと) == set(分け.部の名)
    assert all(部ごと[部] for 部 in 分け.部の名)
    assert 分け.漏れと重なり(部ごと, 全部) == ([], [])
    assert Path(__file__).relative_to(根).as_posix() in 部ごと["1"] + 部ごと["2"]


def test_pytest_が集める_file_と道具の全部が同じ(tmp_path):
    # pytest の既定の集め方（test_*.py・*_test.py）と道具の全部を、作り物の木で照らす（新しい置き場・名の形も入る）。
    for f in ("tests/test_a.py", "tests/下/test_b.py", "tests/下/c_test.py", "tests/下/作る_d.py", "tests/__pycache__/test_e.py"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("def test_x():\n    pass\n" * (len(f) % 3 + 1), encoding="utf-8")
    assert 分け.全部の試験(tmp_path) == sorted(["tests/下/c_test.py", "tests/下/test_b.py", "tests/test_a.py"])
    部ごと = 分け.分ける(tmp_path)
    assert sorted(部ごと["1"] + 部ごと["2"]) == 分け.全部の試験(tmp_path)


def test_部から漏れた試験があれば赤(monkeypatch):
    部ごと = 分け.分ける()
    落とす = 部ごと["2"][0]
    monkeypatch.setattr(分け, "分ける", lambda 根=分け.根: {**部ごと, "2": 部ごと["2"][1:]})
    with pytest.raises(ValueError, match="試験の分けが崩れた"):
        分け.試験("1", None)
    assert 分け.漏れと重なり(分け.分ける(), 分け.全部の試験()) == ([落とす], [])


def test_部に重なりがあれば赤(monkeypatch):
    部ごと = 分け.分ける()
    monkeypatch.setattr(分け, "分ける", lambda 根=分け.根: {**部ごと, "1": 部ごと["1"] + 部ごと["2"][:1]})
    with pytest.raises(ValueError, match="試験の分けが崩れた"):
        分け.試験("2", None)


def test_文書の線():
    assert 分け.文書か("docs/設計/README.md")
    assert 分け.文書か("README.md")
    assert 分け.文書か("CHANGELOG.d/20261204-x.txt")
    assert 分け.文書か("CLAUDE.md") and 分け.文書か(".github/pull_request_template.md")
    for md in ("初期設定/設問.md", "plugins/x/SKILL.md", "出口/形.md", "芯/決まり.md", "tests/作り物/x.md"):
        assert not 分け.文書か(md)      # 製品・試験が読む md は文書に数えない
    assert not 分け.文書か("scripts/check_all.sh")
    assert not 分け.文書か("tests/test_骨.py")


def test_文書だけの直しは形だけを回す():
    変わった = ["docs/設計/README.md", "CHANGELOG.d/20261204-x.txt"]
    回す, 訳 = 分け.回すか("形", 変わった, PR)
    assert 回す and "変えた文書を読む試験" in 訳
    for 部 in ("1", "2", "変異"):
        回す, 訳 = 分け.回すか(部, 変わった, PR)
        assert not 回す and "文書だけの直し" in 訳
    形 = 分け.試験("形", 変わった)
    assert set(分け.形の試験) <= set(形)
    assert 分け.変異の試験 not in 形           # 文書だけの直しで重い変異を回さない
    assert all("README.md" in (根 / f).read_text(encoding="utf-8") or "CHANGELOG" in (根 / f).read_text(encoding="utf-8")
               for f in set(形) - set(分け.形の試験))
    # 文書の外が 1 つでも混ざれば文書だけではない
    assert 分け.回すか("1", 変わった + ["scripts/check_all.sh"], PR)[0]


def test_変異は守る物に触る_PR_と_main_への_push_だけ回す():
    回す, 訳 = 分け.回すか("変異", ["出口/ない.py", "tests/test_骨.py"], PR)
    assert not 回す and "守る物" in 訳 and "scripts/試験の分け.py" in 訳
    for f in ("初期設定/段の解決.py", "芯/設定の表.json", "芯/字.py", 分け.変異の試験):   # 芯/字.py は段の解決の import から辿る
        回す, 訳 = 分け.回すか("変異", [f], PR)
        assert 回す and f in 訳
    assert 分け.回すか("変異", ["出口/ない.py"], PUSH)[0]
    assert 分け.回すか("変異", ["出口/ない.py"], {})[0]
    assert 分け.回すか("1", ["出口/ない.py"], PR)[0]
    assert 分け.回すか("1", None, PR)[0]          # 差が読めない時は回す


def test_守る物の根は在る_file():
    無い = [f for f in 分け.変異が守る物 if not (根 / f).is_file()]
    assert not 無い, f"変異が守る物に無い file がある（名を直した時はここも直す）: {無い}"


def test_ci_の部の並びは道具の部と同じ():
    字 = (根 / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    m = re.search(r"^\s*part:\s*\[(.*)\]\s*$", 字, re.M)
    assert m, "ci.yml に matrix の part が無い"
    assert tuple(x.strip().strip('"') for x in m[1].split(",")) == 分け.部の名
    assert "PAYROLL_PART: ${{ matrix.part }}" in 字
    # 最後の check が全部の部を待ち、全部が緑の時だけ緑
    check = 字[字.index("\n  check:"):]
    assert "needs: [parts]" in check and "if: always()" in check and 'test "$RESULT" = success' in check


def test_PR_の差は日本語の_path_をそのまま読む(tmp_path):
    # git の既定（core.quotepath）は日本語の path を "\\350…" と引用して返し、守る物・文書の線と照らせなかった。
    def g(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", *a],
                       cwd=tmp_path, check=True, capture_output=True)
    g("init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "a"); g("update-ref", "refs/remotes/origin/main", "HEAD")
    for f in ("scripts/試験の分け.py", "docs/設計/説明.md"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("x", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "b")
    変わった = 分け.変わった物(PR, tmp_path)
    assert sorted(変わった) == ["docs/設計/説明.md", "scripts/試験の分け.py"]
    assert 分け.回すか("変異", 変わった, PR)[0]
    assert 分け.回すか("1", ["docs/設計/説明.md"], PR)[0] is False


def test_別の_process_を立てる試験は重く数える(tmp_path):
    # 名の一覧でなく中身で重さを決める（新しい重い試験も名を足さずに散る）。
    軽い, 重い = tmp_path / "test_軽い.py", tmp_path / "test_重い.py"
    軽い.write_text("def test_x():\n    assert 1 + 1 == 2\n", encoding="utf-8")
    重い.write_text("def test_x():\n    subprocess.call([])\n", encoding="utf-8")
    assert 分け.fileの重さ(軽い) == len(軽い.read_bytes())
    assert 分け.fileの重さ(重い) == 2 * len(重い.read_bytes())

