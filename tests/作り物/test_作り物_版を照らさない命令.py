"""回帰の見張り（台帳 H4）: Drive を開く命令は、版の照らし（drive口/置き場.py の 事務所の物）を必ず通るか、
drive口.版を照らさない命令 の表に訳つきで在る（表の正本は drive口/__init__.py の 1 か所・消してよい命令 と同じ作り）。
値は全部作り物（id は作り物の口が振る字だけ）。

- repo の全部の命令（tests の外の .py）で drive口.開く を呼ぶ物は、表に在るか、版を照らす入口のどれかを呼ぶ
- 表に在る命令は在り、Drive を開き、訳を持つ（古い行を残さない）
- 版を照らす入口はどれも、版の違う作り物の Drive で 版が違う で止まる（入口の名だけを並べて照らした事にしない）
"""
import re
from pathlib import Path

import pytest

import drive口
from 作り物の顧客ID import 甲
from drive口 import 置き場 as 置き場の口
from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]
_開く = re.compile(r"(?<![\w.])drive口\.開く\(|(?<![\w.])_google\.開く\(")


def _命令たち() -> dict[str, str]:
    """drive口.開く を呼ぶ tests の外の .py（drive口 の中は除く）→ 中身。"""
    out = {}
    for p in 根.rglob("*.py"):
        道 = p.relative_to(根)
        if {"tests", ".git"} & set(道.parts) or 道.parts[0] == "drive口":
            continue
        字 = p.read_text(encoding="utf-8")
        if _開く.search(字):
            out[str(道)] = 字
    return out


def _入口を呼ぶ(字: str) -> bool:
    return any(re.search(rf"(?<![\w]){re.escape(n)}\(", 字) for n in drive口.版を照らす入口)


def test_Driveを開く命令は版を照らすか表に在る():
    命令たち = _命令たち()
    assert len(命令たち) >= 10   # 探し方が崩れて 0 件で緑にならない
    表のfile = {k.split(" ")[0] for k in drive口.版を照らさない命令}
    外れ = sorted(n for n, 字 in 命令たち.items() if n not in 表のfile and not _入口を呼ぶ(字))
    assert 外れ == [], f"Drive を開くのに版を照らさない命令（drive口.版を照らさない命令 に訳を足すか、版を照らす入口を通す）: {外れ}"


def test_表の命令は在り_Driveを開き_訳を持つ():
    命令たち = _命令たち()
    for 鍵, 訳 in drive口.版を照らさない命令.items():
        file = 鍵.split(" ")[0]
        assert (根 / file).is_file(), 鍵
        assert file in 命令たち, f"表に在るのに Drive を開かない（古い行）: {鍵}"
        assert len(訳.strip()) >= 20, 鍵
        if " " in 鍵:   # 命令の中の 1 つの道: その引数が命令に在る
            assert 鍵.split(" ", 1)[1].lstrip("-") in 命令たち[file], 鍵


def test_写しを作るは写しの元の物で版を照らす():
    """写しを作る は表に無く、版を照らす入口の 写しの元の物 を呼ぶ（本番の木を読む前に版を照らす）。本番へ書かない事は
    tests/作り物/test_作り物_写しを作る.py が見る。"""
    assert "道具/写しを作る.py" not in {k.split(" ")[0] for k in drive口.版を照らさない命令}
    assert re.search(r"(?<![\w])写しの元の物\(", (根 / "道具" / "写しを作る.py").read_text(encoding="utf-8"))


def _版の違う事務所(版: str = "v0.0.1"):
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    所 = 型の口.Driveの版の所()
    管理 = d.シートを作る(r, 型の口.Driveの名(所["シート"]))
    d.物[管理]["タブ"] = {
        型の口.タブの名(所["シート"], 所["タブ"]): [["項目", "今の値", "適用開始"], [所["項目"], 版, ""],
                                                  [所["写しの項目"], "写し（作り物）", ""]],
        型の口.タブの名(所["シート"], "置き場"): [型の口.見出し(所["シート"], "置き場")],
        型の口.タブの名(所["シート"], "会社"): [型の口.見出し(所["シート"], "会社")],
    }
    return d, r


@pytest.mark.parametrize("入口", drive口.版を照らす入口)
def test_版を照らす入口はどれも版が違えば止まる(入口):
    from datetime import datetime
    # 写しの元の物 は前の版の本番を読める（写しの元）＝版の違いは パックより新しい版の印 で見る
    d, r = _版の違う事務所("v999.0.0" if 入口 == "写しの元の物" else "v0.0.1")
    引数 = {"事務所の物": (), "置き場を引く": (), "会社の置き場": (甲,), "写しの元の物": (),
            "事務所の物を控える": (型の口.Driveの名("管理表"), datetime(2099, 1, 1))}[入口]
    with pytest.raises(置き場の口.版が違う):
        getattr(置き場の口, 入口)(d, r, *引数)
