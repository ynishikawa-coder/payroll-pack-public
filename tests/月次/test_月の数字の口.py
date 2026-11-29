"""台帳の 月の数字の口 のタブ（月の合計しか無い会社の行・勤怠の形.md §5）を 月を回す が読むかの試験。作り物の会社・作り物の値だけ。

- 殻が年の台帳の 月の数字の口 のタブ（get_values の形・支給月は YYYY.MM支給）を渡すと、月の数字 の引数で渡した時と同じ結果になる。
- 読み取りの確かめ が 要確認 の行の人は仮＝出口へ出ない。
- 見出しが型と違う・会社/支給月/NO が空・支給月が読めない は止める。タブと 月の数字 の引数を両方渡したら止める（どちらが正か決まらない）。
- 別の会社・別の支給月の行は読まない（同じ年の台帳に並ぶ）。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests" / "月次"))
_s = importlib.util.spec_from_file_location("月の数字の口_試験_月次", 根 / "tests" / "月次" / "test_月次.py")
月 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(月)
import 月次  # noqa: E402

型の口 = 月次.台帳の形.型の口()
台帳 = 型の口.名("台帳")


def _見出し():
    return 型の口.見出し(台帳, "月の数字の口")


def _原本():
    表 = {"原本の名前": "勤怠_作り物の集計.xlsx", "見出し": ["氏名", "出勤日数", "有休"],
         "行": [[名, "17", "1"] for 名 in 月.人たち.values()]}
    return [{"部品": "集計済み勤怠表", "値": 表,
             "引数": {"列の対応": {"氏名": "勤怠の表記", "出勤日数": "出勤日数", "有休": "年休（全日）"}, "時間の書き方": "60進"}}]


_人 = {NO: {"時間.出勤簿が無い": "無い"} for NO in 月.人たち}


def _タブで回す(monkeypatch, tmp_path, 直す=lambda 行: 行, 見出し=None, 両方=False):
    """確定して回す の 月の数字（入口の返り）を、殻が台帳の 月の数字の口 のタブに書いた形で渡し直す。"""
    元 = 月次.月を回す
    見 = 見出し or _見出し()

    def 差す(支給月, 会社, tabs, **k):
        行たち = [[月次.台帳の形.支給月の字.そろえる(a.get(c, ""), "殻") if c == "支給月" else str(a.get(c, "")) for c in 見]
                for a in k["月の数字"]]
        行たち = 直す(行たち)
        k = {**k, "月の数字": k["月の数字"] if 両方 else ()}
        return 元(支給月, 会社, {**tabs, "月の数字の口": [見, *行たち]}, **k)

    monkeypatch.setattr(月次, "月を回す", 差す)
    return 月._回す(tmp_path, 原本=_原本(), 人=_人, 締めの記録=月._締め())[2]


def test_月の数字の口のタブは月の数字の引数と同じに読む(monkeypatch, tmp_path):
    _, _, 前 = 月._回す(tmp_path / "前", 原本=_原本(), 人=_人, 締めの記録=月._締め())
    assert 月._出た人(前)["関所を通った"] == set(月.人たち)
    よそ = lambda 行たち: [*行たち, ["C9", 行たち[0][1], "0001", "", "", "出勤日数", "3", "x", "集計済み勤怠表", "確認済", ""],
                       [行たち[0][0], "2099.01支給", "0001", "", "", "出勤日数", "3", "x", "集計済み勤怠表", "確認済", ""]]
    後 = _タブで回す(monkeypatch, tmp_path / "後", 直す=よそ)
    assert 後["関所を通った"].行たち == 前["関所を通った"].行たち
    assert 後["台帳"]["人ごとの月の数字"] == 前["台帳"]["人ごとの月の数字"]


def test_要確認の行の人は仮で出ない(monkeypatch, tmp_path):
    見 = _見出し()
    i, n = 見.index("読み取りの確かめ"), 見.index("NO")
    o = _タブで回す(monkeypatch, tmp_path, 直す=lambda 行たち: [[*r[:i], "要確認", *r[i + 1:]] if r[n] == "0002" else r for r in 行たち])
    月._仮の人が出ない(o, {"0002"})
    assert 月._出た人(o)["関所を通った"] == set(月.人たち) - {"0002"}


@pytest.mark.parametrize("壊す", ["見出し", "NO", "支給月", "両方"])
def test_読めない月の数字の口は止める(monkeypatch, tmp_path, 壊す):
    見 = _見出し()
    if 壊す == "見出し":
        kw = {"見出し": [*見[:-1]]}
    elif 壊す == "両方":
        kw = {"両方": True}
    else:
        j = 見.index(壊す)
        kw = {"直す": lambda 行たち: [[*r[:j], "" if 壊す == "NO" else "2027年2月", *r[j + 1:]] for r in 行たち]}
    with pytest.raises(ValueError):
        _タブで回す(monkeypatch, tmp_path, **kw)


def test_タブが無いと言いながらタブを渡すと止める(monkeypatch, tmp_path):
    """出口/出す.py が Drive にタブが無いと決めた（月の数字の口が無い）のに タブ も渡る＝どちらが正か決まらない＝止める。"""
    元 = 月次.月を回す

    def 差す(支給月, 会社, tabs, **k):
        return 元(支給月, 会社, {**tabs, "月の数字の口": [_見出し()]}, **{**k, "月の数字": (), "月の数字の口が無い": True})

    monkeypatch.setattr(月次, "月を回す", 差す)
    with pytest.raises(ValueError, match="月の数字の口が無い と言いながら"):
        月._回す(tmp_path, 原本=_原本(), 人=_人, 締めの記録=月._締め())
