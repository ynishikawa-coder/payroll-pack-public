"""届けで起きる出来事の日（退職日・社保の取得日と喪失日・産休と育休の始めと終わり）は網に掛けない（2026-12-14 オーナーの決め）。
届けが無ければ「無い」＝空のままが答え。空を調べ残しと読んで問いの種にしない（その月の変わり目は その月だけの物 の問いが拾う）。
形の照らしだけ（作り物のデータを使わない）: 網の名・芯の表・社員の列の名 の 3 つの正本の間の約束。"""
import importlib.util
from pathlib import Path

根 = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("初期設定_決まりを集める_出来事", 根 / "初期設定" / "決まりを集める.py")
集め = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(集め)


def test_出来事の名は社員の列で芯の表に無いの道を持つ名():
    芯 = 集め._芯の表()
    出来事 = 集め.出来事の名()
    assert 出来事, "社員の列に 無い の道を持つ名が 1 つも無い（芯の表か 社員の列の名 が変わった）"
    for 名 in 集め.段.社員の列の名.values():
        assert (名 in 出来事) == bool((芯.get(名) or {}).get("無い")), 名


def test_出来事の名は網に掛けない():
    網の名 = {x["名"] for x in 集め.網の名()}
    assert not (網の名 & 集め.出来事の名())


def test_無いの道の無い社員の列は網に掛ける():
    # 入社日 など誰にも在る事実は、空なら今までどおり網の空き（ここを外すと空のまま計算へ流れる）
    芯 = 集め._芯の表()
    網の名 = {x["名"] for x in 集め.網の名()}
    for 名 in 集め.段.社員の列の名.values():
        if 名 in 芯 and not (芯.get(名) or {}).get("無い"):
            assert 名 in 網の名, 名
