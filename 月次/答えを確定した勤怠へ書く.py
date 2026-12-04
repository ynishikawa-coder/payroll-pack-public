#!/usr/bin/env python3
"""答えを確定した勤怠へ書く — 質問と回答の答えが返った後の 2 回目。1 回目（`python3 月次/口.py 確定した勤怠を作る`）が
月の 1_届いた物 へ置いた 組んだ原本 を読み、答えで変わった日を 3_確定した勤怠 へ書く 1 つの命令（窓が原本を手で組まない）。

使い方:
  python3 月次/答えを確定した勤怠へ書く.py --会社 <顧客ID> --支給年月 YYYYMM [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>]

- 読む物（Drive の上・どれも無ければ止めて名を挙げる＝仮の値で埋めない）:
  - 組んだ原本: 3_月ごと/<月>/1_届いた物/ の `組んだ原本_<会社>_<YYYY-MM>_<印>.json`（名は 型.json の 名の形 組んだ原本・
    名を組むのは 月次/口.py の `組んだ原本の名`・<印> は中身の印）。無ければ exit 2 で「1 回目を回し直してください」。
    1 回目を中身を変えて回し直すと別の名で 2 つ以上在る（古い方は消さない）。どれが今の原本かは人に選ばせず台帳で決める:
    候補ごとに組み直し、台帳の今の 読んだままの勤怠（1 回目が最後に書いた 1 次）を 1 行も書き換えない物が今の原本。
    それが 0 個（どれも台帳と合わない＝1 回目の書く手順が最後まで当たっていない）か、書く手順の違う物が 2 つ以上なら、
    名を挙げて exit 2 で止める（何も書かない）。
  - マスタ（社員を含む・管理表「既定」が在ればそれも）・台帳_<支給年> の 読んだままの勤怠／確定した勤怠 とその区間・質問と回答。
- 組むのは 月次/口.py の `確定した勤怠を作る`（1 回目と同じ口＝読んだままの 1 次と組んだ原本は同じ中身＝既に在る になる）。
  書くのは 月次/書く手順を当てる.py の `当てる`（行は消さない・同じ名で中身の違う物は上書きせず止める）。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
  stdout の JSON の訳から Drive の id の形は伏せる（`出口/出す.伏せる`）。
exit: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）／0＝書いた／2＝止めた（読む所・組む所で止めた時は何も書いていない）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 出口 import 出す as 出す口  # noqa: E402  台帳・質問と回答の読み方の正本
from 出口.出す import 伏せる  # noqa: E402  訳から id を伏せる正本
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
_空 = {"当てた": [], "残りの手順": [], "要確認": [], "まだ要確認": [], "止まった答え": [], "人の状態": {}, "知らせ": []}


class _止める(Exception):
    """読む所・組む所で止めた（何も書いていない）。訳は人に見せる字。"""


def _組んだ原本たちを読む(口, 置き場: dict, 支給月: str, *, 無くてよい: bool = False) -> list[tuple[str, dict]]:
    """月の 1_届いた物 の組んだ原本を全部読んで (名, 本) の並び（名の順）。0 個・読めない・形の崩れは止める
    （無くてよい＝真なら 0 個は空の並び）。"""
    try:
        月の物 = 当てる口._月の物(口, 置き場, 支給月)   # 月のフォルダの引き方の正本（書く側と同じ）
    except 当てる口._止める as e:
        raise _止める(str(e)) from None
    会社 = 置き場.get("会社", "")
    届いた物 = 型の口.名(型の口.名の形("組んだ原本")["置き場"][1])
    候補 = sorted((c for c in 口.子を並べる(月の物[届いた物]) if 口の口.組んだ原本の名か(c.get("name"), 会社, 支給月)),
                key=lambda c: c["name"])
    if not 候補 and 無くてよい:
        return []
    if not 候補:
        raise _止める(f"{支給月} の {届いた物} に 組んだ原本_{会社}_{支給月}_<印>.json が無い"
                    "＝1 回目（python3 月次/口.py 確定した勤怠を作る）を回し直してください")
    たち = []
    for x in 候補:
        名 = x["name"]
        try:
            本 = json.loads(口.ファイルを読む(x["id"]).decode("utf-8"))
        except drive口.Googleの物は読めない as e:   # ValueError の一種＝下の JSON の崩れより先に受ける
            raise _止める(f"{名}: {drive口.Googleの物は読めない.わけ(e.mime)}＝1 回目を回し直して組んだ原本を作り直し、"
                        f"Google の物は {届いた物} から外してください") from None
        except (UnicodeDecodeError, ValueError) as e:
            raise _止める(f"{名}: JSON として読めない（{e}）＝1 回目を回し直してください") from None
        欠け = [k for k in 口の口.組んだ原本の鍵 if not isinstance(本, dict) or k not in 本]
        if 欠け:
            raise _止める(f"{名}: {'・'.join(欠け)} が無い＝1 回目を回し直してください")
        if 支給月の字.そろえる(本["支給月"], "中") != 支給月 or _社字(本["会社名"]) != _社字(置き場.get("会社", "")):
            raise _止める(f"{名}: 中の 支給月 {本['支給月']!r}・会社名 {本['会社名']!r} が --支給年月・--会社 と違う")
        たち.append((名, 本))
    return たち


def 印字の合計(口, 置き場: dict, 支給月: str) -> dict | None:
    """その会社×支給月の 1_届いた物 の組んだ原本のうち、2 回目（書く）が今の原本と選ぶ物（`_今の原本で組む`）から、原本に
    印字された合計 {NO: {項目: 値}} を読む（月を回す の 印字の合計 へ渡す口＝出口/出す.py はこれを読んで渡すだけ）。
    原本を直して 1 回目を回し直した古い組んだ原本は読まない（違う値でも止めない・古い値を今の値にしない）。
    組んだ原本が無い・選んだ原本が持たない月は None（照らしは 原本の時間 の日の和で効く）。読めない・形の崩れ・
    今の原本が決まらない（2 回目が止まる時）・今の原本と合う物が 2 つ以上で印字の合計が違うは止める（ValueError の訳）。"""
    月 = 支給月の字.そろえる(支給月, "中")
    if not 月:
        raise ValueError(f"支給月: {支給月!r} が YYYY-MM でない")
    try:
        元 = _組む元を読む(口, 置き場, 月, 無くてよい=True)
        if 元 is None:
            return None
        _, 合う本たち = _今の原本で組む(*元, 月)
        return 口の口.印字の合計を読む(合う本たち)
    except (_止める, 口の口.拒む) as e:
        raise ValueError(f"印字の合計: {e}") from None


def _今の原本で組む(たち: list[tuple[str, dict]], 共: dict, 支給月: str) -> tuple[dict, list[dict]]:
    """組んだ原本の候補ごとに 確定した勤怠を作る で組み、台帳の今の 読んだままの勤怠（1 次の日と区間）へ 1 つも書く手順を出さない
    物＝今の原本で組んだ物と、合った組んだ原本の本たちを返す（人に選ばせない＝古い原本で台帳を戻す道を開けない）。
    合う物が 0 個か、合う物の書く手順〔組んだ原本を置く手順を除く〕が違えば止める。"""
    import 月次
    一次 = set(月次.台帳の形.日のタブ[:1]) | set(月次.台帳の形.区間のタブ[:1])
    合う, 合わない = [], []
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
    return 合う[0][1], [x[3] for x in 合う]


def _組む元を読む(口, 置き場: dict, 月: str, *, 無くてよい: bool = False) -> tuple[list[tuple[str, dict]], dict] | None:
    """2 回目が今の原本を選ぶ元: (組んだ原本たち, 共〔マスタ・台帳の今・質問と回答・顧客ID〕)。書く と 印字の合計 が同じ
    1 か所で読む（今の原本の選び方を 2 つに分けない）。読めない・足りない物は止める（_止める）。無くてよい＝真で組んだ原本が
    0 個なら None。"""
    from drive口 import 置き場 as 置
    たち = _組んだ原本たちを読む(口, 置き場, 月, 無くてよい=無くてよい)
    if not たち:
        return None
    台帳の名 = 型の口.台帳の名(int(月[:4]))
    for 名, 本 in たち:
        if 本["台帳の名"] != 台帳の名:
            raise _止める(f"{名}: 組んだ原本の 台帳の名 {本['台帳の名']!r} が {月} の台帳 {台帳の名} と違う")
    赤: list[str] = []
    if not 置き場.get(台帳の名):
        赤.append(f"置き場: 会社の置き場に {台帳の名} が無い")
    if not 置き場.get("質問と回答"):
        赤.append(f"置き場: 事務所の根 に {型の口.名('質問と回答')} が無い")
    if not str(置き場.get("顧客ID") or "").strip():
        赤.append("置き場: 顧客ID が無い（この会社の問いの答えだけを当てる）")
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
        台帳 = 出す口._台帳を読む(口, 置き場[台帳の名], (*形.日のタブ, *形.区間のタブ), 赤, [], 台帳の名)
    表 = 出す口._質問と回答を読む(口, 置き場, 赤) if 置き場.get("質問と回答") else None
    if 赤:
        raise _止める("／".join(赤))
    return たち, {"タブ": マスタ, "今の台帳": 台帳, "社員": マスタ["社員"], "質問と回答": 表, "顧客ID": 置き場["顧客ID"]}


def 書く(口, 置き場: dict, 支給月: str, *, 今日: str | None = None) -> tuple[int, dict]:
    """会社の置き場（drive口/置き場.会社の置き場 の戻り）と支給月 → (code, {当てた, 残りの手順, まだ要確認, 止まった答え,
    人の状態, 知らせ, 赤})。"""
    def 止める(赤):
        return 2, {**_空, "赤": 伏せる(赤 if isinstance(赤, list) else [赤])}

    月 = 支給月の字.そろえる(支給月, "中")
    if not 月:
        return 止める(f"支給月: {支給月!r} が YYYY-MM でない")
    try:
        組んだ, _ = _今の原本で組む(*_組む元を読む(口, 置き場, 月), 月)
    except (_止める, drive口.上限) as e:
        return 止める(str(e))
    手順 = 組んだ.get("書く手順") or []   # タブの名は 当てる が 1 か所で結ぶ
    code, out = 当てる口.当てる(口, 置き場, {**組んだ, "書く手順": 手順}, 支給月=月)
    返り = {"赤": [], **out, **{k: 組んだ.get(k, v) for k, v in _空.items() if k not in out}}
    期待 = 組んだ.get("期待する勤怠") or []
    if code == 0 and not out.get("赤") and 期待:
        照口 = _読み込む("月次_反映済みを照らす", ここ / "反映済みを照らす.py")
        日 = 今日 or datetime.now(timezone(timedelta(hours=9))).date().isoformat()
        try:
            c, 照 = 照口.照らして当てる(口, 置き場, 日, 期待する勤怠=期待,
                                   確認範囲=[s for x in 期待 for s in x["確認範囲"]], 支給月=月)
        except (Exception, KeyboardInterrupt) as e:
            from 月次 import 月の表 as 月表
            return 2, {**返り, "結果保存": "完了", "回答の読戻し": "未完了",
                "保存した日の回答": 月表.日の回答の再開入力(置き場, 月, "月", 期待),
                "赤": 伏せる([f"確定した勤怠は保存済み・回答の読戻しが中断した: {type(e).__name__}: {e}"]),
                "再開": "月次/反映済みを照らす.py --保存した日の回答（返したJSONを標準入力。勤怠を生成し直さない）"}
        当てた = [*返り.get("当てた", []), *照.get("当てた", [])]
        返り.update({**照, "当てた": 当てた})
        if c or 照.get("赤"):
            返り.setdefault("回答の読戻し", "未完了")
            if not (返り.get("保存した根拠") or 返り.get("保存した日の回答")):
                from 月次 import 月の表 as 月表
                返り["保存した日の回答"] = 月表.日の回答の再開入力(置き場, 月, "月", 期待)
                返り.setdefault("再開", "月次/反映済みを照らす.py --保存した日の回答"
                           "（返したJSONを標準入力。勤怠を生成し直さない）")
            if 返り.get("残りの手順") and 返り.get("保存した日の回答"):
                返り["再開"] = "月次/反映済みを照らす.py --保存した日の回答（返したJSONを標準入力。残りの済印だけ読み合わせて保存）"
            return c or 2, {**返り, "赤": 照.get("赤") or ["確定した勤怠の読戻しが終わっていない"]}
    return code, 返り


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="答えが返った後、組んだ原本と質問と回答から 3_確定した勤怠 を書く（2 回目）")
    ap.add_argument("--会社", required=True)
    from 月次 import 月の表 as _月の表
    _月の表.支給年月の引数(ap)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)
    from 芯 import 支給月の字 as _字

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code
    try:
        a.支給月 = _字.そろえる(_月の表.引数の支給年月(a.支給年月), "中")   # 中の字 YYYY-MM（書く口が読む字）
    except Exception as e:  # noqa: BLE001 — 読めない月の字
        return 出す(2, {**_空, "赤": [f"形: {e}"]})

    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {**_空, "赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {**_空, "赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*書く(口, 置き場, a.支給月))
    except Exception as e:  # noqa: BLE001  読む所の誤り（Drive の HttpError など）＝訳の id を伏せる
        return 出す(2, {**_空, "赤": 伏せる([f"Drive を読む所で止まった: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
