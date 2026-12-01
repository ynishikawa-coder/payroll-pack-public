"""Drive を開かずに、会社の一覧（格子）と呼び（顧客ID・会社の呼び名・組の名）から会社たちを引く。作り物の値だけ。

防ぐ故障（穴の台帳 UTC 給与の改修 1-8・1-9）:
  1-8 殻の仕切り（bin/pakku・bin/mae_terasu）が顧客ID→会社を引く口が 会社の置き場（Drive を開く）しか無く、Drive を開かずに引けなかった。
  1-9 組の名で呼ぶと、会社が 2 つ以上の組は 会社の置き場 が引けずに止まった（組→会社たち の口が無かった）。
      組の名と同じ呼び名の会社が組の中に在る時（止めた会社の呼び名が組の名と同じ）は、黙ってその 1 社を選んでいた。
止める訳に会社・組の名を入れない（訳は殻のログ・PR・stdout へ流れる）。指すのは顧客ID だけ。
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests"))
sys.path.insert(0, str(根 / "tests" / "drive口"))
from drive口 import 置き場 as 置  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

頭 = 型の口.見出し("管理表", "会社")
組 = "作り物の組"
名たち = ("作り物の組", "作り物甲", "作り物乙", "作り物丙", "作り物の外")


def _行(**値):
    return [値.get(c, "") for c in 頭]


def _一覧(*足す):
    """組に 3 社（甲＝止めた・呼び名が組の名と同じ／乙・丙＝毎月）。"""
    return [頭,
            _行(顧客ID=顧客.甲, 会社=組, 組=組, 状態="止めた"),
            _行(顧客ID=顧客.乙, 会社="作り物乙", 組=組, 状態="毎月"),
            _行(顧客ID=顧客.丙, 会社="作り物丙", 組=組, 状態="毎月"),
            *足す]


def _ids(当たり):
    return [r["顧客ID"] for r in 当たり]


def _名が無い(訳: str):
    assert not any(n in 訳 for n in 名たち), 訳


def test_顧客IDから1社を引く_止めた会社でも名指しなら返す():
    assert 置.会社たちを引く(_一覧(), 顧客.乙) == [{"顧客ID": 顧客.乙, "会社": "作り物乙", "組": 組, "状態": "毎月"}]
    assert _ids(置.会社たちを引く(_一覧(), 顧客.甲)) == [顧客.甲]


def test_会社の呼び名から1社を引く():
    assert _ids(置.会社たちを引く(_一覧(), "作り物丙")) == [顧客.丙]


def test_組の名から回す会社たちを引く_止めた会社は外す():
    assert _ids(置.会社たちを引く(_一覧(), 組)) == sorted([顧客.乙, 顧客.丙])
    assert _ids(置.会社たちを引く(_一覧(), 組, 止めたも=True)) == sorted([顧客.甲, 顧客.乙, 顧客.丙])


def test_組の会社が全部止めたなら止める():
    一覧 = [頭, _行(顧客ID=顧客.甲, 会社="作り物甲", 組=組, 状態="止めた")]
    with pytest.raises(置.引けない) as e:
        置.会社たちを引く(一覧, 組)
    assert 顧客.甲 in str(e.value)
    _名が無い(str(e.value))


def test_組の名が組の外の会社の呼び名にも当たれば止める():
    外 = _行(顧客ID=顧客.自社, 会社=組, 組="作り物の外", 状態="毎月")
    一覧 = [頭, _行(顧客ID=顧客.乙, 会社="作り物乙", 組=組, 状態="毎月"), 外]
    with pytest.raises(置.引けない) as e:
        置.会社たちを引く(一覧, 組)
    assert 顧客.乙 in str(e.value) and 顧客.自社 in str(e.value)
    _名が無い(str(e.value))


@pytest.mark.parametrize("呼び", ["作り物の外", "", "  "])
def test_当たらない呼びは止める_名を出さない(呼び):
    with pytest.raises(置.引けない) as e:
        置.会社たちを引く(_一覧(), 呼び)
    _名が無い(str(e.value))


def test_会社の一覧が決まりに外れたら止める_名を出さない():
    重なり = _行(顧客ID=顧客.乙, 会社="作り物甲", 組=組, 状態="毎月")
    with pytest.raises(置.引けない) as e:
        置.会社たちを引く(_一覧(重なり), 顧客.乙)
    _名が無い(str(e.value))


@pytest.mark.parametrize("足す, 訳", [
    (_行(顧客ID=顧客.他社, 会社="作り物乙", 組=組, 状態="毎月"), "呼び名"),
    (_行(顧客ID=顧客.他社, 会社="作り物の外", 組="", 状態="毎月"), "組 が空"),
])
def test_会社の一覧の名が入る赤でも名を出さない(足す, 訳):
    """照らしの訳が 会社の呼び名「…」・会社「…」 を持つ赤（呼び名の重なり・組が空）でも、止める訳に名を残さない。"""
    with pytest.raises(置.引けない, match=訳) as e:
        置.会社たちを引く(_一覧(足す), 顧客.乙)
    _名が無い(str(e.value))


def test_口はDriveを開かずに標準入力の会社の一覧から引く():
    """殻の仕切りが呼ぶ口。google を読み込めない（Drive を開けない）所でも引ける。"""
    遮り = "import sys; sys.modules['google']=None; sys.modules['googleapiclient']=None; import runpy; " \
           "sys.argv=['置き場','会社たち']; runpy.run_module('drive口.置き場', run_name='__main__')"
    入 = json.dumps({"会社の一覧": _一覧(), "呼び": 組}, ensure_ascii=False)
    r = subprocess.run([sys.executable, "-c", 遮り], input=入, capture_output=True, text=True, cwd=根)
    assert r.returncode == 0, r.stderr
    assert _ids(json.loads(r.stdout)["会社たち"]) == sorted([顧客.乙, 顧客.丙])
    r = subprocess.run([sys.executable, "-c", 遮り], input=json.dumps({"会社の一覧": _一覧(), "呼び": "作り物の外"}, ensure_ascii=False),
                       capture_output=True, text=True, cwd=根)
    assert r.returncode == 1 and r.stdout == ""
    _名が無い(r.stderr)


def test_会社の置き場への呼びが組の会社たちに当たれば選ばずに止める():
    """組の名＝止めた会社の呼び名 でも、黙ってその 1 社を選ばない（会社たちを引く の 1 か所で引く）。"""
    一覧 = 置.型の口.登録の表を読む(_一覧(), "会社")[0]
    with pytest.raises(置.引けない) as e:
        置._顧客IDを決める(一覧, 組)
    assert all(i in str(e.value) for i in (顧客.甲, 顧客.乙, 顧客.丙))
    _名が無い(str(e.value))
    assert 置._顧客IDを決める(一覧, 顧客.甲) == 顧客.甲


def test_会社の置き場が登録の赤で止まる訳にも名を出さない():
    """会社の置き場 の道（_登録と格子を読む）の照らしの訳からも会社・組の名を外す（訳は殻のログへ流れる）。"""
    import test_drive口_置き場 as 置の試験
    頭 = 置の試験.一覧の頭
    一覧 = [置の試験._行(頭, 顧客ID=顧客.自社, 会社="作り物A", 組="作り物の組"),
            置の試験._行(頭, 顧客ID=顧客.他社, 会社="作り物A", 組="作り物の組")]
    d, 根, _ = 置の試験._事務所(一覧=一覧)
    with pytest.raises(置.引けない, match="重なる") as e:
        置.会社の置き場(d, 根, 顧客.自社)
    assert not any(n in str(e.value) for n in ("作り物A", "作り物B", "作り物の組")), str(e.value)


@pytest.mark.parametrize("入, 訳", [
    ({"会社の一覧": "x", "呼び": 組}, "格子＝行の並び"),
    ([], "格子＝行の並び"),
    ({"会社の一覧": _一覧(), "呼び": 1}, "呼び（字）"),
    ({"会社の一覧": [*_一覧(), "x"], "呼び": 組}, "行ごとに字の並び"),
    ({"会社の一覧": _一覧(), "呼び": 組, "止めたも": "false"}, "止めたも は true か false"),
])
def test_口は形の違う入りを訳つきで止める(入, 訳):
    """入りの形の検査だけが止める（ほかは正しい入り）＝訳がその形を指す。"""
    番, 出, 誤 = 置._口(["会社たち"], json.dumps(入, ensure_ascii=False))
    assert 番 == 1 and 出 == "" and "会社たちを引けない" in 誤 and 訳 in 誤, 誤
