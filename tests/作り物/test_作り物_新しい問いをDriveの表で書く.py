"""新しい問いを 1_問い へ書く道の全部（設問.まとめる → 確認ページの 出し直す → 新しい問いを書く → 書く手順を当てる）を、
窓がパックの命令だけで通す（v0.82.5 では 表＝質問と回答 の全部のタブ と まとめる の 既にある を Drive から読む命令が無く、
窓は 1_問い へ新しい問いを書けなかった）。値は全部作り物（作り物のDrive・作り物の会社）。本物の Drive には触らない。

1. 設問をDriveで呼ぶ まとめる → 確認ページ/Driveで呼ぶ 出し直す → 新しい問いを書く が Drive の表を足して 手順 を返し、
   手順を当てると 1_問い に新しい問いの行が在る。
2. 表・既にある（網 の 既にある も）を窓が渡せば止める（exit 2）。
3. --担当の組: ほかの組の会社なら答えずに 3・ほかの組の問いの鍵と重ねずに振る・ほかの組の名と文を返さない・
   ほかの組の鍵と重なる新しい問いの鍵は赤。"""
import importlib.util
import io
import json
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
for p in (根, 根 / "tests", 根 / "tests" / "初期設定"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import drive口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402
from tests.確認ページ.test_Driveで呼ぶ import _事務所 as _前の事務所  # noqa: E402
from tests.初期設定.test_初期設定_設問 import _その月だけの物の問い, _根拠, _リンク付き, 作り物, 読んだ  # noqa: E402
from tests.確認ページ.test_確認ページ_出し直す import _置く  # noqa: E402


def _読む(名: str, path: Path):
    s = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(s)
    sys.modules[名] = m
    s.loader.exec_module(m)
    return m


設問の口 = _読む("新しい問いの試験_設問をDriveで呼ぶ", 根 / "初期設定" / "設問をDriveで呼ぶ.py")
確認の口 = _読む("新しい問いの試験_確認ページをDriveで呼ぶ", 根 / "確認ページ" / "Driveで呼ぶ.py")

C, 支給月, 今日 = "作り物A", "2099.04支給", "2099-04-01"


def _事務所():
    """自社の Q1 は答えた問い（2_答え に書き先の決まった行が在る＝出し直しに入らない）。"""
    d, 根id = _前の事務所()
    本 = next(i for i, x in d.物.items() if x.get("name") == qa.ファイル())
    頭 = qa.見出し("答え")
    行 = dict.fromkeys(頭, "") | {"答えの番号": "A1", "問いの鍵": "Q1", "顧客ID": 顧客.自社, "書き先": "1_会社", "答えの原文": "作り物の答え"}
    d.物[本]["タブ"][qa.Driveのタブ("答え")].append([行[k] for k in 頭])
    return d, 根id


def _走る(monkeypatch, capsys, d, 口, argv, 入力):
    monkeypatch.setattr(drive口, "開く", lambda **k: d)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(入力, ensure_ascii=False, default=str)))
    code = 口.main(argv)
    out = capsys.readouterr().out
    return code, (json.loads(out) if out.strip() else None)


def _まとめる入力(**足す):
    return {"会社": C, "支給月": 支給月, "今日": 今日, "顧客ID": 顧客.自社, "読んだ資料": _リンク付き(読んだ),
            "種": [作り物.締めの文({**_根拠, **_その月だけの物の問い(支給月, C)})], **足す}


def _通す(monkeypatch, capsys, d, 根id, 組=()):
    """まとめる → 出し直す → 新しい問いを書く を窓と同じ命令だけで通し、新しい問いを書く の答えを返す。"""
    code, m = _走る(monkeypatch, capsys, d, 設問の口, ["まとめる", "--根", 根id, *組], _まとめる入力())
    assert code == 0 and m["問い"], m
    code, o = _走る(monkeypatch, capsys, d, 確認の口, ["出し直す", "--根", 根id, *組],
                   {"顧客ID": 顧客.自社, "新しい問い": m["問い"]})
    assert code == 0 and o["新しい鍵"], o
    新しい = [r for r in o["問い"] if r["問いの鍵"] in o["新しい鍵"]]
    code, w = _走る(monkeypatch, capsys, d, 確認の口, ["新しい問いを書く", "--根", 根id, *組],
                   {"顧客ID": 顧客.自社, "新しい問い": 新しい, "聞いた支給月": "2099-04", "聞いた日": 今日})
    assert code == 0 and w["手順"], w
    return m, w


def _今の格子(d, 根id):
    本 = drive口.置き場.事務所の物(d, 根id)[qa.ファイル()]
    名たち = d.タブを並べる(本)
    return dict(zip(名たち, drive口.まとめて読む(d, 本, [drive口.範囲(n) for n in 名たち])))


def test_Driveの表で新しい問いを書く手順が返り_当てると1_問いに在る(monkeypatch, capsys):
    d, 根id = _事務所()
    m, w = _通す(monkeypatch, capsys, d, 根id)
    鍵たち = [r["問いの鍵"] for r in m["問い"]]
    assert not {"Q1", "Q2"} & set(鍵たち)   # 既にある＝Drive の 1_問い の鍵と重ねずに振った
    格 = _置く(_今の格子(d, 根id), w["手順"])
    assert [q.鍵 for q in qa.読む(格).問いたち] == ["Q1", "Q2", *鍵たち]


def test_表や既にあるを渡せば止める(monkeypatch, capsys):
    d, 根id = _事務所()
    for 入力 in (_まとめる入力(既にある=[]), _まとめる入力(網={"タブ": {}, "既にある": []})):
        code, o = _走る(monkeypatch, capsys, d, 設問の口, ["まとめる", "--根", 根id], 入力)
        assert code == 2 and "既にある は渡さない" in o["赤"][0], o
    for 口名 in ("出し直す", "新しい問いを書く"):
        code, o = _走る(monkeypatch, capsys, d, 確認の口, [口名, "--根", 根id],
                       {"顧客ID": 顧客.自社, "新しい問い": [], "表": {}})
        assert code == 2 and "表 は渡さない" in o["赤"][0], o


def test_担当の組でも通り_ほかの組の鍵と重ねず名と文を返さない(monkeypatch, capsys):
    d, 根id = _事務所()
    組 = ("--担当の組", "作り物の組")
    m, w = _通す(monkeypatch, capsys, d, 根id, 組)
    assert "Q2" not in [r["問いの鍵"] for r in m["問い"]]
    字 = json.dumps([m, w], ensure_ascii=False)
    assert "ほかの組の問い" not in 字 and 顧客.他社 not in 字 and "作り物B" not in 字
    格 = _置く(_今の格子(d, 根id), w["手順"])
    assert [q.鍵 for q in qa.読む(格).問いたち][:2] == ["Q1", "Q2"]   # ほかの組の行は書き換えない


def test_担当の組と違う会社なら答えずに3(monkeypatch, capsys):
    d, 根id = _事務所()
    組 = ["--担当の組", "ほかの組"]
    code, o = _走る(monkeypatch, capsys, d, 設問の口, ["まとめる", "--根", 根id, *組], _まとめる入力())
    assert code == 3 and o is None
    for 口名 in ("出し直す", "新しい問いを書く"):
        code, o = _走る(monkeypatch, capsys, d, 確認の口, [口名, "--根", 根id, *組],
                       {"顧客ID": 顧客.自社, "新しい問い": [], "聞いた支給月": "2099-04", "聞いた日": 今日})
        assert code == 3 and o is None, 口名


def test_担当の組でほかの組の鍵と重なる新しい問いは赤(monkeypatch, capsys):
    d, 根id = _事務所()
    code, m = _走る(monkeypatch, capsys, d, 設問の口, ["まとめる", "--根", 根id], _まとめる入力())
    重なる = [{**m["問い"][0], "問いの鍵": "Q2"}]
    code, o = _走る(monkeypatch, capsys, d, 確認の口, ["出し直す", "--根", 根id, "--担当の組", "作り物の組"],
                   {"顧客ID": 顧客.自社, "新しい問い": 重なる})
    assert code == 2 and "Q2" in o["赤"][0] and "ほかの組の問い" not in json.dumps(o, ensure_ascii=False), o


def test_担当の組で鍵が空の新しい問いもほかの組の鍵を振らない(monkeypatch, capsys):
    """鍵を振る元の表が担当の組の行だけだと、ほかの組の鍵（Q2）を振り直していた。"""
    d, 根id = _事務所()
    組 = ("--担当の組", "作り物の組")
    code, m = _走る(monkeypatch, capsys, d, 設問の口, ["まとめる", "--根", 根id, *組], _まとめる入力())
    鍵なし = [{**m["問い"][0], "問いの鍵": ""}]
    code, w = _走る(monkeypatch, capsys, d, 確認の口, ["新しい問いを書く", "--根", 根id, *組],
                   {"顧客ID": 顧客.自社, "新しい問い": 鍵なし, "聞いた支給月": "2099-04", "聞いた日": 今日})
    assert code == 0 and w["手順"], w
    assert w["問い"] == ["Q3"], w   # 事務所の全部の鍵（Q1・Q2）の次
    assert "ほかの組の問い" not in json.dumps(w, ensure_ascii=False) and 顧客.他社 not in json.dumps(w, ensure_ascii=False)
    鍵たち = [q.鍵 for q in qa.読む(_置く(_今の格子(d, 根id), w["手順"])).問いたち]
    assert 鍵たち[:2] == ["Q1", "Q2"] and len(鍵たち) == 3 and len(set(鍵たち)) == 3, 鍵たち
