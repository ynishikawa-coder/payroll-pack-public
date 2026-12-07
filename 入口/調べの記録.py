"""調べの記録のタブ（型.json 2_マスタ の 調べの記録＝本 マスタの変更の記録 の 11_調べの記録）と芯の行の形の行き来（L17）。

芯（芯/調べの記録.py）は行の形だけを持ち、タブの列を知らない。ここがタブの行 ⇔ 芯の行 の 1 か所。
  タブを読む(行たち)      タブの行（列の名の dict）→ 芯の行の並び。形の外・照らした月の重なりは訳を全部並べて ValueError
  タブへ(行)             芯の行 → タブの行（列の名の dict）。殻が書く時の形
  月の重なり(行たち)      芯の行の並びの照らした月の重なりの訳（空＝重ならない）
  次に調べる方法(...)     締めと計算.md §0 の順（① 書類 → ② 検算 → ③ 原本、決まらない時だけ 答え）で次の方法・決まれば None
  決まった値(...)         §0 の順で最初に値の決まった行（無ければ None＝問いへ）
Drive を開かない（殻が読んだ行を渡し、書くのも殻）。見当・仮の値は作らない。
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

from 芯 import 調べの記録 as 芯の記録

_spec = importlib.util.spec_from_file_location(
    "入口_調べの記録_型の口", Path(__file__).resolve().parent.parent / "初期設定" / "型の口.py")
_口 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_口)

シート, タブの役 = "2_マスタ", "調べの記録"
# タブの列 → 芯の行の鍵（出所の中の鍵は 出所.〇）。列の名と並びの正本は 型.json（見出しはここで照らす＝写さない）
列と鍵 = {"会社": "会社", "項目": "項目", "NO": "人", "値": "値", "方法": "方法",
         "資料": "出所.資料", "場所": "出所.場所", "原文": "出所.原文", "照らした月": "出所.照らした月",
         "日付": "日付", "資料の版": "資料の版"}
月の区切り = ","
_月の形 = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
# 締めと計算.md §0 の順。答え（人に聞く）は ①〜③ で決まらない時だけ
調べる順 = ("書類", "検算", "原本")


def 見出し() -> list[str]:
    """型.json の見出し。列と鍵 と食い違えば ValueError（型と口がずれたまま読まない）。"""
    h = _口.見出し(シート, タブの役)
    if set(h) != set(列と鍵):
        raise ValueError(f"型.json の 調べの記録 の列と 入口/調べの記録 の列が違う: 型だけ {sorted(set(h) - set(列と鍵))}・口だけ {sorted(set(列と鍵) - set(h))}")
    return h


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def 月を読む(セル) -> tuple[list[str], list[str]]:
    """照らした月のセル → (月の並び, 訳)。YYYY-MM を「,」でつなぐ。読めない月・同じ月の重なりは訳に出す。"""
    字 = _字(セル)
    if not 字:
        return [], []
    月たち, 訳 = [], []
    for m in (x.strip() for x in 字.split(月の区切り)):
        if not _月の形.match(m):
            訳.append(f"照らした月「{m}」が YYYY-MM でない")
        elif m in 月たち:
            訳.append(f"照らした月 {m} が重なる（同じ月を 2 回数えない）")
        else:
            月たち.append(m)
    return 月たち, 訳


def _行の名(行: dict) -> str:
    return f"{行.get('会社')}・{行.get('項目')}・{行.get('人') or '会社の値'}・{行.get('資料の版')}"


def 月の重なり(行たち) -> list[str]:
    """芯の行の並びの照らした月の重なり: 1 行の中の同じ月・同じ 項目・会社・人・資料の版 の別の検算の行と重なる月。"""
    訳, 見た = [], {}
    for 行 in 行たち:
        if 行.get("方法") != "検算":
            continue
        月たち = list((行.get("出所") or {}).get(芯の記録.照らした月の鍵) or [])
        重 = sorted({m for m in 月たち if 月たち.count(m) > 1})
        if 重:
            訳.append(f"{_行の名(行)}: 照らした月 {'・'.join(重)} が 1 行の中で重なる")
        鍵 = (行.get("項目"), 行.get("会社"), 行.get("人"), 行.get("資料の版"))
        前 = 見た.setdefault(鍵, set())
        重 = sorted(前 & set(月たち))
        if 重:
            訳.append(f"{_行の名(行)}: 照らした月 {'・'.join(重)} が同じ資料の版の別の検算の行と重なる")
        前 |= set(月たち)
    return 訳


def タブを読む(行たち) -> list[dict]:
    """タブの行（列の名の dict）→ 芯の行。空の行は飛ばす。形の外・重なりは全部の訳を並べて ValueError（黙って読み飛ばさない）。"""
    見出し()
    out, 訳 = [], []
    for i, r in enumerate(行たち or (), start=2):   # 1 行目は見出し
        if not isinstance(r, dict):
            訳.append(f"{i} 行目: 行が表（dict）でない")
            continue
        知らない = [k for k in r if k not in 列と鍵]
        if 知らない:
            訳.append(f"{i} 行目: 知らない列 {'・'.join(map(str, 知らない))}")
            continue
        if not any(_字(v) for v in r.values()):
            continue
        月たち, 月の訳 = 月を読む(r.get("照らした月"))
        訳 += [f"{i} 行目: {x}" for x in 月の訳]
        出所 = {k: _字(r.get(k)) for k in 芯の記録.出所の鍵}
        if _字(r.get("照らした月")):
            出所[芯の記録.照らした月の鍵] = 月たち
        行 = {"項目": _字(r.get("項目")), "会社": _字(r.get("会社")), "人": _字(r.get("NO")) or None,
              "値": _字(r.get("値")) or None, "方法": _字(r.get("方法")), "出所": 出所,
              "日付": _字(r.get("日付")), "資料の版": _字(r.get("資料の版"))}
        try:
            芯の記録.行を照らす(行)
        except ValueError as e:
            訳.append(f"{i} 行目: {e}")
            continue
        out.append(行)
    訳 += 月の重なり(out)
    if 訳:
        raise ValueError("調べの記録のタブが読めない: " + "／".join(訳))
    return out


def タブへ(行: dict) -> dict:
    """芯の行 → タブの行（見出しの並び・空は ""）。形の外・1 行の中の月の重なりは ValueError。"""
    芯の記録.行を照らす(行)
    重 = 月の重なり([行])
    if 重:
        raise ValueError("調べの記録の行が書けない: " + "／".join(重))
    出所 = 行["出所"]
    値たち = {"会社": 行["会社"], "項目": 行["項目"], "NO": 行["人"] or "", "値": "" if 行["値"] is None else str(行["値"]),
             "方法": 行["方法"], "資料": 出所["資料"], "場所": 出所["場所"], "原文": 出所["原文"],
             "照らした月": 月の区切り.join(出所.get(芯の記録.照らした月の鍵) or ()),
             "日付": 行["日付"], "資料の版": 行["資料の版"]}
    for m in 出所.get(芯の記録.照らした月の鍵) or ():
        if not _月の形.match(m):
            raise ValueError(f"照らした月「{m}」が YYYY-MM でない")
    return {h: 値たち[h] for h in 見出し()}


def _その行たち(行たち, 項目, 会社, 人):
    for 行 in 行たち:
        芯の記録.行を照らす(行)
    return [r for r in 行たち if (r["項目"], r["会社"], r["人"]) == (項目, 会社, 人)]


def 決まった値(行たち, 項目: str, 会社: str, 人: str | None):
    """§0 の順（書類 → 検算 → 原本 → 答え）で最初に値の決まった行。どれも決まらなければ None（＝問いへ）。"""
    その = _その行たち(行たち, 項目, 会社, 人)
    for 方法 in (*調べる順, "答え"):
        for r in その:
            if r["方法"] == 方法 and r["値"] is not None:
                return r
    return None


def 次に調べる方法(行たち, 項目: str, 会社: str, 人: str | None, 過去の結果がある: bool = True) -> str | None:
    """§0 の順で次にする方法。値が決まっていれば None。①〜③ を調べ終えて決まらなければ 答え（人に聞く）。
    過去の結果（検算に使う前の月）が無ければ 検算 を飛ばす（無い月で照らした事にしない）。"""
    if 決まった値(行たち, 項目, 会社, 人) is not None:
        return None
    済んだ = {r["方法"] for r in _その行たち(行たち, 項目, 会社, 人)}
    for 方法 in 調べる順:
        if 方法 == "検算" and not 過去の結果がある:
            continue
        if 方法 not in 済んだ:
            return 方法
    return "答え"
