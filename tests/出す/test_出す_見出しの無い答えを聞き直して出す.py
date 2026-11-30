"""見出しの無い答え（分からない）の振り分けの行を、人の道 1 つで 済 にし、出す がその人を出す所までの試験。値は全部作り物。

防ぐ故障: 見出しの無い答えの振り分けの行は、書き戻しが「人が反映する」と言うだけで 済 にする道が無く、その人は毎月
  出す から除かれたままになった（行き止まり）。道は 1 つ＝聞き直す で次の問いを足し（この行は待ちの行になる）、
  次の問いに答えて原本へ入れ、反映済みを照らす が 済 にする。書き戻しの関数を直に呼ばず、人が回す口だけを通す。
"""
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根 = ここ.parents[1]
sys.path.insert(0, str(ここ))
import test_出す_頭から終わりまで as 頭  # noqa: E402

from 月次_試験の例 import 例の問い, 例の振り分け, 例の表  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

置, 手, 出す = 頭.置, 頭.手, 頭.出す
顧 = 顧客.自社
人 = "0002"
鍵 = "Q-作り物-301"


def _読み込む(名, 道):
    s = importlib.util.spec_from_file_location(名, 根 / 道)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _出す(monkeypatch, capsys, d, 根id):
    import drive口
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    code = 出す.main(["--会社", 手.会社, "--支給月", "2027-02", "--回", "給与", "--根", 根id])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["出した"] is True, out
    return out


def _回す(問答, 命令, 入力):
    o = io.StringIO()
    assert 問答.main([命令], 入=io.StringIO(json.dumps(入力, ensure_ascii=False)), 出=o) == 0, o.getvalue()
    return json.loads(o.getvalue())


def test_見出しの無い答えの行は聞き直して次の問いに答えると済になりその人が出る(monkeypatch, capsys):
    import drive口
    from 初期設定 import 質問と回答 as 問答
    照 = _読み込む("見出し無し_照らす", "月次/反映済みを照らす.py")
    当 = _読み込む("見出し無し_当てる", "月次/書く手順を当てる.py")
    表 = 例の表(顧, 問いたち=[例の問い(鍵, 顧, 状態=問答.答えた, 聞いた支給月="2027-02", 文="作り物: 標準報酬は今のままか")],
             答えたち=[{"鍵": 鍵, "回答": "分からない", "回答日": "2027-02-03"}],
             振り分けたち=[例の振り分け(鍵, 顧, 対象=人, 何を="社保.標準報酬", 値="分からない")])
    d, 根id, ids = 置._事務所(("2027.02支給（1月分）",), 年=2027, 会社の値=頭._会社の値(質問と回答=表))
    本 = ids["質問と回答"]
    置き場 = {"1_決まり": ids["決まり"], "マスタ": ids["マスタ"], "マスタの変更の記録": ids["マスタの変更の記録"],
           問答.ファイル(): 本, "顧客ID": 顧, "答えの原本": d.フォルダを作る(根id, "答えの原本")}

    def 格子():
        return {問答.Driveのタブ(t): d.表を読む(本, drive口.範囲(問答.Driveのタブ(t))) for t in 問答.タブたち}

    def 振り分けの行():
        return [r for r in 問答.読む(格子()).振り分けたち if r.顧客ID == 顧 and r.対象 == 人]

    # 前: 見出しの無い答えの行が残る人は除かれる。照らしても 済 にならない（値が決まっていない）
    assert 人 in _出す(monkeypatch, capsys, d, 根id)["除いた人"]
    照.照らして当てる(d, 置き場, "2027-02-04")
    assert not any(r.反映済み for r in 振り分けの行())

    # 人が回す書き戻しの口は書かず、人の道（聞き直す）だけを指す（「人が反映する」＝済にならない手での書き込みへ送らない）
    振頭, *振行 = 格子()[問答.Driveのタブ("振り分け")]
    書 = subprocess.run([sys.executable, str(根 / "月次" / "答えの書き戻し.py")], cwd=根, capture_output=True, text=True,
                       input=json.dumps({"振り分けたち": [dict(zip(振頭, r)) for r in 振行], "顧客ID": 顧, "支給月": "2027-02",
                                         "今日": "2027-02-04", "マスタ": {t: d.表を読む(ids["マスタ"], drive口.範囲(タ))
                                                                        for t, タ in (("社員", "1_社員"), ("人ごとの支給控除", "2_人ごとの支給控除"))}},
                                        ensure_ascii=False))
    戻 = json.loads(書.stdout)
    assert 書.returncode == 0 and 戻["手順"] == [] and not 戻["赤"], 戻
    [開] = [x for x in 戻["開いたまま"] if x["問いの鍵"] == 鍵]
    assert "聞き直す" in 開["訳"] and "人が反映" not in 開["訳"], 開

    # 人の道: 聞き直す → 次の問いを書く手順を当てる（元の行は待ちの行になる）
    聞 = _回す(問答, "聞き直す", {"表": 格子(), "問いの鍵": 鍵, "顧客ID": 顧, "選んだ見出し": "分からない",
                             "聞いた支給月": "2027-02", "聞いた日": "2027-02-05", "リンク": "作り物.html",
                             "選択肢の振り分け": {"今のまま": [{"顧客ID": 顧, "対象": 人, "反映先": "マスタ/社員",
                                                          "何を": "社保.標準報酬", "値": "320000"}]}})
    assert 当.当てる(d, 置き場, 聞)[0] == 0
    [次] = [q for q in 問答.読む(格子()).問いたち if q.状態 == 問答.聞いている]
    assert 次.鍵 != 鍵

    # 次の問いに答えて原本へ入れ、反映済みを照らす（マスタの値と同じ答え）
    答 = _回す(問答, "答えを原本へ入れる", {"表": 格子(), "問いの鍵": 次.鍵, "顧客ID": 顧, "選んだ見出し": "今のまま",
                                     "回答": "作り物: 今のまま", "回答日": "2027-02-06", "受付": "R-作り物-1"})
    assert 当.当てる(d, 置き場, 答)[0] == 0
    照.照らして当てる(d, 置き場, "2027-02-07")

    # 後: その人の振り分けの行は全部 済・出す はその人を出す
    assert 振り分けの行() and all(r.反映済み for r in 振り分けの行()), 振り分けの行()
    後 = _出す(monkeypatch, capsys, d, 根id)
    assert 人 not in 後["除いた人"], 後
