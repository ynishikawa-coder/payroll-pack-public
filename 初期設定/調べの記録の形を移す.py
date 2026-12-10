"""前の形の 11_調べの記録 を型（初期設定/型.json の 2_マスタ／調べの記録）の 13 列の形へ移す 1 命令（全事務所に共通の型の上げ・v0.87 の型）。

前の形（v0.87 より前）の見出しは 社員ID の列を持ち 段・対象・効く月 の並びも違う。今の読み手（入口/調べの記録.タブを読む・
月次/書く手順を当てる）は「知らない列 社員ID」で止まり、答えを足せない。ここはそのタブを型の見出しへ移す口の 1 か所。

本 マスタの変更の記録 は事務所に 1 冊で、その 11_調べの記録 に全部の会社の行が 顧客ID の列で入る＝見出しは全社で 1 つ。
  - 見るだけ（既定）: 顧客ID ごとに移せる行・移さない行の数と、移さない行の「N 行目: 訳」だけを出す（値・原文・会社の語は出さない）。
                       --会社 <顧客ID> はその会社の数だけに絞る（見るだけ）。
  - --書く: タブ全体を一度に移す（見出しが全社で 1 つなので会社ごとには移せない＝ --会社 と一緒には打てない）。
      1. 書く前に元のタブを同じシートの中へ丸ごと写す（11_調べの記録_移す前_<YYYYMMDD_HHMMSS>・値・式・形ごと）。
         写せない・写しが元と違えば何も書かずに止める。元のタブ・写しのタブは消さない。
      2. 型の 13 列の見出しと、照らしを通った行だけを 1 回のまとめ書きで書く（読んだ時と今が違えば書かない）。
         残る前のセルは空にする（社員ID の列が抜けて右端が 1 列余る）。
      3. 書いた後に読み直し、見出しが型どおり・入口/調べの記録.タブを読む が通る・行の数が移した数と同じ、を確かめて初めて 済み。

行の移し方（見当で値を作らない）:
  - 社員ID に値がある行: 対象 が空なら 対象 ← 社員ID（同じ値なら そのまま・違えば 移さない）。段 が空なら 段＝人。
  - 社員ID・対象・段 が全部空の行: 段＝会社。
  - ほかのセルは読んだ字のまま。
  - 移した行が 芯/調べの記録.行を照らす（入口/調べの記録.タブを読む）を通らない行・照らした月が同じ資料の版の別の検算の行と
    重なる行（重なった全部の行・どれが正しいかを選ばない）は新しいタブへ置かない（写しのタブにだけ残る）。

終わりの値: 0＝見た・移した／既に型の形　2＝止めた（何も書いていない・書いた後の照らしの外れは写しのタブの名を添える）　64＝使い方の誤り。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 入口 import 調べの記録 as 入口の記録  # noqa: E402
from 芯 import 調べの記録 as 芯の記録  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本

前の列 = "社員ID"   # v0.87 より前の形だけが持つ列（今の型では 段＝人 の 対象）
控えの頭 = "_移す前_"
重なりの訳 = "照らした月が同じ資料の版の別の検算の行と重なる（重なった行の全部を移さない）"
_括り = re.compile(r"「[^」]*」")
_頭たち = ("調べの記録のタブが読めない: ", "調べの記録の行が形の外: ")
_行の頭 = re.compile(r"^\d+ 行目: ")


class 移せない(ValueError):
    """見出しが読めない・タブが無いなど、行ごとでなくタブ全体を移せない（何も書かない）。"""


def 本の名() -> str:
    return 型の口.タブの本(型の口.名("マスタ"), "調べの記録")


def タブの名() -> str:
    return 型の口.タブの名(型の口.名("マスタ"), "調べの記録")


def 控えのタブの名(今) -> str:
    return f"{タブの名()}{控えの頭}{今:%Y%m%d_%H%M%S}"


def _字(v) -> str:
    return "" if v is None else str(v)


def 訳を伏せる(訳: str) -> list[str]:
    """入口/調べの記録.タブを読む の訳（1 行だけ渡した物）→ 値・原文・会社の語の無い訳の並び。
    「…」の中は … に替え、会社・項目・対象・資料の版を名に持つ 1 行の中の月の重なりの訳は落とす
    （同じ事を 月を読む が値なしで「照らした月 YYYY-MM が重なる」と出す・月だけは値でない）。"""
    s = 訳
    for 頭 in _頭たち:
        if s.startswith(頭):
            s = s[len(頭):]
    out = []
    for x in s.split("／"):
        x = _行の頭.sub("", x.strip())
        for 頭 in _頭たち:
            if x.startswith(頭):
                x = x[len(頭):]
        if not x or x.endswith("が 1 行の中で重なる") or x.endswith("が同じ資料の版の別の検算の行と重なる"):
            continue
        out.append(_括り.sub("「…」", x))
    return out or ["形の外（訳を値なしで書けない）"]


def 見出しを読む(頭の行: list) -> list[str]:
    """1 行目 → 見出しの並び（末の空を落とす）。型の見出しと 社員ID の外の名・重なる名・間の空の見出しは 移せない。"""
    頭 = [_字(c).strip() for c in (頭の行 or [])]
    while 頭 and not 頭[-1]:
        頭.pop()
    if not 頭:
        raise 移せない("1 行目（見出し）が空")
    知る = set(入口の記録.見出し()) | {前の列}
    訳 = []
    if "" in 頭:
        訳.append(f"{頭.index('') + 1} 列目の見出しが空")
    外 = [h for h in 頭 if h and h not in 知る]
    if 外:
        訳.append("型にも前の形にも無い見出し " + "・".join(外))
    重 = sorted({h for h in 頭 if h and 頭.count(h) > 1})
    if 重:
        訳.append("見出しが重なる " + "・".join(重))
    if 訳:
        raise 移せない("見出しが読めない（何も移さない）: " + "／".join(訳))
    return 頭


def 行を移す(行: dict) -> tuple[dict | None, list[str]]:
    """前の形の 1 行（{見出し: 字}）→ (型の見出しの行, 訳)。訳があれば行は None（移さない）。値を作らない。"""
    新 = {h: _字(行.get(h)) for h in 入口の記録.見出し()}
    社員 = _字(行.get(前の列)).strip()
    if 社員:
        対象 = 新["対象"].strip()
        if 対象 and 対象 != 社員:
            return None, ["社員ID と 対象 が違う（どちらかを選ばない）"]
        if not 対象:
            新["対象"] = _字(行.get(前の列))
        if not 新["段"].strip():
            新["段"] = "人"
    elif not 新["対象"].strip() and not 新["段"].strip():
        新["段"] = "会社"
    try:
        入口の記録.タブを読む([新])
    except ValueError as e:
        return None, 訳を伏せる(str(e))
    return 新, []


def _重なる行たち(通った: list[tuple[int, dict]]) -> set[int]:
    """通った行 [(行番号, 型の行)] のうち、照らした月が同じ 項目・会社・段・対象・資料の版 の別の検算の行と重なる行の番号の全部。
    鍵と照らしの読み方は 入口/調べの記録.月の重なり と同じ（1 行ずつ芯の行に読み、組ごとに月を数える）。"""
    組たち: dict[tuple, list[tuple[int, list[str]]]] = {}
    for n, 行 in 通った:
        芯の行 = 入口の記録.タブを読む([行])[0]
        if 芯の行.get("方法") != "検算":
            continue
        鍵 = tuple(芯の行.get(k) for k in ("項目", "会社", "段", "対象", "資料の版"))
        月たち = list((芯の行.get("出所") or {}).get(芯の記録.照らした月の鍵) or [])
        組たち.setdefault(鍵, []).append((n, 月たち))
    out = set()
    for 組 in 組たち.values():
        for n, 月たち in 組:
            if any(set(月たち) & set(他) for m, 他 in 組 if m != n):
                out.add(n)
    return out


def 移す計画(格子: list[list]) -> dict:
    """タブの格子（1 行目が見出し）→ 計画。
    {"既に型の形": bool, "新しい格子": [[...]], "会社ごと": {顧客ID: {"移す": n, "移さない": n}},
     "移さない行": [{"行": n, "顧客ID": 字, "訳": [..]}], "移す数": n}
    既に型の形でも行の照らしは同じにする（移さない行があれば数に出す）。見出しが読めなければ 移せない。"""
    if not 格子:
        raise 移せない("タブが空（見出しも無い）")
    頭 = 見出しを読む(格子[0])
    型 = 入口の記録.見出し()
    通った, 移さない = [], []
    会社ごと: dict[str, dict[str, int]] = {}
    for n, r in enumerate(格子[1:], start=2):
        r = list(r or [])
        外 = [c for c in r[len(頭):] if _字(c).strip()]
        行 = {h: _字(r[i]) if i < len(r) else "" for i, h in enumerate(頭)}
        if not 外 and not any(v.strip() for v in 行.values()):
            continue
        顧客 = 行.get("顧客ID", "").strip()
        数 = 会社ごと.setdefault(顧客, {"移す": 0, "移さない": 0})
        if 外:
            新, 訳 = None, ["見出しの無い列に値がある"]
        else:
            新, 訳 = 行を移す(行)
        if 新 is None:
            移さない.append({"行": n, "顧客ID": 顧客, "訳": 訳})
            数["移さない"] += 1
        else:
            通った.append((n, 新))
    重 = _重なる行たち(通った)
    残す = []
    for n, 新 in 通った:
        顧客 = 新["顧客ID"].strip()
        if n in 重:
            移さない.append({"行": n, "顧客ID": 顧客, "訳": [重なりの訳]})
            会社ごと[顧客]["移さない"] += 1
        else:
            残す.append(新)
            会社ごと[顧客]["移す"] += 1
    移さない.sort(key=lambda x: x["行"])
    if 残す:
        入口の記録.タブを読む(残す)   # 束ねても通る（通らなければここで止まる＝書かない）
    return {
        "既に型の形": 頭 == 型,
        "新しい格子": [list(型)] + [[新[h] for h in 型] for 新 in 残す],
        "会社ごと": 会社ごと,
        "移さない行": 移さない,
        "移す数": len(残す),
    }


def 書く格子(前: list[list], 新: list[list]) -> list[list]:
    """新しい格子を前の格子の広さまで "" で埋めた格子（前のセルが残らない・書く所は前の格子の中だけ）。"""
    行の数 = max(len(前), len(新))
    列の数 = max([len(r or []) for r in 前] + [len(新[0]) if 新 else 0])
    out = []
    for i in range(行の数):
        r = list(新[i]) if i < len(新) else []
        out.append(r + [""] * (列の数 - len(r)))
    return out


def 報せ(計画: dict, 会社: str | None = None) -> dict:
    """人へ出す報せ（数と 行番号＋訳 だけ・値と原文と会社の語は出さない）。会社＝顧客ID で絞る。"""
    会社ごと = 計画["会社ごと"]
    行たち = 計画["移さない行"]
    if 会社 is not None:
        会社ごと = {会社: 会社ごと.get(会社, {"移す": 0, "移さない": 0})}
        行たち = [x for x in 行たち if x["顧客ID"] == 会社]
    return {
        "既に型の形": 計画["既に型の形"],
        "会社ごと": 会社ごと,
        "移さない行": [f"{x['行']} 行目: " + "／".join(x["訳"]) for x in 行たち],
    }


def 移す(口, シートid: str, 今, *, 書く: bool, 会社: str | None = None) -> tuple[int, dict]:
    """Drive のタブを読み、見るだけなら報せ、書くなら 控える → 書く → 読み直す。→ (終わりの値, 返り)。"""
    名 = タブの名()
    if 名 not in 口.タブを並べる(シートid):
        raise 移せない(f"{本の名()} に「{名}」タブが無い")
    前 = 口.表を読む(シートid, drive口.範囲(名))
    計画 = 移す計画(前)
    out = {"書いた": False, **報せ(計画, 会社)}
    if not 書く:
        out["次"] = "見るだけ（何も書いていない）。移すなら --書く（タブ全体を一度に移す・--会社 は付けない）"
        return 0, out
    if 計画["既に型の形"] and drive口.同じ中身(計画["新しい格子"], 前):
        out["次"] = "既に型の形で、移す行も無い（何も書いていない）"
        return 0, out
    控え = 控えのタブの名(今)
    try:
        口.タブを写す(シートid, 名, 控え)
    except Exception as e:  # noqa: BLE001  写せない＝何も書かない
        return 2, {**out, "赤": [f"書く前の控えが写せない（何も書いていない）: {type(e).__name__}: {e}"]}
    out["控えのタブ"] = 控え
    try:
        return _控えた後(口, シートid, 名, 控え, 前, 計画, out)
    except Exception as e:  # noqa: BLE001  控えた後に落ちた＝控えの名を返りに残す
        書いた = "書いた後" if out["書いた"] else "書く前"
        return 2, {**out, "赤": [f"{書いた}に止まった（元は控えのタブ「{控え}」に在る・控えは消さない）: {type(e).__name__}: {e}"]}


def _控えた後(口, シートid: str, 名: str, 控え: str, 前, 計画: dict, out: dict) -> tuple[int, dict]:
    """控えが写せた後: 控えが元と同じか照らす → 1 回のまとめ書き → 読み直す。out["書いた"] は書けた所で立てる。"""
    if not drive口.同じ中身(口.表を読む(シートid, drive口.範囲(控え)), 前):
        return 2, {**out, "赤": [f"控えのタブ「{控え}」が元と違う（何も書いていない・控えは消さない）"]}
    口.表へまとめて書く(シートid, [(drive口.範囲(名, "A1"), 書く格子(前, 計画["新しい格子"]))], 前の値=[前])
    out["書いた"] = True
    後 = 口.表を読む(シートid, drive口.範囲(名))
    外れ = []
    if not 後 or not drive口.同じ行(後[0], 入口の記録.見出し()):
        外れ.append("見出しが型どおりでない")
    else:
        型 = 入口の記録.見出し()
        try:
            読めた = 入口の記録.タブを読む([{h: _字(r[i]) if i < len(r) else "" for i, h in enumerate(型)} for r in 後[1:]])
        except ValueError as e:
            外れ.append("入口/調べの記録.タブを読む が通らない: " + "／".join(訳を伏せる(str(e))))
        else:
            if len(読めた) != 計画["移す数"]:
                外れ.append(f"読み直した行の数 {len(読めた)} が移した数 {計画['移す数']} と違う")
    if 外れ:
        return 2, {**out, "赤": [f"書いた後の読み直しが外れ（元は控えのタブ「{控え}」に在る）: " + "／".join(外れ)]}
    out["次"] = f"移した（元は控えのタブ「{控え}」に残る・消さない）"
    return 0, out


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="前の形の 11_調べの記録 を型の 13 列の形へ移す（既定は見るだけ・--書く でタブ全体を移す）")
    ap.add_argument("--会社", help="顧客ID（見るだけの数をその会社に絞る・--書く とは打てない）")
    ap.add_argument("--書く", action="store_true", help="控えのタブへ写してからタブ全体を移し、読み直して確かめる")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        """人に見せる返りを出す口は ここ 1 か所＝赤の文は全部ここで id を伏せる（例外の文に URL・id が乗っても漏れない）。"""
        if out.get("赤"):
            out = {**out, "赤": 伏せる(out["赤"])}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    if a.書く and a.会社:
        return 出す(2, {"書いた": False, "赤": ["11_調べの記録 は事務所に 1 つで見出しは全社で 1 つ＝会社ごとには移せない。"
                                              "--会社 を外して --書く で全社を一度に移す（見るだけなら --会社 で絞れる）"]})
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"書いた": False, "赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        物 = 置.事務所の物(口, 根)
        if 本の名() not in 物:
            return 出す(2, {"書いた": False, "赤": [f"事務所の根に「{本の名()}」が無い"]})
        return 出す(*移す(口, 物[本の名()], drive口._日本の今(), 書く=a.書く, 会社=a.会社))
    except 移せない as e:
        return 出す(2, {"書いた": False, "赤": [str(e)]})
    except Exception as e:  # noqa: BLE001  開けない・読めない・書けない＝訳の id を伏せる
        return 出す(2, {"書いた": False, "赤": [f"Drive: {type(e).__name__}: {e}"]})


if __name__ == "__main__":
    sys.exit(main())
