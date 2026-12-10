"""調べの記録のタブ（型.json 2_マスタ の 調べの記録＝本 マスタの変更の記録 の 11_調べの記録）と芯の行の形の行き来（L17）。

列の正本は 型.json のタブ 1 か所で、芯（芯/調べの記録.py）がそこから 列たち・行の鍵・出所の列 を読む。ここは芯の束ね方で
タブの行 ⇔ 芯の行 を行き来する 1 か所（列の名と並びを写さない）。
  タブを読む(行たち)      タブの行（Drive の見出しの名の dict）→ 芯の行の並び。形の外・照らした月の重なりは訳を全部並べて ValueError
  内の行を読む(行たち)    マスタを読む が内の名へ読み替えた行 → 芯の行の並び（照らしは タブを読む と同じ）
  タブへ(行)             芯の行 → タブの行（Drive の見出しの名の dict）。殻が書く時の形
タブの行の鍵は Drive の見出し（型の口.Driveの列の読み替え＝マスタは 会社→顧客ID）で、芯の行の鍵は内の名。読み替えは
型の口の 1 か所から引く（写さない）。書く手順の行も読む行も同じ Drive の名＝書いた行をそのまま読み戻せる。
  足す手順(行たち, 顧客ID) 芯の行の並び → 11_調べの記録 へ行を足す書く手順（殻が当てる）。書く手順を組むのはここ 1 か所（答えも書類も同じ口）。
                         行の会社は管理表の 顧客ID でなければ止める
  月の重なり(行たち)      芯の行の並びの照らした月の重なりの訳（空＝重ならない）
11_調べの記録 は証拠の記録（値の出所・答え済みかの判断の元にしない）。値はマスタと確定した勤怠から読む。
Drive を開かない（殻が読んだ行を渡し、書くのも殻）。見当・仮の値は作らない。
"""
from __future__ import annotations

import re

from 初期設定 import 型の口   # 本とタブの名は型の 1 か所（入口の中の読み方は 入口/口.py と同じこの 1 つ）
from 芯 import 調べの記録 as 芯の記録
from 芯.字 import 会社の照らし字

月の区切り = ","
_月の形 = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
# 空なら None に読む列（要る列でも出所でもない列＝対象・値）
_空はNone = tuple(k for k in 芯の記録.行の鍵 if k not in 芯の記録.要る列 and k != "出所")


def _読み替え() -> dict[str, str]:
    """内の名 → Drive の見出しの名（型の口.Driveの列の読み替え の 1 か所・マスタの本）。"""
    return 型の口.Driveの列の読み替え(型の口.名("マスタ"))


def 見出し() -> list[str]:
    """タブの見出し（Drive の名・並びは型.json の列＝芯の 列たち）。書く手順の行の鍵と読む行の鍵はこれ。"""
    換 = _読み替え()
    return [換.get(c, c) for c in 芯の記録.列たち]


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
    """タブの行（Drive の見出しの名の dict・書く手順の行と同じ形）→ 芯の行。空の行は飛ばす。形の外・重なりは全部の訳を並べて
    ValueError（黙って読み飛ばさない）。鍵は Drive の名だけを受ける（内の名の「会社」は知らない列）。"""
    換 = _読み替え()
    return _読む(行たち, {換.get(c, c): c for c in 芯の記録.列たち})


def 内の行を読む(行たち) -> list[dict]:
    """drive口/置き場.マスタを読む が内の名へ読み替えた行（{内の列: 値}）→ 芯の行（タブを読む と同じ照らし）。鍵は内の名だけを受ける。"""
    return _読む(行たち, {c: c for c in 芯の記録.列たち})


def _読む(行たち, 戻し: dict[str, str]) -> list[dict]:
    out, 訳 = [], []
    for i, r in enumerate(行たち or (), start=2):   # 1 行目は見出し
        if not isinstance(r, dict):
            訳.append(f"{i} 行目: 行が表（dict）でない")
            continue
        知らない = [k for k in r if k not in 戻し]
        if 知らない:
            訳.append(f"{i} 行目: 知らない列 {'・'.join(map(str, 知らない))}")
            continue
        r = {戻し[k]: v for k, v in r.items()}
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
    """芯の行 → タブの行（Drive の見出しの名と並び・空は ""）。形の外・1 行の中の月の重なりは ValueError。"""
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
    換 = _読み替え()
    return {換.get(c, c): 値たち[c] for c in 芯の記録.列たち}


def 足す手順(行たち, 顧客ID: str) -> dict:
    """芯の行の並び → 本 マスタの変更の記録 の 11_調べの記録 へ行を足す書く手順（殻が 書く手順を当てる で当てる）。
    調べの記録へ書く手順を組むのはここ 1 か所で、方法＝答え（初期設定/質問と回答.証拠を書く）も 方法＝書類（初期設定/始める）も
    同じ口・同じ行の形（タブへ）を通る。1 行でも形の外なら ValueError＝何も書かない。
    顧客ID＝管理表「会社」のその会社の 顧客ID（001 など）。書く行の「会社」（Drive の列 顧客ID）はこの値でなければ止める
    （会社の名・ほかの会社の ID を書かない＝殻の ateru が --会社 と照らす値をここで決める）。空の 顧客ID も止める。
    前（v0.87.24 まで）: 顧客ID を受けず、始める は行の「会社」に会社の名を入れたまま Drive の 顧客ID の列へ出し、ateru で止まった。"""
    顧客ID = str(顧客ID or "").strip()
    if not 顧客ID:
        raise ValueError("調べの記録の行が書けない: 顧客ID が空（管理表「会社」の 顧客ID を渡す）")
    違う = sorted({str(r.get("会社") or "") for r in 行たち if 会社の照らし字(str(r.get("会社") or "")) != 会社の照らし字(顧客ID)})
    if 違う:
        raise ValueError("調べの記録の行が書けない: " + "／".join(f"行の会社「{x}」が 顧客ID「{顧客ID}」と違う" for x in 違う))
    シート = 型の口.名("マスタ")
    return {"する": "行を足す", "ファイル": 型の口.タブの本(シート, "調べの記録"), "タブ": 型の口.タブの名(シート, "調べの記録"),
            "値": [タブへ(r) for r in 行たち], "書き方": 型の口.字のまま}


def 効く行か(行: dict, 月: str | None) -> bool:
    """その行がその支給月（YYYY-MM）に効くか。効く月 YYYY-MM はその月から後・YYYY-MM-DD はその日の月だけ（空の行は
    芯/調べの記録.行を照らす が止める）。後の月から効く行は今月に使わない。月 None は月で絞らない。"""
    効く = 行["効く月"]
    if 月 is None:
        return True
    return 効く[:7] == 月 if len(効く) == 10 else 効く <= 月

