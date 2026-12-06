"""答えの跡: 質問と回答 の答え（2_答え・3_振り分け）が、どの人のどの項目に効いたかを計算の結果と一緒に出す。

本番の形の行（2_答え・3_振り分け の列の並び・問いの鍵の形 `<顧客ID>-Q<年>.<月>-<番号>`・日付の字 YYYY-MM-DD・反映済み 済）を
作り物の名と値で組み、Drive の格子から 質問と回答.読む で読んで、答えから計算（月を回す）まで回す。
跡の行: {支給月, 会社, NO, 項目, 出所（答え／答えでない（マスタ・決まり））, 問いの鍵, 回答日}。額は載せない。
"""
import importlib.util
import AIの読み  # noqa: E402
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
sys.path.insert(0, str(根 / "tests" / "計算"))
sys.path.insert(0, str(根 / "tests" / "集計"))
sys.path.insert(0, str(根 / "tests"))
_spec = importlib.util.spec_from_file_location("答えの跡_試験_作り物", 根 / "tests" / "初期設定" / "test_初期設定_給与の関所.py")
作 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(作)
_例の_spec = importlib.util.spec_from_file_location("答えの跡_試験の例", 根 / "tests" / "月次" / "月次_試験の例.py")
_試験の例 = importlib.util.module_from_spec(_例の_spec)
_例の_spec.loader.exec_module(_試験の例)
作._タブ = _試験の例.答えたタブ(作)

import 作る_計算  # noqa: E402
import 作る_集計  # noqa: E402
import 月次  # noqa: E402
from 作り物の顧客ID import 自社  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 出口 import 出す  # noqa: E402
from 出口.形 import 対応にする  # noqa: E402
from 月次 import 月の表  # noqa: E402

C, 支給月, 人たち = 作.C, 作.支給月, 作.人たち
鍵 = f"{自社}-Q作り物-01"   # 問いの鍵の形（顧客ID-Q…-番号）。年月の字は顧客の形の見張りに当たるので作り物の字
回答日 = "2027-01-20"          # 2_答え の 回答日 の字（YYYY-MM-DD）
答えた項目 = "社保.標準報酬"


@pytest.fixture(autouse=True)
def _集計が足りない物を返す(monkeypatch):
    元 = 月次.集計する

    def 包む(*a, **k):
        集 = 元(*a, **k)
        for 人 in 集.get("人", ()):
            if 月次.締めの関所.足りない物の欄 not in 人 and str(人.get("状態", "")) == "確認済":
                人[月次.締めの関所.足りない物の欄] = []
        return 集
    monkeypatch.setattr(月次, "集計する", 包む)


def _本番の形の格子(古い答え=()) -> dict:
    """Drive の 質問と回答 の 3 タブの格子（見出しは本番の列の並び・値は作り物）。古い答え: 同じ原本の前の答え（回答, 回答日）。"""
    範囲 = [{"段": "人", "対象": "0001", "項目": 答えた項目, "適用": {"単位": "継続", "開始": "2027-02"}}]
    原本 = "https://answer.example.invalid/作り物の答え/1"
    t = qa.表(
        [qa.問い(鍵, 自社, "2027.02支給", "2027-01-15", "作り物 いちろう の標準報酬は", "", qa.答えた,
                仕事="計算", 確認範囲=qa.確認範囲の字(範囲))],
        [*(qa.答え(鍵, 回答, 日, 原本) for 回答, 日 in 古い答え), qa.答え(鍵, "320000", 回答日, 原本)],
        [qa.振り分け(鍵, 自社, "0001", "計算のルール", 答えた項目, "320000", "2027.02支給", True,
                   反映した日="2027-01-21", 原本リンク=原本, 適用する確認範囲=qa.確認範囲の字(範囲))])
    return {qa.Driveのタブ(x): [qa.見出し(x), *(qa._行の値(x, r) for r in getattr(t, 名))]
            for x, 名 in (("問い", "問いたち"), ("答え", "答えたち"), ("振り分け", "振り分けたち"))}


def _出口():
    対応 = 対応にする([{"項目": "基本給", "欄": "基本給", "形": "円", "渡す": True, "受ける": True},
                    {"項目": "差引支給額", "欄": "差引支給額", "形": "円", "渡す": True, "受ける": True}])
    return {"取り込み": {"道具": "作り物の給与ソフト", "欄の対応": 対応,
                       "形": {"名": "作り物の給与ソフト", "鍵の欄": "NO", "氏名の欄": "氏名", "後ろの欄": "メモ",
                             "文字コード": "utf-8", "委託も取り込む": "いいえ"}, "今ある名": [], "履歴にある名": []},
            "支給控除一覧": {"時間の書き方": "60進"}, "今ある名": [], "履歴にある名": []}


def _回す(tmp_path, monkeypatch, 古い答え=()):
    格子 = _本番の形の格子(古い答え)
    assert 格子["2_答え"][0][:3] == ["問いの鍵", "回答", "回答日"]   # 本番の 2_答え の列の並び
    assert 格子["3_振り分け"][0][:9] == ["問いの鍵", "顧客ID", "対象", "反映先", "何を", "値", "効く月", "反映済み", "反映した日"]
    表 = qa.読む(格子)
    元 = 月次.月を回す
    monkeypatch.setattr(月次, "月を回す", lambda *a, **k: 元(*a, **{**k, "質問と回答": 表}))
    人 = {NO: {"入社日": "2020-04-01", "有給の始めの日": "2027-01-31", "有給の始めの残り": "10",
              "有給の始めの繰越": "0", "時間.週の所定日数": "5"} for NO in 人たち}
    tabs = 作._タブ(人=人)
    置き場 = 作る_計算.置き場(tmp_path)
    return 作.確定して回す(支給月, C, tabs, [AIの読み.原本("Excel出勤簿", 作._出勤簿())], 法の線=作る_集計.法の線,
                       有給の値={}, 出口=_出口(), 置き場=置き場, 顧客ID=自社)


def test_答えが効いた人と項目に問いの鍵と回答日が出てほかは答えでないと出る(tmp_path, monkeypatch):
    o = _回す(tmp_path, monkeypatch)
    跡 = o["答えの跡"]
    答え = [a for a in 跡 if a["出所"] == "答え"]
    assert [(a["NO"], a["項目"], a["問いの鍵"], a["回答日"]) for a in 答え] == [("0001", 答えた項目, 鍵, 回答日)]
    assert all(set(a) == {"支給月", "会社", "NO", "項目", "出所", "問いの鍵", "回答日"} for a in 跡)   # 額は載せない
    # 同じ項目でも答えの届いていない人は 答えでない（マスタ・決まり）
    他 = {a["NO"]: a for a in 跡 if a["項目"] == 答えた項目 and a["NO"] != "0001"}
    assert set(他) == set(人たち) - {"0001"}
    assert all(a["出所"] == "答えでない（マスタ・決まり）" and not a["問いの鍵"] and not a["回答日"] for a in 他.values())
    # 計算した人（確認済）だけに跡が出る
    assert {a["NO"] for a in 跡} == {r.NO for r in o["関所を通った"].行たち}


def test_答えの跡は保存の根拠に載り月の根拠へ人別に重なる(tmp_path, monkeypatch):
    o = _回す(tmp_path, monkeypatch)
    from types import SimpleNamespace
    d = SimpleNamespace(物="取り込み", 表=[["NO"], ["0001"], ["0002"]])
    monkeypatch.setattr(出す, "載せた人", lambda x: ({"0001", "0002"}, None))
    根拠 = 出す._保存した結果の根拠({"版": "v1"}, o, [d], [{"url": "u", "物": "取り込み"}], [], {})
    assert {a["NO"] for a in 根拠["答えの跡"]} == {"0001", "0002"}
    assert any(a["問いの鍵"] == 鍵 and a["回答日"] == 回答日 for a in 根拠["答えの跡"])
    # 2 度目の保存（0002 だけ出し直し）は 0002 の跡だけを置き換え、0001 の答えの跡を残す
    新 = [{**a, "回答日": "x"} for a in 根拠["答えの跡"] if a["NO"] == "0002"]
    重 = 月の表._事実を重ねる({"答えの跡": 根拠["答えの跡"]}, {"答えの跡": 新})
    assert [a for a in 重["答えの跡"] if a["NO"] == "0001"] == [a for a in 根拠["答えの跡"] if a["NO"] == "0001"]
    assert all(a["回答日"] == "x" for a in 重["答えの跡"] if a["NO"] == "0002")


def test_答えが変わった問いの跡には効いた新しい答えの回答日だけが出る(tmp_path, monkeypatch):
    """同じ原本に古い答え（前の回答日）と新しい答えが並ぶ時、跡の回答日は勝った新しい答えの日だけ（退けた古い答えの日を混ぜない）。"""
    r = _回す(tmp_path, monkeypatch, 古い答え=[("310000", "2027-01-10")])
    答え = [a for a in r["答えの跡"] if a["出所"] == "答え"]
    assert [(a["NO"], a["項目"], a["問いの鍵"], a["回答日"]) for a in 答え] == [("0001", 答えた項目, 鍵, 回答日)]
