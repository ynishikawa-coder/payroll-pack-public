"""1_月ごとの進み具合 の工程は、前の同期の写しの字を持ち越さず、台帳・締め・計算・出した物から毎回導く。

見張る事:
- 原本の行が台帳に届いた後の同期で、前の写しの「台帳に原本の行…が無い」を残件に残さない。
- 前の写しの原本の工程に残った字（理由・根拠）を、台帳から組み直す時に使わない。
- 手で記録できる工程は 確認事項の評価・確認事項の送付・給与ソフト取込・最終納品 の 4 つだけ（ほかは導く）。
"""
import importlib.util
import json
from pathlib import Path

import pytest

import 管理表.管理表 as 表
from 月次 import 月の表 as 月

_spec = importlib.util.spec_from_file_location(
    "_月の状態同期の場", Path(__file__).resolve().parents[1] / "月次" / "test_月の状態同期.py")
_場 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_場)
場 = _場.場
_原本, _原本の行, _row, _evidence = _場._原本, _場._原本の行, _場._row, _場._evidence

無い = "台帳に原本の行（原本の名前・原本のリンク）が無い"


def test_原本の行が届いた後の同期は前の写しの原本の行が無いを残さない(場):
    d, p, inp = 場
    fid = _原本(d, p, inp)
    inp["この月の台帳"].pop("読んだままの勤怠")
    月.状態を更新する(d, p, "209901", "月")
    assert 無い in _row(d, p)["残件"]
    inp["この月の台帳"]["読んだままの勤怠"] = _原本の行(d, fid, ["1", "2"])
    月.状態を更新する(d, p, "209901", "月")
    row = _row(d, p)
    assert row["原本受領"] == "完了"
    assert 無い not in row["残件"]
    assert 無い not in json.dumps(_evidence(d, p), ensure_ascii=False)


def test_写しの原本の工程に残った字を台帳から組み直す時に使わない(場):
    d, p, inp = 場
    fid = _原本(d, p, inp)
    inp["この月の台帳"].pop("読んだままの勤怠")
    facts = {"工程": {n: {"対象": 9, "完了": 9, "確認済み": True, "根拠": ["作り物の古い写しの根拠"],
                         "理由": ["作り物の古い写しの理由"]} for n in ("原本受領", "原本読取・台帳取込")}}
    月.状態を更新する(d, p, "209901", "月", 事実=facts)
    e = _evidence(d, p)["工程"]
    for n in ("原本受領", "原本読取・台帳取込"):
        assert "作り物の古い" not in json.dumps(e[n], ensure_ascii=False)
        assert e[n]["対象"] is None and not e[n]["確認済み"]
    inp["この月の台帳"]["読んだままの勤怠"] = _原本の行(d, fid, ["1", "2"])
    月.状態を更新する(d, p, "209901", "月")
    assert "作り物の古い" not in json.dumps(_evidence(d, p), ensure_ascii=False)
    assert "作り物の古い" not in _row(d, p)["残件"]


@pytest.mark.parametrize("名", ["原本受領", "原本読取・台帳取込", "勤怠集計・確定", "給与計算"])
def test_手で記録できる工程は4つだけ(場, 名):
    d, p, _inp = 場
    record = {"工程": 名, "日時": "2099-01-01T10:00:00+09:00", "根拠": "作り物の記録", "版": {"取り込み": "作り物"}}
    with pytest.raises(表.拒む, match="記録できる工程は確認事項の評価・確認事項の送付・給与ソフト取込・最終納品"):
        月.実施記録を組む(d, p, "209901", "月", record)
