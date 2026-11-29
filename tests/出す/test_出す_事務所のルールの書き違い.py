"""出口/出す.py の本物の道（drive口.置き場.会社の置き場 → 出す置き場へ → _出口を組む → 形.形をmdから読む）で、
事務所のルール.md の会社の小見出しの書き違いが黙って共通の形へ戻らず、赤で止まる事を確かめる。

根: 形をmdから読む は 会社の一覧 を省けて、出す.py は省いて呼んでいた＝試験で照らせても本番の道では書き違いの小見出しの
会社が共通の形で出た（#477 のレビュー）。会社の一覧 は置き場（事務所の設定「会社の一覧」）から渡り、省けない引数にした。
値は全部作り物。月を回す は呼ばれない（呼ばれたら落とす）。"""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_出す_置き場 as 置  # noqa: E402
import 作り物の顧客ID as 顧客  # noqa: E402

全角 = 顧客.自社.translate({c: c + 0xFEE0 for c in range(0x21, 0x7F)})   # 自社の顧客ID を全角にした書き違い

手, 出す = 置.手, 置.出す


def _回す(monkeypatch, capsys, 事務所のルール):
    import drive口
    import 月次
    d, 根, _ = 置._事務所(事務所のルール=事務所のルール)
    monkeypatch.setattr(drive口, "開く", lambda **_: d)
    呼んだ = []
    monkeypatch.setattr(月次, "月を回す", lambda *a, **k: 呼んだ.append(k) or {})
    code = 出す.main(["--会社", 手.会社, "--支給月", "2099-01", "--回", "給与", "--根", 根])
    return code, json.loads(capsys.readouterr().out), 呼んだ


@pytest.mark.parametrize("小見出し, 訳", [
    # どの会社にも合わない小見出し（作り物の他社 の書き違い）＝前は黙って読み飛ばし、他社は共通の形で出た
    ("### 作り物の多社", "「作り物の多社」（.* 行目）が事務所の設定「会社の一覧」のどの会社"),
    # この会社の顧客ID と字の揺れだけ違う小見出し＝前はこの会社の上書きが黙って外れた
    (f"### {全角}", f"「{全角}」（.* 行目）がこの会社の「{顧客.自社}」と字の揺れ"),
])
def test_本物の道で会社の小見出しの書き違いは赤で止まる(monkeypatch, capsys, 小見出し, 訳):
    字 = 置.事務所のルールの字.replace("### 作り物の他社", 小見出し)
    code, out, 呼んだ = _回す(monkeypatch, capsys, 字)
    assert code != 0 and out["出した"] is False, out
    assert any(re.search(訳, r) for r in out["赤"]), out
    assert not 呼んだ


def test_本物の道で会社の一覧に合う小見出しは止まらない(monkeypatch, capsys):
    """直した後も、一覧に在る会社の小見出しは今までどおり読む（出口が組めて 月を回す まで届く）。"""
    _, out, 呼んだ = _回す(monkeypatch, capsys, 置.事務所のルールの字)
    assert 呼んだ and 呼んだ[0]["出口"]["取り込み"]["形"]["名"] == "作り物の給与ソフト", out
