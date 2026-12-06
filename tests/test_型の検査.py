"""型の検査（scripts/型の検査.py）: 作り物の repo（tmp の git）で、両向きに照らす。
赤: 型.json が「版」を持つ・Drive の形の契約（型.json・書いた記録の見出し・名と版.py・道具/移し/・移しの点検.py・移しを当てる.py・寄せ/直し/*-字の寄せ.json）が
変わってこの枝が足した断片に「Drive の形が変わる」の行が無い・その行が在るのに契約が変わっていない・ほかの PR の断片の行を印にした・比べる相手が無い。
緑: 確認した場所の説明の字だけ・この枝の断片に「Drive の形が変わる」の行が在って契約が変わった・新しい 型.json・契約の物が 1 つも無い・契約の外だけの直し。

作り物の 型.json は列の名を持つだけの小さな形（repo の 型.json の中身を写さない）。
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

印 = "- Drive の形が変わる: "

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


def _回す(d: Path, 出来事: str = "pull_request", **外: str) -> tuple[int, str]:
    """外: GITHUB_EVENT_PATH・GITHUB_REPOSITORY・PATH（作り物の gh）など。CI の本物の出来事は渡さない。
    push で出来事を渡さなければ、最後の 1 つの commit だけを足した push（前の先端は HEAD^・その先端の ci は緑）。"""
    if 出来事 == "push" and "GITHUB_EVENT_PATH" not in 外:
        外 = {**_pushの出来事(d.parent, _rev(d, "HEAD^"), 緑=True), **外}
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_") and k not in ("GITHUB_EVENT_PATH", "GITHUB_REPOSITORY")}
    p = subprocess.run(["python3", str(道具), str(d)], capture_output=True, text=True,
                       env={**env, "GITHUB_EVENT_NAME": 出来事, **外})
    return p.returncode, p.stdout


def _rev(d: Path, 名: str = "HEAD") -> str:
    return subprocess.run(["git", "-C", str(d), "rev-parse", 名], check=True, capture_output=True, text=True).stdout.strip()


def _pushの出来事(tmp: Path, before: str, 緑: bool) -> dict[str, str]:
    """push の出来事の file と、main の ci の緑を答える作り物の gh（緑なら 1 件・違えば 0 件）。"""
    ev = tmp / "出来事.json"
    ev.write_text(json.dumps({"before": before}), encoding="utf-8")
    道 = tmp / "作り物の道"
    道.mkdir(exist_ok=True)
    (道 / "gh").write_text(f"#!/bin/sh\necho {1 if 緑 else 0}\n", encoding="utf-8")
    (道 / "gh").chmod(0o755)
    return {"GITHUB_EVENT_PATH": str(ev), "GITHUB_REPOSITORY": "作り物/パック", "PATH": f"{道}:{os.environ['PATH']}"}


def test_変えずに回せば緑(作り物の_repo):
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0 and 出.splitlines()[-1].startswith("緑: "), 出


def test_列を変えて断片が無ければ赤(作り物の_repo):
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "作り物/型.json" in 出 and "Drive の形が変わる" in 出, 出
    assert 出.splitlines()[-1].startswith("赤: ")


def test_列を変えてこの枝の断片にDriveの形が変わるが在れば緑(作り物の_repo):
    _書く(作り物の_repo, ["支給月", "会社"])
    _断片(作り物の_repo, "並び", 印 + "作り物の型の列の並びを替えた")
    _commit(作り物の_repo, "並びを替える")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 0, 出


def test_ほかのPRの断片の行は印にしない(作り物の_repo):
    """相手（main）に在った断片の「Drive の形が変わる」は、この枝の型の変わりの印にしない。"""
    _断片(作り物の_repo, "ほか", 印 + "ほかの PR の変わり")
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
    """版を出す PR は断片を版の節へ束ねて消す＝この枝の「Drive の形が変わる」は節に在る（PR でも main への push でも緑）。"""
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _版の節(作り物の_repo, 印 + "作り物の型に列 氏名 を足した")
    _commit(作り物の_repo, "列を足して版を出す")
    assert _回す(作り物の_repo)[0] == 0
    assert _回す(作り物の_repo, "push")[0] == 0


def test_版の節に束ねたほかのPRの行は印にしない(作り物の_repo):
    """相手（main）に在った断片を版の節へ束ねた行は、この枝の型の変わりの印にしない。"""
    _断片(作り物の_repo, "ほか", 印 + "ほかの PR の変わり")
    _commit(作り物の_repo, "ほかの PR")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    (作り物の_repo / "CHANGELOG.d" / "ほか.txt").unlink()
    _版の節(作り物の_repo, 印 + "ほかの PR の変わり")
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _commit(作り物の_repo, "列を足して版を出す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1, 出


def _中身を書く(d: Path, 名: str, 中身: dict) -> None:
    (d / 名).mkdir(exist_ok=True)
    (d / 名 / "型.json").write_text(json.dumps(中身, ensure_ascii=False), encoding="utf-8")


def _前の型を置く(d: Path, 名: str, 中身: dict) -> None:
    _中身を書く(d, 名, 中身)
    _commit(d, "比べる型を置く")
    _git(d, "push", "-q", "origin", "枝:main")
    _git(d, "fetch", "-q", "origin")


@pytest.mark.parametrize("名", ["初期設定", "管理表", "有給"])
def test_確認した型の説明の字だけならPRもpushも緑(作り物の_repo, 名):
    d = 作り物の_repo
    _前の型を置く(d, 名, {"説明": "前の字", "列": [{"名": "作り物の列"}]})
    _中身を書く(d, 名, {"説明": "直した字", "列": [{"名": "作り物の列"}]})
    _commit(d, "説明の字だけ直す")
    for 出来事 in ("pull_request", "push"):
        rc, 出 = _回す(d, 出来事)
        assert rc == 0, 出


def test_タブと製品の項目の文字説明も比較から外す(作り物の_repo):
    d = 作り物の_repo
    def 型(説明):
        return {"シート": [{"シート": "作り物", "説明": 説明, "タブ": [{
            "タブ": "作り物のタブ", "説明": 説明,
            "製品の項目": {"説明": 説明, "作り物の口": "作り物の項目"},
            "列": [{"名": "作り物の列", "意味": "値の単位は分"}],
        }]}]}
    _前の型を置く(d, "初期設定", 型("前の字"))
    _中身を書く(d, "初期設定", 型("直した字"))
    _commit(d, "文字説明だけ直す")
    assert _回す(d)[0] == 0


@pytest.mark.parametrize("前, 今", [
    ({"列": [{"名": "作り物", "意味": "分"}]}, {"列": [{"名": "作り物", "意味": "時間"}]}),
    ({"列": [{"名": "作り物", "形": "字"}]}, {"列": [{"名": "作り物", "形": "数"}]}),
    ({"列": [{"名": "作り物", "選べる値": ["A", "B"]}]}, {"列": [{"名": "作り物", "選べる値": ["A"]}]}),
    ({"シート": [{"本": "前の本"}]}, {"シート": [{"本": "次の本"}]}),
    ({"木": {"名": {"説明": "前の名"}}}, {"木": {"名": {"説明": "次の名"}}}),
    ({"原本の種別": {"種類": {"説明": "ファイル"}}}, {"原本の種別": {"種類": {"説明": "所定どおり"}}}),
])
def test_意味や形や参照と対応表内の同名の鍵は比較に残す(作り物の_repo, 前, 今):
    d = 作り物の_repo
    _前の型を置く(d, "初期設定", {"説明": "前の字", **前})
    _中身を書く(d, "初期設定", {"説明": "直した字", **今})
    _commit(d, "説明と契約を直す")
    rc, 出 = _回す(d)
    assert rc == 1 and "契約の中身が変わった" in 出, 出


@pytest.mark.parametrize("名, 前, 今", [
    ("作り物", {"説明": "前の字"}, {"説明": "直した字"}),
    ("初期設定", {"別の場所": {"説明": "前の字"}}, {"別の場所": {"説明": "直した字"}}),
    ("初期設定", {"説明": "前の字"}, {"説明": {"形": "数"}}),
    ("初期設定", {"注": "前の字"}, {"注": "直した字"}),
])
def test_未確認の型や場所や文字以外を説明として通さない(作り物の_repo, 名, 前, 今):
    d = 作り物の_repo
    _前の型を置く(d, 名, 前)
    _中身を書く(d, 名, 今)
    _commit(d, "確認していない中身を直す")
    rc, 出 = _回す(d, "push")
    assert rc == 1 and "Drive の形が変わる" in 出, 出


def test_版の鍵を持てば赤(作り物の_repo):
    _書く(作り物の_repo, ["会社", "支給月"], 版=3)
    _断片(作り物の_repo, "版", 印 + "版を足した")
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


def test_契約の物が1つも無ければ緑(tmp_path):
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    rc, 出 = _回す(d)
    assert rc == 0, 出


# ── 両向き・契約の範囲・印の字（設計「パックと Drive の版」§2.2/2.3）────────────────────────

def test_印の字はDriveの形が変わる():
    """互換の知らせ（- 互換が切れる:）と別の印＝Drive の形の印は「- Drive の形が変わる: 」だけ。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("型の検査", 道具)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.印 == "- Drive の形が変わる: " == 印


def test_互換が切れるの行は型の変わりの印にしない(作り物の_repo):
    """前の印（- 互換が切れる:）は API・CLI の知らせ＝Drive の形の印にならない。"""
    _書く(作り物の_repo, ["会社", "支給月", "氏名"])
    _断片(作り物の_repo, "互換", "- 互換が切れる: 作り物の型に列を足した")
    _commit(作り物の_repo, "列を足す")
    rc, 出 = _回す(作り物の_repo)
    assert rc == 1 and "Drive の形が変わる" in 出, 出


def test_印が在るのに契約が変わっていなければ赤(作り物の_repo):
    _断片(作り物の_repo, "印だけ", 印 + "何も変えていない")
    _commit(作り物の_repo, "印だけ足す")
    for 出来事 in ("pull_request", "push"):
        rc, 出 = _回す(作り物の_repo, 出来事)
        assert rc == 1 and "何も変わっていない" in 出, 出
        assert 出.splitlines()[-1].startswith("赤: ")


def test_印が在って契約の外だけ直しても赤(作り物の_repo):
    """契約の外（芯・説明の字だけ）の直しに印を付けると版の中の位を無駄に上げる＝赤。"""
    d = 作り物の_repo
    (d / "芯").mkdir()
    (d / "芯" / "計算.py").write_text("x = 1\n", encoding="utf-8")
    _断片(d, "外", 印 + "外の直し")
    _commit(d, "外の直しに印")
    rc, 出 = _回す(d)
    assert rc == 1 and "何も変わっていない" in 出, 出


def test_契約の外だけの直しは印が無くて緑(作り物の_repo):
    d = 作り物の_repo
    (d / "芯").mkdir()
    (d / "芯" / "計算.py").write_text("x = 1\n", encoding="utf-8")
    _commit(d, "外の直し")
    assert _回す(d)[0] == 0


def test_型を消せば変わり(作り物の_repo):
    d = 作り物の_repo
    (d / "作り物" / "型.json").unlink()
    (d / "作り物" / "残り.txt").write_text("", encoding="utf-8")
    _commit(d, "型を消す")
    rc, 出 = _回す(d)
    assert rc == 1 and "作り物/型.json（消した）" in 出, 出


def test_新しい型だけでも印は当てにできる(作り物の_repo):
    """新しい 型.json は印を求めないが、Drive に新しい形を足す＝印を付けても赤にしない。"""
    _書く(作り物の_repo, ["人"], 名="新しい")
    _断片(作り物の_repo, "新しい", 印 + "新しい型を足した")
    _commit(作り物の_repo, "新しい型")
    assert _回す(作り物の_repo)[0] == 0


def _見出しの口(d: Path, 見出し: tuple, 外: str = "") -> None:
    (d / "drive口").mkdir(exist_ok=True)
    (d / "drive口" / "__init__.py").write_text(
        f'"""作り物の口。"""\n{外}書いた記録の見出し = {見出し!r}\n', encoding="utf-8")


@pytest.fixture
def 見出しの在る_repo(作り物の_repo):
    _見出しの口(作り物の_repo, ("いつ", "命令"))
    _commit(作り物の_repo, "見出し")
    _git(作り物の_repo, "push", "-q", "origin", "枝:main")
    _git(作り物の_repo, "fetch", "-q", "origin")
    return 作り物の_repo


def test_書いた記録の見出しを変えて印が無ければ赤(見出しの在る_repo):
    _見出しの口(見出しの在る_repo, ("いつ", "命令", "窓"))
    _commit(見出しの在る_repo, "見出しを足す")
    rc, 出 = _回す(見出しの在る_repo)
    assert rc == 1 and "drive口/__init__.py の 書いた記録の見出し" in 出, 出
    _断片(見出しの在る_repo, "見出し", 印 + "書いた記録に 窓 の列を足した")
    _commit(見出しの在る_repo, "印")
    assert _回す(見出しの在る_repo)[0] == 0


def test_drive口のinitは見出しの外を見ない(見出しの在る_repo):
    """__init__.py の中身は別の窓の物＝見出しのほかの直しは契約の変わりにしない（印も当てにならない）。"""
    _見出しの口(見出しの在る_repo, ("いつ", "命令"), 外="ほかの値 = 3\n")
    _commit(見出しの在る_repo, "見出しの外を直す")
    assert _回す(見出しの在る_repo)[0] == 0
    _断片(見出しの在る_repo, "外", 印 + "見出しの外")
    _commit(見出しの在る_repo, "印")
    rc, 出 = _回す(見出しの在る_repo)
    assert rc == 1 and "何も変わっていない" in 出, 出


def test_書いた記録の見出しが読めなければ赤(見出しの在る_repo):
    (見出しの在る_repo / "drive口" / "__init__.py").write_text("書いた記録の見出し = 作る()\n", encoding="utf-8")
    _commit(見出しの在る_repo, "見出しを式に")
    rc, 出 = _回す(見出しの在る_repo)
    assert rc == 1 and "字の並びとして読めない" in 出, 出


@pytest.mark.parametrize("道", [
    "出口/名と版.py", "道具/移し/作り物の移し.py", "道具/移しの点検.py", "道具/移しを当てる.py", "道具/寄せ/直し/作り物-字の寄せ.json",
])
def test_丸ごとの契約のfileを変えて印が無ければ赤_在れば緑(作り物の_repo, 道):
    d = 作り物の_repo
    f = d / 道
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("前\n", encoding="utf-8")
    _commit(d, "契約の file を置く")
    _git(d, "push", "-q", "origin", "枝:main")
    _git(d, "fetch", "-q", "origin")
    f.write_text("次\n", encoding="utf-8")
    rc, 出 = _回す(d)   # commit 前の作業の木の違いも見る
    assert rc == 1 and 道 in 出, 出
    _commit(d, "契約の file を直す")
    assert _回す(d)[0] == 1
    _断片(d, "形", 印 + f"{道} を直した")
    _commit(d, "印")
    assert _回す(d)[0] == 0
    # main への push は push の前の先端と比べる＝1 度の push の commit の全部（形を変えた commit と印の commit）を見る
    assert _回す(d, "push", **_pushの出来事(d.parent, _rev(d, "origin/main"), 緑=True))[0] == 0


def test_丸ごとの契約に新しいfileを足しても変わり(作り物の_repo):
    d = 作り物の_repo
    (d / "道具" / "移し").mkdir(parents=True)
    (d / "道具" / "移し" / "新しい.py").write_text("", encoding="utf-8")
    rc, 出 = _回す(d)   # git に無い新しい file も見る
    assert rc == 1 and "道具/移し/新しい.py" in 出, 出


@pytest.mark.parametrize("印も", [False, True])
def test_相手に形が1つも無ければ初めて置く形は印が無くても緑(tmp_path, 印も):
    """前の版の main が空の公開の写しと同じ形: 相手に Drive の形の契約が無い＝切れる前の形が無い（印は在っても当てになる）。"""
    元 = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(元)], check=True)
    d = tmp_path / "手元"
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    _git(d, "commit", "-q", "--allow-empty", "-m", "前の版（空）")
    _git(d, "remote", "add", "origin", str(元))
    _git(d, "push", "-q", "origin", "main")
    _git(d, "fetch", "-q", "origin")
    _git(d, "checkout", "-q", "-b", "枝")
    _書く(d, ["会社"])
    _見出しの口(d, ("日時", "命令"))
    (d / "出口").mkdir()
    (d / "出口" / "名と版.py").write_text("", encoding="utf-8")
    (d / "道具" / "移し").mkdir(parents=True)
    (d / "道具" / "移し" / "新しい.py").write_text("", encoding="utf-8")
    if 印も:
        _断片(d, "初め", 印 + "初めて形を置いた")
    _commit(d, "初めて形を置く")
    rc, 出 = _回す(d)
    assert rc == 0 and 出.splitlines()[-1].startswith("緑: "), 出


# ── main への push の比べる相手（push の前の先端・使えなければ前の版の印）────────────────────────

def _形を変えて印の無い_push(d: Path) -> str:
    """main の先端（push の前の先端）から、列を変えた commit と文書だけの commit を 1 度に push する形。前の先端を返す。"""
    前 = _rev(d)
    _書く(d, ["会社", "支給月", "氏名"])
    _commit(d, "列を足す")
    (d / "文書.md").write_text("文書\n", encoding="utf-8")
    _commit(d, "文書だけ")
    return 前


def test_pushは前の先端からの全部のcommitを見る(作り物の_repo):
    d = 作り物の_repo
    前 = _形を変えて印の無い_push(d)
    rc, 出 = _回す(d, "push", **_pushの出来事(d.parent, 前, 緑=True))
    assert rc == 1 and "作り物/型.json" in 出, 出   # 1 つ前の commit（文書だけ）とだけ比べると見落とす


def test_前の先端にciの緑が無ければ前の版の印と比べる(作り物の_repo):
    d = 作り物の_repo
    _git(d, "tag", "v0.1.0")
    _書く(d, ["会社", "支給月", "氏名"])
    _commit(d, "列を足す（ここの push の ci は赤）")
    赤の先端 = _rev(d)
    (d / "文書.md").write_text("文書\n", encoding="utf-8")
    _commit(d, "次の push は文書だけ")
    rc, 出 = _回す(d, "push", **_pushの出来事(d.parent, 赤の先端, 緑=False))
    assert rc == 1 and "作り物/型.json" in 出, 出   # 赤だった先端と比べると、そこで赤だった変わりを緑で通す


@pytest.mark.parametrize("before", ["0" * 40, "a" * 40, "短い"])
def test_前の先端が使えず印も無ければ赤(作り物の_repo, before):
    """枝を作った push（全部 0）・今の祖先でない（強制 push）・形でない before。"""
    d = 作り物の_repo
    _形を変えて印の無い_push(d)
    rc, 出 = _回す(d, "push", **_pushの出来事(d.parent, before, 緑=True))
    assert rc == 1 and "比べる相手が取れない" in 出 and "前の版の印も取れない" in 出, 出
