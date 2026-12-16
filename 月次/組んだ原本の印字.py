"""組んだ原本の印字 — 照らしの元（原本に印字された合計・日付の無い要確認）を読む口（`出口/出す.py` が
月を回す の 印字の合計・日付の無い要確認 へ渡す）。

印字の合計と日付の無い要確認は、LLM が年の台帳のタブへ流し込みで書いた行が正。行が無い月だけ、前に置いた
`組んだ原本_<会社>_<YYYY-MM>_<印>.json`（1_届いた物）を読む。新しくはファイルを作らない。
この file に残すのは 出口/出す.py が呼ぶ `照らしの元`（と前からの包み `印字の合計`）・`元から当てる`（1 命令 `--元` の頭）とその部品だけ（命令ではない）。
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


def _一番新しい組んだ原本を読む(口, 置き場: dict, 支給月: str) -> dict | None:
    """月の 1_届いた物 の組んだ原本のうち Drive で一番新しく作られた 1 本（＝最後に回した 1 回目）を読んで本を返す
    （作った時が同じなら名の字の順の後）。候補 0 個は None。その 1 本が読めない・中が違う（支給月・会社名・台帳の名）・
    鍵が欠ければ古い物へ落ちず止める（_止める）。古い組んだ原本は読まない・消さない。"""
    try:
        月の物 = 当てる口._月の物(口, 置き場, 支給月)   # 月のフォルダの引き方の正本（書く側と同じ）
    except 当てる口._止める as e:
        raise _止める(str(e)) from None
    会社 = 置き場.get("会社", "")
    届いた物 = 型の口.名(型の口.名の形("組んだ原本")["置き場"][1])
    候補 = [c for c in 口.子を並べる(月の物[届いた物]) if 口の口.組んだ原本の名か(c.get("name"), 会社, 支給月)]
    if not 候補:
        return None
    x = max(候補, key=lambda c: (c.get("createdTime") or "", c["name"]))
    名 = x["name"]
    台帳の名 = 型の口.台帳の名(int(支給月[:4]))
    try:
        本 = json.loads(口.ファイルを読む(x["id"]).decode("utf-8"))
    except drive口.Googleの物は読めない as e:   # ValueError の一種＝下の JSON の崩れより先に受ける
        raise _止める(f"一番新しい組んだ原本 {名} が読めない（{drive口.Googleの物は読めない.わけ(e.mime)}）") from None
    except (UnicodeDecodeError, ValueError) as e:
        raise _止める(f"一番新しい組んだ原本 {名} が JSON として読めない（{e}）") from None
    欠け = [k for k in 口の口.組んだ原本の鍵 if not isinstance(本, dict) or k not in 本]
    if 欠け:
        raise _止める(f"一番新しい組んだ原本 {名} に {'・'.join(欠け)} が無い")
    if (支給月の字.そろえる(本["支給月"], "中"), _社字(本["会社名"]), 本["台帳の名"]) != (支給月, _社字(会社), 台帳の名):
        raise _止める(f"一番新しい組んだ原本 {名} の中の 支給月・会社名・台帳の名 {本['支給月']!r}・{本['会社名']!r}・"
                    f"{本['台帳の名']!r} が {支給月}・{会社}・{台帳の名} と違う")
    return 本


def _シートの照らし(口, 置き場: dict, 月: str) -> dict | None:
    """年の台帳の 印字の合計・日付の無い要確認 の、その会社×支給月の行。タブが両方無いか、行が 0 なら None（前のファイルへ落とす）。"""
    import 月次
    形 = 月次.台帳の形
    年 = int(月[:4])
    sid = 置き場.get(型の口.台帳の名(年))
    if not sid:
        return None
    在る = 口.タブを並べる(sid)
    読んだ = {}
    for 役 in ("印字の合計", "日付の無い要確認"):
        名 = 形.在るタブの名(役, 在る)
        if 名 not in 在る:
            読んだ[役] = None
            continue
        読んだ[役] = 形.外した行を除く(口.表を読む(sid, drive口.範囲(名)))
    if 読んだ["印字の合計"] is None and 読んだ["日付の無い要確認"] is None:
        return None
    会社たち = [置き場.get("会社") or "", 置き場.get("顧客ID") or ""]

    def 月の行(表):
        if 表 is None:
            return []
        return [r for r in 形.行たち(表)
                if 支給月の字.同じ月か(r.get("支給月"), 月)
                and any(_社字(r.get("会社")) == _社字(c) for c in 会社たち if c)]

    印字の行, 日付の行 = 月の行(読んだ["印字の合計"]), 月の行(読んだ["日付の無い要確認"])
    if not 印字の行 and not 日付の行:
        return None
    印字: dict = {}
    for r in 印字の行:
        NO, 項目 = str(r.get("NO") or "").strip(), str(r.get("項目") or "").strip()
        値 = r.get("値")
        if NO and 項目 and str(値 or "").strip():
            印字.setdefault(NO, {})[項目] = str(値).strip() if not isinstance(値, (int, float)) else 値
    日付 = [{"NO": str(r.get("NO") or "").strip(), "理由": str(r.get("理由") or "").strip()}
          for r in 日付の行 if str(r.get("NO") or "").strip() and str(r.get("理由") or "").strip()]
    return {"印字の合計": 印字 or None, "日付の無い要確認": 日付}


def 照らしの元(口, 置き場: dict, 支給月: str, 知らせ: list | None = None) -> dict:
    """その会社×支給月の照らしの元を読む（月を回す へ渡す口＝出口/出す.py はこれを読んで渡すだけ）。返りは
    {"印字の合計": {NO: {項目: 値}} | None, "日付の無い要確認": [{NO, 理由}]}。
    先に年の台帳の行（LLM の流し込み）を見る。行が無い月だけ、1_届いた物 の一番新しい組んだ原本を読む。
    - 印字の合計: 勤怠の照らし が確定した勤怠の合計と照らす。持たない月は None。
    - 日付の無い要確認: 日に結べない問い。開いている人は 2 次の行の有無に関係なく 月を回す が止める。
      持たない月は []。
    古い組んだ原本は読まない・消さない。その 1 本が読めない・中が違う・形が崩れていれば古い物へ落ちず止める。"""
    月 = 支給月の字.そろえる(支給月, "中")
    if not 月:
        raise ValueError(f"支給月: {支給月!r} が YYYY-MM でない")
    try:
        シート = _シートの照らし(口, 置き場, 月)
        if シート is not None:
            return {"印字の合計": None if シート["印字の合計"] is None else 口の口.印字の合計の形(シート["印字の合計"]),
                    "日付の無い要確認": 口の口.日付の無い要確認の形(シート["日付の無い要確認"])}
        本 = _一番新しい組んだ原本を読む(口, 置き場, 月)
        if 本 is None:
            return {"印字の合計": None, "日付の無い要確認": []}
        v = 本.get("印字の合計")
        w = 本.get("日付の無い要確認")
        return {"印字の合計": None if v is None else 口の口.印字の合計の形(v),
                "日付の無い要確認": [] if w is None else 口の口.日付の無い要確認の形(w)}
    except (_止める, 口の口.拒む) as e:
        raise ValueError(f"照らしの元: {e}") from None


def 印字の合計(口, 置き場: dict, 支給月: str, 知らせ: list | None = None) -> dict | None:
    """照らしの元 の 印字の合計 だけを返す（前からの名を残す包み）。"""
    return 照らしの元(口, 置き場, 支給月, 知らせ)["印字の合計"]


def _組む共を読む(口, 置き場: dict, 月: str) -> dict:
    """元から当てる が組むのに要る 共〔マスタ・台帳の今〔日・区間・締まった勤怠〕・社員〕を Drive から読む。読めない・足りない物は止める（_止める）。"""
    台帳の名 = 型の口.台帳の名(int(月[:4]))
    赤: list[str] = []
    if not 置き場.get(台帳の名):
        赤.append(f"置き場: 会社の置き場に {台帳の名} が無い")
    シート = 型の口.名("マスタ")
    マスタ = 出す口.マスタのタブを読む(口, 置き場, 赤)   # 月を回す と同じ 1 本（読めないタブは赤）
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


def _並びにする(本: dict, リンク: dict | None = None) -> list:
    """前の 1 回目の JSON（4 表・印字の合計・日付の無い要確認）→ 流し込みの並び。支給月は殻の字にする。

    原本のリンクは埋めない（写しは LLM が書く。空は検品が書き直してを返す）。リンクは受けても使わない。"""
    del リンク
    import 月次
    形 = 月次.台帳の形
    並び = []
    for タブ in 口の口.勤怠の行の鍵:
        for r in 形.行たち(本.get(タブ) or ()):
            行 = {k: v for k, v in r.items() if not str(k).startswith("_")}
            月 = 支給月の字.殻の字へ(行.get("支給月"))
            if 月:
                行["支給月"] = 月
            並び.append({"タブ": タブ, "行": 行})
    殻 = 支給月の字.殻の字へ(本.get("支給月"))
    会社 = 本.get("会社名")
    印字 = 本.get("印字の合計")
    if isinstance(印字, dict):
        for NO, 項目たち in 印字.items():
            if not isinstance(項目たち, dict):
                continue
            for 項目, 値 in 項目たち.items():
                並び.append({"タブ": "印字の合計", "行": {
                    "会社": 会社, "支給月": 殻, "NO": NO, "項目": 項目, "値": "" if 値 is None else str(値)}})
    for q in 本.get("日付の無い要確認") or ():
        if isinstance(q, dict):
            並び.append({"タブ": "日付の無い要確認", "行": {
                "会社": 会社, "支給月": 殻, "NO": q.get("NO", ""), "理由": q.get("理由", "")}})
    return 並び


def 先へ進める(code: int, out: dict) -> tuple[int, dict]:
    """--元 が締めと計算へ進んでよいか。

    書き直して（検品の不合格）も、検品が走らなかったも、この先へは進めない（終わりの値 2・赤に訳）。
    流し込んだは消さない。書いたものは残り、失敗扱いにはしない。流し込み命令そのものの終わりの値は変えない。"""
    赤 = [*(out.get("赤") or [])]
    if out.get("書き直して"):
        赤.extend(r.get("書き直して") for r in out["書き直して"] if isinstance(r, dict) and r.get("書き直して"))
    走らない = str(out.get("検品が走らなかった") or "").strip()
    if 走らない:
        赤.append(走らない)
    if out.get("書き直して") or 走らない:
        return 2, {**out, "赤": 赤}
    return code, out


def 元から当てる(口, 置き場: dict, 月: str, 元) -> tuple[int, dict]:
    """1 命令の頭（出口/出す.py --元）: 元の JSON（4 表。手元の path か、月の 1_届いた物 の file の名）を並びにして流し込む。
    書き直してが残る時と、検品が走らなかった時は、締めと計算へ進まず赤で終える（書いたものは残す）。"""
    from 月次 import 流し込む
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
        並び = _並びにする(本)
        code, out = 流し込む.実行(口, 置き場, 並び)
    except (_止める, 当てる口._止める, 口の口.拒む, ValueError, KeyError) as e:
        return 2, {"当てた": [], "赤": [f"元: {e}"]}
    return 先へ進める(code, out)
