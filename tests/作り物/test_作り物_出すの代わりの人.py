"""見張り: 出す の命令の口から、Drive を開く鍵の変数名と代わりの人（委任）の変数名を渡せる。値は作り物だけ。

根: 出口/出す.py の main は drive口.開く を鍵の変数名だけで呼び、代わりの人の変数名を渡す口が無かった（サービスアカウントそのものが
事務所の根を読めない環境では 出す を回せない）。分けた鍵を吸う形はパックに置かない＝殻が --鍵の変数名 で 1 本の名を選び、
--代理の人の変数名 で委任の宛名の入った変数の名を渡す。
注入: drive口.開く を作り物に替えて main を呼び、渡した 2 つの名がそのまま 開く へ届く事（値は読まない・出さない）。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))

import drive口  # noqa: E402


def _読む(名):
    spec = importlib.util.spec_from_file_location(f"{名}_代わりの人", 根 / "出口" / f"{名}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _開いた(Exception):
    pass


@pytest.mark.parametrize("名, 引数", [
    ("出す", ["--会社", "作り物の会社", "--支給年月", "209901", "--回", "給与", "--根", "作り物の根"]),
])
@pytest.mark.parametrize("代理", [None, "作り物の代理の変数"])
def test_鍵と代わりの人の変数名が開くへ届く(monkeypatch, capsys, 名, 引数, 代理):
    届いた = {}

    def 開く(**kw):
        届いた.update(kw)
        raise _開いた("作り物: ここで止める")
    monkeypatch.setattr(drive口, "開く", 開く)
    m = _読む(名)
    足す = ["--鍵の変数名", "作り物の鍵の変数"] + (["--代理の人の変数名", 代理] if 代理 else [])
    assert m.main(引数 + 足す) == 2
    assert 届いた == {"鍵の変数名": "作り物の鍵の変数", "代理の人の変数名": 代理}
    capsys.readouterr()
