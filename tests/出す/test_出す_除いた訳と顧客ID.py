"""出す の返りと管理表の 除いた人 の訳の大きさと、会社を顧客ID だけで言う事の試験。値は全部作り物。

防ぐ故障 1: 除いた人の訳を人ごと（項目ごと）に並べ直し、同じ決まりの長い字を人の数・項目の数だけ繰り返した
  （1 社の返りが 1MB ほどになり読めない）。訳は決まりごとに 1 度だけ書き、その訳の人の NO を並べる。
防ぐ故障 2: 例の確かめ の赤の字が会社の名を持ち、出す の返り・管理表の止まりの理由へそのまま出た。会社は顧客ID だけで言う。
"""
import copy
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根 = ここ.parents[1]
for p in (ここ, 根 / "tests" / "給与エージェント", 根):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import test_出す as 試  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402
from 管理表 import 管理表 as 管理表の型  # noqa: E402

決まりA = "作り物の決まり 甲: " + "始業前の打刻を数えない（作り物の長い訳）・" * 8
決まりB = "作り物の決まり 乙: " + "標準報酬が決まっていない（作り物の長い訳）・" * 8


def _回して返りと管理表(人の数: int, 項目の数: int, *, 訳=(決まりA, 決まりB)):
    """NO 1・2 は出し、NO 3〜 の 人の数 人を除く（どの人も 訳[0] を 項目の数 だけ・残りの訳を 1 つずつ持つ）。"""
    除く = [{"NO": str(3 + i), "理由": [訳[0]] * 項目の数 + list(訳[1:])} for i in range(人の数)]
    仮 = {"外した人": [{"NO": a["NO"], "理由": a["理由"]} for a in 除く], "仮の人の行": [{"NO": a["NO"]} for a in 除く],
         "待つ訳": [], "除いた人": 除く}

    def 回す(口, 置き場, 会社, 支給月, 回):
        o, 赤 = 試.回す口(仮=copy.deepcopy(仮))(口, 置き場, 会社, 支給月, 回)
        o["取り込み"].表 = [["従業員コード", "氏名", "基本給"], ["1", "作り物 一郎", "1000"], ["2", "作り物 二郎", "2000"]]
        o["取り込み"].人 = ("1", "2")
        return o, 赤

    口, 置き場 = 試.置き場を作る()
    試.移せる(口)
    code, out = 試.出す.出す(口, 置き場, "2099-01", "給与", 回す=回す)
    assert code == 0 and out["出した"] is True, out
    月 = 口.表を読む(置き場["管理表"], f"'{管理表の型.Driveのタブ('月の状況')}'!A1:Z")
    return json.dumps(out, ensure_ascii=False), 月[1][試.月の見出し.index("止まりの理由")]


def test_同じ決まりで多くの人と項目が外れても訳は1度だけで大きさは人の数でしか増えない():
    少, 少の管 = _回して返りと管理表(人の数=1, 項目の数=1)
    多, 多の管 = _回して返りと管理表(人の数=40, 項目の数=6)
    for 字 in (少, 多, 少の管, 多の管):
        assert 字.count(決まりA) == 1 and 字.count(決まりB) == 1, 字[:400]
    # 増えるのは除いた人の NO の字だけ（1 人あたり NO と区切りの十数字）。訳の字（数百字）は人・項目の数で増えない
    assert len(多) - len(少) <= 39 * 20, (len(少), len(多))
    assert len(多の管) - len(少の管) <= 39 * 10, (len(少の管), len(多の管))
    返り = json.loads(多)
    assert 返り["除いた人"] == [str(3 + i) for i in range(40)]
    assert [x["理由"] for x in 返り["除いた訳"]] == [決まりA, 決まりB]
    assert all(x["NO"] == 返り["除いた人"] for x in 返り["除いた訳"])


def _例の確かめが赤の月(monkeypatch, capsys, 会社の名):
    """例の確かめ が赤になる月（給与のルール.md の例の期待を芯と違う時刻にする）を、会社の名を 会社の名 にして回す。"""
    import drive口
    import test_出す_頭から終わりまで as 頭
    monkeypatch.setattr(頭.手, "会社", 会社の名)
    値 = 頭._会社の値()
    例 = 頭.作._例(会社の名)
    例[1][10] = 例[1][10].replace("8:30", "7:30")
    値["給与のルール"] = 頭.例をMDに(例)
    d, 根id, ids = 頭.置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=値)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 頭.出す.main(["--会社", 会社の名, "--支給月", "2027-02", "--回", "給与", "--根", 根id])
    返り = capsys.readouterr().out
    記録 = [str(c) for f in d.物.values() for タブ in (f.get("タブ") or {}).values() for r in タブ for c in r]
    return code, 返り, 記録   # 記録＝作り物の Drive の表に書いた字を全部（管理表・出す物・履歴）


def test_例の確かめが赤でも出すの返りと記録は会社の名を持たず顧客IDだけで言う(monkeypatch, capsys):
    会社の名 = "作り物の青葉印刷"
    code, 返り, 記録 = _例の確かめが赤の月(monkeypatch, capsys, 会社の名)
    assert code == 2, 返り
    out = json.loads(返り)
    訳 = [x["理由"] for x in out["除いた訳"]]
    assert any(x.startswith("例の確かめ") for x in 訳), out   # 例の確かめ の赤で外した
    assert 会社の名 not in 返り, 返り
    assert 顧客.自社 in " ".join(訳), 訳
    止まり = [c for c in 記録 if c.startswith("止まった:")]
    assert 止まり, "管理表に止まった訳が残っていない"
    # 記録の訳の字（止まった・外した・例の確かめ）は会社の名を持たない（会社の欄＝呼び名の欄は別）
    assert not [c for c in 記録 if 会社の名 in c and c != 会社の名], [c for c in 記録 if 会社の名 in c]


def test_例の確かめの訳が会社の名を持っても出すが返りと管理表へ書く訳は顧客IDだけで言う():
    """例の確かめ は会社の全員を外し管理表へは止まった訳だけが残るので、会社の名を持つ訳が外した人の節へ届く道はここで通す。"""
    会社の名 = 試.手.会社   # 作り物の置き場の会社の呼び名（会社の一覧と組む）
    訳 = (f"例の確かめ: {会社の名} の作り物の例 3 が芯と合わない", "作り物の決まり 乙: 標準報酬が決まっていない")
    返り, 管 = _回して返りと管理表(人の数=3, 項目の数=2, 訳=訳)
    assert 会社の名 not in 返り.replace(f"{会社の名}_", "") and 会社の名 not in 管, (返り, 管)   # Drive の物の名（名_版）は外
    out = json.loads(返り)
    assert out["除いた訳"][0]["理由"] == f"例の確かめ: {顧客.自社} の作り物の例 3 が芯と合わない", out
    assert out["顧客ID"] == 顧客.自社 and "会社" not in out, out
    assert f"例の確かめ: {顧客.自社} の作り物の例 3 が芯と合わない（NO 3・4・5）" in 管, 管
