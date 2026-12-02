"""回帰の見張り: パックの版と事務所の Drive の版を照らす 1 か所（drive口/置き場.py 事務所の物）と、Drive の版を書く 1 命令
（道具/移しを当てる.py --Driveの版を書く）。値は全部作り物（id は作り物の口が振る字だけ）。

- 照らす: 同じなら通る・違う／空／行が無い／タブが無いは 版が違う で止める（何も返さない・訳に id を出さない）・止めは毎回（覚えない）
- 抜け道は 1 つ: 版を照らさない内の口を呼ぶのは drive口/置き場.py と 道具/移しを当てる.py の --Driveの版を書く の 2 関数だけ
- 書く: 既定は乾いた回し（書かない）・--当てる で管理表を 9_履歴 へ控えてから書く・行が無ければ足す・同じなら何もしない
- 段の解決・決まりを集めるは「Drive の版」の行を会社の決まりとして読まない（型の口.Driveの版の行か）
- 作業中のパック（版に +未リリース）: 版の字は外さずに比べ、写しの印の無い Drive（本番）は止める・印の在る Drive（写し）は通る。
  --Driveの版を書く も作業中の版は写しにだけ書く（台帳 U1）。版の印のパックは印が無くても通る
"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from drive口 import 置き場 as 置き場の口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("移しを当てる_版", 根 / "道具" / "移しを当てる.py")
当 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(当)
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
所 = 型の口.Driveの版の所()
版 = 型の口.版()
既定のタブ = 型の口.タブの名(所["シート"], 所["タブ"])


写しの行 = [所["写しの項目"], "写し（作り物）", ""]


def _事務所(既定=None, *, 写し=True):
    """事務所の根と管理表だけの作り物。既定＝None ならタブを置かない、リストなら「既定」タブの行（見出しの下）。
    写し＝True なら末に「写し」の印の行を足す（作り物の事務所は写し＝作業中のパックでも回る）。"""
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    設定 = d.シートを作る(r, 型の口.Driveの名(所["シート"]))
    d.物[設定]["タブ"] = {}
    if 既定 is not None:
        d.物[設定]["タブ"][既定のタブ] = [["項目", "今の値", "適用開始"], *既定, *([list(写しの行)] if 写し else [])]
    return d, r, 設定


def test_パックの版は版の印の字で作業中の印を外さない():
    from 出口.名と版 import パックの版
    assert 版.startswith("v") and 版 == パックの版()
    assert 型の口.作業中の版か("v0.0.9+未リリース") and not 型の口.作業中の版か("v0.0.9")


@pytest.mark.parametrize("パック, Drive, 写し, 通る", [
    ("v0.0.9+未リリース", "v0.0.9+未リリース", False, False),   # 作業中 × 本番（印が無い）＝止める
    ("v0.0.9+未リリース", "v0.0.9+未リリース", True, True),     # 作業中 × 写し＝通る
    ("v0.0.9+未リリース", "v0.0.9", True, False),               # +未リリース を外して比べない
    ("v0.0.9", "v0.0.9+未リリース", True, False),
    ("v0.0.9", "v0.0.9", False, True),                         # 版の印のパック × 本番＝通る
    ("v0.0.9", "v0.0.9", True, True),                          # 版の印のパック × 写し＝通る
])
def test_作業中のパックは写しの印の在るDriveでだけ回る(monkeypatch, パック, Drive, 写し, 通る):
    monkeypatch.setattr(型の口, "版", lambda: パック)
    d, r, 設定 = _事務所([[所["項目"], Drive, ""]], 写し=写し)
    if 通る:
        assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定
        return
    with pytest.raises(置き場の口.版が違う) as e:
        置き場の口.事務所の物(d, r)
    訳 = str(e.value)
    assert パック in 訳 and "何も回さない" in 訳 and 設定 not in 訳 and r not in 訳
    if not 写し:
        assert "写しの印が無い" in 訳


def test_作業中の版は写しにだけ書く(monkeypatch, capsys):
    monkeypatch.setattr(型の口, "版", lambda: "v0.0.9+未リリース")
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=False)
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 2
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    assert "写しの印が無い" in capsys.readouterr().err
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=True)
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[1][:2] == [所["項目"], "v0.0.9+未リリース"]
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定


def test_版の印の版は印の無いDriveにも書ける(monkeypatch):
    monkeypatch.setattr(型の口, "版", lambda: "v0.0.9")
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=False)
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[1][:2] == [所["項目"], "v0.0.9"]


def test_写しの印の行は会社の決まりでない():
    assert 型の口.Driveの版の行か({所["項目の列"]: 所["写しの項目"], 所["値の列"]: "写し（作り物）"})


def test_同じ版なら通り_2度目は読まない(capsys):
    d, r, 設定 = _事務所([["作り物の項目", "1", ""], [所["項目"], 版, ""]])
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定
    d.物[設定]["タブ"][既定のタブ][2][1] = "v0.0.1"   # 照らせた口と根は覚える（同じ回の中で読み直さない）
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("既定, 字", [
    ([[所["項目"], "v0.0.1", ""]], "違う"),
    ([[所["項目"], "", ""]], "空"),
    ([["作り物の項目", "1", ""]], "空"),
    (None, "読めない"),
])
def test_違う_空_読めないは止めて何も返さず_idを出さない(既定, 字):
    d, r, 設定 = _事務所(既定)
    with pytest.raises(置き場の口.版が違う) as e:
        置き場の口.事務所の物(d, r)
    訳 = str(e.value)
    assert 字 in 訳 and 版 in 訳 and "何も回さない" in 訳
    assert 設定 not in 訳 and r not in 訳 and "http" not in 訳
    assert isinstance(e.value, 置き場の口.引けない)   # 引けない を受ける呼ぶ側はそのまま止まる


def test_止めは覚えず毎回止め_版を書けば通る():
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]])
    for _ in range(2):
        with pytest.raises(置き場の口.版が違う):
            置き場の口.事務所の物(d, r)
    assert _回す(d, r, "--当てる") == 0   # 版の違う Drive に版を書く道（--Driveの版を書く）は通る
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定


def test_止まると控えも置き場も引けない():
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]])
    with pytest.raises(置き場の口.版が違う):
        置き場の口.事務所の物を控える(d, r, 型の口.Driveの名(所["シート"]), 今)
    assert _控えと記録(d) == ([], [])


def test_版を照らさない内の口を呼ぶのは版を書く命令だけ():
    """抜け道を広げない: 照らさない内の口の名が出る file は 置き場.py と 移しを当てる.py だけで、移しを当てる.py の中では
    Driveの版の案・Driveの版を書く の 2 関数の中だけに在る（引数で照らしを切る口は作らない）。照らしの中身
    （_控える・_照らした根・_Driveの版を照らす）は 置き場.py の外（tests を除く）に出ない。"""
    import re
    名たち = ("_版を照らさずに事務所の物を引く", "_版を照らさずに控える")
    # 照らしの中身（照らした印・照らす口・物を渡す控え）は 置き場.py の外から触らない（自分で組んだ物を渡す・印を足すで抜けない）
    中の名たち = ("_控える", "_照らした根", "_Driveの版を照らす")

    def 出る所(名たち):
        式 = re.compile("|".join(rf"(?<![\w]){re.escape(n)}(?![\w])" for n in 名たち))
        return sorted(str(p.relative_to(根)) for p in 根.rglob("*.py")
                      if "tests" not in p.relative_to(根).parts and 式.search(p.read_text(encoding="utf-8")))
    assert 出る所(名たち) == ["drive口/置き場.py", "道具/移しを当てる.py"]
    assert 出る所(中の名たち) == ["drive口/置き場.py"]
    import ast
    木 = ast.parse((根 / "道具" / "移しを当てる.py").read_text(encoding="utf-8"))
    呼ぶ関数 = {f.name for f in ast.walk(木) if isinstance(f, ast.FunctionDef)
              for x in ast.walk(f) if isinstance(x, ast.Attribute) and x.attr in 名たち}
    assert 呼ぶ関数 == {"Driveの版の案", "Driveの版を書く"}
    import inspect
    assert list(inspect.signature(置き場の口.事務所の物).parameters) == ["口", "根id"]   # 照らしを切る引数を持たない
    assert list(inspect.signature(置き場の口.事務所の物を控える).parameters) == ["口", "根id", "名", "今"]


def test_Driveの版の行は会社の決まりでない():
    assert 型の口.Driveの版の行か({所["項目の列"]: 所["項目"], 所["値の列"]: 版})
    assert not 型の口.Driveの版の行か({所["項目の列"]: "作り物の項目", 所["値の列"]: "1"})


def _回す(d, r, *a):
    return 当.main(["--根", r, "--Driveの版を書く", *a], 口=d, 今=今)


def _既定(d, 設定):
    return d.物[設定]["タブ"][既定のタブ]


def _控えと記録(d):
    名 = [x["name"] for x in d.物.values()]
    return [x for x in 名 if x.startswith(置き場の口.控えの頭)], [x for x in 名 if x.startswith(当.記録の頭)]


def test_乾いた回しは書かない(capsys):
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]])
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r) == 0
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["Drive の版"] == {"する": "書く", "前": "v0.0.1", "後": 版}
    assert 設定 not in json.dumps(out, ensure_ascii=False)


def test_当てると控えてから今の値を書き_2度目は何もしない(capsys):
    d, r, 設定 = _事務所([["作り物の項目", "1", ""], [所["項目"], "v0.0.1", "作り物の日"]])
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[2] == [所["項目"], 版, "作り物の日"]
    assert _既定(d, 設定)[1] == ["作り物の項目", "1", ""]   # ほかの行は触らない
    控え, 記録 = _控えと記録(d)
    assert len(控え) == 1 and 控え[0].endswith(型の口.Driveの名(所["シート"])) and len(記録) == 1
    capsys.readouterr()
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["Drive の版"]["する"] == "無い"
    assert _控えと記録(d) == (控え, 記録)   # 同じなら控えも記録も置かない


def test_行が無ければ足す():
    d, r, 設定 = _事務所([["作り物の項目", "1", ""]])
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[-1][:2] == [所["項目"], 版]


@pytest.mark.parametrize("既定", [None, [[所["項目"], "v0.0.1", ""], [所["項目"], "v0.0.2", ""]]])
def test_タブが無い_行が2つは書かずに止める(capsys, 既定):
    d, r, _ = _事務所(既定)
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 2
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    assert r not in capsys.readouterr().err


def test_案の後に変わったら書かずに止める():
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]])
    案 = 当.Driveの版の案(d, r)
    _既定(d, 設定).append(["ほかの人の行", "1", ""])
    with pytest.raises(当.止める, match="変わった"):
        当.Driveの版を書く(d, r, 案, 今=今)
    assert _控えと記録(d) == ([], [])


def test_ほかの絞りと一緒には渡さない():
    d, r, _ = _事務所([[所["項目"], "v0.0.1", ""]])
    assert _回す(d, r, "--会社", "作り物") == 2


def test_Driveの版は管理表の既定のタブから読む():
    """Drive の版の置き場は 管理表「既定」（8_事務所の既定）。作り物の Drive口 の 管理表 から 置き場.Driveの版を読む で引ける。"""
    assert 所["シート"] == 型の口.管理表の役 and 所["タブ"] == "既定"
    assert 既定のタブ == 型の口.タブの名("管理表", "既定") == "8_事務所の既定"
    d, r, 設定 = _事務所([["作り物の項目", "1", ""], [所["項目"], "v0.0.7", ""]])
    assert 置き場の口.Driveの版を読む(d, {型の口.Driveの名(所["シート"]): 設定}) == "v0.0.7"
