"""会社の根の印と確認ページの名の印は、それぞれ型.json の 1 か所に揃う（台帳 815d・2026-12-10 名は会社ごと）。

根（置き場 `10_会社/<組>`）は組のフォルダ、確認ページの名（名の形.確認事項 `確認ページ_<会社>_…`）は会社ごと
（組に会社が 2 つ以上在ると組の名ではページの名が重なる）。紙・道具のどこかが別の印に戻れば、この試験が名指しで落ちる。"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[2]
見る物 = [p for g in ("docs/**/*.md", "*/README.md", "初期設定/*.md", "確認ページ/*.py", "出口/*.py", "道具/**/*.py",
                    "plugins/payroll-agent/**/*.py", "plugins/payroll-agent/**/*.md")
         for p in 根.glob(g)]
_根の印 = re.compile(r"10_会社/(<[^>/]+>)")
_名の印 = re.compile(r"確認ページ_(<[^>_]+>)_")
_型 = json.loads((根 / "初期設定/型.json").read_text(encoding="utf-8"))


def _ただ1つ(pat, 文) -> str:
    印たち = set(pat.findall(文))
    assert len(印たち) == 1, f"型.json の印が 1 つでない: {印たち}"
    return 印たち.pop()


def _型の根の印() -> str:
    return _ただ1つ(_根の印, json.dumps(_型, ensure_ascii=False))


def _型の名の印() -> str:
    return _ただ1つ(_名の印, json.dumps(_型, ensure_ascii=False))


def 外れ(根の印: str, 名の印: str, 文たち: dict[str, str]) -> list[str]:
    return [f"{名}: {m}" for 名, 文 in 文たち.items() for pat, 印 in ((_根の印, 根の印), (_名の印, 名の印))
            for m in pat.findall(文) if m != 印]


def test_紙と道具の会社の根は組_確認ページの名は会社の印だけを使う():
    assert (_型の根の印(), _型の名の印()) == ("<組>", "<会社>")
    文たち = {str(p.relative_to(根)): p.read_text(encoding="utf-8") for p in 見る物}
    assert 外れ(_型の根の印(), _型の名の印(), 文たち) == []


def test_確認ページの根の印は型の根の印と同じ():
    import importlib.util
    spec = importlib.util.spec_from_file_location("確認ページ", 根 / "確認ページ/確認ページ.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.会社の印 == _型の根の印()


@pytest.mark.parametrize("文", ["`10_会社/<会社>/3_確認ページ/`", "確認ページ_<組>_<支給月>_v<版>.html"])
def test_根と名の印を取り違えた紙は拒む(文):
    assert 外れ("<組>", "<会社>", {"作り物.md": 文}) != []
