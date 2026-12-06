"""実際の 出す の道（作り物の Drive から 1 命令）で勤怠の照らしが効き、照らしで止めた日が 読んだままの勤怠 の 要確認 へ戻る。
出す は 1_届いた物 の file の名（原本の名たち）を読んで 月次._回す へ渡し、返りの 要確認へ戻す行 を 台帳の形.止めた行を要確認へ の形で
年の台帳へ書く。値は全部作り物。"""
import importlib.util
import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
_spec = importlib.util.spec_from_file_location("照らしで止めた日_頭から", Path(__file__).parent / "test_出す_頭から終わりまで.py")
頭 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(頭)
置, 手, 出す = 頭.置, 頭.手, 頭.出す

_人, _日, _外の原本 = "0001", "2027-02-01", "作り物_届いていない原本.xlsx"


def _台帳のタブ(d, ids, 役):
    return d.物[ids[2027]]["タブ"][置.型の口.タブの名(置.型の口.名("台帳"), 役)]


def _その日(格子, NO=_人, 日付=_日):
    h = 格子[0]
    return [dict(zip(h, r)) for r in 格子[1:] if str(r[h.index("NO")]) == NO and str(r[h.index("日付")]) == 日付]


def test_確定した勤怠の原本が届いた物に無い日はその人だけ照らしで止まり_残りは出て_その日は読んだままの勤怠の要確認へ戻る(monkeypatch, capsys):
    import drive口
    d, 根id, ids = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=頭._会社の値())

    # 全員を締めた後に、1 人の 1 日だけ 確定した勤怠 の原本を 1_届いた物 に無い名へ替える（出所の外）
    確定 = _台帳のタブ(d, ids, "確定した勤怠")
    h = 確定[0]
    [i] = [i for i, r in enumerate(確定) if i and str(r[h.index("NO")]) == _人 and str(r[h.index("日付")]) == _日]
    確定[i] = [_外の原本 if c == "原本の名前" else v for c, v in zip(h, 確定[i])]
    [前] = _その日(_台帳のタブ(d, ids, "読んだままの勤怠"))
    assert 前["読み取りの確かめ"] != "要確認", 前

    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id])
    out = json.loads(capsys.readouterr().out)

    # 照らしが効いた: その人だけ止まり（全体完了でない＝全体完了 False・exit は 0）、残りの人は出る
    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out
    訳 = 頭._除いた(out)
    assert _人 in 訳 and "勤怠の照らし" in str(訳[_人]) and "出所" in str(訳[_人]), out

    # 止めた日は 読んだままの勤怠 の 要確認 へ戻った（ほかの日・ほかの人は動かない）
    [後] = _その日(_台帳のタブ(d, ids, "読んだままの勤怠"))
    assert 後["読み取りの確かめ"] == "要確認", 後
    assert _外の原本 in 後["要確認の理由"], 後
    for k in ("出勤の時刻", "退勤の時刻", "原本の名前"):
        assert 後[k] == 前[k], (k, 前, 後)
    for NO, 日付 in ((_人, "2027-02-02"), ("0002", _日)):
        for r in _その日(_台帳のタブ(d, ids, "読んだままの勤怠"), NO, 日付):
            assert r["読み取りの確かめ"] != "要確認", r


def test_組んだ原本の印字の合計が確定した勤怠と違う人だけ照らしで止まり_残りは出る(monkeypatch, capsys):
    """出す は 1_届いた物 の組んだ原本の 印字の合計 を 組んだ原本の印字.印字の合計 で読んで 月次._回す へ渡す。"""
    import drive口
    from 芯 import 支給月の字
    from 月次 import 組んだ原本の印字 as 書
    # この作り物の台帳は 1 回目で組んでいない＝台帳の今と合う組んだ原本を作れない。今の原本の選び（台帳との照らし・
    # tests/月次/test_組んだ原本の印字.py が見る）だけを置いた物に替える。会社の置き場・台帳の名・file の読みは本物の道。
    monkeypatch.setattr(書, "_今の原本で組む", lambda たち, 共, 月: (None, [本 for _, 本 in たち]))
    d, 根id, ids = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=頭._会社の値())
    月 = 支給月の字.そろえる("2027-02", "中")
    名 = 置.型の口.名の形("組んだ原本")["形"].replace("<会社>", 手.会社).replace("<支給月>", 月).replace("<印>", "0" * 12)
    本 = {"支給月": 月, "会社名": 手.会社, "原本": [], "原本のリンク": {}, "台帳の名": 置.型の口.台帳の名(2027),
         "印字の合計": {_人: {"勤務した日": 99}}}
    d.ファイルを置く(ids[f"2027.02支給（1月分）/{置.型の口.名('届いた物')}"], 名,
                 json.dumps(本, ensure_ascii=False).encode("utf-8"), "application/json")

    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id])
    out = json.loads(capsys.readouterr().out)

    assert code == 0 and out["出した"] is True and out["全体完了"] is False, out
    訳 = 頭._除いた(out)
    assert _人 in 訳 and "印字の合計と違う" in str(訳[_人]), out
    assert "0002" not in 訳, out


def test_置き場に届いた物が無い月は照らしを飛ばさず赤で止める():
    """防ぐ故障: 1_届いた物 の無い置き場で 原本の名たち を {} にして、原本の出所を照らさずに月を回す（黙って照らしが外れる）。"""
    赤, 知らせ = [], []
    assert 出す._原本を読む(None, {}, {}, 手.会社, "2027-02", 赤, 知らせ) == {}
    assert len(赤) == 1 and 置.型の口.名("届いた物") in 赤[0] and "照らしの原本が読めない" in 赤[0], 赤
