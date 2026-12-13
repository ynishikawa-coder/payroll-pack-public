"""skill payroll-steps の「値を調べて埋める」（docs/設計/締めと計算.md §0「順番」）の形の照らし。作り物は使わない。

防ぐ故障: 窓が検算の手順を持たず、空の値をすぐ問いにする（同じ問いを毎月出す・止まる人が増える）。
検算の材料を読む口が 口の一覧 に無く、窓がパックのコードに過去の結果を読ませる。"""
import re

from 手伝い import 根

SKILL = 根 / "plugins" / "payroll-agent" / "skills" / "payroll-steps" / "SKILL.md"
口の一覧 = 根 / "plugins" / "payroll-agent" / "口の一覧.md"


def _節(本文, 見出し):
    i = 本文.index(見出し)
    j = 本文.find("\n## ", i + len(見出し))
    return 本文[i: j if j >= 0 else None]


def test_調べる順が書類_検算_原本_書く_問いの並び():
    節 = _節(SKILL.read_text(encoding="utf-8"), "## 値を調べて埋める")
    位置 = [節.index(k) for k in ("**① 書類**", "**② 検算**", "**③ 原本・法・ふつうの実務**", "**書く**", "**問いにする**")]
    assert 位置 == sorted(位置)
    assert "`調べた行たち`" in 節 and "月次/口.py 答えを書く" in 節


def test_検算の手順は候補_過去の月_2か月以上円まで_出所_記録():
    節 = _節(SKILL.read_text(encoding="utf-8"), "## 値を調べて埋める")
    検算 = 節[節.index("**② 検算**"): 節.index("**③ 原本")]
    for 字 in ("候補", "計算し直し", "2 か月以上・円まで", "出所.照らした月", "合った・合わない", "問いにする", "逆算"):
        assert 字 in 検算, 字


def test_検算の材料の口が口の一覧に在る():
    節 = _節(SKILL.read_text(encoding="utf-8"), "## 値を調べて埋める")
    使う口 = set(re.findall(r"〔口: ([^〕]+)〕", 節[節.index("**② 検算**"): 節.index("**③ 原本")]))
    assert {"ファイルを取る", "シートを読む", "記録を置く"} <= 使う口
    一覧 = 口の一覧.read_text(encoding="utf-8")
    for 口 in 使う口:
        assert f"| 〔口: {口}〕 |" in 一覧, 口
