"""回帰の見張り: パックの形の版（vX.Y）と事務所の Drive の版を照らす 1 か所（drive口/置き場.py 事務所の物）と、Drive の版を書く 1 命令
（道具/移しを当てる.py --Driveの版を書く）。値は全部作り物（id は作り物の口が振る字だけ）。

- 照らす: 同じなら通る・違う／空／行が無い／タブが無いは 版が違う で止める（何も返さない・訳に id を出さない）・止めは毎回（覚えない）
- 抜け道は 1 つ: 版を照らさない内の口を呼ぶのは drive口/置き場.py と 道具/移しを当てる.py の --Driveの版を書く の 2 関数だけ
- 書く: 既定は乾いた回し（書かない）・--当てる で管理表を 9_履歴 へ控えてから書く・行が無ければ足す・同じなら何もしない
- 段の解決・決まりを集めるは「Drive の版」の行を会社の決まりとして読まない（型の口.Driveの版の行か）
- 作業中のパック（版に +未リリース）: 版の字は外さずに比べ、写しの印の無い Drive（本番）は止める・印の在る Drive（写し）は通る。
  --Driveの版を書く も作業中の版は写しにだけ書く（台帳 U1）。版の印のパックは印が無くても通る
- 形の版（型の口.形の版）: パックの版 vX.Y.Z の中の位まで。作業中は断片の `- Drive の形が変わる: ` の行で中を 1 上げる。
  前の Drive が書いた vX.Y.Z は vX.Y として照らす（同じ形なら通る・--Driveの版を書く が vX.Y の字へ書き直す）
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
import 作り物の顧客ID as 顧客

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("移しを当てる_版", 根 / "道具" / "移しを当てる.py")
当 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(当)
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
所 = 型の口.Driveの版の所()
版 = 型の口.形の版()
既定のタブ = 型の口.タブの名(所["シート"], 所["タブ"])


写しの行 = [所["写しの項目"], "写し（作り物）", ""]


def _事務所(既定=None, *, 写し=True):
    """移行の残りが無い空の表の作り物。既定＝None なら既定タブを置かない、リストならその行（見出しの下）。
    写し＝True なら末に「写し」の印の行を足す（作り物の事務所は写し＝作業中のパックでも回る）。"""
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    設定 = d.シートを作る(r, 型の口.Driveの名(所["シート"]))
    d.物[設定]["タブ"] = {
        型の口.タブの名("管理表", t): [型の口.見出し("管理表", t)]
        for t in ("月の表", "会社", "置き場", "出した物", "突き合わせの記録", "確認ページ")}
    if 既定 is not None:
        d.物[設定]["タブ"][既定のタブ] = [型の口.Driveの見出し(所["シート"], 所["タブ"]), *既定, *([list(写しの行)] if 写し else [])]
    本たち = {}
    for 役 in ("マスタ", "質問と回答"):
        型 = 型の口.シートの型(役)
        for t in 型["タブ"]:
            本 = 型の口.タブの本(型["シート"], t["タブ"])
            if 本 not in 本たち:
                本たち[本] = d.シートを作る(r, 本)
            d.物[本たち[本]]["タブ"][t["名"]] = (
                [[t["式"]]] if t.get("形") == "見る" else [型の口.Driveの見出し(型["シート"], t["タブ"])])
            if t.get("形") == "見る":
                d.物[本たち[本]].setdefault("計算結果", {})[t["名"]] = [list(t["見せる列"])]
    return d, r, 設定


def test_パックの版は版の印の字で作業中の印を外さない():
    from 出口.版の口 import パックの版
    assert 型の口.版() == パックの版() and 型の口.版().startswith("v")
    assert 版.startswith("v") and 版 == 型の口.形の版()
    assert 型の口.作業中の版か(型の口.版()) == 型の口.作業中の版か(版)   # 形の版も +未リリース を外さない
    assert 型の口.作業中の版か("v0.0.9+未リリース") and not 型の口.作業中の版か("v0.0.9")


@pytest.mark.parametrize("パックの版, 印, 形", [
    ("v0.64.3", False, "v0.64"),                   # 出した版＝中の位まで
    ("v0.64.3", True, "v0.64"),                    # 出した版は断片を見ない
    ("v0.64.3+未リリース", False, "v0.64+未リリース"),   # 作業中・形は変わらない＝今の中のまま
    ("v0.64.3+未リリース", True, "v0.65+未リリース"),    # 作業中・断片に形が変わる印＝中を 1 上げる
    ("v1.9.0+未リリース", True, "v1.10+未リリース"),
    ("", False, ""),                               # 読めなければ空
])
def test_形の版はパックの版の中の位までで_形が変わる印で中を上げる(monkeypatch, パックの版, 印, 形):
    monkeypatch.setattr(型の口, "版", lambda: パックの版)
    monkeypatch.setattr(型の口, "_形が変わる断片が在る", lambda *a: 印)
    assert 型の口.形の版() == 形


def test_形が変わる印は断片の行の頭だけを見る(tmp_path):
    d = tmp_path / "CHANGELOG.d"
    d.mkdir()
    (d / "README.md").write_text(f"{型の口.形が変わる印}README は断片でない\n", encoding="utf-8")
    assert not 型の口._形が変わる断片が在る(tmp_path)
    (d / "20990101-a.txt").write_text(f"- 甲の直し（{型の口.形が変わる印.strip()} とは書かない）\n", encoding="utf-8")
    assert not 型の口._形が変わる断片が在る(tmp_path)
    (d / "20990101-b.txt").write_text(f"- 乙の直し\n{型の口.形が変わる印}列を足した\n", encoding="utf-8")
    assert 型の口._形が変わる断片が在る(tmp_path)
    assert not 型の口._形が変わる断片が在る(tmp_path / "無い")


@pytest.mark.parametrize("字, 形", [
    ("v0.64.3", "v0.64"), ("v0.64", "v0.64"), (" v0.64.3+未リリース ", "v0.64+未リリース"),
    ("v0.64+未リリース", "v0.64+未リリース"), ("", ""), ("作り物", "作り物"),
])
def test_前の形の版の字は形の版に直して読む(字, 形):
    assert 型の口.形の版の字(字) == 形


@pytest.mark.parametrize("Drive, パック, 写し, 前", [
    ("v0.63", "v0.64", False, True),
    ("v0.63.2", "v0.64", False, True),             # 前の Drive の 3 段の値も読む
    ("v0.64.1", "v0.64", False, False),            # 同じ形（小はパックだけの直し）＝前でない
    ("v0.64", "v0.64", False, False),
    ("v0.65", "v0.64", False, False),              # 新しい
    ("v0.64", "v0.64+未リリース", False, True),     # 出した形の Drive を作業中のパックが写しで移せる
    ("v0.64+未リリース", "v0.65+未リリース", True, True),
    ("v0.64+未リリース", "v0.65+未リリース", False, False),   # 作業中の字は写しの時だけ読む
    ("作り物", "v0.64", False, False),
])
def test_前の版かは形の版で比べる(Drive, パック, 写し, 前):
    assert 置き場の口.前の版か(Drive, パック, 写し=写し) is 前


@pytest.mark.parametrize("パック, Drive, 写し", [
    ("v0.9", "v0.9.3", False),                    # 前の Drive の vX.Y.Z は同じ形なら止めない
    ("v0.9+未リリース", "v0.9.3+未リリース", True),
])
def test_前の形の版の字のDriveも同じ形なら通る(monkeypatch, パック, Drive, 写し):
    monkeypatch.setattr(型の口, "形の版", lambda: パック)
    d, r, 設定 = _事務所([[所["項目"], Drive, ""]], 写し=写し)
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定


def test_前の形の版の字は形の版の字へ書き直す(monkeypatch, capsys):
    monkeypatch.setattr(型の口, "形の版", lambda: "v0.9")
    d, r, 設定 = _事務所([[所["項目"], "v0.9.3", ""]], 写し=False)
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["Drive の版"] == {"する": "書く", "前": "v0.9.3", "後": "v0.9"}
    assert _既定(d, 設定)[1][:2] == [所["項目"], "v0.9"]


@pytest.mark.parametrize("パック, Drive, 写し, 通る", [
    ("v0.9+未リリース", "v0.9+未リリース", False, False),   # 作業中 × 本番（印が無い）＝止める
    ("v0.9+未リリース", "v0.9+未リリース", True, True),     # 作業中 × 写し＝通る
    ("v0.9+未リリース", "v0.9", True, False),               # +未リリース を外して比べない
    ("v0.9", "v0.9+未リリース", True, False),
    ("v0.9", "v0.9", False, True),                         # 版の印のパック × 本番＝通る
    ("v0.9", "v0.9", True, True),                          # 版の印のパック × 写し＝通る
])
def test_作業中のパックは写しの印の在るDriveでだけ回る(monkeypatch, パック, Drive, 写し, 通る):
    monkeypatch.setattr(型の口, "形の版", lambda: パック)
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
    monkeypatch.setattr(型の口, "形の版", lambda: "v0.9+未リリース")
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=False)
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 2
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    assert "写しの印が無い" in capsys.readouterr().err
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=True)
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[1][:2] == [所["項目"], "v0.9+未リリース"]
    assert 置き場の口.事務所の物(d, r)[型の口.Driveの名(所["シート"])] == 設定


def test_版の印の版は印の無いDriveにも書ける(monkeypatch):
    monkeypatch.setattr(型の口, "形の版", lambda: "v0.9")
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]], 写し=False)
    assert _回す(d, r, "--当てる") == 0
    assert _既定(d, 設定)[1][:2] == [所["項目"], "v0.9"]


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
    """Drive の版の置き場は 管理表「既定」（6_事務所の既定）。作り物の Drive口 の 管理表 から 置き場.Driveの版を読む で引ける。"""
    assert 所["シート"] == 型の口.管理表の役 and 所["タブ"] == "既定"
    assert 既定のタブ == 型の口.タブの名("管理表", "既定") == "6_事務所の既定"
    d, r, 設定 = _事務所([["作り物の項目", "1", ""], [所["項目"], "v0.0.7", ""]])
    assert 置き場の口.Driveの版を読む(d, {型の口.Driveの名(所["シート"]): 設定}) == "v0.0.7"


def _移す値のある事務所(*, Drive="v0.0.1"):
    """社員の前の列を締めのルールへコピーし、読戻してから元を空にする最小の値。"""
    d, r, 管 = _事務所([[所["項目"], Drive, ""]])
    h = 型の口.見出し("管理表", "会社")
    d.物[管]["タブ"][型の口.タブの名("管理表", "会社")].append([
        {"顧客ID": 顧客.自社, "会社": "作り物A", "組": "作り物の組", "状態": "毎月"}.get(c, "") for c in h])
    マ = 型の口.名("マスタ")
    本 = d.名で引く(r, 型の口.タブの本(マ, "社員"))["id"]
    社 = 型の口.タブの名(マ, "社員")
    h = [*型の口.Driveの見出し(マ, "社員"), "時間.日の所定"]
    d.物[本]["タブ"][社] = [h, [
        {"顧客ID": 顧客.自社, "社員ID": "1", "氏名": "作り物 一", "時間.日の所定": "8:00"}.get(c, "") for c in h]]
    先 = 型の口.タブの名(マ, "締めのルール")
    return d, r, 管, 本, 社, 先


def _残った元(d, 本, 社):
    g = d.物[本]["タブ"][社]
    return g[1][g[0].index("時間.日の所定")]


def test_乾いた版更新は必要な移行を示し値も版も変えない(capsys):
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["移行"]["残り"] and not out["完了"]
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前


@pytest.mark.parametrize("同じ版", [False, True])
def test_版更新はコピーと元の片付けを読み直して終えてから版を記入する(capsys, 同じ版):
    d, r, 管, 本, 社, 先 = _移す値のある事務所(Drive=版 if 同じ版 else "v0.0.1")
    書く = d.表へ書く

    def 最後に版を書く(sid, 範囲, 値):
        if sid == 管 and 値 == [[版]]:
            assert _残った元(d, 本, 社) == ""
            assert len(d.物[本]["タブ"][先]) == 2
        return 書く(sid, 範囲, 値)
    d.表へ書く = 最後に版を書く
    assert _回す(d, r, "--当てる") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["完了"] and out["当てた"]["移行"]["回数"] >= 2
    assert _残った元(d, 本, 社) == ""
    assert len(d.物[本]["タブ"][先]) == 2
    assert _既定(d, 管)[1][1] == 版
    控え, 記録 = _控えと記録(d)
    assert len(控え) == len(set(控え)) and len(記録) == len(set(記録))   # 同じ秒の複数回も別の控え・記録
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["当てた"]["移行"]["回数"] == 0
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前


def test_直接版を書く口でも移せない値が残れば版を進めない():
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    h = d.物[本]["タブ"][先][0]
    d.物[本]["タブ"][先].append([
        {"顧客ID": 顧客.自社, "段": "人", "対象": "1", "項目": "時間.日の所定", "値": "7:00", "出所": "作り物の問い"}.get(c, "") for c in h])
    案 = 当.Driveの版の案(d, r)
    with pytest.raises(当.止める, match="未完了"):
        当.Driveの版を書く(d, r, 案, 今=今)
    assert _既定(d, 管)[1][1] == "v0.0.1" and _残った元(d, 本, 社) == "8:00"


def test_コピー成功後に応答が落ちても旧版のまま再開でき二重追加しない(capsys):
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    足す = d.表へまとめて書く   # 足す行もシートごとの まとめて書く 1 回に入る
    落とした = []

    def 書いてから落ちる(sid, 書く, **k):
        足す(sid, 書く, **k)
        if sid == 本 and any(先 in 範囲 for 範囲, _ in 書く):
            落とした.append(sid)
            raise RuntimeError("作り物の応答欠落")
    d.表へまとめて書く = 書いてから落ちる
    assert _回す(d, r, "--当てる") == 3
    assert 落とした   # 差し替えた口が本当に呼ばれて落ちた
    capsys.readouterr()
    assert _既定(d, 管)[1][1] == "v0.0.1" and _残った元(d, 本, 社) == "8:00"
    assert len(d.物[本]["タブ"][先]) == 2
    d.表へまとめて書く = 足す
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert len(d.物[本]["タブ"][先]) == 2 and _残った元(d, 本, 社) == ""
    控え, 記録 = _控えと記録(d)
    assert len(控え) == len(set(控え)) and len(記録) == len(set(記録))   # 同じ時刻を渡した再開でも衝突しない


def test_書込が反映されなければその回の読戻しで未完了にする(capsys):
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    足す = d.表へ書く   # 足す行もシートごとの まとめて書く 1 回に入り、作り物の まとめて書く は範囲ごとに 表へ書く を通る
    落とした = []

    def 足していない(sid, 範囲, 値, **k):   # Drive が書いたと答えても値が載らない＝まとめて書く の後の読み返しが見つける
        if sid == 本 and 先 in 範囲:
            落とした.append(sid)
            return
        return 足す(sid, 範囲, 値, **k)
    d.表へ書く = 足していない
    assert _回す(d, r, "--当てる") == 3
    assert 落とした   # 差し替えた口が本当に呼ばれて先のタブを書かなかった
    assert "読戻し" in capsys.readouterr().err
    assert _既定(d, 管)[1][1] == "v0.0.1" and _残った元(d, 本, 社) == "8:00"


def test_変換結果が別の有効な支給月でも読戻し不一致なら版を進めない(capsys):
    from 初期設定 import 質問と回答 as qa
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    q = d.名で引く(r, qa.ファイル())["id"]
    g = d.物[q]["タブ"][qa.Driveのタブ("問い")]
    h = g[0]
    g.append([{"問いの鍵": "作り物の問い1", "顧客ID": 顧客.自社, "聞いた支給月": "2099.01支給",
               "問いの文": "作り物の問い", "状態": qa.まだ聞いていない}.get(c, "") for c in h])
    一覧 = next(t for t in 型の口.シートの型("質問と回答")["タブ"] if t.get("形") == "見る")
    d.物[q]["計算結果"][一覧["名"]].append(["作り物の問い1", 顧客.自社, "2099-02", qa.まだ聞いていない, "作り物の問い", "", "", "", ""])
    書く = d.表へ書く

    def 別の有効な月になる(sid, 範囲, 値, **kwargs):
        if sid == q and 値 == [["2099-01"]]:
            値 = [["2099-02"]]
        書く(sid, 範囲, 値, **kwargs)
    d.表へ書く = 別の有効な月になる
    assert _回す(d, r, "--当てる") == 3
    出た = capsys.readouterr()
    assert "読戻し" in 出た.err and not json.loads(出た.out)["完了"]
    assert g[1][h.index("聞いた支給月")] == "2099-02"   # 構文は正しいので単なる再点検では見つからない
    assert 当.点.移行の残り(当.点.移行を点検(当._版まで移す口(d), r)) == []
    assert _既定(d, 管)[1][1] == "v0.0.1"
    記録 = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(当.記録の頭)]
    assert 記録[-1]["状態"] == "止まった" and "読戻し" in 記録[-1]["止まった"]


def test_移行後の読戻し失敗では版を進めず再点検から再開する(monkeypatch, capsys):
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    点検 = 当.点.移行を点検
    回数 = 0

    def 読み直せない(*a, **kw):
        nonlocal 回数
        回数 += 1
        if 回数 == 3:   # 乾いた計画・適用前の計画の後、初回適用の読戻し
            raise RuntimeError("作り物の読取失敗")
        return 点検(*a, **kw)
    monkeypatch.setattr(当.点, "移行を点検", 読み直せない)
    assert _回す(d, r, "--当てる") == 3
    assert "読み切れない" in capsys.readouterr().err
    assert _既定(d, 管)[1][1] == "v0.0.1"
    monkeypatch.setattr(当.点, "移行を点検", 点検)
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert _残った元(d, 本, 社) == "" and len(d.物[本]["タブ"][先]) == 2


def test_版を書いた読戻しが失敗すれば完了を返さず同じ命令で確かめ直せる(capsys):
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    書く, 読む = d.表へ書く, d.表を読む
    書いた = False

    def 版を書く(sid, 範囲, 値):
        nonlocal 書いた
        書く(sid, 範囲, 値)
        if sid == 管 and 値 == [[版]]:
            書いた = True

    def 読み直せない(sid, 範囲, **kwargs):
        if 書いた and sid == 管 and 既定のタブ in 範囲:
            raise RuntimeError("作り物の読取失敗")
        return 読む(sid, 範囲, **kwargs)
    d.表へ書く, d.表を読む = 版を書く, 読み直せない
    assert _回す(d, r, "--当てる") == 3
    out = json.loads(capsys.readouterr().out)
    assert not out["完了"]
    記録 = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(当.記録の頭)]
    assert 記録[-1]["状態"] == "止まった"
    d.表へ書く, d.表を読む = 書く, 読む
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["完了"]


def test_単発の適用は移行の途中でも版を書かない(capsys):
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    assert 当.main(["--根", r, "--当てる"], 口=d, 今=今) == 0
    capsys.readouterr()
    assert _既定(d, 管)[1][1] == "v0.0.1" and _残った元(d, 本, 社) == "8:00"
    assert len(d.物[本]["タブ"][先]) == 2


def test_質問と回答の列と参照も移して読戻してから版を書く(capsys):
    from 初期設定 import 質問と回答 as qa
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    q = d.名で引く(r, qa.ファイル())["id"]
    ts = d.物[q]["タブ"]
    問い, 答え, 振り = (qa.Driveのタブ(t) for t in ("問い", "答え", "振り分け"))
    ts[問い][0].append("宛先")
    ts[答え][0].remove("年度")   # 標準の列補完 → 専用の意味を保った参照変換の順で進める
    一覧 = next(t["名"] for t in 型の口.シートの型("質問と回答")["タブ"] if t.get("形") == "見る")
    del ts[一覧]
    h = ts[振り][0]
    ts[振り].append([{"問いの鍵": "作り物の問い1", "顧客ID": 顧客.自社,
                      "反映先": "マスタ/支給控除の項目/割増の基礎", "何を": "作り物の手当", "値": "含む"}.get(c, "") for c in h])
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r) == 0
    乾いた = json.loads(capsys.readouterr().out)
    assert "質問と回答の専用口" in 乾いた["移行"]
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前
    書く = d.表へ書く

    def 参照が移った後だけ版を書く(sid, 範囲, 値, **kwargs):
        if sid == 管 and 値 == [[版]]:
            assert "宛先" not in ts[問い][0] and "年度" in ts[答え][0]
            assert ts[振り][1][h.index("反映先")] == "マスタ/支給控除の項目/作り物の手当/割増の基礎"
            assert ts[振り][1][h.index("何を")] == "割増の基礎"
            assert ts[一覧][0][0].startswith("=")
        書く(sid, 範囲, 値, **kwargs)
    d.表へ書く = 参照が移った後だけ版を書く
    assert _回す(d, r, "--当てる") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["完了"] and any(x.get("部品") == "質問と回答" for x in out["当てた"]["移行"]["当てた"])
    assert _既定(d, 管)[1][1] == 版
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["当てた"]["移行"]["回数"] == 0
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前


@pytest.mark.parametrize("空の見出し", [[], [["項目"]]])
def test_旧既定の新タブ作成や見出し記入で止まっても旧値から再開できる(capsys, 空の見出し):
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""], ["作り物の項目", "残す値", ""]])
    前のタブ = 当._既定のタブ().形.前の形の既定のタブ
    ts = d.物[管]["タブ"]
    ts[前のタブ], ts[既定のタブ] = ts[既定のタブ], 空の見出し
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["完了"]
    assert len(ts[前のタブ]) == 1
    assert ["作り物の項目", "残す値", "", "", ""] in ts[既定のタブ]
    assert next(x[1] for x in ts[既定のタブ][1:] if x[0] == 所["項目"]) == 版


def test_変わり続ける案でも有限回で止まり版を記入しない(monkeypatch, capsys):
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    読んだ, 当てた = 0, []

    def 収まらない(*args):
        nonlocal 読んだ
        読んだ += 1
        # 点検部品が毎回違う案を出し続ける故障。無限に書かず、同一案の検知とは別の上限で止める。
        計画 = {"事務所": {"書く": [{"値": str(読んだ)}], "足す": [], "消す": [], "広げる": [], "当てない": [], "問う物": []}}
        return {}, 計画, ["事務所: 書く物 1 件"]
    monkeypatch.setattr(当, "_移行を読む", 収まらない)
    monkeypatch.setattr(当, "当てる", lambda *a, **kw: 当てた.append(True) or {"記録": "作り物の記録"})
    assert _回す(d, r, "--当てる") == 3
    assert "回で収まらない" in capsys.readouterr().err
    assert 1 < len(当てた) < 100 and _既定(d, 管)[1][1] == "v0.0.1"


def test_専用口の書込が反映されなければファイルの版だけ進んでも完了しない(capsys):
    from 初期設定 import 質問と回答 as qa
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    q = d.名で引く(r, qa.ファイル())["id"]
    一覧 = next(t["名"] for t in 型の口.シートの型("質問と回答")["タブ"] if t.get("形") == "見る")
    d.物[q]["タブ"][一覧] = []
    前の版, 式を書く = d.版を読む(q), d.式を書く
    d.式を書く = lambda *args, **kwargs: None   # 式は書けず、後のタブ保護だけが成功してファイルの版が進む
    assert _回す(d, r, "--当てる") == 3
    assert "未完了" in capsys.readouterr().err
    専用 = 当.点.部品を読む()["質問と回答"]
    記録 = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(専用.記録の頭)]
    assert len(記録) == 1 and 記録[0]["状態"] == "止まった" and "一覧の式の読戻しが型の正本と違う" in 記録[0]["止まった"]
    assert d.版を読む(q) != 前の版 and _既定(d, 管)[1][1] == "v0.0.1"
    d.式を書く = 式を書く
    assert _回す(d, r, "--当てる") == 0
    assert json.loads(capsys.readouterr().out)["完了"]


def test_必要な移行部品が欠けたまま版を書けない(monkeypatch, capsys):
    d, r, 管 = _事務所([[所["項目"], "v0.0.1", ""]])
    部品 = 当.点.部品を読む()
    del 部品["質問と回答"]
    monkeypatch.setattr(当.点, "部品を読む", lambda *args: 部品)
    前 = json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)
    assert _回す(d, r, "--当てる") == 3
    assert "未完了" in capsys.readouterr().err
    assert json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr) == 前


def _住民税の行(d, r, **値):
    """マスタ 住民税と委託 に 1 行を足す（作り物の値）。"""
    マ = 型の口.名("マスタ")
    本 = d.名で引く(r, 型の口.タブの本(マ, "住民税と委託"))["id"]
    タ = 型の口.タブの名(マ, "住民税と委託")
    h = d.物[本]["タブ"][タ][0]
    d.物[本]["タブ"][タ].append([値.get(c, "") for c in h])
    return 本, タ


def test_答え待ちの問いだけが残る時は版を書き_数を記録に残す(capsys):
    """答え待ち＝新しい置き場に値がまだ無い（住民税の年度が空）。計算の時に新しい版がその月を止めて問う＝版を書く関所を止めない。"""
    d, r, 設定 = _事務所([[所["項目"], "v0.0.1", ""]])
    名 = sorted(当.点.段の解決.年度つきの名)[0]
    _住民税の行(d, r, 顧客ID=顧客.自社, 社員ID="1", 種=名, 額="1000", 年度="")
    結果 = 当.点.移行を点検(当._版まで移す口(d), r)
    assert 当.点.移行の残り(結果) == [] and 当.点.答え待ちの数(結果) == 1
    assert _回す(d, r, "--当てる") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["完了"] and out["移行"]["答え待ち"] == 1 and out["当てた"]["移行"]["答え待ち"] == 1
    assert _既定(d, 設定)[1][1] == 版
    記録 = [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(当.記録の頭)]
    assert 記録[-1]["状態"] == "済んだ" and 記録[-1]["答え待ちで残した問いの数"] == 1   # 9_履歴 の記録


def test_置き場の残りが1つでも在れば答え待ちと一緒でも版を書かない():
    """置き場の残り＝新しい版が読まずに飛ばす値（社員の前の列に残った時間.日の所定・新しい置き場の値と食い違う）。
    答え待ち（住民税の年度が空）が一緒に在っても関所は止め、版も元の値も変えない。"""
    d, r, 管, 本, 社, 先 = _移す値のある事務所()
    h = d.物[本]["タブ"][先][0]
    d.物[本]["タブ"][先].append([
        {"顧客ID": 顧客.自社, "段": "人", "対象": "1", "項目": "時間.日の所定", "値": "7:00", "出所": "作り物の問い"}.get(c, "") for c in h])
    前の答え待ち = 当.点.答え待ちの数(当.点.移行を点検(当._版まで移す口(d), r))
    名 = sorted(当.点.段の解決.年度つきの名)[0]
    _住民税の行(d, r, 顧客ID=顧客.自社, 社員ID="1", 種=名, 額="1000", 年度="")
    結果 = 当.点.移行を点検(当._版まで移す口(d), r)
    assert 当.点.移行の残り(結果) and 当.点.答え待ちの数(結果) == 前の答え待ち + 1
    案 = 当.Driveの版の案(d, r)
    with pytest.raises(当.止める, match="未完了"):
        当.Driveの版を書く(d, r, 案, 今=今)
    assert _既定(d, 管)[1][1] == "v0.0.1" and _残った元(d, 本, 社) == "8:00"
