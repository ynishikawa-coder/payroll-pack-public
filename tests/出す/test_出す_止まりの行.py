"""出口/出す.py の止まった回の 1 行（D1）と 429 の尽き（E1）。値は作り物だけ。

防ぐ故障: 0 人・思わぬ赤・429 の尽き で止まった回に、管理表の 1_月の表 に何も残らず「やったのか・止まったのか」が
  分からない（勤怠の空の月で起きた形）。429 が続くと生の traceback で落ち、何も JSON で返さない。
"""
import copy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_出す as 元  # noqa: E402
from test_出す import 出す, 手, 表  # noqa: E402

import drive口  # noqa: E402
from drive口 import _google  # noqa: E402

月 = 元.月のタブ


class _赤(Exception):
    def __init__(self, 状態):
        super().__init__(f"作り物の赤 {状態}")
        self.resp = SimpleNamespace(status=状態)


class _429が続く頼み:
    def __init__(self):
        self.打った = 0

    def execute(self):
        self.打った += 1
        raise _赤(429)


def _落ちる(赤):
    def 回す(口, 置き場, 会社, 支給月, 回):
        raise 赤
    return 回す


def _429で尽きる(口, 置き場, 会社, 支給月, 回):
    """回す の中の Sheets の読みが 429 を返し続ける（打ち直しは _google._実行 の本物・眠りだけ作り物）。"""
    頼み = _429が続く頼み()
    _google._実行(頼み, 眠る=lambda s: None, 乱=lambda: 0.5)


def _月の行(口, 置き場):
    格子 = 口.物[置き場["管理表"]]["タブ"][月]
    h = 格子[0]
    return [dict(zip(h, r)) for r in 格子[1:] if r[h.index("顧客ID")] == 元.顧客.自社 and r[h.index("支給年月")] == 元.支給年月]


@pytest.mark.parametrize("名, 回す, 赤の頭", [
    ("0 人（全員仮）", 元.全員仮の回す口({"除いた人": [{"NO": "1", "理由": ["基本給が仮"]}, {"NO": "2", "理由": ["基本給が仮"]}]}), "仮: "),
    ("思わぬ赤", _落ちる(KeyError("作り物の鍵")), "止まった: KeyError: "),
    ("429 の尽き", _429で尽きる, "429 が 1 分の枠が戻った後も続いた"),
    ("書く途中の上限", _落ちる(drive口.上限で書けない("作り物の上限")), "作り物の上限"),
])
@pytest.mark.parametrize("前の行", [True, False])
def test_止まった回は管理表の月の表に止まりを残す(名, 回す, 赤の頭, 前の行):
    口, 置き場 = 元.置き場を作る()
    if not 前の行:   # 顧客ID×支給月の行がまだ無い管理表＝行を起こすのは事務所の段（型 v7）＝足さず「残せない」と赤で言う
        口.物[置き場["管理表"]]["タブ"][月] = 口.物[置き場["管理表"]]["タブ"][月][:1]
    前 = 元._中身(口), copy.deepcopy(口.物[置き場["管理表"]]["タブ"])
    code, out = 出す.出す(口, 置き場, "2099-01", "給与", 回す=回す)   # 生の traceback で落ちない
    assert code == 2 and out["出した"] is False, 名
    assert any(赤の頭 in r for r in out["赤"]), out
    assert out["管理表に残した"] is 前の行, out
    元.止まりを残しただけ(口, 置き場, 前, out)
    if not 前の行:
        assert _月の行(口, 置き場) == [], out
        return
    行 = _月の行(口, 置き場)
    assert len(行) == 1 and 赤の頭.strip(": ") in 行[0]["止まりの訳"] and 行[0]["止まり"] == 表.段たち[-1], 行
    assert len(行[0]["止まりの訳"]) <= 出す._止まりの字の長さ


@pytest.mark.parametrize("回す", [_落ちる(KeyError("作り物の鍵")), _429で尽きる])
def test_試しに書かないは止まっても管理表へ書かない(回す):
    口, 置き場 = 元.置き場を作る()
    前 = copy.deepcopy(口.物)
    code, out = 出す.出す(口, 置き場, "2099-01", "給与", 書かない=True, 回す=回す)
    assert code == 2 and "管理表に残した" not in out and 口.物 == 前


def test_次に出せた回は止まった訳を外す():
    口, 置き場 = 元.置き場を作る()
    元.移せる(口)
    出す.出す(口, 置き場, "2099-01", "給与", 回す=_落ちる(KeyError("作り物の鍵")))
    assert _月の行(口, 置き場)[0]["止まりの訳"].startswith("止まった: ")
    code, out = 出す.出す(口, 置き場, "2099-01", "給与", 回す=元.回す口())
    assert code == 0, out
    行 = _月の行(口, 置き場)
    assert len(行) == 1 and 行[0][表.段たち[-1]] and 行[0]["止まり"] == "" and 行[0]["止まりの訳"] == "", 行   # 関所の 外す


@pytest.mark.parametrize("置き場の替え, 赤", [
    ({"顧客ID": ""}, "管理表: 止まった事を残せない"),   # 月の表の鍵は 顧客ID×支給年月×回（会社の呼び名は鍵でない）
    ({"管理表": ""}, "管理表: 止まった事を残せない"),
])
def test_行の鍵が組めなければ残さず赤で言う(置き場の替え, 赤):
    口, 置き場 = 元.置き場を作る()
    前 = copy.deepcopy(口.物)
    置き場 = {**置き場, **置き場の替え}
    code, out = 出す.出す(口, 置き場, "2099-01", "給与", 回す=_落ちる(KeyError("作り物の鍵")))
    assert code == 2 and out["管理表に残した"] is False and 口.物 == 前
    assert any(r.startswith(赤) for r in out["赤"]), out
    assert any(r.startswith("管理表: 止まった事を残せない") for r in out["赤"]), out


def test_429の尽きは打ち直す時を言い7回で止める():
    頼み = _429が続く頼み()
    with pytest.raises(drive口.上限) as e:
        _google._実行(頼み, 眠る=lambda s: None, 乱=lambda: 0.5)
    assert 頼み.打った == 7 and "打ち直す" in str(e.value)
