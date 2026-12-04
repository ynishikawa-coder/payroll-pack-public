"""見張り: --Driveの版を書く --当てる は 移行を完了する の後・Drive の版を書く前に、前の形のマスタのルールの値が今のルールのタブに同じ値で在るかを事務所の会社ごとに照らす。
  - 前のマスタ＝9_履歴 に移しが置いた マスタ の控え（前の形＝ルールのタブが無い 1 冊）を道具が引く（引数で渡さない）。
  - 1 社でも差が在れば版を書かずに 3 で止める。その時の Drive: 移しは済み（ルールのタブに値・控えと記録は 9_履歴）・版は前のまま。
  - 差を直して同じ命令を回し直すと、移しは 0 回（二度は当てない）・差は 0・版を書いて 0。
値は全部作り物（実の会社・人・額・id を持たない）。
"""
import importlib.util
import json
from pathlib import Path

from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]


def _読む(名, path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


前 = _読む("移しの締めと計算_照らしの試験", Path(__file__).with_name("test_作り物_移しの締めと計算.py"))
当 = 前.当
形 = 前.形
マ = 型の口.名("マスタ")


def _版(d):
    管 = 前._シート(d, 型の口.Driveの名("管理表"))
    所 = 型の口.Driveの版の所()
    for タブ in (形.既定のタブ, 形.前の形の既定のタブ):
        for 行 in d.物[管]["タブ"].get(タブ, [])[1:]:
            if 行 and 行[0] == 所["項目"]:
                return 行[1]
    return None


def _日の所定(d):
    本 = 型の口.タブの本(マ, "社員")
    g = d.物[前._シート(d, 本)]["タブ"][形.締めのルールのタブ]
    return g, g[0].index("項目"), g[0].index("値")


def _履歴の名たち(d):
    履歴 = next(i for i, x in d.物.items() if x["name"] == 型の口.名("履歴"))
    return [x["name"] for x in d.子を並べる(履歴)]


def test_移しの後の照らしで差が在れば版を書かずに3で止まり_直して回し直せば二度は当てずに版を書く(capsys, monkeypatch):
    d, r = 前._前の形の事務所()
    元の版 = _版(d)
    本物 = 当.移行を完了する

    def 移して値がずれる(口, 根id, *, 今=None):   # 移した後にルールの値が前の形と違ってしまった時（人の書き換え・移しの誤り）
        out = 本物(口, 根id, 今=今)
        g, 項, 値 = _日の所定(d)
        next(x for x in g[1:] if x[項] == "時間.日の所定")[値] = "9:00"
        return out

    monkeypatch.setattr(当, "移行を完了する", 移して値がずれる)
    n = 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=前.今)
    c = capsys.readouterr()
    assert n == 3, c
    out = json.loads(c.out)
    照 = out["照らし"]
    assert 照["前の形の控え"].startswith("控え_") and 照["前の形の控え"].endswith("_" + 型の口.Driveの名(型の口.タブの本(マ, "会社")))
    差 = [x for 表 in 照["会社"].values() for x in 表["落ち・変わり"]]
    assert any(x["種"] == "変わり" for x in 差), 照
    assert "Drive の版は書いていない" in c.err and "同じ命令で回し直す" in c.err and "二度は当てない" in c.err
    # 止まった時の Drive: 移しは済み（ルールのタブに値・控えと記録が 9_履歴）・版は前のまま
    assert _版(d) == 元の版
    名たち = _履歴の名たち(d)
    assert any(n.startswith("控え_") for n in 名たち) and any(n.startswith("移しを当てた記録_") for n in 名たち)

    # 人が差を直して、同じ命令を回し直す
    monkeypatch.setattr(当, "移行を完了する", 本物)
    g, 項, 値 = _日の所定(d)
    next(x for x in g[1:] if x[項] == "時間.日の所定")[値] = "8:00"
    n = 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=前.今)
    c = capsys.readouterr()
    assert n == 0, c
    out = json.loads(c.out)
    assert out["完了"] and out["当てた"]["移行"]["回数"] == 0   # 移しは二度当てない
    assert all(表["件数"] == {"落ち": 0, "変わり": 0, "言い換え": 0} for 表 in out["当てた"]["照らし"]["会社"].values())
    assert _版(d) != 元の版
    n = 当.main(["--根", r, "--Driveの版を書く"], 口=d, 今=前.今)
    assert n == 0 and json.loads(capsys.readouterr().out)["Drive の版"]["する"] == "無い"


def test_寄せの表に載った言い換えは訳つきで並べて止めず_載らない違いは止める(capsys, monkeypatch):
    """寄せの表（字を寄せる）で前の字を寄せた字が今の値なら 言い換え（訳つき・版を書く）。寄せた字とも違えば 変わり（3 で止める）。"""
    from 道具.移し import マスタの形 as 寄
    d, r = 前._前の形の事務所()
    本物 = 当.移行を完了する
    今の字 = {"字": "8:00 の言い換え"}

    def 移して字が言い換わる(口, 根id, *, 今=None):
        out = 本物(口, 根id, 今=今)
        g, 項, 値 = _日の所定(d)
        next(x for x in g[1:] if x[項] == "時間.日の所定")[値] = 今の字["字"]
        return out

    表 = {("時間.日の所定", "8:00"): {"後": "8:00 の言い換え", "訳": "作り物の訳", "元": "作り物-字の寄せ.json"}}
    monkeypatch.setattr(寄, "字の寄せの表", lambda *a, **k: 表)
    monkeypatch.setattr(当, "移行を完了する", 移して字が言い換わる)
    今の字["字"] = "8:00 の別の字"   # 寄せた字とも違う＝変わり
    n = 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=前.今)
    c = capsys.readouterr()
    assert n == 3, c
    照 = json.loads(c.out)["照らし"]
    assert any(x["種"] == "変わり" for 表_ in 照["会社"].values() for x in 表_["落ち・変わり"]), 照

    今の字["字"] = "8:00 の言い換え"
    monkeypatch.setattr(当, "移行を完了する", 本物)
    g, 項, 値 = _日の所定(d)
    next(x for x in g[1:] if x[項] == "時間.日の所定")[値] = "8:00 の言い換え"
    n = 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=前.今)
    c = capsys.readouterr()
    assert n == 0, c
    会社 = json.loads(c.out)["当てた"]["照らし"]["会社"]
    言 = [x for 表_ in 会社.values() for x in 表_["言い換え"]]
    assert 言 and all(x["訳"].startswith("字の寄せ（作り物-字の寄せ.json）: 作り物の訳") and x["項目"] == "時間.日の所定" for x in 言)
    assert all(表_["件数"]["落ち"] == 0 and 表_["件数"]["変わり"] == 0 for 表_ in 会社.values())
