"""出した版の写し（git の無い写し＝git archive・GitHub の tarball で取り出した物）でパックの版が読めるか。

壊れると、本番の窓が出した版の写しで回した時に「パックの版が読めない」で止まり（出口/出す.py・drive口/置き場.py）、
出した版を本番で動かす道が無くなる。repo の木の中では印を刻まない（刻む前の字のまま）ので、手元の試験・CI は
git の木で回る限り気づかない＝取り出した写しを作って照らす。網に出ず、手元の git だけで回す。
"""
import importlib.util
import io
import shutil
import subprocess
import tarfile
from pathlib import Path

from 出口 import 版の口

根 = Path(__file__).resolve().parent.parent


def _git(d, *args, **kw):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", *args],
                          cwd=d, check=True, capture_output=True, **kw)


def _元(tmp_path):
    """この repo の .gitattributes と 版の印の刻み を持つ作り物の repo（印 v1.2.3）。"""
    元 = tmp_path / "元"
    (元 / "出口").mkdir(parents=True)
    _git(元, "init", "-q", "-b", "main")
    shutil.copy(根 / ".gitattributes", 元 / ".gitattributes")
    shutil.copy(根 / 版の口.版の印の刻み, 元 / 版の口.版の印の刻み)
    _git(元, "add", "-A")
    _git(元, "commit", "-q", "-m", "x")
    _git(元, "tag", "-a", "v1.2.3", "-m", "v1.2.3")
    return 元


def _取り出す(元, 先, ref="HEAD"):
    data = _git(元, "archive", "--format=tar", ref).stdout
    先.mkdir()
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(先, filter="data")
    return 先


def test_repoの木では印を刻まず読まない():
    assert (根 / ".git").exists()
    assert 版の口.刻んだ印() == ("", "")   # 刻む前の字のまま＝git の木では git の印を読む


def test_取り出した写しは刻んだ印で版を読む(tmp_path, monkeypatch):
    元 = _元(tmp_path)
    写し = _取り出す(元, tmp_path / "写し")
    assert not (写し / ".git").exists()
    monkeypatch.setattr(版の口, "_根", 写し)
    印, c = 版の口.刻んだ印()
    assert 印 == "v1.2.3" and c and c in _git(元, "rev-parse", "HEAD", text=True).stdout
    assert 版の口.パックの版() == "v1.2.3"   # 出した版（置き場.py が本番で回す版）


def test_印より先の写しは未リリース_印の無い写しは空(tmp_path, monkeypatch):
    元 = _元(tmp_path)
    _git(元, "commit", "-q", "--allow-empty", "-m", "先")
    monkeypatch.setattr(版の口, "_根", _取り出す(元, tmp_path / "先"))
    assert 版の口.パックの版() == "v1.2.3+未リリース"
    _git(元, "tag", "-d", "v1.2.3")
    monkeypatch.setattr(版の口, "_根", _取り出す(元, tmp_path / "無印"))
    assert 版の口.パックの版() == ""   # ほかの所から読み足さず止める側
    monkeypatch.setattr(版の口, "_根", tmp_path / "刻みも無い")
    assert 版の口.パックの版() == ""


def test_公開版へは刻む前の中身のまま運ぶ(tmp_path):
    spec = importlib.util.spec_from_file_location("public_mirror", 根 / "scripts" / "public_mirror.py")
    出す = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(出す)
    元 = _元(tmp_path)
    公 = tmp_path / "公"
    公.mkdir()
    _git(公, "init", "-q", "-b", "main")
    (公 / "a.txt").write_text("古\n", encoding="utf-8")
    _git(公, "add", "-A")
    _git(公, "commit", "-q", "-m", "x")
    assert 出す.build_tree(str(元), str(公), "v1.2.3", base="main")
    _git(公, "commit", "-q", "-m", "y")
    assert 出す.tree_gap(出す.tree_entries(str(元), "v1.2.3"), 出す.tree_entries(str(公), "HEAD")) == []
