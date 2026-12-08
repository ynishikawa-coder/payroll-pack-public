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
        # 型 41 の 質問と回答 の 問い・答え・振り分け は事務所の根の 1 冊だけのタブ＝1 列目は 問いの鍵（会社は 顧客ID の列）
        if 鍵 in ("質問と回答/問い", "質問と回答/振り分け"):
            assert 見出し[0] == "問いの鍵", 鍵
        elif 鍵 == "質問と回答/答え":   # 2 タブの 2_答え は 1 行 1 答え＝1 列目は 答えの番号（docs/設計/答えの表.md）
            assert 見出し[0] == "答えの番号", 鍵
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
