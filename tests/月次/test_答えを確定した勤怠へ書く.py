"""月次/答えを確定した勤怠へ書く: 1 回目（月次/口.py 確定した勤怠を作る）が 1_届いた物 へ置いた 組んだ原本 を読み、
質問と回答・社員・台帳と合わせて 3_確定した勤怠 へ書く 2 回目の 1 命令。値は全部作り物（作り物のDrive・作り物の会社 C1）。
本物の Drive には触らない。

防ぐ故障: 答えを確定した勤怠へ当てるのに原本が要るのに、1 回目が組んだ原本を残さず、窓が原本を手で組み直す。
  組んだ原本が無い・読む物が欠けるのに黙って空で組む。1 回目を中身を変えて回し直すと同じ名で止まり行き止まりになる・
  2 つ在る組んだ原本のうち古い方で組み、台帳の 読んだままの勤怠 を前の値へ戻す（人に選ばせると選び違いで戻る）。
"""
import copy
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


書 = _読む("月次_答えを確定した勤怠へ書く_試験", 根 / "月次" / "答えを確定した勤怠へ書く.py")
試口 = _読む("試験_答えを確定した勤怠へ書く_口", 根 / "tests" / "月次" / "test_口.py")
当てる口, 口の口 = 書.当てる口, 書.口の口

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
    """作り物の会社 C1 の置き場（マスタ・台帳_2027・質問と回答・3_月ごと/<2027.02 支給の月>/1_届いた物）と 1 回目の入力。"""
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
    台帳 = 書.出す口._台帳を読む(d, 置き場[台帳の名], (*形.日のタブ, *形.区間のタブ), 赤, [], 台帳の名)
    assert 赤 == [], 赤
    return 台帳


def _回し直す入力(d, 置き場, 壊す) -> dict:
    _, _, 入, _ = _会社(壊す)
    return {**入, "今の台帳": _今の台帳(d, 置き場)}


def _一回目(d, 置き場, 入, *, 原本だけ=False, 一次だけ=False):
    """1 回目: 確定した勤怠を作る の書く手順を当てる（原本だけ=True は 組んだ原本 を置く手順だけ＝台帳は空のまま。
    一次だけ=True は 読んだままの勤怠 と組んだ原本だけ＝確定した勤怠は空のまま）。"""
    組んだ = 口の口.口たち["確定した勤怠を作る"](入)
    if 原本だけ:
        組んだ = {"書く手順": [x for x in 組んだ["書く手順"] if x["する"] == "ファイルを作る"]}
    if 一次だけ:
        組んだ = {"書く手順": [x for x in 組んだ["書く手順"] if x["する"] == "ファイルを作る" or x.get("タブ") in _一次の役()]}
    # 台帳のタブは型の「名」（1_読んだままの勤怠 など）で置いた。手順は役の名のまま渡す＝当てる が 1 か所で結ぶ
    code, out = 当てる口.当てる(d, 置き場, 組んだ, 支給月=月)
    assert code == 0, out
    return 組んだ


def _行の数(d, 置き場, 役: str) -> int:
    return len(d.表を読む(置き場[台帳の名], drive口.範囲(型の口.タブの名(型の口.名("台帳"), 役)))) - 1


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


@pytest.mark.parametrize("壊す, 仮の人", [
    (None, set()),
    (試口._読めない時刻, {"0001"}),   # 答えの無い要確認の日は 2 回目も確定へ書かない＝その人は仮のまま
])
def test_2回目は組んだ原本と質問と回答から書き_同じ中身は既に在るで重ねない(壊す, 仮の人):
    d, 置き場, 入, _ = _会社(壊す)
    _一回目(d, 置き場, 入)
    前 = {役: _行の数(d, 置き場, 役) for 役 in ("読んだままの勤怠", "確定した勤怠")}
    code, out = 書.書く(d, 置き場, 月)
    assert code == 0, out
    assert out["赤"] == []
    assert {役: _行の数(d, 置き場, 役) for 役 in 前} == 前   # 1 回目と同じ行は足さない
    assert {n for n, s in out["人の状態"].items() if s == "仮"} == 仮の人
    assert bool(out["要確認"]) == bool(仮の人)


def test_書くと確定した勤怠が埋まる():
    d, 置き場, 入, _ = _会社()
    _一回目(d, 置き場, 入, 一次だけ=True)   # 1 回目の読んだままの勤怠と原本が在り確定した勤怠は空
    code, out = 書.書く(d, 置き場, 月)
    assert code == 0, out
    assert _行の数(d, 置き場, "読んだままの勤怠") == 84 and _行の数(d, 置き場, "確定した勤怠") == 84


def _置き場から外す(鍵):
    def f(d, 置き場, ids):
        del 置き場[鍵]
    return f


def _原本を替える(**替え):
    def f(d, 置き場, ids):
        x = d.名で引く(ids[届いた物], _原本たち(d, ids)[0])
        本 = {**json.loads(d.ファイルを読む(x["id"]).decode("utf-8")), **替え}
        d.ファイルを書き換える(x["id"], json.dumps(本, ensure_ascii=False).encode("utf-8"))
    return f


def _社員の本を外す(d, 置き場, ids):
    del 置き場[型の口.タブの本(型の口.名("マスタ"), "社員")]


@pytest.mark.parametrize("一回目, 壊す, 訳", [
    (False, None, "1 回目（python3 月次/口.py 確定した勤怠を作る）を回し直してください"),
    (True, _置き場から外す("質問と回答"), "質問と回答 が無い"),
    (True, _置き場から外す(台帳の名), f"{台帳の名} が無い"),
    (True, _社員の本を外す, "社員"),
    (True, _原本を替える(会社名="C2"), "会社名 'C2'"),
    (True, _原本を替える(原本のリンク=None, 台帳の名="台帳_2026"), "台帳_2026"),
    (True, None, "どれも台帳の今の読んだままの勤怠と合わない"),   # 原本だけ在り台帳が空＝1 回目が最後まで当たっていない
])
def test_無い物と合わない物は名を挙げて止め何も書かない(一回目, 壊す, 訳):
    d, 置き場, 入, ids = _会社()
    if 一回目:
        _一回目(d, 置き場, 入, 原本だけ=True)
    if 壊す:
        壊す(d, 置き場, ids)
    前 = copy.deepcopy(d.物)
    code, out = 書.書く(d, 置き場, 月)
    assert code == 2, out
    assert any(訳 in s for s in out["赤"]), out["赤"]
    assert out["当てた"] == [] and d.物 == 前


def test_組んだ原本がGoogleの物で置かれていればJSONの崩れと言わずに止める():
    """組んだ原本が Google の物（ドキュメントなど）に変わって置かれた時、「JSON として読めない」と取り違えず、Google の物で
    読めない訳と、作り直して Google の物を外す直し方を出す（Googleの物は読めない は ValueError の一種＝広い受けに飲まれない）。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, 入, 原本だけ=True)
    x = d.名で引く(ids[届いた物], _原本たち(d, ids)[0])
    d.物[x["id"]]["mimeType"] = "application/vnd.google-apps.document"
    前 = copy.deepcopy(d.物)
    code, out = 書.書く(d, 置き場, 月)
    assert code == 2, out
    赤 = [s for s in out["赤"] if x["name"] in s]
    assert len(赤) == 1 and "JSON として読めない" not in 赤[0], out["赤"]
    assert "Google のドキュメント" in 赤[0] and "1 回目" in 赤[0] and "から外して" in 赤[0], 赤
    assert out["当てた"] == [] and d.物 == 前


@pytest.mark.parametrize("支給月", ["2027-13", "", "二月"])
def test_読めない支給月は止める(支給月):
    d, 置き場, _, _ = _会社()
    code, out = 書.書く(d, 置き場, 支給月)
    assert code == 2 and any("YYYY-MM でない" in s for s in out["赤"])


def test_根が無ければ何も開かず止める(monkeypatch, capsys):
    monkeypatch.delenv(drive口.根の変数名の既定, raising=False)
    assert 書.main(["--会社", "C1", "--支給年月", 月.replace("-", "")]) == 2
    assert "根" in json.loads(capsys.readouterr().out)["赤"][0]


@pytest.mark.parametrize("手, 先", [
    ({"する": "行を足す", "ファイル": "台帳_2027", "タブ": "確定した勤怠"}, "3_確定した勤怠"),
    ({"する": "行を足す", "ファイル": "台帳_2027", "タブ": "知らないタブ"}, "知らないタブ"),   # 結べない＝当てる が止める
    ({"する": "行を足す", "ファイル": "マスタ", "タブ": "確定した勤怠"}, "確定した勤怠"),     # ほかの file は触らない
])
def test_手順のタブを今在るタブの名へ当てる口が結ぶ(手, 先):
    d, 置き場, _, _ = _会社()
    assert 当てる口._タブへ結ぶ(d, 当てる口._引く(d, 置き場, 月), [手])[0]["タブ"] == 先


def test_1回目を中身を変えて回し直しても止まらず_2回目は台帳と合う今の原本で書く():
    """原本（ここでは 原本のリンク）を変えて 1 回目を回し直すと、組んだ原本は中身の印で別の名に置く（前の物は消さない）。
    2 回目は人に選ばせず、台帳の今の 読んだままの勤怠 と合う物で組む（ここは両方とも台帳と同じ物を書く＝止めない）。"""
    d, 置き場, 入, ids = _会社()
    一 = _一回目(d, 置き場, 入)
    前の名 = next(x["名"] for x in 一["書く手順"] if x["する"] == "ファイルを作る")
    _一回目(d, 置き場, 入)   # 同じ中身の回し直し＝同じ名・既に在る（増えない）
    assert _原本たち(d, ids) == [前の名]
    別のリンク = {**入["原本のリンク"], "後から届いた原本.csv": "作り物://原本/2"}
    二 = _一回目(d, 置き場, {**入, "今の台帳": _今の台帳(d, 置き場), "原本のリンク": 別のリンク})
    今の名 = next(x["名"] for x in 二["書く手順"] if x["する"] == "ファイルを作る")
    assert 今の名 != 前の名 and _原本たち(d, ids) == sorted([前の名, 今の名])
    code, out = 書.書く(d, 置き場, 月)
    assert code == 0 and out["赤"] == [], out


def _出の時刻を替える(時刻):
    def f(簿):
        簿["行"][0][2] = 時刻   # 0001 の 2027-02-01 の出の時刻（値だけ変わる・行の数は同じ）
    return f


def test_台帳の値が変わる回し直しの後_古い組んだ原本では台帳を戻さず今の原本で書く():
    """1 回目を原本の値を変えて回し直すと、台帳の 読んだままの勤怠 は 値を書く で今の値になる（行は減らない＝行を消す の
    人の関所に当たらない）。古い組んだ原本で組むと前の値へ戻す手順になる＝2 回目はそれを選ばず、今の原本で書く。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, 入)
    前の名 = _原本たち(d, ids)[0]
    _一回目(d, 置き場, _回し直す入力(d, 置き場, _出の時刻を替える("10:00")))
    今の名 = next(n for n in _原本たち(d, ids) if n != 前の名)
    一次 = copy.deepcopy(d.表を読む(置き場[台帳の名], drive口.範囲(型の口.タブの名(型の口.名("台帳"), "読んだままの勤怠"))))
    assert any("10:00" in "".join(map(str, r)) for r in 一次)
    code, out = 書.書く(d, 置き場, 月)
    assert code == 0 and out["赤"] == [], out
    assert d.表を読む(置き場[台帳の名], drive口.範囲(型の口.タブの名(型の口.名("台帳"), "読んだままの勤怠"))) == 一次
    assert {前の名, 今の名} == set(_原本たち(d, ids))   # 古い方は消さない


def test_台帳がどの組んだ原本とも合わなければ名を挙げて止め何も書かない():
    """台帳の 読んだままの勤怠 が 2 つの組んだ原本のどちらとも違う（人が直した・1 回目が途中で落ちた）＝今の原本が決まらない。"""
    d, 置き場, 入, ids = _会社()
    _一回目(d, 置き場, 入)
    _一回目(d, 置き場, _回し直す入力(d, 置き場, _出の時刻を替える("10:00")))
    三 = 口の口.口たち["確定した勤怠を作る"](_回し直す入力(d, 置き場, _出の時刻を替える("11:00")))
    手順 = [x for x in 三["書く手順"] if x.get("タブ") in _一次の役()]
    assert 当てる口.当てる(d, 置き場, {**三, "書く手順": 手順}, 支給月=月)[0] == 0   # 台帳だけ 3 つ目の値（原本は置かない）
    前 = copy.deepcopy(d.物)
    code, out = 書.書く(d, 置き場, 月)
    assert code == 2 and out["当てた"] == [] and d.物 == 前, out
    訳 = "".join(out["赤"])
    assert "どれも台帳の今の読んだままの勤怠と合わない" in 訳 and all(n in 訳 for n in _原本たち(d, ids))


@pytest.mark.parametrize("名, 合う", [
    ("組んだ原本_C1_2027-02_0123456789ab.json", True),
    ("組んだ原本_C1_2027-02.json", False),                 # 印の無い名
    ("組んだ原本_C1_2027-02_0123456789AB.json", False),    # 印は小文字の 16 進
    ("組んだ原本_C2_2027-02_0123456789ab.json", False),    # ほかの会社
    ("組んだ原本_C1_2027-03_0123456789ab.json", False),    # ほかの月
])
def test_組んだ原本の名かは会社と月と印の形だけを通す(名, 合う):
    assert 口の口.組んだ原本の名か(名, "C1", 月) is 合う
