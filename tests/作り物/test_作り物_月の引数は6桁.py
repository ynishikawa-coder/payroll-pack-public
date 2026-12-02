"""見張り（H5）: 命令の月の引数は 月次/月の表.支給年月の引数 の 1 か所を通す（`--支給年月` 6 桁だけ・前の名 `--支給月` と前の字は正しい形を見せて止める）。
repo の .py に `add_argument("--支給月"` を直に書く命令が無いこと・引数の口が 6 桁だけ通し、前の名・前の字・読めない字を止めること。"""
import argparse
import re
from pathlib import Path

import pytest

from 月次 import 月の表

根 = Path(__file__).resolve().parents[2]


def test_月の引数を直に書く命令が無い():
    直 = []
    for f in 根.rglob("*.py"):
        if "tests" in f.parts or ".git" in f.parts or f == 根 / "月次" / "月の表.py":   # 口そのもの
            continue
        for n, 行 in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"""add_argument\(\s*["']--(支給月|支給年月)["']""", 行):
                直.append(f"{f.relative_to(根)}:{n}")
    assert not 直, "月の引数は 月次/月の表.支給年月の引数 を通す: " + "・".join(直)


def test_6桁は通る():
    ap = argparse.ArgumentParser()
    月の表.支給年月の引数(ap)
    assert 月の表.引数の支給年月(ap.parse_args(["--支給年月", "209911"]).支給年月) == "209911"


@pytest.mark.parametrize("字", ["209911", "2099-11"])
def test_前の名は正しい形を見せて止める(字):
    ap = argparse.ArgumentParser()
    月の表.支給年月の引数(ap)
    with pytest.raises(月の表.表.拒む, match="--支給年月 YYYYMM"):
        月の表.引数の支給年月(ap.parse_args(["--支給月", 字]).支給年月)


@pytest.mark.parametrize("字", ["2099-11", "2099.11支給", "2099.11支給（10月分）", "20991", "209913"])
def test_前の字と読めない字は止める(字):
    ap = argparse.ArgumentParser()
    月の表.支給年月の引数(ap)
    with pytest.raises(月の表.表.拒む):
        月の表.引数の支給年月(ap.parse_args(["--支給年月", 字]).支給年月)


def test_答え合わせは読めない月を渡した月が読めないで止める(capsys, tmp_path):
    from 道具.答え合わせ import __main__ as 答
    j = tmp_path / "x.json"
    j.write_text("[]", encoding="utf-8")
    assert 答.main(["戻す", "--変更の記録", str(j), "--今日", "2099-11-01", "--支給年月", "作り物の月", "--出す", str(tmp_path / "o.json")]) == 2
    assert "渡した月が読めない" in capsys.readouterr().err
