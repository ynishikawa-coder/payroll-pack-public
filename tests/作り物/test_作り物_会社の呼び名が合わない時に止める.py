"""会社の呼び名・顧客ID が 1_社員 と合わない時は、決まり 0 件・計算に入る人 0 人のまま進めず止める。作り物の値だけ。

防ぐ故障: 出す.読んで回す の「会社」に顧客ID を渡す（置き場の会社の呼び名と違う字）と、月次が会社の字で行を絞って 0 行になり、
  止まらずに空の表を出した（2026-11-29 の影響の測り）。マスタの 1_社員 に顧客ID の行が 0 行の時も同じに空で進んだ。
0 行でよいタブ（社員の外）は止めない＝その訳は drive口/置き場.py の 行が要るタブ と docs/設計/Drive の型.md §4 マスタ。
"""
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests" / "出す"))
from drive口 import 置き場 as 置  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

マ = 型の口.名("マスタ")
顧 = 顧客.自社


def _行(頭, **値):
    return [値.get(c, "") for c in 頭]


def _置き場(タブ, 行たち, 顧客ID=顧):
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    本 = d.シートを作る(r, 型の口.タブの本(マ, タブ))
    頭 = 型の口.Driveの見出し(マ, タブ)
    d.物[本]["タブ"] = {型の口.タブの名(マ, タブ): [頭, *(_行(頭, **v) for v in 行たち)]}
    return d, {型の口.タブの本(マ, タブ): 本, "顧客ID": 顧客ID, "会社": "作り物A"}


def test_1_社員に顧客IDの行が無ければ止めて合わないと言う():
    d, p = _置き場("社員", [dict(顧客ID="Q-作り物-999", 社員ID="E001", 氏名="作り物 一")])
    with pytest.raises(置.引けない, match=f"会社の呼び名.*{型の口.タブの名(マ, '社員')}.*合わない") as e:
        置.マスタを読む(d, p, "社員")
    assert 顧 in str(e.value) and "作り物A" not in str(e.value)   # 指すのは顧客ID だけ（呼び名をログ・PR へ流さない）


def test_1_社員が見出しだけ_空のタブでも止める():
    d, p = _置き場("社員", [])
    with pytest.raises(置.引けない, match="合わない"):
        置.マスタを読む(d, p, "社員")


def test_照らす両側を同じ形にそろえる_置き場の顧客IDの前後の空白でも当たる():
    d, p = _置き場("社員", [dict(顧客ID=f" {顧} ", 社員ID="E001", 氏名="作り物 一")], 顧客ID=f"{顧} ")
    人 = 置.マスタを読む(d, p, "社員")
    assert [(r["NO"], r["会社"]) for r in 人] == [("E001", "作り物A")]


@pytest.mark.parametrize("タブ", [t for t in 型の口.マスタのタブたち() if t not in 置.行が要るタブ])
def test_0行でよいタブは止めずに空を返す(タブ):
    # 会社・勤務の型＝段の広い方で値を持てる／人ごとの支給控除・支給控除の項目・対応表＝持たない会社が在る／変更の記録＝直しが無い
    d, p = _置き場(タブ, [])
    assert 置.マスタを読む(d, p, タブ) == []


def test_行が要るタブは型のマスタのタブの中だけ():
    assert set(置.行が要るタブ) <= set(型の口.マスタのタブたち()) and "社員" in 置.行が要るタブ


def test_読んで回すに置き場の呼び名と違う字_顧客IDを渡せば回さず止める():
    import test_出す as 元
    from test_出す import 出す
    口, 置き場 = 元.置き場を作る(前の版=True)
    置き場["顧客ID"] = 顧
    o, 赤 = 出す.読んで回す(口, 置き場, 顧, "2099.01支給", "月")
    assert o == {} and len(赤) == 1 and "合わない" in 赤[0] and 型の口.タブの名(マ, "社員") in 赤[0], 赤
    _, 赤 = 出す.読んで回す(口, 置き場, f" {置き場['会社']} ", "2099.01支給", "月")   # 前後の空白は同じ形にそろえて照らす
    assert not [r for r in 赤 if "合わない" in r], 赤


def test_事務所の既定_管理表の無い置き場は黙って読まずに回さず止める():
    """K23: 置き場に 事務所（管理表＝既定のタブ）が無いと、前は黙って事務所の既定を読まずに回した（事務所の既定で決まる項目が
    全部「無い」の仮に化ける）。今は欠けとして言って止める。"""
    import re
    import test_出す as 元
    from test_出す import 出す
    口, 置き場 = 元.置き場を作る(前の版=True)

    def 欠け(p):
        _, 赤 = 出す.読んで回す(口, p, p["会社"], "2099.01支給", "月")
        m = next((re.search(r"の置き場に (.+) が無い", r) for r in 赤 if "の置き場に" in r), None)
        return set(m.group(1).split("・")) if m else set()

    assert "事務所" in 欠け(置き場)
    assert "事務所" not in 欠け({**置き場, "事務所": 置き場["管理表"]})
