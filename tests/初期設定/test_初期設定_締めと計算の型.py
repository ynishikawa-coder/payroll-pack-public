"""見張り: 締めと計算を分けた型（v0.60.0）。決まりは仕事ごとのルールのタブへ・事実は段のタブへ・計算が読む勤怠は 締まった勤怠 1 つ。
名の正本は 初期設定/型.json・初期設定/項目.json・管理表/型.json（試験の側に並びを写さない）。"""
import importlib.util
from pathlib import Path

根 = Path(__file__).resolve().parent.parent.parent
_spec = importlib.util.spec_from_file_location("初期設定_型の口_締めと計算", 根 / "初期設定" / "型の口.py")
口 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(口)


def _マスタのタブ(名: str) -> dict:
    return next(t for t in 口.シートの型("マスタ")["タブ"] if t["タブ"] == 名)


def test_項目はどれも仕事を持つ():
    for it in 口.項目たち():
        assert it.get("仕事") in 口.ルールのタブ, it["項目"]


def test_ルールのタブは型に在り段と対象の列を持つ():
    for タブ in 口.ルールのタブ.values():
        assert タブ in 口.マスタのタブたち() and タブ in 口.決まりのタブ
        列 = [c["名"] for c in 口.タブの列(_マスタのタブ(タブ))]
        assert {"会社", 口.ルールの段の列, 口.ルールの対象の列, "項目", "値", "適用開始", "出所"} <= set(列), タブ


def test_決まりは仕事のルールのタブへ_事実は段のタブへ():
    for it in 口.項目たち():
        for 段 in it["段"]:
            if 段 not in 口.段のタブ or 口.置く所のタブ(it):
                continue
            先 = 口.段の反映先(段, it["項目"])
            if 口.事実の項目か(段, it["項目"]):
                assert 先 == 口.マスタの反映先(口.段のタブ[段], it["項目"]), it["項目"]
            else:
                assert 先 == 口.マスタの反映先(口.ルールのタブ[it["仕事"]], it["項目"]), it["項目"]
    assert 口.事実の項目か("人", "人.区分") and 口.事実の項目か("会社", "支払.締め日")


def test_段のタブは決まりの列を持たない():
    for タブ in 口.段のタブ.values():
        assert not _マスタのタブ(タブ).get("項目の列"), タブ


def test_締まった勤怠は締めの状態を持ち_古いタブは無い():
    台帳 = next(s for s in 口.型()["シート"] if s["シート"].startswith("台帳"))
    タブたち = {t["タブ"]: t for t in 台帳["タブ"]}
    assert "人ごとの月の数字" not in タブたち and "締めの記録" not in タブたち
    列 = [c["名"] for c in タブたち["締まった勤怠"]["列"]]
    assert {"締めの状態", "締めた日", "締めた時のパックの版", "締め直しの理由"} <= set(列) and "状態" not in 列


def test_事務所の既定は月の段のタブの名でない():
    assert 口.タブの名("管理表", "既定") == "8_事務所の既定"


def test_問いの行にも型にも見当と拠り所が無い():
    型 = 口.型()
    列 = [c["名"] for c in 型["問いの行"]["列"]]
    assert "見当" not in 列 and "見当の拠り所" not in 列 and "見込み" not in 列
    assert "問いの元の表" not in 型
    for 名 in ("問いの元の列", "拠り所の頭たち", "拠り所の頭", "見込みの拠り所か", "拠り所に直す"):
        assert not hasattr(口, 名), 名


def test_ルールのタブは足りない値を既定で埋めず問いにする():
    for タブ in ("締めのルール", "計算のルール"):
        t = 口.タブ(口.名("マスタ"), タブ)
        assert "会社 → 項目の既定" not in t["説明"] and "問いにして止める" in t["説明"], タブ
        値 = [c for c in t["列"] if c["名"] == "値"][0]
        assert "既定と同じなら行を置かない" not in 値["意味"], タブ


def test_締まった勤怠は締めていない人を計算しない():
    t = 口.タブ(口.名("台帳"), "締まった勤怠")
    assert "計算するが出口へ出さない" not in t["説明"] and "計算せず" in t["説明"]


def test_既定は項目の辞書だけで_見当して仮の注が無い():
    import json
    辞書 = json.loads((根 / "初期設定" / "項目.json").read_text(encoding="utf-8"))
    assert 口.項目たち() == 辞書["項目"]
    assert not hasattr(口, "既定を表から入れる")
    for 名 in ("初期設定/項目.json", "初期設定/型.json"):
        字 = (根 / 名).read_text(encoding="utf-8")
        assert "見当して仮" not in 字 and "仮＋問い" not in 字, 名
