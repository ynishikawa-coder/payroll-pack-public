"""月次/組んだ原本の印字: 1 回目（月次/口.py 確定した勤怠を作る）が 1_届いた物 へ置いた 組んだ原本 と、
出口/出す.py が呼ぶ 印字の合計 の読み口。値は全部作り物（作り物のDrive・作り物の会社 C1）。本物の Drive には触らない。

防ぐ故障: 1 回目が組んだ原本を残さず、印字の合計の置き場が無い。組んだ原本が読めない・形の崩れ・違う印字の合計を持つ物が
  2 つ在るのに黙って 1 つを選ぶ。1 回目を中身を変えて回し直すと同じ名で止まり行き止まりになる。
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))

import drive口  # noqa: E402
from drive口.作り物 import 作り物のDrive  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 芯 import 支給月の字  # noqa: E402


def _読む(名: str, path: Path):
    if 名 not in sys.modules:
        s = importlib.util.spec_from_file_location(名, path)
        m = importlib.util.module_from_spec(s)
        sys.modules[名] = m
        s.loader.exec_module(m)
    return sys.modules[名]


書 = _読む("月次_組んだ原本の印字_試験", 根 / "月次" / "組んだ原本の印字.py")
試口 = _読む("試験_組んだ原本の印字_口", 根 / "tests" / "月次" / "test_口.py")
当てる口, 口の口 = 書.当てる口, 書.口の口
from 出口 import 出す as 出す口  # noqa: E402  台帳の読み方の正本

月 = "2027-02"
顧客ID = "K900"
台帳の名 = 型の口.台帳の名(2027)
届いた物 = 型の口.名("届いた物")


def _原本たち(d, ids) -> list[str]:
    return sorted(c["name"] for c in d.子を並べる(ids[届いた物]) if 口の口.組んだ原本の名か(c["name"], "C1", 月))


def _月のフォルダの名() -> str:
    for 月分 in (2, 1, 12):
        try:
            return 支給月の字.字にする(2027, 2, "置き場", 月分=月分)
        except ValueError:
            continue
    raise AssertionError("作り物の月のフォルダの名が組めない")


def _表を置く(d, 本id: str, 名: str, 格子: list) -> None:
    d.物[本id]["タブ"].setdefault(名, [])
    d.表へ書く(本id, f"'{名}'!A1", [list(r) for r in 格子])


def _会社(壊す=None):
    """作り物の会社 C1 の置き場（マスタ・台帳_2027・質問と回答・2_月ごと/<2027.02 支給の月>/1_届いた物）と 1 回目の入力。"""
    入 = 試口._確定した勤怠を作るの入力(壊す)
    d = 作り物のDrive()
    根id = d.根を作る()
    マ = 型の口.名("マスタ")
    換 = 型の口.Driveの列の読み替え(マ)
    置き場 = {}
    for t in 型の口.マスタのタブたち():
        本 = 型の口.タブの本(マ, t)
        if 本 not in 置き場:
            置き場[本] = d.シートを作る(根id, 本)
        頭 = list(型の口.Driveの見出し(マ, t))
        行たち = [{**{換.get(k, k): v for k, v in r.items()}, 換.get("会社", "会社"): 顧客ID} for r in 入["タブ"].get(t, ())]
        頭 += list(dict.fromkeys(k for r in 行たち for k in r if k not in 頭))
        _表を置く(d, 置き場[本], 型の口.タブの名(マ, t), [頭, *[[r.get(c, "") for c in 頭] for r in 行たち]])
    組 = d.フォルダを作る(根id, "作り物の組")
    帳 = d.シートを作る(組, 台帳の名)
    for 役, 格子 in 入["今の台帳"].items():
        _表を置く(d, 帳, 型の口.タブの名(型の口.名("台帳"), 役), 格子)
    問答 = d.シートを作る(根id, qa.ファイル(), [qa.Driveのタブ(t) for t in qa.タブたち])
    for t in qa.タブたち:
        d.表へ書く(問答, f"'{qa.Driveのタブ(t)}'!A1", [qa.見出し(t)])
    月ごと = d.フォルダを作る(組, 型の口.名("月ごと"))
    m = d.フォルダを作る(月ごと, _月のフォルダの名())
    ids = {名: d.フォルダを作る(m, 名) for 名 in 型の口.物たち("月の物")}
    置き場.update({台帳の名: 帳, "質問と回答": 問答, 型の口.名("月ごと"): 月ごと,
                "顧客ID": 顧客ID, "会社": 入["会社名"], "組": "作り物の組"})
    from 管理表 import 管理表 as 管
    management = d.シートを作る(根id, "管理表", [t["名"] for t in 管.型()["タブ"]])
    for t in 管.型()["タブ"]:
        h = 管.見出し(t["タブ"])
        d.格子を広げる(management, t["名"], 1000, len(h))
        d.表へ書く(management, drive口.範囲(t["名"], "A1"), [h])
    h = 管.見出し("会社")
    company = {"顧客ID": 顧客ID, "会社": 入["会社名"], "組": "作り物の組", "状態": "毎月"}
    cg = [h, [company.get(k, "") for k in h]]
    d.表へ書く(management, drive口.範囲(管.Driveのタブ("会社"), "A1"), cg)
    置き場.update({"管理表": management, "事務所": management, "会社の一覧の格子": cg,
                  型の口.名("履歴"): d.フォルダを作る(組, 型の口.名("履歴"))})
    return d, 置き場, 入, ids


def _一次の役() -> tuple[str, str]:
    import 月次
    return (月次.台帳の形.日のタブ[0], 月次.台帳の形.区間のタブ[0])


def _今の台帳(d, 置き場) -> dict:
    """1 回目を回し直す時に渡す台帳の今（本番の 1 回目と同じく Drive の台帳を読んだまま）。"""
    import 月次
    形 = 月次.台帳の形
    赤: list[str] = []
    台帳 = 出す口._台帳を読む(d, 置き場[台帳の名], (*形.日のタブ, *形.区間のタブ), 赤, [], 台帳の名)
    assert 赤 == [], 赤
    return 台帳


def _回し直す入力(d, 置き場, 壊す) -> dict:
    _, _, 入, _ = _会社(壊す)
    return {**入, "今の台帳": _今の台帳(d, 置き場)}


def _出の時刻を替える(時刻):
    def f(簿):
        簿["行"][0][2] = 時刻   # 0001 の 2027-02-01 の出の時刻（値だけ変わる・行の数は同じ）
    return f


def _一回目(d, 置き場, 入, *, 原本だけ=False):
    """1 回目: 確定した勤怠を作る の書く手順を当てる（原本だけ=True は 組んだ原本 を置く手順だけ＝台帳は空のまま）。"""
    組んだ = 口の口.口たち["確定した勤怠を作る"](入)
    if 原本だけ:
        組んだ = {"書く手順": [x for x in 組んだ["書く手順"] if x["する"] == "ファイルを作る"]}
    # 台帳のタブは型の「名」（1_原本の勤怠（日） など）で置いた。手順は役の名のまま渡す＝当てる が 1 か所で結ぶ
    code, out = 当てる口.当てる(d, 置き場, 組んだ, 支給月=月)
    assert code == 0, out
    return 組んだ


def test_1回目は組んだ原本を月の1_届いた物へ1つのJSONで置く():
    d, 置き場, 入, ids = _会社()
    組んだ = _一回目(d, 置き場, 入)
    作る = [x for x in 組んだ["書く手順"] if x["する"] == "ファイルを作る"]
    assert [x["先"] for x in 作る] == [届いた物] and _原本たち(d, ids) == [作る[0]["名"]]
    assert 作る[0]["名"].startswith("組んだ原本_C1_2027-02_") and 作る[0]["名"].endswith(".json")
    f = d.名で引く(ids[届いた物], 作る[0]["名"])
    assert f is not None
    本 = json.loads(d.ファイルを読む(f["id"]).decode("utf-8"))
    assert set(口の口.組んだ原本の鍵) <= set(本)
    assert 本["原本"] == json.loads(json.dumps(入["原本"], ensure_ascii=False))
    assert (本["支給月"], 本["会社名"], 本["台帳の名"]) == (入["支給月"], "C1", "台帳_2027")
    assert not any(k in 本 for k in ("タブ", "今の台帳", "社員", "質問と回答"))   # Drive から読み直す物は写さない


def test_組んだ原本がGoogleの物で置かれていればJSONの崩れと言わずに止める():
    """組んだ原本が Google の物（ドキュメントなど）に変わって置かれた時、「JSON として読めない」と取り違えず、Google の物で
    読めない訳と、作り直して Google の物を外す直し方を出す（Googleの物は読めない は ValueError の一種＝広い受けに飲まれない）。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, 入, 原本だけ=True)
    x = d.名で引く(ids[届いた物], _原本たち(d, ids)[0])
    d.物[x["id"]]["mimeType"] = "application/vnd.google-apps.document"
    with pytest.raises(ValueError) as e:
        書.印字の合計(d, 置き場, 月)
    赤 = str(e.value)
    assert x["name"] in 赤 and "JSON として読めない" not in 赤, 赤
    assert "Google のドキュメント" in 赤 and "1 回目" in 赤 and "から外して" in 赤, 赤


@pytest.mark.parametrize("支給月", ["2027-13", "", "二月"])
def test_読めない支給月は止める(支給月):
    d, 置き場, _, _ = _会社()
    with pytest.raises(ValueError, match="YYYY-MM でない"):
        書.印字の合計(d, 置き場, 支給月)


@pytest.mark.parametrize("名, 合う", [
    ("組んだ原本_C1_2027-02_0123456789ab.json", True),
    ("組んだ原本_C1_2027-02.json", False),                 # 印の無い名
    ("組んだ原本_C1_2027-02_0123456789AB.json", False),    # 印は小文字の 16 進
    ("組んだ原本_C2_2027-02_0123456789ab.json", False),    # ほかの会社
    ("組んだ原本_C1_2027-03_0123456789ab.json", False),    # ほかの月
])
def test_組んだ原本の名かは会社と月と印の形だけを通す(名, 合う):
    assert 口の口.組んだ原本の名か(名, "C1", 月) is 合う


# 原本に印字された合計の置き場: 1 回目の入力 印字の合計 を組んだ原本に置き、出口/出す.py が 印字の合計 で読んで 月を回す へ渡す。
# 防ぐ故障: 印字の合計の置き場が無く、出す.py が None を渡して印字の照らしが本番で 1 度も効かない。
_印字 = {"0001": {"総労働": 480}}


def test_印字の合計は組んだ原本に置かれ_印字の合計で読める():
    d, 置き場, 入, ids = _会社()
    assert 書.印字の合計(d, 置き場, 月) is None   # 組んだ原本の無い月は None（照らしは 原本の時間 の日の和で効く）
    _一回目(d, 置き場, 入)
    assert 書.印字の合計(d, 置き場, 月) is None   # 持たない組んだ原本は None
    _一回目(d, 置き場, {**入, "今の台帳": _今の台帳(d, 置き場), "印字の合計": _印字})
    assert len(_原本たち(d, ids)) == 2            # 中身が変わる＝別の名（前の物は消さない）
    assert 書.印字の合計(d, 置き場, 月) == _印字  # 持たない古い組んだ原本は数えない


def test_違う印字の合計の組んだ原本が2つ在れば決めずに止める():
    d, 置き場, 入, _ = _会社()
    _一回目(d, 置き場, {**入, "印字の合計": _印字})
    _一回目(d, 置き場, {**入, "今の台帳": _今の台帳(d, 置き場), "印字の合計": {"0001": {"総労働": 470}}})
    with pytest.raises(ValueError, match="違う 印字の合計"):
        書.印字の合計(d, 置き場, 月)


@pytest.mark.parametrize("今の印字", [{"0001": {"総労働": 470}}, None])
def test_原本を直して回し直した後の印字の合計は今の原本から読む(今の印字):
    """原本を直して 1 回目を回し直すと古い組んだ原本が残る。印字の合計は台帳の今と合う今の原本だけから読む。
    防ぐ故障: 全部の組んだ原本から読むと、古い原本と値が違えば止まり（締めが不当に止まる）、今の原本が持たなければ古い値を返す。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, {**入, "印字の合計": _印字})
    今 = _回し直す入力(d, 置き場, _出の時刻を替える("10:00"))
    _一回目(d, 置き場, {**今, **({} if 今の印字 is None else {"印字の合計": 今の印字})})
    assert len(_原本たち(d, ids)) == 2
    assert 書.印字の合計(d, 置き場, 月) == 今の印字


def test_今の原本が決まらなければ印字の合計も止める():
    """どの組んだ原本も台帳の今と合わない月は、印字の合計も古い原本から読まずに止める。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, {**入, "印字の合計": _印字})
    三 = 口の口.口たち["確定した勤怠を作る"](_回し直す入力(d, 置き場, _出の時刻を替える("11:00")))
    手順 = [x for x in 三["書く手順"] if x.get("タブ") in _一次の役()]
    assert 当てる口.当てる(d, 置き場, {**三, "書く手順": 手順}, 支給月=月)[0] == 0   # 台帳だけ別の値（原本は置かない）
    with pytest.raises(ValueError, match="どれも台帳の今の読んだままの勤怠と合わない"):
        書.印字の合計(d, 置き場, 月)


@pytest.mark.parametrize("印字", [
    [], {"": {"総労働": 1}}, {"0001": {}}, {"0001": {"": 1}}, {"0001": {"総労働": True}}, {"0001": {"総労働": " "}},
    {"0001": {"総労働": None}}, {1: {"総労働": 1}},
])
def test_崩れた印字の合計は1回目で止める(印字):
    _, _, 入, _ = _会社()
    with pytest.raises(口の口.拒む, match="印字の合計"):
        口の口.口たち["確定した勤怠を作る"]({**入, "印字の合計": 印字})
