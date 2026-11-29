"""仮で止めた訳が人の関所（誰が・何の命令で締め、何で続けるか）を名指しする試験。値は全部作り物。"""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))

import 月次  # noqa: E402

会社, 支給月 = "作り物の会社", "2099.02支給"
勤怠のある日 = [{"会社": 会社, "支給月": "2099-02", "NO": "1", "日付": "2099-02-01"}]


@pytest.mark.parametrize("表A, 締め, 始め, 命令たち", [
    # 確定した勤怠が無い: 確定する口 → 書く手順を当てる → 締める
    ([], {}, "その支給月の確定した勤怠も月の数字も無い",
     ["python3 月次/口.py 確定した勤怠を作る", "python3 月次/書く手順を当てる.py", "python3 月次/締めの関所.py 締める"]),
    # 締めの記録に行が無い / まだ: 締めの関所 → 締めの記録の行 → 書く手順を当てる → 出す を回し直す
    (勤怠のある日, {}, "締めの記録に行が無い",
     ["python3 月次/締めの関所.py 締める", "python3 月次/口.py 締めの記録の行", "python3 月次/書く手順を当てる.py",
      "python3 出口/出す.py"]),
    (勤怠のある日, {"1": "まだ"}, "締めの記録が「まだ」",
     ["python3 月次/締めの関所.py 締める", "python3 月次/口.py 締めの記録の行", "python3 月次/書く手順を当てる.py",
      "python3 出口/出す.py"]),
])
def test_仮の訳は締める人と命令を名指しする(表A, 締め, 始め, 命令たち):
    訳 = 月次._締まっていない人(支給月, 会社, 表A, 締め, SimpleNamespace(挙がり=[]), {"1": "作り物 一郎"},
                        行の無い人も止める=True)["1"]
    assert 訳.startswith(始め) and "人の関所" in 訳 and "担当者" in 訳
    assert all(c in 訳 for c in 命令たち), 訳


def test_締まった人は止めない():
    assert 月次._締まっていない人(支給月, 会社, 勤怠のある日, {"1": "締まった"}, SimpleNamespace(挙がり=[]),
                          {"1": "作り物 一郎"}, 行の無い人も止める=True) == {}
