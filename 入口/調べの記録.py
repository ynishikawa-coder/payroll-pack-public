"""調べの記録のタブ（型.json 2_マスタ の 調べの記録＝本 マスタの変更の記録 の 11_調べの記録）と芯の行の形の行き来（L17）。

列の正本は 型.json のタブ 1 か所で、芯（芯/調べの記録.py）がそこから 列たち・行の鍵・出所の列 を読む。ここは芯の束ね方で
タブの行 ⇔ 芯の行 を行き来する 1 か所（列の名と並びを写さない）。
  タブを読む(行たち)      タブの行（列の名の dict）→ 芯の行の並び。形の外・照らした月の重なりは訳を全部並べて ValueError
  タブへ(行)             芯の行 → タブの行（列の名の dict）。殻が書く時の形
  月の重なり(行たち)      芯の行の並びの照らした月の重なりの訳（空＝重ならない）
  次に調べる方法(...)     締めと計算.md §0 の順（① 書類 → ② 検算 → ③ 原本、決まらない時だけ 答え）で次の方法・決まれば None
  決まった値(..., 月=…)   §0 の順で最初に値の決まった方法の、いちばん後の行（その月に効く行だけ・無ければ None＝問いへ）
  人に効く行たち(...)     その人のその月に効く行（段の狭い順 人 → 勤務の型〔その人の型〕→ 会社・段の中の勝ちは 決まった値）。
                         同じ段の勝つ行と 効く月 の読みはここと 決まった値 の 1 か所（月次はこれを呼ぶ）
Drive を開かない（殻が読んだ行を渡し、書くのも殻）。見当・仮の値は作らない。
"""
from __future__ import annotations

import re

from 芯 import 調べの記録 as 芯の記録
from 芯.字 import 会社の照らし字

月の区切り = ","
_月の形 = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
# 締めと計算.md §0 の順。答え（人に聞く）は ①〜③ で決まらない時だけ
調べる順 = ("書類", "検算", "原本")
# 空なら None に読む列（要る列でも出所でもない列＝対象・値）
_空はNone = tuple(k for k in 芯の記録.行の鍵 if k not in 芯の記録.要る列 and k != "出所")


def 見出し() -> list[str]:
    """タブの見出し（型.json の列の並び＝芯の 列たち）。"""
    return list(芯の記録.列たち)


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
    return f"{行.get('会社')}・{行.get('項目')}・{行.get('段')}{('・' + str(行['対象'])) if 行.get('対象') else ''}・{行.get('資料の版')}"


def 月の重なり(行たち) -> list[str]:
    """芯の行の並びの照らした月の重なり: 1 行の中の同じ月・同じ 項目・会社・段・対象・資料の版 の別の検算の行と重なる月。"""
    訳, 見た = [], {}
    for 行 in 行たち:
        if 行.get("方法") != "検算":
            continue
        月たち = list((行.get("出所") or {}).get(芯の記録.照らした月の鍵) or [])
        重 = sorted({m for m in 月たち if 月たち.count(m) > 1})
        if 重:
            訳.append(f"{_行の名(行)}: 照らした月 {'・'.join(重)} が 1 行の中で重なる")
        鍵 = (行.get("項目"), 行.get("会社"), 行.get("段"), 行.get("対象"), 行.get("資料の版"))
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
        知らない = [k for k in r if k not in 芯の記録.列たち]
        if 知らない:
            訳.append(f"{i} 行目: 知らない列 {'・'.join(map(str, 知らない))}")
            continue
        if not any(_字(v) for v in r.values()):
            continue
        月たち, 月の訳 = 月を読む(r.get(芯の記録.照らした月の鍵))
        訳 += [f"{i} 行目: {x}" for x in 月の訳]
        出所 = {k: _字(r.get(k)) for k in 芯の記録.出所の鍵}
        if _字(r.get(芯の記録.照らした月の鍵)):
            出所[芯の記録.照らした月の鍵] = 月たち
        行 = {k: (_字(r.get(k)) or None) if k in _空はNone else _字(r.get(k))
             for k in 芯の記録.行の鍵 if k != "出所"}
        行["出所"] = 出所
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
    値たち = {k: "" if 行[k] is None else str(行[k]) for k in 芯の記録.行の鍵 if k != "出所"}
    値たち.update({k: 出所[k] for k in 芯の記録.出所の鍵})
    値たち[芯の記録.照らした月の鍵] = 月の区切り.join(出所.get(芯の記録.照らした月の鍵) or ())
    for m in 出所.get(芯の記録.照らした月の鍵) or ():
        if not _月の形.match(m):
            raise ValueError(f"照らした月「{m}」が YYYY-MM でない")
    return {h: 値たち[h] for h in 見出し()}


def 効く行か(行: dict, 月: str | None) -> bool:
    """その行がその支給月（YYYY-MM）に効くか。効く月 YYYY-MM はその月から後・YYYY-MM-DD はその日の月だけ（空の行は
    芯/調べの記録.行を照らす が止める）。後の月から効く行は今月に使わない。月 None は月で絞らない。"""
    効く = 行["効く月"]
    if 月 is None:
        return True
    return 効く[:7] == 月 if len(効く) == 10 else 効く <= 月


def _その行たち(行たち, 項目, 会社, 段, 対象, 月=None):
    for 行 in 行たち:
        芯の記録.行を照らす(行)
    return [r for r in 行たち if (r["項目"], r["段"], r["対象"]) == (項目, 段, 対象)
            and 会社の照らし字(r["会社"]) == 会社の照らし字(会社) and 効く行か(r, 月)]


def 決まった値(行たち, 項目: str, 会社: str, 段: str, 対象: str | None, 月: str | None = None):
    """その月に効く行のうち、効き始めのいちばん新しい行たち（効く月が後の行が前の行を替える）だけを見て、
    §0 の順（書類 → 検算 → 原本 → 答え）で最初に値の決まった方法の、いちばん後の行（日付が後・同じ日なら並びの後＝前の行を替える）。
    新しく効き始めた行たちで値が決まらなければ、古い効き始めの行へ倒さず None（＝問いへ・止める）。
    月（YYYY-MM）を渡せば、その月に効く行（効く行か）だけから選ぶ。"""
    その = _その行たち(行たち, 項目, 会社, 段, 対象, 月)
    if その:
        新しい = max(r["効く月"] for r in その)   # 効き始めの並び＝YYYY-MM と YYYY-MM-DD の字の並び
        その = [r for r in その if r["効く月"] == 新しい]
    for 方法 in (*調べる順, "答え"):
        決まった = [(r["日付"], i, r) for i, r in enumerate(その) if r["方法"] == 方法 and r["値"] is not None]
        if 決まった:
            return max(決まった, key=lambda x: x[:2])[2]
    return None


def 次に調べる方法(行たち, 項目: str, 会社: str, 段: str, 対象: str | None, 過去の結果がある: bool = True) -> str | None:
    """§0 の順で次にする方法。値が決まっていれば None。①〜③ を調べ終えて決まらなければ 答え（人に聞く）。
    過去の結果（検算に使う前の月）が無ければ 検算 を飛ばす（無い月で照らした事にしない）。"""
    if 決まった値(行たち, 項目, 会社, 段, 対象) is not None:
        return None
    済んだ = {r["方法"] for r in _その行たち(行たち, 項目, 会社, 段, 対象)}
    for 方法 in 調べる順:
        if 方法 == "検算" and not 過去の結果がある:
            continue
        if 方法 not in 済んだ:
            return 方法
    return "答え"


def 人に効く行たち(行たち, 項目: str, 会社: str, NO: str, 型たち, 月: str | None = None) -> list[dict | None]:
    """その人のその月に効く行を、その人の勤務の型ごとに 1 つずつ返す（会社の全部の型でなく、その人の型〔型たち〕だけを見る）。
    型たち: その人のその月の勤務の型の名（日ごとに違えば複数・分からない型は ""）。空なら型の分からない 1 つ（""）と読む。
    型ごとに段の狭い順（人 → 勤務の型 → 会社）で、その月に効く行の在る最初の段を取り、その段の勝つ行は 決まった値 で決める。
    行は在るが値の決まらない段は {"項目", "値": None, "出所": 最後の行の出所}（空＝止める）。
    型の分からない人に勤務の型の段の行が在る時は、どの型の値か決まらない＝値 None（会社の値へ黙って倒さない）。
    どの段にも行の無い型は None（＝まだ調べていない）。"""
    out: list[dict | None] = []
    for 型 in sorted(set(型たち or ()) or {""}):
        取った = None
        for 段 in reversed(芯の記録.段たち):   # 狭い順（芯の 段たち は 会社 → 勤務の型 → 人）
            if 段 == "勤務の型" and not 型:
                if any(r["段"] == 段 for r in 行たち if r["項目"] == 項目 and 会社の照らし字(r["会社"]) == 会社の照らし字(会社) and 効く行か(r, 月)):
                    取った = {"項目": 項目, "値": None, "出所": None}
                    break
                continue
            対象 = NO if 段 == "人" else 型 if 段 == "勤務の型" else None
            その = _その行たち(行たち, 項目, 会社, 段, 対象, 月)
            if その:
                取った = 決まった値(その, 項目, 会社, 段, 対象) or {"項目": 項目, "値": None, "出所": その[-1]["出所"]}
                break
        if 取った not in out or 取った is None:
            out.append(取った)
    return out
