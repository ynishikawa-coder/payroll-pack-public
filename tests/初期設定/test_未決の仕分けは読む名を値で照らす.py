"""前任の未決の仕分け: 計算に効くかを、読み手の file の字に名が在るかでなく、正本（芯/設定の表.json）と
読み手のコードが名をそのままの字の値で読むかで決める。作り物の読み手（tests の一時の file）で照らす。"""
import importlib.util
from pathlib import Path

根 = Path(__file__).resolve().parents[2]


def _仕():
    s = importlib.util.spec_from_file_location("試_未決の仕分け_値で照らす", 根 / "初期設定" / "未決の仕分け.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _作り物の読み手(tmp_path, monkeypatch):
    仕 = _仕()
    f = tmp_path / "作り物の読み手.py"
    f.write_text('"""作り物.説明だけ の名を説明に書く。"""\n'
                 "# 作り物.注だけ は注に書くだけ\n"
                 "def 読む(d):\n"
                 '    return d.get("作り物.読む名の長い方")\n', encoding="utf-8")
    monkeypatch.setattr(仕, "_読み手", (f,))
    return 仕


def test_注と説明に在るだけの名は計算に効かない(tmp_path, monkeypatch):
    仕 = _作り物の読み手(tmp_path, monkeypatch)
    assert not 仕.計算に効くか({"項目": "作り物.注だけ"})
    assert not 仕.計算に効くか({"項目": "作り物.説明だけ"})
    作り物の項目 = {"項目": "作り物.注だけ", "段": ["会社"]}
    monkeypatch.setattr(仕.口, "項目", lambda 名: 作り物の項目 if 名 == "作り物.注だけ" else (_ for _ in ()).throw(KeyError(名)))
    r = 仕.一つを分ける({"番号": "未決-1", "項目": "作り物.注だけ"}, {})
    assert r["分類"] == "計算に効かない"


def test_ほかの名の頭に在るだけの名は計算に効かない(tmp_path, monkeypatch):
    仕 = _作り物の読み手(tmp_path, monkeypatch)
    assert not 仕.計算に効くか({"項目": "作り物.読む名"})          # 「作り物.読む名の長い方」の頭
    assert 仕.計算に効くか({"項目": "作り物.読む名の長い方"})      # コードが値で読む名は効く


def test_芯の外で読む名の形に在る名は読み手の外でも計算に効く(tmp_path, monkeypatch):
    仕 = _作り物の読み手(tmp_path, monkeypatch)
    assert 仕.計算に効くか({"項目": "出口.実働の上限"})              # 出口が読む（正本＝芯の外で読む名の形）
