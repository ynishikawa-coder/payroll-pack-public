"""組んだ原本の印字 — 組んだ原本から 原本に印字された合計 を読む口（`出口/出す.py` が 月を回す の 印字の合計 へ渡す）。

組んだ原本は 1 回目（`python3 月次/口.py 確定した勤怠を作る`）が月の 1_届いた物 へ置く
`組んだ原本_<会社>_<YYYY-MM>_<印>.json`（名は 型.json の 名の形 組んだ原本・名を組むのは 月次/口.py の `組んだ原本の名`）。
答えで確定した勤怠を直すのは `月次/口.py 答えを書く`（書く手順を組むのは 月次/台帳へ書く.答えを書く手順 の 1 本だけ）。
この file に残すのは 出口/出す.py が呼ぶ `印字の合計`・`元から当てる`（1 命令 `--元` の頭）とその部品だけ（命令ではない）。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 出口 import 出す as 出す口  # noqa: E402  台帳・質問と回答の読み方の正本
from 芯 import 支給月の字  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402  (会社の照らしの正本)


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


当てる口 = _読み込む("月次_書く手順を当てる", ここ / "書く手順を当てる.py")
口の口 = _読み込む("月次_口の命令", ここ / "口.py")


class _止める(Exception):
    """読む所・組む所で止めた（何も書いていない）。訳は人に見せる字。"""


def _組んだ原本たちを読む(口, 置き場: dict, 支給月: str, *, 無くてよい: bool = False) -> tuple[list[tuple[str, dict]], list[str]]:
    """月の 1_届いた物 の組んだ原本の候補を全部読んで、読めた物 (名, 本) の並び（名の順）と、読めない・中が違う候補の訳
    （合わない）を返す（1 つが読めなくても止めない＝今の原本は `_今の原本で組む` の 1 か所で選ぶ）。候補 0 個は止める
    （無くてよい＝真なら空の並び）。"""
    try:
        月の物 = 当てる口._月の物(口, 置き場, 支給月)   # 月のフォルダの引き方の正本（書く側と同じ）
    except 当てる口._止める as e:
        raise _止める(str(e)) from None
    会社 = 置き場.get("会社", "")
    届いた物 = 型の口.名(型の口.名の形("組んだ原本")["置き場"][1])
    候補 = sorted((c for c in 口.子を並べる(月の物[届いた物]) if 口の口.組んだ原本の名か(c.get("name"), 会社, 支給月)),
                key=lambda c: c["name"])
    if not 候補 and not 無くてよい:
        raise _止める(f"{支給月} の {届いた物} に 組んだ原本_{会社}_{支給月}_<印>.json が無い"
                    "＝1 回目（python3 月次/口.py 確定した勤怠を作る）を回し直してください")
    台帳の名 = 型の口.台帳の名(int(支給月[:4]))
    たち, 合わない = [], []
    for x in 候補:
        名 = x["name"]
        try:
            本 = json.loads(口.ファイルを読む(x["id"]).decode("utf-8"))
            欠け = [k for k in 口の口.組んだ原本の鍵 if not isinstance(本, dict) or k not in 本]
            if 欠け:
                訳 = f"{'・'.join(欠け)} が無い"
            elif (支給月の字.そろえる(本["支給月"], "中"), _社字(本["会社名"]), 本["台帳の名"]) != (支給月, _社字(会社), 台帳の名):
                訳 = f"中の 支給月・会社名・台帳の名 {本['支給月']!r}・{本['会社名']!r}・{本['台帳の名']!r} が {支給月}・{会社}・{台帳の名} と違う"
            else:
                訳 = ""
        except drive口.Googleの物は読めない as e:   # ValueError の一種＝下の JSON の崩れより先に受ける
            訳 = drive口.Googleの物は読めない.わけ(e.mime)
        except (UnicodeDecodeError, ValueError) as e:
            訳 = f"JSON として読めない（{e}）"
        if 訳:
            合わない.append(f"{名}（{訳}）")
        else:
            たち.append((名, 本))
    return たち, 合わない


def 印字の合計(口, 置き場: dict, 支給月: str, 知らせ: list | None = None) -> dict | None:
    """その会社×支給月の 1_届いた物 の組んだ原本から今の原本を 1 つ選び（`_今の原本で組む`）、それが持つ原本に
    印字された合計 {NO: {項目: 値}} を読む（月を回す の 印字の合計 へ渡す口＝出口/出す.py はこれを読んで渡すだけ）。
    合計は選んだ今の原本 1 つからだけ取る（ほかの組んだ原本は読まない・消さない・外してと頼まない）。選べた月でも、
    外した候補の訳は 知らせ へ足す。組んだ原本が無い・選んだ原本が持たない月は None。今の原本が選べない
    （どれも合わない・合う物の書く物が違う）・共が読めない・選んだ物の形の崩れは止める（ValueError の訳）。"""
    月 = 支給月の字.そろえる(支給月, "中")
    if not 月:
        raise ValueError(f"支給月: {支給月!r} が YYYY-MM でない")
    try:
        元 = _組む元を読む(口, 置き場, 月, 無くてよい=True)
        if 元 is None:
            return None
        _, 本, 合わない = _今の原本で組む(*元, 月)
        if 知らせ is not None:
            知らせ.extend(f"組んだ原本 {x} は今の原本に選ばなかった" for x in 合わない)
        v = 本.get("印字の合計")
        return None if v is None else 口の口.印字の合計の形(v)
    except (_止める, 口の口.拒む) as e:
        raise ValueError(f"印字の合計: {e}") from None


def _今の原本で組む(たち: list[tuple[str, dict]], 共: dict, 支給月: str,
                 合わない: list[str]) -> tuple[dict, dict, list[str]]:
    """今の原本を選ぶ 1 か所。組んだ原本の候補ごとに 確定した勤怠を作る で組み、台帳の今の 読んだままの勤怠
    （1 次の日と区間）へ 1 つも書く手順を出さない物＝今の原本で組んだ物を選ぶ（人に選ばせない＝古い原本で台帳を戻す道を
    開けない）。読めない・中が違う候補（合わない＝`_組んだ原本たちを読む` の訳）もここで外す候補に並べる。
    返りは (組んだ物, その組んだ原本の本, 外した候補の訳)。合う物が 2 つ以上で書く物も同じ時は名の順の最初を選ぶ
    （決め手がデータに無い）。合う物が 0 個か、合う物の書く手順〔組んだ原本を置く手順を除く〕が違えば止める
    （訳に外した候補を並べる）。"""
    import 月次
    一次 = set(月次.台帳の形.日のタブ[:1]) | set(月次.台帳の形.区間のタブ[:1])
    合う, 合わない = [], list(合わない)
    for 名, 本 in たち:
        try:
            組んだ = 口の口.口たち["確定した勤怠を作る"]({**本, **共})
        except (口の口.拒む, ValueError, KeyError) as e:
            合わない.append(f"{名}（確定した勤怠を作る が止めた: {type(e).__name__}: {e}）")
            continue
        手順 = 組んだ.get("書く手順") or []
        if any(isinstance(s, dict) and s.get("タブ") in 一次 for s in 手順):
            合わない.append(f"{名}（台帳の今の {'・'.join(sorted(一次))} と違う）")
            continue
        合う.append((名, 組んだ, [s for s in 手順 if not (isinstance(s, dict) and s.get("する") == "ファイルを作る")], 本))
    if not 合う:
        raise _止める(f"{支給月} の組んだ原本のどれも台帳の今の読んだままの勤怠と合わない（{'・'.join(合わない)}）"
                    "＝1 回目（python3 月次/口.py 確定した勤怠を作る）を回し直し、書く手順を最後まで当ててください")
    if any(x[2] != 合う[0][2] for x in 合う[1:]):
        raise _止める(f"{支給月} の組んだ原本で台帳の今の読んだままの勤怠と合う物が {len(合う)} つ在り、書く物が違う"
                    f"（{'・'.join(x[0] for x in 合う)}）＝どれが今の原本か決まらない。"
                    "1 回目（python3 月次/口.py 確定した勤怠を作る）を回し直し、書く手順を最後まで当ててください")
    return 合う[0][1], 合う[0][3], 合わない


def _組む元を読む(口, 置き場: dict, 月: str, *,
               無くてよい: bool = False) -> tuple[list[tuple[str, dict]], dict, list[str]] | None:
    """今の原本を選ぶ元: (読めた組んだ原本たち, 共〔マスタ・台帳の今・社員〕, 読めない・中が違う候補の訳)。
    選ぶのは `_今の原本で組む` の 1 か所。共が読めない・足りないは止める（_止める）。無くてよい＝真で組んだ原本の
    候補が 0 個なら None。"""
    たち, 合わない = _組んだ原本たちを読む(口, 置き場, 月, 無くてよい=無くてよい)
    if not たち and not 合わない:
        return None
    return たち, _組む共を読む(口, 置き場, 月), 合わない


def _組む共を読む(口, 置き場: dict, 月: str) -> dict:
    """組むのに要る 共〔マスタ・台帳の今〔日・区間・締まった勤怠〕・社員〕を Drive から読む。読めない・足りない物は止める（_止める）。"""
    from drive口 import 置き場 as 置
    台帳の名 = 型の口.台帳の名(int(月[:4]))
    赤: list[str] = []
    if not 置き場.get(台帳の名):
        赤.append(f"置き場: 会社の置き場に {台帳の名} が無い")
    シート = 型の口.名("マスタ")
    マスタ = {}
    for t in 型の口.マスタのタブたち():
        if 置き場.get(型の口.タブの本(シート, t)):
            try:
                マスタ[t] = 置.マスタを読む(口, 置き場, t)
            except drive口.上限:
                raise
            except Exception as e:  # noqa: BLE001  読めない＝組む元が欠ける＝止める
                赤.append(f"{型の口.タブの本(シート, t)} の「{型の口.タブの名(シート, t)}」が読めない（{type(e).__name__}: {e}）")
    if 置き場.get("事務所"):
        try:
            マスタ["事務所"] = 置.タブを読む(口, 置き場["事務所"], 型の口.名("管理表"), "既定")
        except drive口.上限:
            raise
        except Exception as e:  # noqa: BLE001
            赤.append(f"{型の口.Driveの名('管理表') + '「既定」'} が読めない（{type(e).__name__}: {e}）")
    if "社員" not in マスタ and not 赤:
        赤.append(f"置き場: {型の口.タブの本(シート, '社員')} の 社員 が読めない（無い）")
    import 月次
    形 = 月次.台帳の形
    台帳 = {}
    if 置き場.get(台帳の名):
        # 締まった勤怠（人×月の印）も読む＝締めた人の日が替わった時、確定した勤怠へ書くこの道がその場で締めの印を当て直す
        from 月次 import 締めの関所
        台帳 = 出す口._台帳を読む(口, 置き場[台帳の名], (*形.日のタブ, *形.区間のタブ, 締めの関所.締めのタブ), 赤, [], 台帳の名)
    if 赤:
        raise _止める("／".join(赤))
    return {"タブ": マスタ, "今の台帳": 台帳, "社員": マスタ["社員"]}


def 元から当てる(口, 置き場: dict, 月: str, 元) -> tuple[int, dict]:
    """1 命令の頭（出口/出す.py --元）: 元〔確定した勤怠を作る の入力の JSON。手元の path か、月の 1_届いた物 の file の名〕に
    Drive の 共 と原本の在り処（月の 1_届いた物 の一覧＝窓が URL を書かない）を足して 1 回目（月次/口.py 確定した勤怠を作る）を回し、
    書く手順を台帳へ当てる（書く手順を当てる.当てる）。在る口を呼ぶだけ（計算は足さない）。返りは 当てる の (code, out)・読めない元は (2, 赤)。"""
    try:
        届 = 当てる口._月の物(口, 置き場, 月)[型の口.名("届いた物")]
        たち = 出す口._原本のfileたち(口, 届)
        p = Path(元)
        合う = [x for x in たち if x.get("name") == 元]
        if not p.is_file() and len(合う) != 1:
            raise _止める(f"{元!r} が手元の file にも {月} の {型の口.名('届いた物')} にも 1 つに決まらない（{len(合う)} 個）")
        本 = json.loads(p.read_text(encoding="utf-8") if p.is_file() else 口.ファイルを読む(合う[0]["id"]).decode("utf-8"))
        if 支給月の字.そろえる(str(本.get("支給月", "")), "中") != 月:
            raise _止める(f"元の 支給月 {本.get('支給月')!r} が {月} と違う")
        リンク = {**{x["name"]: 口.リンク(x["id"]) for x in たち}, **(本.get("原本のリンク") or {})}
        組んだ = 口の口.口たち["確定した勤怠を作る"]({**本, "原本のリンク": リンク, **_組む共を読む(口, 置き場, 月)})
    except (_止める, 当てる口._止める, 口の口.拒む, ValueError, KeyError) as e:
        return 2, {"当てた": [], "赤": [f"元: {e}"]}
    return 当てる口.当てる(口, 置き場, 組んだ, 支給月=月)
