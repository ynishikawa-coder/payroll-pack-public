"""給与ソフトの出力の PDF（給与の一覧表）をページごとにセルの字へ写した物を 1 つの CSV の字につなぐ口。

出口/支払いの照らし.表を読む が受ける CSV の字（1 行目＝見出し・`鍵の欄` がある）にするだけで、比べない・欄の名を読み替えない。
PDF からセルの字を写すのは殻（入口は PDF を開かない）。製品の名と既定の見出しを持たない（向き・鍵の欄は事務所の給与ソフトの形から殻が渡す）。

- 向き＝横（人が行）: 各ページの中で 鍵の欄 を含む最初の行が見出し。それより上（表題・会社名）は捨てる。
  見出しは 1 ページ目と同じでなければ止める（並びの違うページを黙ってつながない）。ページの中で繰り返す見出しの行は捨てる。
- 向き＝縦（人が列）: 0 列目が欄の名。鍵の欄の行より上（表題）は捨てる。各ページの欄の名の並びが 1 ページ目と同じでなければ止める。人の列を横につなぐ。
  0 列目が空の行は、残りも全部空の時だけ捨てる（字がある行は止める）。
セルの字の直し（読む側が読めない書き方だけ）: NFKC で全角をそろえる・`△`／`▲` が頭の数と後ろが `-` の数は負の数にする・
`-`／`―`／`－`／`ー` だけのセルは空（給与ソフトの 0）。ほかの字は変えない（読めない字は読む側が要確認に返す）。
"""
import csv
import io
import re
import unicodedata

向きたち = ("横", "縦")
_空の印 = {"-", "--", "―", "－", "ー", "‐", "−"}
_数 = r"[¥￥]?\d[\d,]*(?:\.\d+)?(?:円)?"


def セルを直す(字) -> str:
    s = " ".join(unicodedata.normalize("NFKC", str(字 or "")).split())
    if s in _空の印:
        return ""
    m = re.fullmatch(rf"[△▲]\s*({_数})", s) or re.fullmatch(rf"({_数})\s*[-−]", s)
    if m:
        return "-" + m.group(1)
    return s


def _直した表(ページ) -> list[list[str]]:
    return [[セルを直す(c) for c in r] for r in ページ or () if any(セルを直す(c) for c in r)]


def _横(ページたち, 鍵の欄) -> tuple[list[list[str]], list[str]]:
    見出し, out, 要確認 = None, [], []
    for p, ページ in enumerate(ページたち, start=1):
        表 = _直した表(ページ)
        i = next((n for n, r in enumerate(表) if 鍵の欄 in r), None)
        if i is None:
            if 表:
                raise ValueError(f"{p} ページ目に鍵の欄「{鍵の欄}」の見出しが無い（写した並びを確かめる）")
            要確認.append(f"{p} ページ目が空")
            continue
        頭 = 表[i]
        while 頭 and not 頭[-1]:
            頭 = 頭[:-1]
        if 見出し is None:
            見出し = 頭
            out.append(頭)
        elif 頭 != 見出し:
            raise ValueError(f"{p} ページ目の見出しが 1 ページ目と違う（{'・'.join(頭)} ／ {'・'.join(見出し)}）。並びの違う表はつながない")
        for r in 表[i + 1:]:
            r2 = r[:]
            while len(r2) > len(見出し) and not r2[-1]:
                r2.pop()
            if r2 == 見出し:
                continue   # ページの中で繰り返す見出しの行
            if len(r2) > len(見出し):
                raise ValueError(f"{p} ページ目の行「{'・'.join(r2)}」が見出しより長い（写した列がずれている）")
            out.append(r2)
    if 見出し is None:
        raise ValueError(f"どのページにも鍵の欄「{鍵の欄}」の見出しが無い")
    return out, 要確認


def _縦(ページたち, 鍵の欄) -> tuple[list[list[str]], list[str]]:
    名たち, out, 要確認 = None, [], []
    for p, ページ in enumerate(ページたち, start=1):
        表 = _直した表(ページ)
        if not 表:
            要確認.append(f"{p} ページ目が空")
            continue
        i = next((n for n, r in enumerate(表) if r[0] == 鍵の欄), None)
        if i is None:
            raise ValueError(f"{p} ページ目に鍵の欄「{鍵の欄}」の行が無い")
        表 = 表[i:]   # 鍵の欄の行より上（表題・会社名）は捨てる
        無名 = [r for r in 表 if not r[0]]
        if 無名:
            raise ValueError(f"{p} ページ目に欄の名（0 列目）の無い行がある（{'・'.join(無名[0])}）。写した並びを確かめる")
        名 = [r[0] for r in 表]
        if 名たち is None:
            名たち = 名
            out = [[n] for n in 名]
        elif 名 != 名たち:
            raise ValueError(f"{p} ページ目の欄の名の並びが 1 ページ目と違う。並びの違う表はつながない")
        幅 = max(len(r) for r in 表) - 1
        for o, r in zip(out, 表):
            o += (r[1:] + [""] * 幅)[:幅]
    if 名たち is None:
        raise ValueError("ページが 1 つも無い")
    return out, 要確認


def つなぐ(ページたち: list, 向き: str, 鍵の欄: str) -> tuple[str, list[str]]:
    """ページたち（ページ → 行 → セルの字）→ (支払いの照らし.表を読む が読む CSV の字, 要確認)。"""
    if 向き not in 向きたち:
        raise ValueError(f"向き「{向き}」は {'・'.join(向きたち)} の外（事務所の給与ソフトの形から殻が渡す）")
    鍵の欄 = セルを直す(鍵の欄)
    if not 鍵の欄:
        raise ValueError("鍵の欄が無い（事務所の給与ソフトの形から殻が渡す）")
    表, 要確認 = (_横 if 向き == "横" else _縦)(list(ページたち or ()), 鍵の欄)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(表)
    return buf.getvalue(), 要確認
