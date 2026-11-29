"""型の版の検査（scripts/型の版の検査.py）: 作り物の repo（tmp の git）で、中身が変わって版がそのまま（この枝の断片に「型の版 次」も無い）・版が下がった・相手が無い時は赤、版が上がる・この枝の断片に「<型の名>の型の版 次」が在れば緑。

作り物の 型.json は列の名を持つだけの小さな形（repo の 型.json の中身を写さない）。
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
道具 = 根 / "scripts" / "型の版の検査.py"


def _git(d: Path, *引数: str) -> None:
    subprocess.run(["git", "-C", str(d), "-c", "user.name=作り物", "-c", "user.email=a" "@" "example.invalid", *引数],
                   check=True, capture_output=True)


def _書く(d: Path, 版: int, 列: list[str]) -> None:
    (d / "作り物").mkdir(exist_ok=True)
    (d / "作り物" / "型.json").write_text(json.dumps({"版": 版, "列": [{"名": 名} for 名 in 列]}, ensure_ascii=False),
                                       encoding="utf-8")


def _commit(d: Path, 文: str) -> None:
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", 文)


@pytest.fixture
def 作り物の_repo(tmp_path):
    """origin（bare）の main に 版 3 の型を置き、枝を切った手元の repo。"""
    元 = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(元)], check=True)
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    _書く(d, 3, ["会社", "支給月"])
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


def test_列を変えて版そのままは赤(作り物の_repo):
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "作り物/型.json" in 出 and "前の版 3" in 出 and "今の版 3" in 出 and "版を上げる" in 出
    assert 出.splitlines()[-1].startswith("赤: ")


def test_文だけの直しも版そのままは赤(作り物の_repo):
    """型.json の文（説明の字）だけを直した commit も、断片に「次」が無ければ main への push で赤（59fbf10 の形）。"""
    def 説明つき(字: str) -> None:
        (作り物の_repo / "作り物" / "型.json").write_text(
            json.dumps({"版": 3, "列": [{"名": "会社", "説明": 字}]}, ensure_ascii=False), encoding="utf-8")
    説明つき("前の字")
    _commit(作り物の_repo, "説明を足す")
    説明つき("直した字")
    _commit(作り物の_repo, "説明の字だけ直す")
    rc, 出 = _回す(作り物の_repo, "push")
    assert rc == 1 and "文（説明の字など）だけの直しも" in 出 and "作り物の型の版 次" in 出, 出


def test_列を変えて版を上げたら緑(作り物の_repo):
    _書く(作り物の_repo, 4, ["支給月", "会社"])
    _commit(作り物の_repo, "並びを替えて版を上げる")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出
    assert 出.splitlines()[-1].startswith("緑: ")


def test_版だけ上げたら緑(作り物の_repo):
    _書く(作り物の_repo, 4, ["会社", "支給月"])
    _commit(作り物の_repo, "版だけ")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出


def test_版を下げたら赤(作り物の_repo):
    _書く(作り物の_repo, 2, ["会社", "支給月"])
    _commit(作り物の_repo, "版を下げる")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "前の版 3" in 出 and "今の版 2" in 出 and "版を上げる" in 出


def test_比べる相手が無ければ赤(作り物の_repo):
    _git(作り物の_repo, "remote", "remove", "origin")  # origin/main が無い＝merge-base が取れない
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "比べる相手が取れない" in 出


def test_main_への_push_は前の_commit_と比べ最初の_commit_なら赤(作り物の_repo):
    _書く(作り物の_repo, 3, ["会社"])
    _commit(作り物の_repo, "列を消す")
    rc, 出 = _回す(作り物の_repo, "push")
    assert rc == 1 and "HEAD^" not in 出.splitlines()[-1], 出
    単 = 作り物の_repo.parent / "単"
    subprocess.run(["git", "init", "-q", "-b", "main", str(単)], check=True)
    _書く(単, 1, ["会社"])
    _commit(単, "最初")
    rc, 出 = _回す(単, "push")
    assert rc == 1 and "比べる相手が取れない" in 出, 出


def test_相手に無い新しい型は通す(作り物の_repo):
    (作り物の_repo / "新しい").mkdir()
    (作り物の_repo / "新しい" / "型.json").write_text('{"版": 1, "列": []}', encoding="utf-8")
    _commit(作り物の_repo, "新しい型")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0 and 出.splitlines()[-1].startswith("緑: "), 出  # 版 1 の新しい型は緑のまま


@pytest.mark.parametrize("今の版", [None, "1", True, 0, -1], ids=["版が無い", "文字", "真偽", "零", "負"])
def test_新しい型も版が_1_以上の整数でなければ赤(作り物の_repo, 今の版):
    # 相手に無い新しい 型.json でも、版の形は見る（比べる相手が無い事は通す訳だが、版を見ない訳ではない）
    中身 = {"列": []} if 今の版 is None else {"版": 今の版, "列": []}
    (作り物の_repo / "新しい").mkdir()
    (作り物の_repo / "新しい" / "型.json").write_text(json.dumps(中身, ensure_ascii=False), encoding="utf-8")
    _commit(作り物の_repo, "版の形が違う新しい型")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "新しい/型.json" in 出 and f"今の版 {今の版!r}" in 出 and "「版」を 1 以上の整数にする" in 出, 出
    assert "作り物/型.json" not in 出, 出
    assert 出.splitlines()[-1].startswith("赤: ")


@pytest.mark.parametrize("今の版", [0, -2, "3", True, None], ids=["零", "負", "文字", "真偽", "版が無い"])
def test_在る型で版が_1_以上の整数でなければ比べる前に赤(作り物の_repo, 今の版):
    _書く(作り物の_repo, 今の版, ["会社", "支給月"])
    if 今の版 is None:
        (作り物の_repo / "作り物" / "型.json").write_text(json.dumps({"列": [{"名": "会社"}, {"名": "支給月"}]}, ensure_ascii=False),
                                               encoding="utf-8")
    _commit(作り物の_repo, "版の形を崩す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "作り物/型.json" in 出 and f"今の版 {今の版!r}" in 出 and "「版」を 1 以上の整数にする" in 出, 出
    assert "版が下がった" not in 出, 出  # 前の版との比べより先に止まる
    assert 出.splitlines()[-1].startswith("赤: ")


def test_型が_1_つも無ければ相手が無くても緑(tmp_path):
    空 = tmp_path / "空"
    subprocess.run(["git", "init", "-q", "-b", "main", str(空)], check=True)
    rc, 出 = _回す(空)
    assert rc == 0 and 出.splitlines()[-1].startswith("緑: "), 出


def _断片(d: Path, 名: str, 文: str) -> None:
    (d / "CHANGELOG.d").mkdir(exist_ok=True)
    (d / "CHANGELOG.d" / f"{名}.txt").write_text(文, encoding="utf-8")


def test_列を変えて版そのままでもこの枝の断片に型の版_次が在れば緑(作り物の_repo):
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])
    _断片(作り物の_repo, "20990101-列", "- 互換が切れる: 作り物の型の版 次: 氏名の列を足した\n")
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出
    # main への push（squash の 1 commit）でも同じ commit が断片を足すので緑
    _git(作り物の_repo, "checkout", "-q", "main")
    _git(作り物の_repo, "merge", "-q", "--squash", "枝")
    _commit(作り物の_repo, "列を足す（squash）")
    rc, 出 = _回す(作り物の_repo, "push")
    assert rc == 0, 出


def test_ほかの枝の次の断片が既に_main_に在っても自分の枝が断片を足さなければ赤(作り物の_repo):
    _git(作り物の_repo, "checkout", "-q", "main")
    _断片(作り物の_repo, "20990101-前", "- 互換が切れる: 作り物の型の版 次: ほかの PR の列\n")
    _commit(作り物の_repo, "ほかの PR")
    _git(作り物の_repo, "push", "-q", "origin", "main")
    _git(作り物の_repo, "checkout", "-q", "-b", "枝2")
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])   # 型の中身だけ変え、断片を足さない
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "作り物の型の版 次" in 出, 出
    # ほかの PR の断片を書き換えて「次」を持たせても、この枝が足した断片でない＝赤
    _断片(作り物の_repo, "20990101-前", "- 互換が切れる: 作り物の型の版 次: ほかの PR の列と氏名の列\n")
    _commit(作り物の_repo, "ほかの断片を書き換える")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出


@pytest.mark.parametrize("行", [
    "- 互換が切れる: 別の型の版 次: 別の型の列\n",       # ほかの型の名
    "- 互換が切れる: 型の版 次: 名の無い行\n",           # 名が無い
    "- 互換が切れる: 大作り物の型の版 次: 名の前に字\n",  # 名と完全一致しない
])
def test_次の名指しは変えた型の名と完全一致だけを数える(作り物の_repo, 行):
    (作り物の_repo / "別").mkdir()
    (作り物の_repo / "別" / "型.json").write_text(json.dumps({"版": 1, "列": [{"名": "日"}]}), encoding="utf-8")
    _commit(作り物の_repo, "別の型")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])
    _断片(作り物の_repo, "20990102-列", 行)
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "作り物/型.json" in 出 and "別/型.json" not in 出, 出


def test_版を出す_PR_は断片を消し版を上げ中身は同じで緑(作り物の_repo):
    # 型を変える PR が main へ入った（squash）＝中身が変わり、断片に「次」
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])
    _断片(作り物の_repo, "20990101-列", "- 互換が切れる: 作り物の型の版 次: 氏名の列を足した\n")
    _commit(作り物の_repo, "列を足す")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    # 版を出す PR: 断片を消し、版だけ上げる（中身は同じ）
    _git(作り物の_repo, "checkout", "-q", "-b", "版を出す")
    (作り物の_repo / "CHANGELOG.d" / "20990101-列.txt").unlink()
    _書く(作り物の_repo, 4, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "版を出す")
    assert _回す(作り物の_repo)[0] == 0                # PR（merge-base と比べる）
    rc, 出 = _回す(作り物の_repo, "push")              # main への push（HEAD^ と比べる）
    assert rc == 0, 出


def test_相手に在ったままの断片や別の型の次は印にならない(作り物の_repo):
    _git(作り物の_repo, "checkout", "-q", "main")
    _断片(作り物の_repo, "20990101-前", "- 互換が切れる: 作り物の型の版 次: ほかの PR の列\n")
    _commit(作り物の_repo, "ほかの PR")
    _git(作り物の_repo, "push", "-q", "origin", "main")
    _git(作り物の_repo, "checkout", "-q", "-b", "枝2")
    _書く(作り物の_repo, 3, ["会社", "支給月", "氏名"])
    _断片(作り物の_repo, "20990102-列", "- 互換が切れる: 別の型の型の版 次: 別の型の列\n")
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "作り物の型の版 次" in 出, 出


@pytest.mark.parametrize("前の版", [None, "3", True], ids=["版が無い", "文字", "真偽"])
def test_比べる相手の版が数でなければ赤(作り物の_repo, 前の版):
    _git(作り物の_repo, "checkout", "-q", "main")
    前 = {"列": [{"名": "会社"}]} if 前の版 is None else {"版": 前の版, "列": [{"名": "会社"}]}
    (作り物の_repo / "作り物" / "型.json").write_text(json.dumps(前, ensure_ascii=False), encoding="utf-8")
    _commit(作り物の_repo, "版が数でない型")
    _git(作り物の_repo, "push", "-q", "origin", "main")
    _git(作り物の_repo, "checkout", "-q", "-b", "枝2")
    _書く(作り物の_repo, 4, ["会社"])
    _commit(作り物の_repo, "版を数にする")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出
    assert "作り物/型.json" in 出 and f"前の版 {前の版!r}" in 出 and "今の版 4" in 出, 出
    assert "比べられない" in 出 and "「版」を数にする" in 出 and "比べる元の版" in 出, 出
    assert 出.splitlines()[-1].startswith("赤: ")
    # main への push（HEAD^ と比べる）でも同じく赤
    rc, 出 = _回す(作り物の_repo, "push")
    assert rc == 1 and f"前の版 {前の版!r}" in 出, 出


def test_比べる相手の型が表でなければ赤(作り物の_repo):
    _git(作り物の_repo, "checkout", "-q", "main")
    (作り物の_repo / "作り物" / "型.json").write_text('[{"版": 3}]', encoding="utf-8")
    _commit(作り物の_repo, "表でない型")
    _git(作り物の_repo, "push", "-q", "origin", "main")
    _git(作り物の_repo, "checkout", "-q", "-b", "枝2")
    _書く(作り物の_repo, 4, ["会社"])
    _commit(作り物の_repo, "表にする")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "比べる相手" in 出 and "表" in 出, 出


def test_今の型が表でなければ赤(作り物の_repo):
    (作り物の_repo / "作り物" / "型.json").write_text("[3]", encoding="utf-8")
    _commit(作り物の_repo, "表でない型")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "表" in 出 and "Traceback" not in 出, 出


def test_相手の版が数でない型が在っても新しい型は通す(作り物の_repo):
    # 新しい 型.json（相手に無い）は、ほかの型の事情に関わらず通す＝赤はほかの型の分だけ
    _git(作り物の_repo, "checkout", "-q", "main")
    (作り物の_repo / "作り物" / "型.json").write_text('{"版": "3", "列": []}', encoding="utf-8")
    _commit(作り物の_repo, "版が文字の型")
    _git(作り物の_repo, "push", "-q", "origin", "main")
    _git(作り物の_repo, "checkout", "-q", "-b", "枝2")
    (作り物の_repo / "新しい").mkdir()
    (作り物の_repo / "新しい" / "型.json").write_text('{"版": 1, "列": []}', encoding="utf-8")
    _commit(作り物の_repo, "新しい型")
    rc, 出 = _回す(作り物の_repo)
    assert "新しい/型.json" not in 出, 出
