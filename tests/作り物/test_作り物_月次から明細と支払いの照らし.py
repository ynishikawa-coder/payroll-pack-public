"""見張り: 明細 と 支払いの照らし を月次の流れと 出す.py の出す物につなぐ（穴の台帳 5P2-1）。値は作り物だけ。

根: 出口/明細.py と 出口/支払いの照らし.py は部品だけがあり、`月次.月を回す` から呼ぶつなぎも 出す.py の出す物たちの並びにも無かった
（明細を渡しても出ず、支払いの照らしは殻が関所を通った・マスタの NO を手で組み直すしかなかった）。
注入: 出口 に 明細 を渡して月を回す → 返りに 明細（委託の人も載る・名は 明細_<会社>_<月>_v<n>）・出す物たちに載る。
回した物そのものを `月次.支払いを照らす` へ渡す → 関所を通った・マスタの NO を口が持ち、殻は組み直さない。賞与の回は明細を作らず止まる。
"""
import importlib.util
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
for p in (根, 根 / "tests" / "出口", 根 / "tests" / "計算", 根 / "tests" / "集計"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import 月次  # noqa: E402
from 出口 import 出す  # noqa: E402

_spec = importlib.util.spec_from_file_location("作り物_月次から明細_月次", 根 / "tests" / "月次" / "test_月次.py")
月 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(月)

明細の形 = {"名": "作り物の明細", "鍵の欄": "NO", "氏名の欄": "氏名", "文字コード": "utf-8"}


def _回す(tmp_path, 明細=None):
    出口 = 月._出口()
    if 明細 is not None:
        出口["明細"] = 明細
    return 月.作.確定して回す(月.支給月, 月.C, 月.作._タブ(人=月._人()), [{"部品": "Excel出勤簿", "値": 月.作._出勤簿()}],
                         法の線=月.作る_集計.法の線, 例=月.作._例(), 出口=出口, 置き場=月.作る_計算.置き場(tmp_path))


def test_出口に明細を渡せば月を回すが明細を返し出す物たちに載る(tmp_path):
    o = _回す(tmp_path, {"形": 明細の形, "欄の対応": 月._出口()["取り込み"]["欄の対応"]})
    m = o["明細"]
    assert m.物 == "明細" and m.名.名.startswith(f"明細_{月.C}_")
    assert set(m.人) == set(月.人たち) - {a["NO"] for a in o["除いた人"]}
    assert m.表[0][:2] == ("NO", "氏名")
    assert m in 出す.出す物たち(o)
    # 渡さなければ作らない（前と同じ）
    assert "明細" not in _回す(tmp_path / "b")


def test_明細の欄の対応も道具もなければ止まる(tmp_path):
    with pytest.raises(ValueError, match="明細"):
        _回す(tmp_path, {"形": 明細の形})


@pytest.mark.parametrize("鍵", ["時間の書きかた", "欄の対応表", "道具名"])
def test_明細の知らない鍵は読まずに捨てず止まる(tmp_path, 鍵):
    """注入: 出口.明細 の鍵の字を違えて渡す → 前は読まずに捨て、会社の既定のまま明細が黙って出た。"""
    with pytest.raises(ValueError, match=鍵):
        _回す(tmp_path, {"形": 明細の形, "欄の対応": 月._出口()["取り込み"]["欄の対応"], 鍵: "60進"})


def test_支払いを照らすは回した物から関所とマスタのNOを読む(tmp_path):
    o = _回す(tmp_path)
    通 = o["突き合わせの元"]["関所を通った"]
    払う = {r.NO: int(r.値) for r in 通.行たち if r.項目 == "差引支給額"}
    assert 払う
    NO1, *他 = sorted(払う)
    行たち = [{"NO": n, "額": 払う[n]} for n in 他] + [{"NO": NO1, "額": 払う[NO1] + 1}, {"NO": "9999", "額": 1}]
    結 = 月次.支払いを照らす(o, 行たち)
    assert [(d.NO, d.支払い) for d in 結.額の差] == [(NO1, 払う[NO1] + 1)]
    assert 結.マスタに居ない == ("9999",)
    with pytest.raises(ValueError, match="支払いを照らす"):
        月次.支払いを照らす({"関所を通った": 通}, 行たち)   # 殻が組んだ物は受けない


def test_賞与の回の明細は形が決まるまで推して作らず止まる():
    """5P2-5: 賞与の明細の形の正本が無い＝形を推して作らず、何が決まっていないかを言って止まる。"""
    from 出口 import 関所, 明細 as 明
    通 = 関所.通す([], {})
    with pytest.raises(ValueError, match="賞与の明細の形"):
        明.明細(通, "9", "2026-12-賞与", 明細の形, [], "60進", 今ある名=[], 履歴にある名=[])


def test_明細の欄の対応と道具の両方は片方を捨てず止まる(tmp_path):
    """注入: 欄の対応 と 道具 を両方渡す → 前は 道具 を読まず確かめずに捨て、欄の対応だけで明細が出た（同じ類の 2 回目）。
    根治: 出口.明細 の鍵は表 1 つ（`_明細の鍵の表`）で読み、欄の対応 と 道具 は同じ組＝どちらか 1 つだけ。"""
    with pytest.raises(ValueError, match="どれか 1 つだけ.*欄の対応・道具"):
        _回す(tmp_path, {"形": 明細の形, "欄の対応": 月._出口()["取り込み"]["欄の対応"], "道具": "存在しない道具"})


def test_明細の欄の対応も道具も無い時は組の文で止まる(tmp_path):
    with pytest.raises(ValueError, match="どれも無い"):
        _回す(tmp_path, {"形": 明細の形})


def test_明細の知らない鍵は受ける鍵を添えて止まる(tmp_path):
    with pytest.raises(ValueError, match="知らない鍵 色.*受けるのは 形・欄の対応・道具"):
        _回す(tmp_path, {"形": 明細の形, "欄の対応": 月._出口()["取り込み"]["欄の対応"], "色": "赤"})


@pytest.mark.parametrize("明細, 文", [
    (["形"], "出口.明細 は表"),
    ({"形": "作り物の明細", "道具": "作り物の道具"}, "出口.明細.形 は表"),
    ({"形": 明細の形, "道具": "  "}, "出口.明細.道具 が空"),
    ({"形": 明細の形, "道具": "作り物の道具", "氏名": {}}, "氏名 は渡さない"),
])
def test_明細の形の違いは何を直すかの文で止まる(tmp_path, 明細, 文):
    with pytest.raises(ValueError, match=文):
        _回す(tmp_path, 明細)


def test_鍵を読むは受けた鍵を全部返し読まずに捨てる鍵が無い():
    """表の形そのものの確かめ: 通った時の戻りは受けた鍵と同じ集合（捨てた鍵が無い）。"""
    受けた = {"形": {}, "道具": "作り物の道具", "時間の書き方": "60進", "今ある名": [], "履歴にある名": []}
    assert set(月次._鍵を読む("作り物", 受けた, 月次._明細の鍵の表)) == set(受けた)
