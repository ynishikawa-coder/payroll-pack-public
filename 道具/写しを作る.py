"""写しを作る — 事務所の Drive（本番の根の下の木）を、本番の根の外のフォルダへ丸ごと写す 1 命令。

乾いた回し・試しの回しを本番に当てずに写しへ当てるための物。本番の木へは書かない（読むのは 子を並べる・タブを並べる・
表を読む だけ）。書くのは写しの根の下だけ:
  1. 本番の根の下を全部たどる（フォルダは 子を並べる）。写しの根が本番の根か本番の木の中なら、何も作らずに止める。
  2. 写しの根が空でなければ止める（2 度目の写しを混ぜない・回し直す時は新しい空のフォルダを渡す）。
  3. フォルダは同じ名で作り、フォルダの外の物は ファイルを複製する で丸ごと写す（シートは全部のタブ・中身のまま）。
     ショートカットは写さない（数だけ出す）。
  4. 写したシートの全部のタブのセルで、本番の木の id（置き場の ID の列・リンクの字の中の id）を写しの id へ書き換える
     （変わるセルだけを 1 つずつ書く＝ほかのセルは触らない）。写しから本番の物を指したまま残さない。
     式だけのタブ（`型の口.式だけのタブか`・質問と回答 の 0_一覧）は読まず書かない（表示の値を書くと式が広がれず #REF! になる・
     式は書き換えた元のタブから計算し直す）。
     本番の根の id そのものも写しの根の id へ書き換える。
  5. 写しの管理表「既定」（8_事務所の既定）に「写し」の印の行を書く（所は 型の口.Driveの版の所 の 写しの項目・書くのはこの命令だけ）。
     作業中のパック（版に +未リリース）は、この印の在る Drive でだけ回る（drive口/置き場.py の照らし・本番は版の印のパックだけ）。
出す字は数だけ（フォルダ・ファイル・書き換えたシートとセルの数・写さなかったショートカットの数）。名・id・鍵は出さない。
版の照らし: 木をたどる前に drive口/置き場.py の 写しの元の物（版を照らす入口の 1 つ）で本番の版を照らす。本番の版がパックの版と
同じか前の版の印なら写す（作業中のパックでも写せる・本番は読むだけ）。空・読めない・パックより新しい版は 版が違う で止め、何も作らない。
写しは元の版の印のまま写る（写しへ作業中の版を書くのは 道具/移しを当てる.py の --Driveの版を書く だけ）。

使い方: python 道具/写しを作る.py --写しの根 <写しのフォルダの id> [--根 <本番の事務所の根の id>]
  本番の根は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は drive口.開く が環境から読む（値は出さない）。
  写しの根の id も秘密と同じに扱う（repo・PR・記録に書かない）。
  終わりの値: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）・0＝写した・2＝止めた（写しの根が本番か本番の中・写しの根が空でない・本番の版が照らせない・根や鍵が無い）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
if str(根) not in sys.path:
    sys.path.insert(0, str(根))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import importlib.util  # noqa: E402

import drive口  # noqa: E402
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402

フォルダのmime = "application/vnd.google-apps.folder"
シートのmime = "application/vnd.google-apps.spreadsheet"
ショートカットのmime = "application/vnd.google-apps.shortcut"


class 写せない(Exception):
    """写しを作らずに止める訳（id・名を持たない）。"""


def _たどる(口, 根id: str) -> list[tuple[str, str, dict]]:
    """本番の根の下の物を親から先の順で [(親id, 種類, 物)] に並べる（読むだけ）。"""
    out, 待ち = [], [根id]
    while 待ち:
        親 = 待ち.pop(0)
        for x in 口.子を並べる(親):
            out.append((親, x["mimeType"], x))
            if x["mimeType"] == フォルダのmime:
                待ち.append(x["id"])
    return out


def _列の字(n: int) -> str:
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def 写す(口, 本番の根: str, 写しの根: str) -> dict:
    """本番の根の下を写しの根の下へ写し、写したシートの本番の id を写しの id へ書き換える。数だけを返す。"""
    if not 写しの根 or 写しの根 == 本番の根:
        raise 写せない("写しの根が本番の根と同じ（本番へは写さない）")
    置き場の口.写しの元の物(口, 本番の根, _前の既定のタブ)   # 本番の版を照らす（合わなければ 版が違う で止める・木をたどる前＝何も作らない）
    物たち = _たどる(口, 本番の根)
    if any(x["id"] == 写しの根 for _, _, x in 物たち):
        raise 写せない("写しの根が本番の根の木の中に在る（本番の木へは写さない）")
    if 口.子を並べる(写しの根):
        raise 写せない("写しの根が空でない（2 度目の写しを混ぜない・新しい空のフォルダを渡す）")

    # 書いた記録は写しの根の 9_履歴 へ（本番へは書かない・途中で止まっても書いた所までを残す）
    try:
        数 = _写す(口, 本番の根, 写しの根, 物たち)
    except BaseException:
        try:
            drive口.記録の根を決める(口, 写しの根)
        except Exception as e:  # noqa: BLE001 — 元の止まりを隠さない（記録が置けない訳は数と型の名だけ）
            print(f"書いた記録を写しへ置けない（{drive口.訳(e)}）", file=sys.stderr)
        raise
    drive口.記録の根を決める(口, 写しの根)
    return 数


def _写す(口, 本番の根: str, 写しの根: str, 物たち: list) -> dict:
    対応 = {本番の根: 写しの根}
    数 = {"フォルダ": 0, "ファイル": 0, "写さなかったショートカット": 0, "書き換えたシート": 0, "書き換えたセル": 0}
    シートたち = []
    for 親, mime, x in 物たち:
        if mime == ショートカットのmime:
            数["写さなかったショートカット"] += 1
            continue
        if mime == フォルダのmime:
            対応[x["id"]] = 口.フォルダを作る(対応[親], x["name"])
            数["フォルダ"] += 1
            continue
        対応[x["id"]] = 口.ファイルを複製する(x["id"], 対応[親], x["name"])
        数["ファイル"] += 1
        if mime == シートのmime:
            シートたち.append((対応[x["id"]], x["name"]))

    # 長い id から先に当てる（短い id が長い id の一部の時に取り違えない）
    型 = re.compile("|".join(re.escape(i) for i in sorted(対応, key=len, reverse=True)))
    for シート, 本の名 in シートたち:
        変えた = False
        # 式だけのタブ（0_一覧）は表示の値を書き戻さない＝広がる所に値が入ると式が #REF! になる。
        # 式は元のタブ（書き換えた写しの id）から計算し直す。
        タブたち = [t for t in 口.タブを並べる(シート) if not 型の口.式だけのタブか(本の名, t)]
        for タブ, 行たち in zip(タブたち, drive口.まとめて読む(口, シート, [drive口.範囲(t) for t in タブたち])):
            for r, 行 in enumerate(行たち):
                for c, 字 in enumerate(行):
                    新 = 型.sub(lambda m: 対応[m.group(0)], 字) if isinstance(字, str) else 字
                    if 新 != 字:
                        口.表へ書く(シート, drive口.範囲(タブ, f"{_列の字(c)}{r + 1}"), [[新]])
                        数["書き換えたセル"] += 1
                        変えた = True
        数["書き換えたシート"] += 変えた
    写しの印を書く(口, 写しの根)
    return 数


def 写しの印の値() -> str:
    """写しの印の今の値（空でない字・本番の id や名を持たない）。"""
    return "写し（道具/写しを作る.py）"


def _前の既定のタブ(タブたち: list[str]) -> str | None:
    """前の形の管理表のタブ（新しい「既定」のタブの前の名）。名を知るのは 道具/移し/ だけ＝その部品から引く（ここに名を写さない）。"""
    名 = "移し_既定のタブ_写し"
    if 名 not in sys.modules:
        s = importlib.util.spec_from_file_location(名, 根 / "道具" / "移し" / "既定のタブ.py")
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        sys.modules[名] = m
    return sys.modules[名].前のタブを引く(タブたち)


def 写しの印を書く(口, 写しの根: str) -> None:
    """写しの根の直下の管理表「既定」に「写し」の印の行を書く（同じ行が在れば値だけ・無ければ足す・何度打っても同じ）。
    所は 型の口.Driveの版の所 の 1 か所。管理表・タブ・見出しが無ければ 写せない（印の無い写しは作業中のパックで回らない）。
    前の形の Drive（新しいタブが無く前の名のタブが在る）の写しは前の名のタブに書く＝移しを当てる.py --Driveの版を書く が
    そのタブを丸ごと新しいタブへ移す時に印も一緒に移る。"""
    所 = 型の口.Driveの版の所()
    管理表 = [x for x in 口.子を並べる(写しの根) if x["name"] == 型の口.Driveの名(所["シート"])]
    if len(管理表) != 1:
        raise 写せない(f"写しの根の直下に「{型の口.Driveの名(所['シート'])}」が {len(管理表)} つ（写しの印を書けない）")
    シート = 管理表[0]["id"]
    タブ = 型の口.タブの名(所["シート"], 所["タブ"])
    タブたち = 口.タブを並べる(シート)
    if タブ not in タブたち:
        タブ = _前の既定のタブ(タブたち)
    if タブ is None:
        raise 写せない(f"写しの管理表に「{型の口.タブの名(所['シート'], 所['タブ'])}」タブが無い（写しの印を書けない）")
    格子 = 口.表を読む(シート, drive口.範囲(タブ))
    頭 = [str(x).strip() for x in (格子[0] if 格子 else [])]
    if 所["項目の列"] not in 頭 or 所["値の列"] not in 頭:
        raise 写せない(f"写しの管理表「{タブ}」の見出しに「{所['項目の列']}」「{所['値の列']}」が無い（写しの印を書けない）")
    i, j = 頭.index(所["項目の列"]), 頭.index(所["値の列"])
    for n, 行 in enumerate(格子[1:], start=2):
        if len(行) > i and str(行[i]).strip() == 所["写しの項目"]:
            if not (len(行) > j and str(行[j]).strip() == 写しの印の値()):
                口.表へ書く(シート, drive口.範囲(タブ, f"{_列の字(j)}{n}"), [[写しの印の値()]])
            return
    行 = [""] * len(頭)
    行[i], 行[j] = 所["写しの項目"], 写しの印の値()
    口.表へ足す(シート, drive口.範囲(タブ), [行])


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="事務所の Drive を本番の根の外のフォルダへ丸ごと写す（本番へは書かない）")
    ap.add_argument("--写しの根", required=True, help="写しを置く空のフォルダの id（本番の根の外）")
    ap.add_argument("--根", help="本番の事務所の根の id（無ければ環境の変数 PAYROLL_OFFICE_ROOT_ID）")
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）で開く時の、宛名を持つ環境の変数の名")
    a = ap.parse_args(argv)
    try:
        本番の根 = 置き場の口.根を受け取る(a.根)
        if a.写しの根.strip() == 本番の根:   # 鍵を開く前に止める
            raise 写せない("写しの根が本番の根と同じ（本番へは写さない）")
        口 = drive口.開く(鍵の変数名=drive口.鍵の変数名の既定, 鍵のファイル=None, 代理の人の変数名=a.代理の人の変数名)
        数 = 写す(口, 本番の根, a.写しの根.strip())
    except 写せない as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 — 訳に id を出さない
        print(f"止めた: {drive口.訳(e)}", file=sys.stderr)
        return 2
    for k, v in 数.items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
