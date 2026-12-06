"""出口/出す.py の 1 命令（--元）を作り物の Drive（drive口/作り物.py）の上で通す試験。値は全部作り物。

防ぐ故障: 会社・支給年月・元（確定した勤怠を作る の入力の JSON）から 入口→芯→出口→管理表 まで回すのに、
  組む（--当てる）・締める（--締める）・出す を人が 3 回打ち分け、途中の段の取り違え（締めずに出す等）が起きた。
  1 命令は既に在る口を順に呼ぶだけ（計算を足さない）・止まった段で止めて段ごとの返りを並べる。
"""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根 = ここ.parents[1]
for p in (根 / "tests" / "出す", 根 / "tests" / "月次", 根 / "tests", 根):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import test_出す_置き場 as 置  # noqa: E402
import AIの読み  # noqa: E402
from 初期設定 import 質問と回答 as 問答  # noqa: E402

_spec = importlib.util.spec_from_file_location("元から1命令_作り物", 根 / "tests" / "初期設定" / "test_初期設定_給与の関所.py")
作 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(作)

手, 出す, 型の口 = 置.手, 置.出す, 置.型の口
_月 = "2027.02支給（1月分）"


def _事務所(monkeypatch):
    """作り物の会社 1 社（マスタだけ・台帳は見出しだけ＝まだ誰も組んでいない・締めていない・問いは無い）。"""
    import drive口
    作.C = 手.会社
    始め = {"有給の始めの日": "2027-01-31", "有給の始めの残り": "10", "有給の始めの繰越": "0"}
    タブ = 作._タブ(型={"日勤": {"時間.週の所定日数": "5"}}, 人={NO: {"入社日": "2020-04-01", **始め} for NO in 作.人たち})
    d, 根id, ids = 置._事務所((_月,), 年=2027, 会社の値={"マスタ": タブ, "質問と回答": 問答.表([], [], [])})
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    # 原本は 1_届いた物 に在る（在り処は一覧から引く＝元の 原本のリンク は空でよい）
    d.ファイルを置く(ids[f"{_月}/{型の口.名('届いた物')}"], 作._出勤簿()["原本の名前"], b"tsukuri", "application/octet-stream")
    return d, 根id, ids


def _元(**上書き) -> dict:
    return {"支給月": "2027-02", "会社名": 手.会社, "原本": [AIの読み.原本("Excel出勤簿", 作._出勤簿())],
            "原本のリンク": {}, "台帳の名": 型の口.台帳の名(2027), **上書き}


def _1命令(根id, 元) -> tuple[int, dict]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = 出す.main(["--会社", 手.会社, "--支給年月", "202702", "--回", "給与", "--根", 根id,
                          "--元", 元, "--締めた日", "2027-02-20"])
    return code, json.loads(buf.getvalue())


def test_元の手元のJSONから組む_締める_出すが1命令で通り管理表まで書く(monkeypatch, tmp_path):
    d, 根id, ids = _事務所(monkeypatch)
    p = tmp_path / "元.json"
    p.write_text(json.dumps(_元(), ensure_ascii=False), encoding="utf-8")
    code, out = _1命令(根id, str(p))
    assert code == 0 and out["出した"] is True and out["全体完了"] is True, out
    assert set(out["段ごと"]) == {"当てた", "締めた"}, out
    assert out["段ごと"]["締めた"]["締めた"], out                                  # 組んだ人を締めた
    届 = [x["name"] for x in d.子を並べる(ids[f"{_月}/{型の口.名('届いた物')}"])]
    assert any("組んだ原本" in n for n in 届), 届                                  # 組んだ原本が 1_届いた物 に残る
    管理 = d.表を読む(ids["管理表"], f"'{置.表.Driveのタブ(置.表.月の表)}'!A1:ZZ")
    h = 管理[0]
    [行] = [r for r in 管理[1:] if r[h.index("会社")] == 手.会社 and r[h.index("支給年月")] == "202702"]
    assert all(行[h.index(段)] for 段 in 置.表.段たち[:5]), 管理                   # ①〜⑤ を管理表へ書いた（⑥ は納品の後）


def test_元は月の1_届いた物の名でも読め_無ければ組む段で止まり後の段を回さない(monkeypatch):
    d, 根id, ids = _事務所(monkeypatch)
    届 = ids[f"{_月}/{型の口.名('届いた物')}"]
    d.ファイルを置く(届, "作り物の元.json", json.dumps(_元(), ensure_ascii=False).encode(), "application/json")
    code, out = _1命令(根id, "作り物の元.json")
    assert code == 0 and out["出した"] is True, out
    code, out = _1命令(根id, "無い元.json")
    assert code == 2 and out["出した"] is False and out["止まった段"] == 置.表.段たち[0], out
    assert "無い元.json" in json.dumps(out["赤"], ensure_ascii=False) and "締めた" not in out["段ごと"], out
