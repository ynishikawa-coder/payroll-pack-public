#!/usr/bin/env python3
"""答えの書き戻しを当てる — 質問と回答「3_振り分け」のまだ済でない行（書き起こした決まり・答え）を、反映先が名指す
マスタ・台帳・決まりの md へ書く 1 つの命令（殻が Drive の口を手で打たない・入力の JSON を手で組まない）。

使い方:
  python3 月次/答えの書き戻しを当てる.py --会社 <顧客ID> --支給年月 YYYYMM [--回 月|賞与] [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON]
                                       [--代理の人の変数名 <変数名>] [--今日 YYYY-MM-DD]

- 書く手順を組むのは `月次/答えの書き戻し.py` の `振り分けの書き戻し`（正本＝ここで書き方を写さない）。ここは
  ① Drive から 質問と回答（問い・答え・振り分け）・マスタ・会社の 1_決まり の md・台帳_<支給年> を読む ② その口に渡す
  ③ 赤が無ければ返った手順を `月次/書く手順を当てる.py` の `当てる` で当てる（md は `決まりのmdを書き換える` へ回る）
  ④ 書いた後、`月次/反映済みを照らす.py` の門で照らし、合った行だけ 反映済み=済 を書く、だけをする。
- 月の表: 入る前に段の関所の ③回答 を通り（②質問 まで済んでいない＝何も書かない・前の形で済み＝飛ばす）、止まらずに終われば
  ③回答 の 済んだ日 を書く（書く行が 0・開いたままの問いが在っても書く＝③ は書き戻しを回した事・答えの無い人は計算で止まる）。
- 全部か無しか: 書けない行が 1 つでも在れば何も書かず、行ごとの訳（問いの鍵・反映先・なぜ書けないか）を 赤 に並べて 2 で止める。
- 反映先が 台帳/確定した勤怠（日の問い）の行は ここでは書かない（`答えを確定した勤怠へ書く.py` の道）＝赤で止める。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
  stdout の訳から Drive の id の形は伏せる。消す道は持たない（行を消す手順は 書く手順を当てる が止める）。
exit: 64＝使い方の誤り（知らない旗・要る引数が無い＝人に聞かず命令を直す）／0＝書いた（か書く行が無い）／2＝止めた（読む所・組む所で止めた時は何も書いていない）。
"""
from __future__ import annotations

import datetime as _dt
import importlib.util
import json
import os
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402  (使い方の誤りは終わりの値 64)

import drive口  # noqa: E402
from 初期設定 import 型の口  # noqa: E402
from 初期設定 import 質問と回答 as qa  # noqa: E402
from 芯.字 import 会社の照らし字 as _社字  # noqa: E402
from 出口.出す import 伏せる  # noqa: E402


def _読み込む(名: str, path: Path):
    if 名 in sys.modules:
        return sys.modules[名]
    spec = importlib.util.spec_from_file_location(名, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[名] = m
    spec.loader.exec_module(m)
    return m


書き戻し = _読み込む("月次_答えの書き戻し", ここ / "答えの書き戻し.py")
当てる口 = _読み込む("月次_書く手順を当てる", ここ / "書く手順を当てる.py")
照らす口 = _読み込む("月次_反映済みを照らす", ここ / "反映済みを照らす.py")
_日本 = _dt.timezone(_dt.timedelta(hours=9))
_止める = 照らす口._止める


def マスタを読む(口, 置き場: dict) -> dict[str, list[list[str]]]:
    """マスタの型のタブを全部（変更の記録の本も）Drive から読む → {型のタブの名（会社・支給控除の項目 …）: 格子}。
    本ごとに 1 回で読む。置き場に本が無ければ _止める（推して読まない）。在らないタブは渡さない。"""
    マスタ = 型の口.名("マスタ")
    本ごと: dict[str, dict[str, str]] = {}   # 本の名 → {Drive のタブの名: 型のタブの名}
    for t in 型の口.シートの型("マスタ")["タブ"]:
        本ごと.setdefault(型の口.タブの本(マスタ, t["タブ"]), {})[型の口.タブの名(マスタ, t["タブ"])] = t["タブ"]
    out = {}
    for 本, 名たち in 本ごと.items():
        if not 置き場.get(本):
            raise _止める(f"置き場: 事務所の根 に {本} が無い")
        for d, g in 照らす口._読む(口, 置き場[本], list(名たち)).items():
            out[名たち[d]] = g
    return out


def 読んで組む(口, 置き場: dict, 支給月: str, 今日: str) -> dict:
    """Drive から書き戻しの口の入力を読み、`振り分けの書き戻し` の返り {手順, 書いた, 開いたまま, 赤} を返す（書かない）。"""
    顧客ID = 置き場.get("顧客ID", "")
    名 = qa.ファイル()
    if not 置き場.get(名):
        raise _止める(f"置き場: 事務所の根 に {名} が無い")
    格子 = 照らす口._読む(口, 置き場[名], [qa.Driveのタブ(t) for t in ("問い", "答え", "振り分け")])
    try:
        表 = qa.読む(格子)
    except ValueError as e:
        raise _止める(f"{名}: {e}") from e
    振り分けたち = [f for f in 表.振り分けたち if _社字(f.顧客ID) == _社字(顧客ID) and not f.反映済み]
    if not 振り分けたち:
        return {"手順": [], "書いた": [], "開いたまま": [], "赤": []}

    マスタ = マスタを読む(口, 置き場)

    md: dict[str, str] = {}
    for f in 振り分けたち:
        先 = (f.反映先 or "").strip()
        if 先.endswith(".md") or ".md#" in 先:
            m = 照らす口._md_の名(先)
            if m and m not in md:
                md[m] = 照らす口._md_を読む(口, 置き場, m)

    台帳, 台帳の名 = None, ""
    if any((f.反映先 or "").strip().startswith("台帳/") for f in 振り分けたち):
        台帳の名 = 型の口.名("台帳").replace("<支給年>", 支給月[:4])
        if not 置き場.get(台帳の名):
            raise _止める(f"置き場: 会社の置き場に {台帳の名} が無い")
        台帳 = 照らす口._読む(口, 置き場[台帳の名], list(口.タブを並べる(置き場[台帳の名])))

    return 書き戻し.振り分けの書き戻し(
        振り分けたち, 顧客ID, 支給月, 今日=今日, マスタ=マスタ, md=md, 台帳=台帳, 台帳の名=台帳の名,
        会社名=置き場.get("会社", ""), 答えたち=表.答えたち, 問いたち=表.問いたち)


def 書き戻して当てる(口, 置き場: dict, 支給月: str, 今日: str) -> tuple[int, dict]:
    """会社の置き場 → (code, {書いた, 開いたまま, 当てた, 済にする, 合わない, 赤})。赤が在れば何も書かない。"""
    空 = {"書いた": [], "開いたまま": [], "当てた": [], "済にする": [], "合わない": []}
    for 字, 形 in ((今日, "YYYY-MM-DD"), (支給月 + "-01", "YYYY-MM")):
        try:
            _dt.date.fromisoformat(字)
        except ValueError:
            return 2, {**空, "赤": [f"{形} でない: {字}"]}
    try:
        組んだ = 読んで組む(口, 置き場, 支給月, 今日)
    except (_止める, 書き戻し.書き戻しの誤り, drive口.上限) as e:
        return 2, {**空, "赤": 伏せる([str(e)])}
    基 = {**空, "書いた": 組んだ["書いた"], "開いたまま": 組んだ["開いたまま"]}
    if 組んだ.get("確かめる問い"):
        基["確かめる問い"] = 組んだ["確かめる問い"]
    if 組んだ["赤"]:   # 全部か無しか＝1 行でも書けなければ何も書かず、訳を全部出して止める
        return 2, {**基, "赤": 伏せる(組んだ["赤"])}
    if not 組んだ["手順"] and not 組んだ["書いた"]:
        return 0, {**基, "赤": []}
    if 組んだ["手順"]:   # 手順が空＝反映先に既に同じ値が在る（書かずに照らして済にするだけ）
        code, out = 当てる口.当てる(口, 置き場, {"書く手順": 組んだ["手順"]})
        基["当てた"] = out.get("当てた", [])
        if code != 0 or out.get("赤"):
            return code or 2, {**基, **out}
    c2, 照 = 照らす口.照らして当てる(口, 置き場, 今日)   # 書いた行を実物と照らして 済 にする（照らしの正本は門の側）
    return c2, {**基, "済にする": 照.get("済にする", []), "合わない": 照.get("合わない", []), "赤": 照.get("赤", [])}


def 段まで当てる(口, 置き場: dict, 支給月: str, 今日: str, 回: str = "月") -> tuple[int, dict]:
    """段の関所（③回答）を通ってから 書き戻して当てる を回し、止まらず・合わない 行も残らずに終われば 月の表の ③回答 の 済んだ日 を書く
    （合わない が残る時は書かず、返りの 月の表 に 書かなかった の訳）。"""
    from 月次 import 段の関所 as 関, 月の表 as 月
    try:
        関.入る(口, 置き場, 支給月, 回, "3")
    except 関.飛ばした as e:   # 前の形で済み の月＝何も書かずに終える（赤でない）
        return 0, {"飛ばした": str(e)}
    except (関.止めた, 月.表.拒む) as e:
        return 2, {"赤": 伏せる([str(e)])}
    code, out = 書き戻して当てる(口, 置き場, 支給月, 今日)
    if code == 0 and not out.get("赤") and out.get("合わない"):   # 反映先と合わない行が残る＝③ は済んでいない（書かない）
        out["月の表"] = {"書かなかった": f"{月.表.段たち[2]}: 合わない行が {len(out['合わない'])} 残る（直してから回し直すと書く）"}
    elif code == 0 and not out.get("赤"):
        try:
            out["月の表"] = {"済んだ日": 月.表.段たち[2], "書いた": len(月.済んだ日を書く(口, 置き場, 支給月, 回, 月.表.段たち[2]))}
        except Exception as e:  # noqa: BLE001  書けない＝書き戻しは戻さない・赤で返す（もう一度回すと埋まる）
            return 2, {**out, "赤": 伏せる([f"月の表: {type(e).__name__}: {e}"])}
    return code, out


def main(argv: list[str] | None = None) -> int:
    ap = 口の引数.引数の読み(description="質問と回答 の振り分け（決まり・答え）を反映先のマスタ・台帳・md へ書き、照らして済にする")
    ap.add_argument("--会社", required=True)
    from 月次 import 月の表 as _月の表
    _月の表.支給年月の引数(ap)   # 効く月が空の行に効かせる支給月（6 桁の YYYYMM）
    ap.add_argument("--回", default="月", help="月の表の回（月|賞与・既定 月）")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    ap.add_argument("--今日", help="記録に書く日（YYYY-MM-DD・無ければ日本時間の今日）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    from 芯 import 支給月の字 as _字
    try:
        支給月 = _字.そろえる(_月の表.引数の支給年月(a.支給年月), "中")   # 中の字 YYYY-MM（書き戻しの口が読む字）
    except Exception as e:  # noqa: BLE001 — 読めない月の字
        return 出す(2, {"赤": [f"形: {e}"]})
    今日 = a.今日 or _dt.datetime.now(_日本).date().isoformat()
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 出す(2, {"赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]})
    try:
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        置き場 = 置.会社の置き場(口, 根, a.会社)
    except Exception as e:  # noqa: BLE001  開けない・置き場が引けない＝何も書かない
        return 出す(2, {"赤": 伏せる([f"Drive: {type(e).__name__}: {e}"])})
    try:
        return 出す(*段まで当てる(口, 置き場, 支給月, 今日, a.回))
    except Exception as e:  # noqa: BLE001  読む所の誤り＝訳の id を伏せる
        return 出す(2, {"赤": 伏せる([f"Drive を読む所で止まった: {type(e).__name__}: {e}"])})


if __name__ == "__main__":
    sys.exit(main())
