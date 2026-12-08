"""見張り: Drive を開くどの命令も 代わりの人（委任）の口 `--代理の人の変数名` を持ち、drive口.開く へそのまま渡す（穴の台帳 5P2-4）。

根: 代わりの人の口は 出口/出す.py・月次/段の関所.py にあり、月次 の命令と 道具（移しを当てる・移しの点検）は
鍵 1 本の開き方のままだった＝委任でしか開けない置き場では、出すは通るのに月次の書き戻しや移しの道具が開けなかった。
注入: drive口.開く を写して止め、どの命令にも作り物の変数名を渡す → 開く が同じ名を受ける。Drive を開く命令が増えても
下の数え上げ（drive口.開く を呼ぶ file を全部）が見張る。値（宛名）は渡さない・環境の変数の名だけ。
"""
import importlib
import importlib.util
import io
import re
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import drive口  # noqa: E402

名 = "作り物_代理の人"
命令たち = {
    "月次.月の表": ["同期", "--会社", "9", "--支給年月", "202611"],
    "月次.段の関所": ["入る", "--段", "6", "--会社", "9", "--支給年月", "202611", "--回", "給与", "--根", "作り物の根"],
    "月次.答えの書き戻しを当てる": ["--会社", "9", "--支給年月", "202611"],
    "月次.書く手順を当てる": ["--会社", "9"],
    "道具.移しを当てる": [],
    "道具.移しの点検": [],
    "道具.答えとマスタの照らし": ["--会社", "9"],
    "道具.書いた記録の点検": ["--月", "2099-03"],
    "出口.出す": ["--会社", "9", "--支給年月", "202611", "--回", "月"],
    "初期設定.Driveから組む": ["始める", "--会社", "9", "--組", "作り物の組", "--最初の支給月", "2099.04支給"],
    "初期設定.人の名たち": ["作り物の組"],
    "確認ページ.Driveで呼ぶ": ["貼り戻し"],
    "初期設定.質問と回答をDriveで呼ぶ": ["読む"],
    "初期設定.設問をDriveで呼ぶ": ["まとめる"],
    "確認ページ.前の答えの表を置く": ["--会社", "9", "--置く所", "作り物の置く所"],
}
# 移しの部品（道具/移し/）は自分で Drive を開かず、道具/移しを当てる.py --部品 が開いた口を受ける＝その道でも同じ名が 開く へ渡る
部品たち = {
    "事務所の設定": [],
    "対応表": ["--会社", "9", "--支給年月", "202610"],
    "月の表": ["--規則の日", "2099-01-01"],
    "質問と回答": [],
    "答えの表": [],
    "名の付け直し": [],
    "事務所を起こす": [],
}


def _読み込む(命令: str):
    """命令の file を path で読む（確認ページ のように同じ名の .py が在って package として import できない dir も読める）。"""
    名 = f"代理の人の試験_{命令}"
    spec = importlib.util.spec_from_file_location(名, 根.joinpath(*命令.split(".")).with_suffix(".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


def test_drive口を開くfileは全部数え上げに居る():
    呼ぶ = set()
    for p in 根.rglob("*.py"):
        r = p.relative_to(根)
        if r.parts[0] in ("tests", "drive口", ".git") or "寄せ" in r.parts:
            continue
        if re.search(r"drive口\.開く\(", p.read_text(encoding="utf-8")):
            呼ぶ.add(".".join(r.with_suffix("").parts))
    assert 呼ぶ == set(命令たち)


# 出口/出す.py の中の別の口（Drive へ書く命令は出す.py だけ＝写しを作る・受け取り口を登録する は出す.py の口）
出すの口たち = {
    "写しを作る": ["--写しを作る", "--写しの根", "作り物の写しの根"],
    "受け取り口を登録する": ["--受け取り口を登録する", "--顧客ID", "9", "--ID", "作り物の受け取り口"],
}


@pytest.mark.parametrize("口", sorted(出すの口たち))
def test_出すの別の口も代理の人の変数名を開くへ渡す(口, monkeypatch, capsys):
    受けた = []

    def 開く(**kw):
        受けた.append(kw)
        raise drive口.開けない("作り物: ここで止める")

    monkeypatch.setattr(drive口, "開く", 開く)
    m = _読み込む("出口.出す")
    try:
        m.main([*出すの口たち[口], "--根", "作り物の根", "--代理の人の変数名", 名])
    except SystemExit:
        pass
    except Exception:  # noqa: BLE001
        pass
    assert 受けた and 受けた[0].get("代理の人の変数名") == 名, capsys.readouterr()


@pytest.mark.parametrize("命令", sorted(命令たち))
def test_代理の人の変数名を開くへ渡す(命令, monkeypatch, capsys):
    受けた = []

    def 開く(**kw):
        受けた.append(kw)
        raise drive口.開けない("作り物: ここで止める")

    monkeypatch.setattr(drive口, "開く", 開く)
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    m = _読み込む(命令)
    try:
        m.main([*命令たち[命令], "--根", "作り物の根", "--代理の人の変数名", 名])
    except SystemExit:
        pass
    except Exception:  # noqa: BLE001  開けない の後の止め方は命令ごと（ここでは開く へ渡った名だけを見る）
        pass
    assert 受けた and 受けた[0].get("代理の人の変数名") == 名, capsys.readouterr()


def test_移しの部品はどれも当てる命令の口から開く():
    m = _読み込む("道具.移しを当てる")
    assert set(部品たち) == set(m.部品たち)


@pytest.mark.parametrize("部品", sorted(部品たち))
def test_移しの部品も代理の人の変数名を開くへ渡す(部品, monkeypatch, capsys):
    受けた = []

    def 開く(**kw):
        受けた.append(kw)
        raise drive口.開けない("作り物: ここで止める")

    monkeypatch.setattr(drive口, "開く", 開く)
    m = _読み込む("道具.移しを当てる")
    try:
        m.main(["--部品", 部品, *部品たち[部品], "--根", "作り物の根", "--代理の人の変数名", 名])
    except SystemExit:
        pass
    except Exception:  # noqa: BLE001
        pass
    assert 受けた and 受けた[0].get("代理の人の変数名") == 名, capsys.readouterr()
