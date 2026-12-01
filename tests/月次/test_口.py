"""月次/口.py: 月次の純な口を 1 つの命令で呼ぶ入口（殻が python を組まない）。返りは各口の返す物と同じ・
崩れは {"拒む": 訳} と終わりの値 2。書く手順 を持つ返りは 書く手順を当てる へそのまま渡る。値は全部作り物。"""
import importlib.util
import json

import pytest
import subprocess
import sys
from pathlib import Path
import 作り物の顧客ID as 顧客  # noqa: E402

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))

命令 = 根 / "月次" / "口.py"


def _読む(名, p):
    s = importlib.util.spec_from_file_location(名, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _打つ(口, 入力):
    r = subprocess.run([sys.executable, str(命令), 口], input=json.dumps(入力, ensure_ascii=False),
                       capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_知らない口と欠けた入力は拒む():
    code, out = _打つ("無い口", {})
    assert code == 2 and "知らない口" in out["拒む"]
    code, out = _打つ("届いた物の写す手順", {"届いた物": []})
    assert code == 2 and "今ある名" in out["拒む"]
    r = subprocess.run([sys.executable, str(命令), "止まりを集める"], input="{", capture_output=True, text=True)
    assert r.returncode == 2 and "JSON でない" in json.loads(r.stdout)["拒む"]


def test_届いた物の写す手順は口を直に呼んだ物と同じ():
    届 = _読む("試験_口_届いた物", 根 / "月次" / "届いた物.py")
    物 = [{"在り処": "f1", "元の名": "12月 勤怠.xlsx", "受け取った日": "2099-12-03", "頭": "勤怠_"}]
    code, out = _打つ("届いた物の写す手順", {"届いた物": 物, "今ある名": []})
    assert code == 0
    assert out == json.loads(json.dumps(届.写す手順(物, 今ある名=[]), ensure_ascii=False))
    assert out["書く手順"][0]["する"] == "ファイルを写す"


def test_届いた物の写す手順は支給年月を渡すと段1の済んだ日の頼みを末に足す():
    物 = [{"在り処": "f1", "元の名": "12月 勤怠.xlsx", "受け取った日": "2099-12-03", "頭": "勤怠_"}]
    code, out = _打つ("届いた物の写す手順", {"届いた物": 物, "今ある名": [], "支給年月": "209912", "回": "賞与"})
    assert code == 0
    assert out["書く手順"][0]["する"] == "ファイルを写す"
    assert out["書く手順"][-1] == {"する": "月の表の済んだ日", "段": "①原本の回収", "支給年月": "209912", "回": "賞与"}
    code, out = _打つ("届いた物の写す手順", {"届いた物": 物, "今ある名": []})
    assert all(h["する"] != "月の表の済んだ日" for h in out["書く手順"])


def test_口の誤りは拒むで返す():
    code, out = _打つ("届いた物の写す手順", {"届いた物": [{"在り処": "f1", "元の名": "a.xlsx", "受け取った日": "2099/12/03",
                                                  "頭": "勤怠_"}], "今ある名": []})
    assert code == 2 and "YYYY-MM-DD" in out["拒む"]


def test_止まりを集めるは表の値を受ける():
    code, out = _打つ("止まりを集める", {"表": {"問いたち": [], "答えたち": [], "振り分けたち": []},
                                    "顧客ID": 顧客.自社, "支給月": "2099-02"})
    assert code == 0 and out["止まり"] == [] and out["形の崩れ"] == []


def test_口の書く手順はそのまま当てる口へ渡る():
    from drive口.作り物 import 作り物のDrive
    当 = _読む("試験_口_書く手順を当てる", 根 / "月次" / "書く手順を当てる.py")
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    m = d.フォルダを作る(d.フォルダを作る(r, "3_月ごと"), "2099.12支給（12月分）")
    届 = d.フォルダを作る(m, "1_届いた物")
    d.フォルダを作る(m, "2_出す物")
    元 = d.ファイルを置く(r, "受け取り口の勤怠.xlsx", "作り物".encode(), "application/octet-stream")
    code, out = _打つ("届いた物の写す手順", {"届いた物": [{"在り処": 元, "元の名": "勤怠.xlsx", "受け取った日": "2099-12-03",
                                                  "頭": "勤怠_"}], "今ある名": []})
    assert code == 0
    code, res = 当.当てる(d, {"3_月ごと": d.名で引く(r, "3_月ごと")["id"]}, out, 支給月="2099-12")
    assert code == 0, res
    assert d.名で引く(届, "勤怠_2099-12-03_勤怠.xlsx") is not None


def test_月の台帳と締めの記録の行は口を直に呼んだ物と同じ():
    t = _読む("試験_口_台帳へ書くの試験", 根 / "tests" / "月次" / "test_台帳へ書く.py")
    入 = {"台帳": t._月の表(t._人ごと("1", "", "18")), "今の台帳": t._空の台帳(), "台帳の名": t.台帳, "社員": t.社員}
    code, out = _打つ("月の台帳", 入)
    直 = t.書.月の台帳(入["台帳"], 今の台帳=入["今の台帳"], 台帳の名=t.台帳, 社員=t.社員)
    assert code == 0 and out == json.loads(json.dumps(直, ensure_ascii=False)) and out["書く手順"]
    code, out = _打つ("月の台帳", {**入, "社員": [["会社", "NO", "氏名"]]})
    assert code == 2 and "拒む" in out


def _確定した勤怠を作るの入力(壊す=None, 行を消す=False, **他):
    """作り物の会社 C1・2027.02支給 の出勤簿（tests/初期設定 の作り物）から 確定した勤怠を作る の入力を組む。"""
    作 = _読む("試験_口_給与の関所の作り物", 根 / "tests" / "初期設定" / "test_初期設定_給与の関所.py")
    t = _読む("試験_口_台帳へ書くの作り物", 根 / "tests" / "月次" / "test_台帳へ書く.py")
    簿 = 作._出勤簿()
    if 壊す:
        壊す(簿)
    if 行を消す:
        簿["行"] = []
    return {"支給月": 作.支給月, "会社名": 作.C, "タブ": 作._タブ(型={"日勤": {"時間.週の所定日数": "5"}}),
            "原本": [{"部品": "Excel出勤簿", "値": 簿}], "今の台帳": t._空の台帳(), "台帳の名": "台帳_2027",
            "社員": [{"会社": 作.C, "NO": n, "氏名": f"作り物 {v}"} for n, v in 作.人たち.items()],
            "原本のリンク": {簿["原本の名前"]: "作り物://原本/1"}, **他}


def _読めない時刻(簿):
    簿["行"][0][2] = "九時"   # 0001 の 2027-02-01 の出の時刻が読めない＝その日は要確認


@pytest.mark.parametrize("壊す, 確定の日の数, 仮の人", [
    (None, 84, set()),                 # 読めない日が無い＝1 次の日が全部 2 次へ
    (_読めない時刻, 83, {"0001"}),      # 要確認の日は 2 次へ書かない＝その人は仮のまま
])
def test_確定した勤怠を作るは届いた物から1次と2次を1命令で書く手順にする(壊す, 確定の日の数, 仮の人):
    code, out = _打つ("確定した勤怠を作る", _確定した勤怠を作るの入力(壊す))
    assert code == 0, out
    数 = {x["タブ"]: len(x["値"]) for x in out["書く手順"] if x["する"] == "行を足す"}
    assert 数["読んだままの勤怠"] == 84 and 数["確定した勤怠"] == 確定の日の数
    assert {n for n, s in out["人の状態"].items() if s == "仮"} == 仮の人


@pytest.mark.parametrize("他, 拒むか", [
    ({}, True),                                  # 勤怠の行が 0 の月は人の関所で止まる（パックが勤務の無い月と決めない）
    ({"勤務の無い月と確かめた": True}, False),   # 人が確かめた印がある時だけ 0 行で進む（書く物は無い）
])
def test_勤怠の行が0の月は人に聞いて止め_確かめた印があれば進む(他, 拒むか):
    code, out = _打つ("確定した勤怠を作る", _確定した勤怠を作るの入力(行を消す=True, **他))
    if 拒むか:
        assert code == 2 and "勤務が無かったのか" in out["拒む"] and "勤務の無い月と確かめた" in out["拒む"]
    else:
        assert code == 0 and out["書く手順"] == [] and any("勤務の無い月" in s for s in out["知らせ"])


def test_足りないタブは口を直に呼んだ物と同じ():
    書 = _読む("口_試験_台帳へ書く", 根 / "月次" / "台帳へ書く.py")
    今 = [k for k in 書.台帳のタブ if k != "月の数字の口"]
    code, out = _打つ("足りないタブ", {"今のタブ": 今, "台帳の名": "台帳_2027"})
    assert code == 0 and out == {"書く手順": 書.足りないタブ(今, 台帳の名="台帳_2027")}, out
    assert [x["する"] for x in out["書く手順"]] == ["タブを足す", "値を書く"]
    code, out = _打つ("足りないタブ", {"台帳の名": "台帳_2027"})
    assert code == 2 and "今のタブ" in out["拒む"]
