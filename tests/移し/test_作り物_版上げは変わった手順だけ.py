"""見張り: 版上げは Drive の版より後に変わった手順だけを当て、その手順が引くタブだけを読む。
前: 15 手順の全部を読み直した（移行を完了する の回し直しの上限 32 回）。後: 変わった手順だけ・無ければ 1 回も読まない。
値は全部作り物（実の会社・人・額・id を持たない）。"""
import importlib.util
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("移しの点検の試験_版上げ", 根 / "tests" / "移し" / "test_作り物_移しの点検.py")
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)
点 = t.点
シートの呼び = ("タブを並べる", "表を読む", "表をまとめて読む")


def _読んで数える(段だけ):
    d, r = t._移行の事務所(月の表=("2099.03支給（2月分）",))
    d.呼びを数え直す()
    res = 点.移行を点検(d, r, 段だけ=段だけ)
    return res, sum(v for k, v in d.呼びの数().items() if k in シートの呼び)


def test_変わった手順が無ければ1回も読まない():
    res, 数 = _読んで数える(())
    assert 数 == 0 and 点.移行の残り(res) == []


def test_変わった手順が一つならその手順の分だけ読み_進みを出す(capsys):
    _, 全部 = _読んで数える(None)
    capsys.readouterr()
    res, 一つ = _読んで数える(("丸めの根拠",))
    err = capsys.readouterr().err
    assert 0 < 一つ < 全部, (一つ, 全部)
    assert "版上げ: 手順 1/1 丸めの根拠" in err
    assert 点.移行の残り(res) == []


def test_無い手順の名は未完了にする():
    res, _ = _読んで数える(("無い手順",))
    assert any("移行の部品が無い" in x for x in 点.移行の残り(res))


def test_当てる段は版の印から変わった手順だけ(monkeypatch):
    from 出口 import 版の口
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"道具/移し/丸めの根拠.py", "道具/移し/質問と回答.py"})
    assert 点.当てる段("v0.79.3") == ("質問と回答", "丸めの根拠")   # 部品の順に並ぶ
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"道具/移し/_新しい形.py"})
    assert 点.当てる段("v0.79.3") is None   # 前の形の名が変わった → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"初期設定/型.json"})
    assert 点.当てる段("v0.79.3") is None   # 型の正本だけが変わった → 全部（手順の file は変わらなくても列を足す手順がある）
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"道具/移し/_ルールの値.py", "道具/移し/丸めの根拠.py"})
    assert 点.当てる段("v0.79.3") is None   # 手順が共に使う部品が変わった → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"道具/移しの点検.py"})
    assert 点.当てる段("v0.79.3") is None   # 部品の外の照らしが変わった → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"管理表/型.json"})
    assert 点.当てる段("v0.79.3") is None   # 手で並べた見張りの外（タブと列の形）が変わった → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: {"芯/何か.py", "道具/移し/丸めの根拠.py"})
    assert 点.当てる段("v0.79.3") is None   # 知らない道が 1 つでも変わった → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物",
                        lambda 版, *置き場: {"道具/移し/丸めの根拠.py", "tests/移し/x.py", "docs/設計/x.md", "CHANGELOG.d/x.txt"})
    assert 点.当てる段("v0.79.3") == ("丸めの根拠",)   # 動く時に読まない物（試験・文書・変更の記録）だけは数えない
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: None)
    assert 点.当てる段("v0.79.3") is None   # 印が読めない → 全部
    monkeypatch.setattr(版の口, "形の版から変わった物", lambda 版, *置き場: set())
    assert 点.当てる段("v0.79.3") == ()
