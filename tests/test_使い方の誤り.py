"""命令の使い方の誤りは終わりの値 64 で返り、「止めた（人の答え待ち）」の 2 と混ざらない。

見張る壊れ: 命令が argparse.ArgumentParser を直に作ると、打ち間違いが 2 で返り、窓が「止めた」と読んで人に聞く
（台帳 2026-12-03）。全部の命令が 口の引数.引数の読み を通り、知らない旗で 64 を返すかを照らす。
argparse を使わず自分で口の名を読む命令も、知らない口で 64 を返すかを照らす。
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parents[1]
_直の作り = re.compile(r"argparse\.ArgumentParser\(")


def _命令たち() -> list[Path]:
    出 = []
    for p in sorted(根.rglob("*.py")):
        rel = p.relative_to(根)
        if rel.parts[0] in ("tests", ".git") or "__pycache__" in rel.parts:
            continue
        if "口の引数.引数の読み(" in p.read_text(encoding="utf-8"):
            出.append(rel)
    return 出


def test_argparse_を直に作る命令が無い():
    直 = []
    for p in sorted(根.rglob("*.py")):
        rel = p.relative_to(根)
        if rel.parts[0] in ("tests", ".git") or "__pycache__" in rel.parts:
            continue
        if _直の作り.search(p.read_text(encoding="utf-8")):
            直.append(str(rel))
    assert not 直, "命令は 口の引数.引数の読み を作る（使い方の誤りを 2 で返さない）: " + "・".join(直)


def test_命令が見つかる():
    # 見つけ方が壊れて 0 本で黙って通るのを見張る（公開版は scripts/public_mirror.py を持たないので 20 本）
    assert len(_命令たち()) >= 20


_部品 = {Path("道具/移し") / f"{名}.py": 名 for 名 in
       ("事務所の設定", "対応表", "月の表", "質問と回答", "答えの表", "名の付け直し", "事務所を起こす")}


@pytest.mark.parametrize("命令", _命令たち(), ids=str)
def test_知らない旗は64で返る(命令):
    if 命令 in _部品:   # 移しの部品は単独で回らず 移しを当てる --部品 <名> でだけ回る（形を書く命令は 1 つ）
        cmd = [sys.executable, str(根 / "道具" / "移しを当てる.py"), "--部品", _部品[命令], "--知らない旗"]
    elif 命令.name == "__main__.py":
        cmd = [sys.executable, "-m", ".".join(命令.parent.parts), "--知らない旗"]
    else:
        cmd = [sys.executable, str(根 / 命令), "--知らない旗"]
    r = subprocess.run(cmd, cwd=根, capture_output=True, text=True, timeout=120)
    assert r.returncode == 64, (r.returncode, r.stderr[-500:])
    assert "usage:" in r.stderr


# argparse を使わず argv[1] で口の名を読む命令（-m で回す物は "-m" を頭に）
_手で読む命令 = [
    ("月次/締めの関所.py",), ("月次/口.py",), ("月次/出口の指定.py",),
    ("-m", "初期設定.質問と回答"), ("初期設定/設問.py",), ("確認ページ/確認ページ.py",),
    ("-m", "drive口.置き場"), ("scripts/changelog.py",), ("管理表/管理表.py",), ("初期設定/型の口.py",),
    ("plugins/payroll-agent/scripts/差し込む.py",),
]


def _在る(命令) -> bool:
    if 命令[0] == "-m":
        return (根 / (命令[1].replace(".", "/") + ".py")).exists()
    return (根 / 命令[0]).exists()


@pytest.mark.parametrize("命令", _手で読む命令, ids=lambda c: c[-1])
def test_手で口を読む命令は知らない口で64を返す(命令):
    if not _在る(命令):
        pytest.skip("この写しに無い命令")
    頭 = ["-m", 命令[1]] if 命令[0] == "-m" else [str(根 / 命令[0])]
    for 入 in ("{}", ""):   # stdin が空・崩れでも名の誤りが先（stdin を読む前に名を照らす）
        r = subprocess.run([sys.executable, *頭, "存在しない口の名"], cwd=根, input=入,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 64, (命令, repr(入), r.returncode, r.stdout[-300:], r.stderr[-300:])


_2で返す知らない口 = re.compile(r'拒む\(f?"知らない口|SystemExit\(f?"(使い方|口 )')


def test_知らない口を2で返す書き方が無い():
    残り = []
    for p in sorted(根.rglob("*.py")):
        rel = p.relative_to(根)
        if rel.parts[0] in ("tests", ".git") or "__pycache__" in rel.parts:
            continue
        if _2で返す知らない口.search(p.read_text(encoding="utf-8")):
            残り.append(str(rel))
    assert not 残り, "知らない口・使い方の誤りは 口の引数.知らない口 か 使い方を誤った で 64 にする: " + "・".join(残り)
