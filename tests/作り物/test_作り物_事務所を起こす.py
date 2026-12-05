"""回帰の見張り: 空の事務所の根に事務所の物を型から起こす 1 命令（道具/移しを当てる.py --部品 事務所を起こす）。値は全部作り物（id は作り物の口が振る字だけ）。

- 起こす物は 型.json の 木.事務所の物 の役ちょうど（名・種類）。シートのタブ・見出し・0_一覧 の式と守り・md の中身が型どおり
- 既定は乾いた回し（書かない）・空でない根は何も書かずに 2 で止める・出す字に id を出さない
- 9_履歴 を最初に起こす（書いた記録の口が名で引く置き場）・26 列を超える見出しも書ける
- 起こした後に 事務所の物 を引け、道具/移しを当てる.py --Driveの版を書く が乾いた回しも --当てる も通る
"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import drive口
from drive口 import 置き場 as 置き場の口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]


def _読む(名: str, 道: Path):
    s = importlib.util.spec_from_file_location(名, 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


起 = _読む("事務所を起こす", 根 / "道具" / "移し" / "事務所を起こす.py")
当 = _読む("移しを当てる_起こす", 根 / "道具" / "移しを当てる.py")


def _起こす(argv, *, 口):
    """起こすは 道具/移しを当てる.py --部品 事務所を起こす でだけ回る（形を書く命令は 1 つ）。"""
    return 当.main(["--部品", "事務所を起こす", *argv], 口=口)
今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
所 = 型の口.Driveの版の所()


def _空():
    d = 作り物のDrive()
    return d, d.根を作る("給与計算")


def _写し(d):
    return json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=repr)


def _起こした():
    d, r = _空()
    assert _起こす(["--根", r, "--当てる"], 口=d) == 0
    return d, r


def _本の型() -> dict[str, list[tuple[str, dict]]]:
    """本の名 → [(Drive のタブの名, 型のタブ)]（型の口から引き直す＝命令の組み方を写さない）。"""
    out: dict[str, list] = {}
    for シート, タブたち in [(s["シート"], s["タブ"]) for s in 型の口.型()["シート"] if not s.get("置き場")] + [
            ("管理表", 型の口._管理表の型()["タブ"])]:
        for t in タブたち:
            out.setdefault(型の口.タブの本(シート, t["タブ"]), []).append((シート, t))
    return out


def test_起こす物は木の事務所の物ちょうど():
    物 = 起.起こす物()
    assert sorted(x["名"] for x in 物) == sorted(型の口.Driveの名(役) for 役 in 型の口.木()["事務所の物"])
    assert 物[0]["名"] == 型の口.Driveの名("履歴")   # 書いた記録の置き場を最初に起こす
    種類 = {x["名"]: x["種類"] for x in 物}
    assert {n for n, k in 種類.items() if k == "シート"} == set(_本の型())
    assert 種類["事務所のルール.md"] == "md"
    assert 種類[型の口.Driveの名("会社たち")] == "フォルダ"


def test_乾いた回しは書かず_idを出さない(capsys):
    d, r = _空()
    前 = _写し(d)
    assert _起こす(["--根", r], 口=d) == 0
    assert _写し(d) == 前
    出 = capsys.readouterr()
    assert json.loads(出.out)["乾いた回し"] is True
    assert r not in 出.out + 出.err


def test_空でない根は何も書かずに止める(capsys):
    d, r = _空()
    d.フォルダを作る(r, "何か")
    前 = _写し(d)
    assert _起こす(["--根", r, "--当てる"], 口=d) == 2
    assert _写し(d) == 前
    assert "空でない" in capsys.readouterr().err


def test_根が無ければ止める(monkeypatch):
    monkeypatch.delenv("PAYROLL_OFFICE_ROOT_ID", raising=False)
    assert _起こす([], 口=作り物のDrive()) == 2


def test_起こした物は型どおり(capsys):
    d, r = _起こした()
    出 = capsys.readouterr()
    for i in d.物:
        assert i not in 出.out + 出.err   # 出す字に id を出さない
    物 = 置き場の口._版を照らさずに事務所の物を引く(d, r)
    for 本, タブたち in _本の型().items():
        sid = 物[本]
        assert d.タブを並べる(sid) == [型の口.タブの名(s, t["タブ"]) for s, t in タブたち]
        for シート, t in タブたち:
            名 = 型の口.タブの名(シート, t["タブ"])
            if t.get("形") == "見る":
                assert d.表を読む(sid, drive口.範囲(名), 式で=True) == [[t["式"]]]
                assert 名 in d.物[sid]["守り"]
            else:
                assert d.表を読む(sid, drive口.範囲(名)) == [list(型の口.Driveの見出し(シート, t["タブ"]))]
    assert d.ファイルを読む(物["事務所のルール.md"]).decode("utf-8") == 型の口.雛形("事務所のルール.md")
    for 役 in ("履歴", "会社たち", "答えの原本"):
        assert d.子を並べる(物[型の口.Driveの名(役)]) == []


def test_起こした後に_Driveの版を書くが通る():
    d, r = _起こした()
    管理 = d.名で引く(r, 型の口.Driveの名(所["シート"]))["id"]
    既定 = 型の口.タブの名(所["シート"], 所["タブ"])
    assert d.物[管理]["タブ"][既定] == [list(型の口.Driveの見出し(所["シート"], 所["タブ"]))]   # 版の行は無い＝これから書く
    d.物[管理]["タブ"][既定].append([所["写しの項目"], "写し（作り物）", ""])   # 作業中のパックは写しの印の在る Drive にだけ書く
    for x in d.物.values():   # 作り物は式を計算しない＝Google が 0_一覧 の式を計算した見出しを置く
        for 名, 表 in x.get("タブ", {}).items():
            t = next((t for t in 型の口.シートの型("質問と回答")["タブ"] if t.get("形") == "見る" and t["名"] == 名), None)
            if t:
                x.setdefault("計算結果", {})[名] = [list(t["見せる列"])]
    assert 当.main(["--根", r, "--Driveの版を書く"], 口=d, 今=今) == 0
    assert 当.main(["--根", r, "--Driveの版を書く", "--当てる"], 口=d, 今=今) == 0
    置き場の口.事務所の物(d, r)   # 版を照らして通る（版が違う なら上がる）


def test_書く途中で止まれば3(monkeypatch, capsys):
    d, r = _空()

    def 落ちる(*a, **k):
        raise RuntimeError("作り物の失敗")
    monkeypatch.setattr(d, "ファイルを置く", 落ちる)
    assert _起こす(["--根", r, "--当てる"], 口=d) == 3
    assert "根を空にしてから" in capsys.readouterr().err
