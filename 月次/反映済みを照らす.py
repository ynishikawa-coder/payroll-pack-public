#!/usr/bin/env python3
"""反映済みを照らす — 質問と回答「3_振り分け」のまだ済でない行を、反映先の実物（マスタ・台帳・決まりの md）と Drive の上で
照らし、合った行だけ 反映済み=済・反映した日 を書く 1 つの命令（殻が Drive の口を手で打たない・python を手で組まない）。

使い方:
  python3 月次/反映済みを照らす.py --会社 <顧客ID> [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>] [--今日 YYYY-MM-DD]
                                 [--試しに書かない]

- 照らす門は 初期設定/質問と回答.py の `反映済みを照らして書く`（合うかの正本＝ここで照らし方を写さない）。ここは
  ① Drive から照らす元を読む ② その門に渡す ③ 返った手順を 月次/書く手順を当てる.py の `当てる` で当てる、だけをする。
- 照らすのはこの会社（顧客ID）の行だけ（質問と回答 は事務所に 1 冊＝ほかの会社の行は触らない）。
- 読むのは、まだ済でない行の反映先が要る物だけ（Sheets の 1 分の枠を使いすぎない＝同じシートは `drive口.まとめて読む` で 1 回）:
  - `マスタ/<タブ>[/<列>]` → 門が読むタブ（正本は `質問と回答.照らしに要るマスタのタブ`＝そのタブ・効く月が在れば
    勤務の型は 変更の記録 も・人の行は 社員・会社・変更の記録 と 管理表「既定」も＝徴収の月 の会社と事務所の段）。
  - `台帳/<タブ>` → 台帳_<支給年> のそのタブ。支給年は その行の問いの 聞いた支給月（問いが無ければ 効く月）の年。
    年が決まらない行は照らさない＝合わない（年を推さない）。その年の台帳が置き場に無ければ止める。
  - `<md>[#節]` → 会社の 1_決まり の中のその名の md（事務所の物の md は事務所の根の物）。無ければ止める。
  - `反映しない` → 読まない（門はいつも合う）。
  - 待ち（`事務所待ち`）→ マスタを読まない。値（次の問いの鍵）の問いが 答えた なら済。
- 合わない行は書かない（人が反映し直すか、振り分けを直す）。返りの 合わない に行の番号・鍵・対象・反映先・何を を置く。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
  stdout の JSON の訳から Drive の id の形は伏せる（`出口/出す.伏せる`）。消す道は持たない。
exit: 0＝書いた（か試しで通る・済にする行が無い）／2＝止めた（読む所で止めた時は何も書いていない）。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 初期設定 import _書く口の証 as _証  # noqa: E402  (実物の読んだ証を付ける＝Drive から読んだ道だけ)
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


当てる口 = _読み込む("月次_書く手順を当てる", ここ / "書く手順を当てる.py")
_日本 = _dt.timezone(_dt.timedelta(hours=9))


class _止める(Exception):
    """読む所で止めた（何も書いていない）。訳は人に見せる字。"""


def _読む(口, シートid: str, タブたち: list[str]) -> dict[str, list[list[str]]]:
    """同じシートのタブたちを 1 回で読む（無いタブは読まず返さない＝門は 実物が無い で合わないとする）。"""
    在る = set(口.タブを並べる(シートid))
    名たち = [t for t in dict.fromkeys(タブたち) if t in 在る]
    if not 名たち:
        return {}
    return dict(zip(名たち, drive口.まとめて読む(口, シートid, [drive口.範囲(t) for t in 名たち])))


def _型のタブ(シート役: str, 名: str) -> dict | None:
    return next((t for t in 型の口.シートの型(シート役)["タブ"] if 名 in (t["タブ"], t.get("名"))), None)


def _年(f, 問いたち: dict) -> str | None:
    q = 問いたち.get((f.鍵, _社字(f.顧客ID)))
    for 月 in ((q.聞いた支給月 if q else ""), f.効く月):
        月 = (月 or "").strip()
        if len(月) >= 7 and 月[:4].isdigit() and 月[4] in "-." and 月[5:7].isdigit():
            return 月[:4]
    return None


def _md_の名(先: str) -> str | None:
    片たち = 型の口.反映先を読む(先)
    if len(片たち) != 1 or 片たち[0].種 != "md":
        return None
    return 片たち[0].md_の名


def _md_を読む(口, 置き場: dict, 名: str) -> str:
    if 置き場.get(名):   # 事務所の物の md（事務所のルール.md）
        fid = 置き場[名]
    else:
        決まり = 置き場.get(型の口.名("決まり"))
        if not 決まり:
            raise _止める(f"置き場: 会社の置き場に {型の口.名('決まり')} が無い（{名} を照らせない）")
        x = 口.名で引く(決まり, 名)
        if x is None:
            raise _止める(f"置き場: {型の口.名('決まり')} に {名} が無い")
        fid = x["id"]
    return 口.ファイルを読む(fid).decode("utf-8")


def 質問と回答を読む(口, 置き場: dict):
    """事務所の 質問と回答 の 問い・振り分け を 1 回で読む → qa.表（ほかの命令も Drive から読む時はこれを呼ぶ）。
    置き場に無い・形が読めない時は _止める。"""
    名 = qa.ファイル()
    if not 置き場.get(名):
        raise _止める(f"置き場: 事務所の根 に {名} が無い")
    try:
        return qa.読む(_読む(口, 置き場[名], [qa.Driveのタブ("問い"), qa.Driveのタブ("振り分け")]))
    except ValueError as e:
        raise _止める(f"{名}: {e}") from e


def 実物を読む(口, 置き場: dict, 振り分けたち: list, 問いたち: list) -> dict[str, tuple[list, dict]]:
    """振り分けたちの反映先が要る実物だけを Drive から読み、支給年ごとに分ける（ほかの命令も同じ読み方をする時はこれを呼ぶ）。
    → {支給年（決まらない行と台帳の要らない行は ""）: (その年の振り分けたち, 実物たち)}。
    実物たち は `質問と回答.照らす` の形 {"マスタ": {Driveのタブ名: 格子}, "会社": {顧客ID: {md の名: 本文, "台帳": {タブ: 格子}}}}
    に、門（`質問と回答.反映済みを照らして書く`）が照らす 読んだ証 を足した物（読んだ証を付けるのはここだけ＝手で組んだ実物では済を書けない）。
    同じシートは 1 回で読む。置き場に要る本・md が無い時は _止める（推して読まない）。"""
    顧客ID = 置き場.get("顧客ID", "")
    問い = {(q.鍵, _社字(q.顧客ID)): q for q in 問いたち}
    マスタ = 型の口.名("マスタ")
    マスタのタブ: dict[str, list[str]] = {}   # 本の名 → Drive のタブの名
    年の行: dict[str, list] = {}
    mdたち: dict[str, str] = {}
    既定を読む = False
    for f in 振り分けたち:
        先 = (f.反映先 or "").strip()
        片 = 先.split("/")
        年 = ""
        if 要る := qa.照らしに要るマスタのタブ(f):   # 門が読むタブの正本は門の側（ここで写さない）
            for t in 要る:
                if t == qa.事務所の既定:   # マスタのタブでなく管理表「既定」（門は同じ鍵で読む）
                    既定を読む = True
                    continue
                マスタのタブ.setdefault(型の口.タブの本(マスタ, t), []).append(型の口.タブの名(マスタ, t))
        elif 片[0] == "台帳" and len(片) >= 2:
            年 = _年(f, 問い) or ""   # 年の決まらない行は台帳を渡さない＝門は合わないとする
        elif 先.endswith(".md") or ".md#" in 先:
            md = _md_の名(先)
            if md and md not in mdたち:
                mdたち[md] = _md_を読む(口, 置き場, md)
        年の行.setdefault(年, []).append(f)

    実のマスタ: dict[str, list] = {}
    for 本, タブたち in マスタのタブ.items():
        if not 置き場.get(本):
            raise _止める(f"置き場: 事務所の根 に {本} が無い")
        実のマスタ.update(_読む(口, 置き場[本], タブたち))
    if 既定を読む:
        設定 = 型の口.Driveの名("管理表")
        if not 置き場.get(設定):
            raise _止める(f"置き場: 事務所の根 に {設定} が無い")
        名 = 型の口.タブの名("管理表", "既定")
        if 名 in (読んだ := _読む(口, 置き場[設定], [名])):   # 無いタブは渡さない＝事務所の段は無い
            実のマスタ[qa.事務所の既定] = 読んだ[名]

    out = {}
    for 年, 行たち in 年の行.items():
        台帳 = {}
        if 年:
            本 = 型の口.名("台帳").replace("<支給年>", 年)
            if not 置き場.get(本):
                raise _止める(f"置き場: 会社の置き場に {本} が無い")
            タブたち = []
            for f in 行たち:
                型の = _型のタブ("台帳", "/".join(f.反映先.strip().split("/")[1:]).strip())
                if 型の is not None:
                    タブたち.append(型の口.タブの名(型の口.名("台帳"), 型の["タブ"]))
            台帳 = _読む(口, 置き場[本], タブたち)
        実物 = {"マスタ": 実のマスタ, "会社": {顧客ID: {**mdたち, "台帳": 台帳}}}
        out[年] = (行たち, {**実物, qa.読んだ証: _証.出す(qa.実物の証の用途, qa.実物の字(実物))})   # 読んだ証を付けるのはここだけ
    return out


def 照らして当てる(口, 置き場: dict, 今日: str, *, 書かない: bool = False) -> tuple[int, dict]:
    """会社の置き場（drive口/置き場.会社の置き場 の戻り）→ (code, {済にする, 合わない, 当てた, 残りの手順, 赤})。"""
    def 止める(赤):
        return 2, {"済にする": [], "合わない": [], "当てた": [], "残りの手順": [], "赤": 伏せる([赤])}

    try:
        _dt.date.fromisoformat(今日)
    except ValueError:
        return 止める(f"今日: {今日} が YYYY-MM-DD でない")
    顧客ID = 置き場.get("顧客ID", "")
    try:
        表 = 質問と回答を読む(口, 置き場)
        開いた = [f for f in 表.振り分けたち if _社字(f.顧客ID) == _社字(顧客ID) and not f.反映済み and f.行 is not None]
        年ごと = 実物を読む(口, 置き場, 開いた, 表.問いたち)
    except (_止める, drive口.上限) as e:
        return 止める(str(e))

    手順: list[dict] = []
    済にする, 合わない = [], []
    for 行たち, 実物 in 年ごと.values():
        門 = qa.反映済みを照らして書く(replace(表, 振り分けたち=行たち), 実物, 今日)   # 判定と手順は同じ 1 回の照らしから
        for 先, 置く in (("済にする", 済にする), ("合わない", 合わない)):
            置く += [{"行": f.行, "鍵": f.鍵, "対象": f.対象, "反映先": f.反映先, "何を": f.何を} for f in 門[先]]
        手順 += 門["書く手順"]
    済にする.sort(key=lambda x: x["行"])
    合わない.sort(key=lambda x: x["行"])
    if not 手順:
        return 0, {"済にする": [], "合わない": 合わない, "当てた": [], "残りの手順": [], "赤": []}
    code, out = 当てる口.当てる(口, 置き場, {"書く手順": 手順}, 書かない=書かない)
    return code, {"済にする": 済にする, "合わない": 合わない, **out}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="質問と回答 の振り分けを反映先の実物と照らし、合った行だけ 反映済み=済 を書く")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    ap.add_argument("--今日", help="反映した日 に書く日（YYYY-MM-DD・無ければ日本時間の今日）")
    ap.add_argument("--試しに書かない", action="store_true")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    空 = {"済にする": [], "合わない": [], "当てた": [], "残りの手順": []}
    今日 = a.今日 or _dt.datetime.now(_日本).date().isoformat()
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {**空, "赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {**空, "赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*照らして当てる(口, 置き場, 今日, 書かない=a.試しに書かない))
    except Exception as e:  # noqa: BLE001  読む所の誤り（Drive の HttpError など）＝まだ何も書いていない・訳の id を伏せる
        return 出す(2, {**空, "赤": 伏せる([f"Drive を読む所で止まった（何も書いていない）: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
