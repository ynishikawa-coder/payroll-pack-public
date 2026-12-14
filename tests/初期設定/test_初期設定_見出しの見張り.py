"""見張り: 型から出す見出しの並びの形（1 列目の名など）。見出しの並びの正本は 初期設定/型.json 1 つ（試験の側に並びを写さない）。"""
import importlib.util
from pathlib import Path

ここ = Path(__file__).resolve().parent
根 = ここ.parent.parent
_spec = importlib.util.spec_from_file_location("初期設定_型の口_試験", 根 / "初期設定" / "型の口.py")
口 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(口)


def test_組のシートの全タブの1列目は会社():
    for 鍵, 見出し in 口.全部の見出し().items():
        # 質問と回答 の 問い は事務所の根の 1 冊だけのタブ＝1 列目は 問いの鍵（会社は 顧客ID の列）（答え・振り分け のタブは無い）
        if 鍵 == "質問と回答/問い":
            assert 見出し[0] == "問いの鍵", 鍵
        elif not 鍵.startswith("管理表/"):
            assert 見出し[0] == "会社", 鍵
    for 鍵, 見出し in 口.全部の見出し().items():
        if 鍵.startswith("台帳_"):
            assert 見出し[1] == "支給月", 鍵


def test_md_の雛形の見出しを口が全部返す():
    """正本の 型.json の「md の雛形」を直に読み、各雛形の # の行を全部・並びのまま、口（全部の_md_の見出し）が返す事を見る。"""
    import json
    型 = json.loads((根 / "初期設定" / "型.json").read_text(encoding="utf-8"))
    雛形たち = 型["md の雛形"]
    assert 雛形たち, "型.json の「md の雛形」が空"
    期待 = {}
    for m in 雛形たち:
        行 = (根 / "初期設定" / m["雛形"]).read_text(encoding="utf-8").splitlines()
        期待[m["名"]] = [l for l in 行 if l.startswith("#")]
        assert 期待[m["名"]], f'{m["名"]} の雛形に見出しが無い'
    assert 口.全部の_md_の見出し() == 期待


def test_見出しの照らしは名で_畳んだ列は通し_型に無い列と同じ名の列は止める():
    """見出しの照らしの正本は 型の口.見出しの外 の 1 つ（表ごとに写さない）。列は型.json の社員タブの名で照らす。"""
    型 = 口.見出し("2_マスタ", "社員")
    畳んだ = 口.畳んだ列("2_マスタ", "社員")
    assert 畳んだ, "社員タブに畳んだ列が無い（旧NO を畳んだ列に持つ）"
    assert not set(型) & set(畳んだ), "畳んだ列が型の列と重なる"
    assert 口.見出しの外(list(reversed(型)), 型) == []                         # 並びは問わない
    assert 口.見出しの外([*型, 畳んだ[0], ""], 型, 畳んだ=畳んだ) == []          # 畳んだ列・後ろの空は通す
    assert 口.見出しの外([*型, 畳んだ[0]], 型) == [f"型に無い列: {畳んだ[0]}"]
    assert 口.見出しの外([*型, 型[1]], 型) == [f"同じ名の列が 2 つ: {型[1]}"]
    assert 口.見出しの外(型[1:], 型) == [f"無い列: {型[0]}"]
    assert 口.見出しの外([f" {型[0]}", *型[1:]], 型) == [f"型に無い列:  {型[0]}", f"無い列: {型[0]}"]   # 字のまま照らす


def test_見出しの照らしは表ごとに写さない():
    """読む口・書く口は 型の口.見出しの外 を呼ぶ（前の 見出しの違い・_見出しの違い を戻さない）。"""
    for p in (根 / "初期設定").glob("*.py"), (根 / "月次").glob("*.py"), (根 / "管理表").glob("*.py"):
        for f in p:
            字 = f.read_text(encoding="utf-8")
            assert "def 見出しの違い" not in 字 and "def _見出しの違い" not in 字, f.name
