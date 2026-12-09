#!/usr/bin/env python3
"""月の表の共通更新口。会社×支給年月×回について、口が書いた物（工程の事実・変更・失敗）だけで9工程を決める。

業務の結果保存・再開記録・管理表保存と読戻しを区別する。書いていない工程の欄は他の段の根拠を読み直して評価し直さない。
同期だけで給与計算・勤怠の締め・成果物生成は行わない。成果物を作っただけで最終納品を記録しない。
工程の欄は、その工程を終えた口が終えたその場で `工程を書く` を呼んで書く（自分の工程の事実だけを渡す）。
人が止める・外す 止まり は `止まりを書く`（月次/段の関所.py）だけが書く。
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import os
import re
import sys
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根の場所 = Path(__file__).resolve().parents[1]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

from 管理表 import 管理表 as 表  # noqa: E402
from 芯 import 支給月の字  # noqa: E402
from 芯.字 import 同じ会社か  # noqa: E402

回の名 = {"給与": "月", "月": "月", "賞与": "賞与"}


def _版の番号(名) -> int:
    """出した物の名（`..._v<n>`・拡張子つきも）の版の番号。読めなければ -1（この file の中の読みはここ 1 つ。
    出口/名と版.py の読みは Drive の形の契約＝形を変えない直しでは足さない）。"""
    m = re.search(r"_v(\d+)(?:\.[^.]+)?$", str(名 or ""))
    return int(m.group(1)) if m else -1


def 支給年月(v) -> str:
    """命令の支給月（6 桁・`YYYY-MM`・`YYYY.MM支給` の読める字）→ 6 桁の YYYYMM。読めない字は 拒む。"""
    x = 支給月の字.読む(v)
    if x is None:
        raise 表.拒む(f"支給年月 {v!r} が読めない（6 桁の YYYYMM で渡す・例 202611）")
    return 支給月の字.字にする(*x, "年月")


class _前の名の字(str):
    """前の名 `--支給月` で渡された字の印（引数の支給年月 が止める）。"""


class _前の名(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, _前の名の字(values))


def 支給年月の引数(ap, *, required: bool = True, help: str = "") -> None:
    """命令の月の引数の 1 か所: `--支給年月`（6 桁の YYYYMM）。前の名 `--支給月` は受けて印を付け、`引数の支給年月` が正しい形を見せて止める。
    字は呼ぶ側が `引数の支給年月`（6 桁だけ・前の名と前の字 YYYY-MM・YYYY.MM支給 は 拒む）で読み、命令の終わりの値と赤で止める
    （argparse で止めると命令の赤の形が崩れる）。月の引数を持つ命令はここを通す。"""
    g = ap.add_mutually_exclusive_group(required=required)
    g.add_argument("--支給年月", dest="支給年月", help=help or "6 桁の YYYYMM（例 202611）")
    g.add_argument("--支給月", dest="支給年月", action=_前の名, help=argparse.SUPPRESS)


def 引数の支給年月(v) -> str:
    """命令の引数の月 → 6 桁の YYYYMM。6 桁の YYYYMM だけ通し、前の名 `--支給月`・前の字（YYYY-MM・YYYY.MM支給）は正しい形を見せて 拒む。"""
    if isinstance(v, _前の名の字):
        raise 表.拒む(f"前の名 --支給月 は止めた。--支給年月 YYYYMM（例 202611）で渡す（渡した字 {str(v)!r}）")
    if not re.fullmatch(r"\d{6}", str(v or "").strip()):
        raise 表.拒む(f"--支給年月 は 6 桁の YYYYMM（例 202611）で渡す（渡した字 {v!r}・前の字 YYYY-MM・YYYY.MM支給 は止めた）")
    return 支給年月(str(v).strip())


def 回(v) -> str:
    return 表.回(回の名.get(str(v or "").strip(), v))


def 今日() -> str:
    return datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y%m%d")


def _置き場の入力(置き場: dict, 今の値: list) -> dict:
    return {"今の値": 今の値, "会社の一覧": 置き場.get("会社の一覧の格子"), "受け持つ組": str(置き場.get("組") or ""),
            表.顧客ID: str(置き場.get("顧客ID") or "").strip()}


def _読む(口, 置き場: dict) -> list:
    from 出口 import 出す as 出
    return 出._管理表を読む(口, 置き場, 表.月の表)


def 行を読む(口, 置き場: dict, 支給年月の字, 回の字) -> dict | None:
    """月の表のこの会社（置き場の顧客ID）×支給年月×回 の行（無ければ None）。"""
    今の値 = _読む(口, 置き場)
    鍵 = {表.顧客ID: str(置き場.get("顧客ID") or "").strip(), "支給年月": 支給年月(支給年月の字), "回": 回(回の字)}
    行たち = 表.行の辞書(表.月の表, 今の値)
    i = 表._探す(表.月の表, 行たち, 鍵)
    return None if i is None else 行たち[i]


def _当てる(口, 置き場: dict, 手順: list) -> list:
    if 手順:
        from 出口 import 出す as 出
        出.管理表へ当てる(口, 置き場[出._管理表の鍵()], 手順)
    return 手順


def 止まりを書く(口, 置き場: dict, 支給年月の字, 回の字, 止まり: str, 訳: str = "", *, 今日の字: str | None = None) -> list:
    """月の表の 止まり・止まりの訳 を書く（止まりの関所＝月次/段の関所.py だけが呼ぶ・空の 止まり は外す）。返り: 当てた手順。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字),
          "止まり": 止まり, "止まりの訳": 訳, "今日": 今日の字 or 今日()}
    return _当てる(口, 置き場, 表.止まり(入力))


def 本番対象か(置き場: dict, 支給年月の字) -> bool:
    """管理表の会社の設定で本番の範囲を判断する。対象年月・勤怠の日付では除かない。"""
    一覧 = 表.会社の一覧を読む(置き場.get("会社の一覧の格子") or [])
    c = 一覧.get(str(置き場.get("顧客ID") or ""))
    if c is None:
        raise 表.拒む("本番対象の会社を会社の一覧から特定できない")
    return 表.本番対象か(c, 支給年月(支給年月の字))


@contextmanager
def 同期の錠(置き場: dict):
    """同じ実行環境（1 つの機械）の中だけで管理表の更新を重ねない錠。別の窓（別の機械）とは錠を分け合えない。

    同じ鍵で書く窓は同時に 1 つだけ（docs/設計/月の状態.md）。それでも重なった時の守りは書く道の中に在る: シートごとの
    束（drive口.表へまとめて書く）の書く直前に読み直して照らし、違えばその束を書かずに止める（drive口.版が違う）。
    月の無い行を足す時は drive口.鍵で足す（同じ鍵の上の行が勝ち・下の重なりは空にする）。照らす物と見つからない隙の正本は
    plugins/payroll-agent/口の一覧.md の同時書きの項。
    """
    import fcntl
    from 初期設定 import 型の口
    本 = str(置き場.get(型の口.Driveの名("管理表")) or 置き場.get("事務所") or "")
    if not 本:
        raise 表.拒む("管理表の登録が無い")
    道 = Path(tempfile.gettempdir()) / "payroll-pack-monthly-locks"
    道.mkdir(mode=0o700, exist_ok=True)
    名 = hashlib.sha256(本.encode()).hexdigest()
    with (道 / 名).open("a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def 入力の根拠(口, 置き場: dict, 支給年月の字, 回の字) -> dict:
    """保存前後を照合するための、計算を呼ばない入力の読み口。"""
    from 月次 import 月の根拠
    return 月の根拠.入力を読む(口, 置き場, 支給年月(支給年月の字), 回(回の字))


def _今() -> str:
    return datetime.now(ZoneInfo("Asia/Tokyo")).isoformat(timespec="microseconds")


def _根拠を読む(行: dict | None, *, 口=None, 置き場=None, 支給年月=None, 回=None) -> dict:
    """旧inline・履歴参照を同じ口で読む。参照が壊れても空の証拠に代えない。"""
    from 月次 import 月の根拠の保存 as 保存
    try:
        return 保存.読む(口, 置き場 or {}, 行, 支給年月=支給年月, 回=回)
    except 保存.根拠の保存の誤り as e:
        raise 表.拒む(str(e)) from e


def _記録の親(置き場):
    from 初期設定 import 型の口
    親 = 置き場.get(型の口.名("履歴"))
    if not 親:
        raise 表.拒む("管理表だけの再開に使う履歴の登録が無い（履歴を登録してから同期する）")
    return 親


def _記録の頭(置き場, ym, kind):
    # 顧客IDはDriveの事務所の中だけ。repo・ログには実物を書かない。
    return f"月の状態_{置き場['顧客ID']}_{ym}_{kind}_"


def _証拠の正規形(v):
    """証拠の対象の並びは集合として扱い、型を保って同じ事実を1件にする。"""
    if isinstance(v, dict):
        return {k: _証拠の正規形(x) for k, x in v.items()}
    if isinstance(v, list):
        return sorted((_証拠の正規形(x) for x in v),
                      key=lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return v


def _実行IDを確かめる(v):
    if "実行ID" in v and (not isinstance(v["実行ID"], str) or not re.fullmatch(r"[0-9a-f]{32}", v["実行ID"])):
        raise 表.拒む("再開する実行IDは保存時の32桁の識別子をそのまま渡す")


def _変更の並び(変更) -> list[dict]:
    """変更（月の状態.影響する工程 の形）は 1 つの辞書か辞書の並び（書いた口が種の違う変更を一度に返す時）。"""
    if not 変更:
        return []
    cs = [変更] if isinstance(変更, dict) else 変更
    if not isinstance(cs, list) or not all(isinstance(c, dict) for c in cs):
        raise 表.拒む("変更は 月の状態.影響する工程 の形の辞書か、その並びで渡す")
    return cs


def 月の無い変更を受けるか(行: dict | None) -> bool:
    """月を持たない変更（マスタ・答え・支給月の読めない指示）をこの月が受けるか＝9 工程が済み切っていない。
    済み切った月は開かない（締めた後に決まり・マスタが替わっても止めない）。決めるのは 状態を更新する の錠の中
    （未反映の記録を重ねた後の評価に当てる）。戻す工程が完了かは 変更を反映する が決める（成功の無い工程は触らない）。
    書く口の同期の 書く手順を当てる._途中の月 は、同期を回す月を減らすためだけに錠の外の行へも当てる。"""
    return bool(行) and 表.今の段(行) is not None


def _記録を置く(口, p, ym, kind, 事実, 変更, 失敗):
    # 新しい業務実行と、同じ実行の応答欠落後の再開を区別する。
    # 呼んだ側にも印を残すので、保存自体が失敗しても返却JSONから同じ印で再開できる。
    for v in (事実, *_変更の並び(変更), 失敗):
        if v:
            _実行IDを確かめる(v)
            v.setdefault("実行ID", uuid.uuid4().hex)
    中身 = _証拠の正規形({"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind,
            "事実": 事実 or {}, "変更": 変更 or {}, "失敗": 失敗 or {}})
    digest = hashlib.sha256(json.dumps(中身, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()).hexdigest()
    名 = _記録の頭(p, ym, kind) + digest[:24] + ".json"
    親 = _記録の親(p)
    在る = 口.名で引く(親, 名)
    if 在る:
        保存 = json.loads(口.字を読む(在る["id"]))
        if any(保存.get(k) != v for k, v in 中身.items()):
            raise 表.拒む("同じ名の月の実行記録の中身が違う")
        return 名
    中身["記録日時"] = _今()
    from 月次 import 書く手順を当てる as 書く   # Drive へ書くのは 当てる の 1 口
    try:
        fid = 書く.作った物のid(書く.手順を当てる(口, p, [{"する": "ファイルを置く", "親のid": 親, "名": 名, "mime": "application/json",
                                                          "中身": json.dumps(中身, ensure_ascii=False, sort_keys=True).encode()}]), 1)
    except 書く.当てられない as e:
        raise 表.拒む(f"月の実行記録を置けない（{e}）") from None
    if json.loads(口.字を読む(fid)) != 中身:
        raise 表.拒む("月の実行記録の読戻しが合わない")
    return 名


def _未反映の記録(口, p, ym, kind, 済んだ):
    from 初期設定 import 型の口
    親 = p.get(型の口.名("履歴"))
    if not 親:
        return []
    out = []
    for f in 口.子を並べる(親):
        if not f["name"].startswith(_記録の頭(p, ym, kind)) or f["name"] in 済んだ:
            continue
        x = json.loads(口.字を読む(f["id"]))
        if (x.get("顧客ID"), x.get("支給年月"), x.get("回")) != (p["顧客ID"], ym, kind):
            raise 表.拒む("月の実行記録の鍵がファイルの名と合わない")
        out.append((f["name"], x))
    return sorted(out, key=lambda x: (x[1].get("記録日時", ""), x[0]))


def 結果を記録する(口, 置き場: dict, 支給年月の字, 回の字, 事実: dict) -> str:
    """結果の保存直後の再開記録。後続の旧版整理・管理表保存より先に呼ぶ。"""
    with 同期の錠(置き場):
        if not 本番対象か(置き場, 支給年月の字):
            raise 表.拒む("本番開始支給月より前の結果は月の管理へ登録しない")
        return _記録を置く(口, 置き場, 支給年月(支給年月の字), 回(回の字), 事実, None, None)


def _事実を重ねる(証拠, 事実):
    """人別に保存した成功を重ねる。今回止まった人で前の他人の成功を消さない。"""
    out = deepcopy(証拠)
    for k, v in (事実 or {}).items():
        if k in ("工程", "出した物", "関連記録", "実行ID", "実施日時", "書いた工程"):
            continue
        if k == "取り込んだ原本":
            out[k] = {**out.get(k, {}), **deepcopy(v)}
        elif k == "旧版の整理":
            out[k] = list({x["url"]: deepcopy(x) for x in [*out.get(k, []), *v]}.values())
        elif k == "答えの跡":   # 人別に重ねる: 今回保存した人の跡で置き換え、前に保存した他の人の跡は残す
            今回 = list(v)
            out[k] = [x for x in out.get(k, [])
                      if not any(同じ会社か(x.get("会社"), y.get("会社")) and str(x.get("NO")) == str(y.get("NO")) for y in 今回)
                      ] + deepcopy(list(v))
        else:
            out[k] = deepcopy(v)
    工程 = out.setdefault("工程", {})
    for 名 in (事実 or {}).get("成功した工程") or []:
        for k in ("再処理の実施", "明示再処理の理由"):
            工程.get(名, {}).pop(k, None)
    for 名, f0 in (事実 or {}).get("工程", {}).items():
        f = deepcopy(f0)
        前 = 工程.get(名, {})
        if "理由" in f:
            f["保存時の理由"] = list(f["理由"])
        if f.get("保存済み"):
            from 月次.月の根拠 import 鍵たち
            今済んだ = 鍵たち(f.get("完了の鍵"))
            前済んだ = 鍵たち(前.get("完了の鍵"))
            f["完了の鍵"] = sorted(set(前済んだ) | set(今済んだ))
            f["再処理の鍵"] = sorted(set(鍵たち(前.get("再処理の鍵"))) - set(今済んだ))
            f["根拠"] = list(dict.fromkeys([*(前.get("根拠") or []), *(f.get("根拠") or [])]))
        工程[名] = {**前, **f}
    if (事実 or {}).get("出した物"):
        for x in 事実["出した物"]:
            old = out.get("成果物の根拠", {}).get(x["物"], {})
            if _版の番号(old.get("版")) > _版の番号(x["名"]):
                continue
            out.setdefault("成果物の根拠", {})[x["物"]] = {
                "版": x["名"], "対象の鍵": x.get("対象の鍵"),
                "必要対象の鍵": x.get("必要対象の鍵"),
                "保存した内容の版": x.get("保存した内容の版", ""), "根拠": x["url"]}
    return out


def _関連を登録する(口, p, ym, kind, 事実):
    from 出口 import 出す
    物たち = 事実.get("出した物") or []
    if 物たち:
        g = 出す._管理表を読む(口, p, "出した物")
        今の行 = 表.行の辞書("出した物", g)
        行たち = []
        for x in 物たち:
            if not x.get("物") or not x.get("名") or not x.get("url"):
                raise 表.拒む("保存した成果物の物・名・リンクが無い")
            前 = next((r for r in 今の行 if 同じ会社か(r.get("顧客ID"), p["顧客ID"])
                       and (r.get("支給年月"), r.get("回"), r.get("物")) == (ym, kind, x["物"])), None)
            if 前 and _版の番号(前.get("今の版")) > _版の番号(x["名"]):
                continue  # 古い応答の再開で、後から保存した版を巻き戻さない。
            行たち.append({"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind, "物": x["物"],
                           "今の版": x["名"], "リンク": x["url"],
                           "対象の鍵": json.dumps(x.get("対象の鍵") or [], ensure_ascii=False), "更新日": 今日()})
        if 行たち:
            出す.管理表へ当てる(口, p[出す._管理表の鍵()], 表.書く({"タブ": "出した物", "今の値": g,
                "会社の一覧": p["会社の一覧の格子"], "受け持つ組": p.get("組", ""), "行たち": 行たち}))
    for x in 事実.get("関連記録") or []:
        名 = x.get("タブ")
        if 名 not in ("出した物", "確認ページ"):
            raise 表.拒む("月の実施記録は出した物・確認ページへ書く")
        g = 出す._管理表を読む(口, p, 名)
        row = {**x["行"], "顧客ID": p["顧客ID"]}
        出す.管理表へ当てる(口, p[出す._管理表の鍵()], 表.書く({"タブ": 名, "今の値": g,
            "会社の一覧": p["会社の一覧の格子"], "受け持つ組": p.get("組", ""), "行たち": [row]}))


def _旧版の整理を確かめる(口, e):
    """同期は移動しない。予定した旧版が履歴へ移った事実だけで残件を解消する。"""
    tasks = e.get("旧版の整理") or []
    if not tasks:
        return
    cache, remaining = {}, []
    for x in tasks:
        for p in (x["元"], x["先"]):
            if p not in cache:
                cache[p] = {(f["name"], 口.リンク(f["id"])) for f in 口.子を並べる(p)}
        key = (x["名"], x["url"])
        if key in cache[x["元"]] or key not in cache[x["先"]]:
            remaining.append(x["名"])
    failures = e.setdefault("直近の失敗", {})
    if remaining:
        reasons = ["履歴への移動を確認する旧版: " + "・".join(remaining)]
        if failures.get("成果物の整理", {}).get("理由") != reasons:
            failures["成果物の整理"] = {"日時": _今(), "理由": reasons}
    else:
        failures.pop("成果物の整理", None)


def 工程を書く(口, 置き場: dict, 支給年月の字, 回の字, 工程, *, 事実=None, 変更=None, 失敗理由=None,
           失敗した工程: str | None = None) -> dict:
    """工程を終えた口が、終えたその場で自分の工程の欄を書く 1 つの口（月の表の行が無ければ起こす）。

    工程は 管理表/月の状態.工程たち の 1 つ（1 度の実行で続けて終える口は、その工程たちの組）。
    事実はこの口の工程の事実だけ（`工程` の鍵はこの口の工程だけ・`成功した工程` はこの口の工程と「業務の保存」だけ）。
    事実の dict はそのまま記録へ渡す（`書いた工程` にこの口の工程を入れ、実行ID が呼んだ側の dict にも付き、再開に使える）。
    失敗理由を渡すと 失敗した工程（工程が 1 つならその工程）の直近の中断として書く。
    変更（月の状態.影響する工程 の形）は、勤怠・マスタ・指示を書いた口が、変えた人の工程を戻す時に渡す
    （戻すのは 月の状態.変更を反映する）。ほかの工程の欄は保存済みのまま触らない（読み直して評価し直さない）。
    中は 状態を更新する（記録→この口の工程だけ評価→保存→読戻し）。"""
    from 管理表 import 月の状態 as 状態
    名たち = (工程,) if isinstance(工程, str) else tuple(工程)
    外 = [n for n in 名たち if n not in 状態.工程たち]
    if not 名たち or 外:
        raise 表.拒む(f"工程 {外 or 工程!r} は {'・'.join(状態.工程たち)} のどれか")
    他 = sorted(set((事実 or {}).get("工程") or {}) - set(名たち))
    if 他:
        raise 表.拒む(f"{'・'.join(名たち)} を書く口が ほかの工程 {他} の事実を渡した（その工程を終えた口が書く）")
    他 = sorted(set((事実 or {}).get("成功した工程") or []) - {*名たち, "業務の保存"})
    if 他:
        raise 表.拒む(f"{'・'.join(名たち)} を書く口が ほかの工程 {他} の成功を渡した（その工程を終えた口が書く）")
    他 = sorted(set((事実 or {}).get("書いた工程") or []) - set(名たち))
    if 他:
        raise 表.拒む(f"{'・'.join(名たち)} を書く口が ほかの工程 {他} を書いたと渡した（その工程を終えた口が書く）")
    事実 = 事実 if 事実 is not None else {}
    事実["書いた工程"] = [n for n in 状態.工程たち if n in 名たち]
    失敗 = None
    if 失敗理由:
        n = 失敗した工程 or (名たち[0] if len(名たち) == 1 else None)
        if n not in 名たち:
            raise 表.拒む(f"失敗した工程 {n!r} は {'・'.join(名たち)} のどれか")
        失敗 = {"工程": n, "理由": list(失敗理由) if isinstance(失敗理由, (list, tuple)) else [str(失敗理由)]}
    return 状態を更新する(口, 置き場, 支給年月の字, 回の字, 事実=事実, 変更=変更, 失敗=失敗)


def 書いた工程(事実) -> set[str]:
    """記録の事実から、書いた口が書いた工程を読む（`書いた工程`・工程の事実・成功した工程・実施記録の行）。"""
    from 管理表 import 月の状態 as 状態
    f = 事実 or {}
    名たち = {*(f.get("書いた工程") or []), *(f.get("工程") or {}), *(f.get("成功した工程") or [])}
    if f.get("取り込んだ原本"):
        名たち.add("原本読取・台帳取込")
    if f.get("出した物"):
        名たち.add("成果物作成")
    for x in f.get("関連記録") or []:
        行 = x.get("行") or {}
        if x.get("タブ") == "確認ページ":
            名たち.add("確認事項の送付")
        elif x.get("タブ") == "出した物":
            名たち |= {n for n, 列 in (("給与ソフト取込", "給与ソフト取込日時"), ("最終納品", "納品日時")) if 行.get(列)}
    return 名たち & set(状態.工程たち)


# 書いた工程ごとに、その工程の欄を組み直す読む口（照らす工程・その口が組む欄）。
# 原本を書いた時は、取り込んだ原本で質問の評価が古くなるかも照らす（原本の書き手が書いた物の帰結）。
_評価の組 = (
    ("済んだ人", ("勤怠集計・確定", "給与計算")),
    ("原本", ("原本受領", "原本読取・台帳取込")),
    ("問い", ("確認事項の送付", "回答・設定反映")),
    ("関連記録", ("成果物作成", "給与ソフト取込", "最終納品")),
)


def _評価し直す(口, p, ym, kind, e: dict, 書いた: set[str], 入力: dict) -> dict:
    """書いた工程の欄だけを、その工程の読む口で組み直す。書いていない工程の欄は保存済みのまま戻す。"""
    from 管理表 import 月の状態 as 状態
    from 月次 import 月の根拠 as 根拠
    保存済み = deepcopy(e.get("工程") or {})
    採る: set[str] = set()

    def 未確認(名たち, 訳, ex):
        for n in 名たち:
            e.setdefault("工程", {})[n] = {"対象": None, "確認済み": False,
                                            "理由": [f"{訳}: {type(ex).__name__}: {ex}"]}

    for 組, 名たち in _評価の組:
        当たる = set(名たち) & 書いた
        if 組 == "問い" and 書いた & {"原本受領", "原本読取・台帳取込"}:
            当たる = set(名たち)
        if not 当たる:
            continue
        if 組 == "済んだ人":
            e = 根拠.済んだ人を今の対象に当てる(e, 入力)
            採る |= 当たる   # 勤怠を締めた口が給与計算の欄を組み直さない
            continue
        採る |= set(名たち)
        try:
            if 組 == "原本":
                e = 根拠.原本を照らす(口, p, ym, e, 入力)
            elif 組 == "問い":
                e["質問評価が現在"] = bool(根拠.原本取込が現在(e) and
                    e.get("質問評価の版") == 根拠.確認事項評価の版(e, 入力))
                e = 根拠.問いを読む(口, p, ym, e, 入力)
            else:
                e = 根拠.関連記録を読む(口, p, ym, kind, e, 入力)
        except Exception as ex:
            未確認(名たち, "原本の記録未確認" if 組 == "原本" else "根拠の記録未確認", ex)
    工程 = e.setdefault("工程", {})
    for n in 状態.工程たち:
        if n not in 採る:
            if n in 保存済み:
                工程[n] = 保存済み[n]
            else:
                工程.pop(n, None)
    return e


def 状態を更新する(口, 置き場: dict, 支給年月の字, 回の字, *, 事実=None, 変更=None, 失敗=None) -> dict:
    """保存結果→再開記録→書いた工程だけ評価→変更セルだけ保存→読戻し。

    状態は書いた口が書いた物（記録の事実の工程・変更・失敗）だけで決める。書いた工程（`書いた工程` で読む）の欄だけを
    その工程の読む口で組み直し、ほかの工程の欄は保存済みのまま（他の段の根拠を読み直して評価し直さない）。
    変更は 月の状態.変更を反映する が当たる人を戻し、失敗は直近の中断として載せる。
    保存に失敗したら例外を返す。呼ぶ側は結果保存と管理表保存を分けて未完了を報告し、
    `同期` だけを再開する（給与計算・締め・成果物の再生成はここから呼ばない）。
    """
    import drive口
    from 出口 import 出す
    from 管理表 import 月の状態 as 状態
    from 月次 import 月の根拠 as 根拠
    ym, kind = 支給年月(支給年月の字), 回(回の字)
    p = dict(置き場)
    with 同期の錠(p):
        # 開始月の設定が他の処理で変わった場合も、古い置き場の格子で判定しない。
        p["会社の一覧の格子"] = 出す._管理表を読む(口, p, "会社")
        if not 本番対象か(p, ym):
            return {"対象外": True, "訳": "本番開始支給月より前（行を作らず、元の勤怠・設定は残す）", "管理表更新完了": True}
        月なし = [c for c in _変更の並び(変更) if not c.get("支給年月")]
        変更 = [c for c in _変更の並び(変更) if c.get("支給年月")] or None
        if 事実 or 変更 or 失敗:
            _記録を置く(口, p, ym, kind, 事実, 変更, 失敗)
        p = 根拠.置き場をそろえる(口, p, ym)
        # 前値の競合は新しい値を読んで組み直す。元の業務処理は繰り返さない。
        for 試行 in range(3):
            g = _読む(口, p)
            rows = 表.行の辞書(表.月の表, g)
            key = {"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind}
            i = 表._探す(表.月の表, rows, key)
            前 = rows[i] if i is not None else None
            e = _根拠を読む(前, 口=口, 置き場=p, 支給年月=ym, 回=kind)
            済んだ = list(e.get("反映した記録") or [])
            書いた: set[str] = set()
            for 名, x in _未反映の記録(口, p, ym, kind, 済んだ):
                for c in _変更の並び(x.get("変更")):
                    e = 状態.変更を反映する(e, c, ym)
                f = x.get("事実") or {}
                書いた |= 書いた工程(f)
                _関連を登録する(口, p, ym, kind, f)
                e = _事実を重ねる(e, f)
                for n, fact in (f.get("工程") or {}).items():
                    if fact.get("保存済み"):
                        e.setdefault("直近の失敗", {}).pop(n, None)
                for n in f.get("成功した工程") or []:
                    e.setdefault("直近の失敗", {}).pop(n, None)
                if f.get("出した物") and "必要な成果物" not in f:
                    e["必要な成果物"] = sorted({a["物"] for a in f["出した物"]})
                if x.get("失敗"):
                    fail = x["失敗"]
                    n = fail.get("工程") or "業務の保存"
                    e.setdefault("直近の失敗", {})[n] = {"日時": x["記録日時"],
                        "理由": fail.get("理由") or ["直近の処理が中断した"]}
                済んだ.append(名)
            def _評価(e, p):
                _旧版の整理を確かめる(口, e)
                入力 = {}
                if 書いた:   # 書いた工程が在る時だけ、その工程の欄を組むのに今の入力を読む
                    入力 = 入力の根拠(口, p, ym, kind)
                    p = 入力.get("置き場") or p
                    e = _評価し直す(口, p, ym, kind, e, 書いた, 入力)
                for n in 状態.期間の列:
                    if 入力.get(n):
                        e[n] = 表.日(入力[n], n)
                    elif (前 or {}).get(n) and n not in e:
                        e[n] = 前[n]
                    if e.get(n):
                        e[n] = 表.日(e[n], n)
                e["反映した記録"] = list(dict.fromkeys(済んだ))
                e["状態更新日時"] = _今()
                for n, fail in e.get("直近の失敗", {}).items():
                    if n in 状態.工程たち:
                        f = e.setdefault("工程", {}).setdefault(n, {})
                        f["理由"] = list(dict.fromkeys([*(f.get("理由") or []),
                            *(f"直近の処理中断: {v}" for v in fail["理由"])]))
                値 = {**key, **状態.評価する(e, 前)}
                if e.get("直近の失敗"):
                    中断 = [f"{n}: {'・'.join(f['理由'])}" for n, f in e["直近の失敗"].items()]
                    値["残件"] = "直近の処理中断: " + "／".join(中断) + "／" + 値["残件"]
                return e, 値, p

            渡さなかった = []
            if 月なし:
                # 済み切ったかは錠の中で、未反映の記録を重ねた後の根拠で決める（錠の外の行は古い事がある）。
                # 受ける時だけ記録を置いてから戻す＝済み切った月は開かず、受けた変更は再開でも落ちない。
                if 月の無い変更を受けるか({**key, **_評価(deepcopy(e), p)[1]}):
                    済んだ.append(_記録を置く(口, p, ym, kind, None, 月なし, None))
                    for c in 月なし:
                        e = 状態.変更を反映する(e, c, ym)
                    月なし = []
                else:
                    渡さなかった = 月なし
            e, 値, p = _評価(e, p)
            # 完全な根拠を履歴へ保存・読戻ししてから、最後のセルに短い参照を置く。
            # 途中失敗では旧参照と未反映の実行記録から、業務を繰り返さず再開する。
            from 月次 import 月の根拠の保存 as 保存
            値.pop("進捗の根拠")
            commit = 保存.保存する(口, p, ym, kind, e)
            値 = 保存.表示を収める(値, commit)
            手順 = 表.書く({"タブ": 表.月の表, "今の値": g, "会社の一覧": p["会社の一覧の格子"],
                          "受け持つ組": p.get("組", ""), "行たち": [値], "今日": 今日(),
                          "_状態の口": True, "_起こす": i is None})
            try:
                _当てる(口, p, 手順)
                後 = 行を読む(口, p, ym, kind)
                if 後 is None or any(str(後.get(k) or "") != str(v or "")
                                    for k, v in 値.items()):
                    raise drive口.版が違う("月の状態の読戻しが予定と違う")
                readback = _根拠を読む(後, 口=口, 置き場=p, 支給年月=ym, 回=kind)
                if json.dumps(readback, ensure_ascii=False, sort_keys=True) != json.dumps(e, ensure_ascii=False, sort_keys=True):
                    raise drive口.版が違う("月の状態の参照先の読戻しが予定と違う")
                return {"管理表更新完了": True, "書いた": len(手順), "全体状況": 後["全体状況"],
                        "次にすること": 後["次にすること"], "状態更新日時": 後["状態更新日時"],
                        **({"渡さなかった変更": 渡さなかった} if 渡さなかった else {}),
                        "再開": "月次/月の表.py 同期（給与計算・出力を繰り返さず管理表だけ同期）"}
            except drive口.版が違う:
                if 試行 == 2:
                    raise
        raise 表.拒む("月の状態の更新が競合した")


def 実施記録を組む(口, p, ym, kind, 記録: dict) -> dict:
    """実施済みの送付・ソフト取込・納品を、既存の履歴表の行へ変換する。

    状態文字を手で渡す口ではない。日時・版・対象・参照がそろった実施事実だけを受ける。
    """
    from 月次.月の根拠 import _管理の行, 鍵たち
    名, 日時, 根拠 = (str(記録.get(k) or "").strip() for k in ("工程", "日時", "根拠"))
    try:
        t = datetime.fromisoformat(日時.replace("Z", "+00:00"))
        if t.tzinfo is None:
            raise ValueError
    except ValueError as e:
        raise 表.拒む("実施日時はタイムゾーンつきの日時で渡す") from e
    if not 根拠:
        raise 表.拒む("実施根拠の参照が要る")
    meta = {"実施日時": 日時, "実行ID": hashlib.sha256(json.dumps(_証拠の正規形(記録), ensure_ascii=False,
            sort_keys=True, allow_nan=False).encode()).hexdigest()[:32]}
    if 名 not in ("確認事項の評価", "確認事項の送付", "給与ソフト取込", "最終納品"):   # ほかの工程は台帳・締め・計算から毎回導く
        raise 表.拒む("記録できる工程は確認事項の評価・確認事項の送付・給与ソフト取込・最終納品")
    facts = {"関連記録": [], **meta}
    if 名 == "確認事項の評価":
        current = _根拠を読む(行を読む(口, p, ym, kind), 口=口, 置き場=p, 支給年月=ym, 回=kind)
        from 月次 import 月の根拠 as 証
        inp = 入力の根拠(口, p, ym, kind)
        current = 証.原本を照らす(口, p, ym, current, inp)
        version = 証.確認事項評価の版(current, inp)
        if not 証.原本取込が現在(current) or not version:
            raise 表.拒む("質問不要の判定の前に必要原本を全て受領し、現在の内容を全て取込済みか確認する")
        return {**meta, "質問の評価済み": [根拠], "質問評価の版": version,
                "成功した工程": ["確認事項の送付", "回答・設定反映"]}
    if 名 == "確認事項の送付":
        from 月次 import 月の根拠 as 証
        pages = 証._問いの送付記録(口, p)
        row = 証.現在の確認ページ(pages).get(記録.get("確認ページ"))
        sent = set(鍵たち(記録.get("問いの鍵")))
        if row is None or not 記録.get("ページ版") or not sent:
            raise 表.拒む("登録済み確認ページ・ページ版・送った問いの鍵が要る")
        if (記録["ページ版"] != row.get("ページ版") or
                not sent <= set(鍵たち(row.get("問いの鍵"))) or row.get("状況") in ("差し替え", "取り下げ")):
            raise 表.拒む("実送付した版・問いの鍵が、登録済みの現在の確認ページと合わない")
        current = _根拠を読む(行を読む(口, p, ym, kind), 口=口, 置き場=p, 支給年月=ym, 回=kind)
        invalidated = set(current.get("工程", {}).get(名, {}).get("再処理の実施") or {})
        if row.get("実送付版") == 記録["ページ版"]:
            sent |= set(鍵たち(row.get("実送付問いの鍵"))) - invalidated
        facts["関連記録"].append({"タブ": "確認ページ", "行": {"載せた日": row["載せた日"],
            "確認ページ": row["確認ページ"], "実送付日時": 日時, "実送付根拠": 根拠,
            "実送付版": 記録["ページ版"], "実送付問いの鍵": json.dumps(sorted(sent), ensure_ascii=False)}})
        return facts
    版 = 記録.get("版")
    if not isinstance(版, dict) or not 版:
        raise 表.拒む("実施した成果物の版を {物: 今の版} で渡す")
    rows = _管理の行(口, p, "出した物", ym, kind)
    if any(not any(r.get("物") == k and r.get("今の版") == v for r in rows) for k, v in 版.items()):
        raise 表.拒む("実施した版が出した物の現在の版と合わない")
    from 月次 import 月の根拠 as 証
    current = _根拠を読む(行を読む(口, p, ym, kind), 口=口, 置き場=p, 支給年月=ym, 回=kind)
    invalidated = current.get("工程", {}).get(名, {}).get("再処理の実施") or {}
    for 物, v in 版.items():
        base = next(r for r in rows if r.get("物") == 物 and r.get("今の版") == v)
        古い実施 = invalidated.get(物) == 証.実施行の指紋(名, base)
        supplied = 記録.get("対象の鍵")
        supplied = supplied.get(物) if isinstance(supplied, dict) else supplied
        if not isinstance(supplied, list) or any(not isinstance(n, str) or not n for n in supplied):
            raise 表.拒む("実際に処理した対象の鍵を配列または {物: 配列} で渡す")
        keys = set(鍵たち(supplied))
        if not keys <= set(鍵たち(base.get("対象の鍵"))):
            raise 表.拒む("実施した対象が、その版の成果物の対象に含まれない")
        row = {"支給年月": ym, "回": kind, "物": 物}
        if 名 == "給与ソフト取込":
            if 物 not in ("取り込み", "賞与の取り込み"):
                raise 表.拒む("給与ソフトへ取り込む物の版を渡す")
            if base.get("給与ソフト取込版") == v and not 古い実施:
                keys |= set(鍵たち(base.get("給与ソフト取込対象の鍵")))
            row.update({"給与ソフト取込日時": 日時, "給与ソフト取込版": v, "給与ソフト取込根拠": 根拠,
                        "給与ソフト取込対象の鍵": json.dumps(sorted(keys), ensure_ascii=False)})
        else:
            if 記録.get("目的") != "最終納品" or not 記録.get("納品先"):
                raise 表.拒む("送付目的（最終納品）と納品先が要る")
            if (base.get("納品版"), base.get("納品目的"), base.get("納品先")) == (v, 記録["目的"], 記録["納品先"]) and not 古い実施:
                keys |= set(鍵たち(base.get("納品対象の鍵")))
            row.update({"納品日時": 日時, "納品版": v, "納品目的": 記録["目的"], "納品先": 記録["納品先"], "納品根拠": 根拠,
                        "納品対象の鍵": json.dumps(sorted(keys), ensure_ascii=False)})
        facts["関連記録"].append({"タブ": "出した物", "行": row})
    return facts


def 原本の版を読む(口, p, ym) -> dict:
    """読取り前に現在の原本の内容を特定する。新しい置き場は作らない。"""
    from 月次 import 月の根拠 as 根拠
    parent = 根拠.原本の置き場(口, p, ym)
    files = 口.子を並べる(parent) if parent else []
    files = [f for f in files if f.get("mimeType") != "application/vnd.google-apps.folder"]
    if len({f["name"] for f in files}) != len(files):
        raise 表.拒む("同じ名の原本が複数ある")
    return {f["name"]: 根拠.原本の指紋(口, f) for f in files}


def _原本の行の名(入力) -> dict:
    """書く手順のうち原本を持つ台帳へ書く行を、支給年月ごとの {支給年月: {原本の名前}} で返す（名の無い行の月は空の組）。"""
    from 月次 import 月の根拠 as 根拠
    from 月次 import 台帳へ書く
    plans = 入力 if isinstance(入力, list) else next((入力[k] for k in ("書く手順", "手順", "残りの手順")
                                                  if isinstance(入力, dict) and isinstance(入力.get(k), list)), [])
    out = {}
    for x in plans:
        tab = str(x.get("タブ") or "") if isinstance(x, dict) else ""
        logical = next((n for n in 根拠.原本を持つ台帳 if n in tab), None)
        if not logical:
            continue
        headers = 台帳へ書く.形.見出し(logical)
        for r in x.get("値") if isinstance(x.get("値"), list) else []:
            if isinstance(r, list):
                if not str(x.get("範囲", "")).startswith("A"):
                    continue
                r = dict(zip(headers, r))
            if not isinstance(r, dict) or not r.get("支給月") or r.get("支給月") == "支給月":
                continue
            names = out.setdefault(支給年月(r["支給月"]), set())
            if r.get("原本の名前"):
                names.add(str(r["原本の名前"]))
    return out


def 原本の版を付ける(口, p, 入力, 支給月=None):
    """原本の行を書く手順に、書く前の原本の版 {原本の名: 内容の指紋} を付けて返す。

    原本の版は、台帳を作った後で元の原本が書き換わったのを見つける元（書込みの根拠 が 取り込んだ原本 の版として残し、
    原本の工程を書く時に今の原本と照らす）。窓が読取前に取った原本の版を渡した時は、今の原本と同じかを照らしてそれを使う。
    原本の行の無い手順は版を要らない（そのまま返す）。
    """
    月たち = _原本の行の名(入力)
    渡した = 入力.get("原本の版") if isinstance(入力, dict) else None
    if 渡した is None and not 月たち:
        return 入力
    if 渡した is not None and (not isinstance(渡した, dict) or any(
            not isinstance(n, str) or not re.fullmatch(r"[a-f0-9]{64}", str(v)) for n, v in 渡した.items())):
        raise 表.拒む("原本の版は読取前の口が返した {原本の名: 内容の指紋} を渡す")
    yms = sorted(月たち) or ([支給年月(支給月)] if 支給月 else [])
    if not yms:
        raise 表.拒む("原本の版を照らす支給年月を指定する")
    current = {}
    for ym in yms:
        for n, v in 原本の版を読む(口, p, ym).items():
            current.setdefault(n, v)
    if 渡した is not None:
        if any(current.get(n) != v for n, v in 渡した.items()):
            raise 表.拒む("読取後に原本の内容が変わった（現在の原本を読み直して手順を作る）")
        return 入力
    return {**入力, "原本の版": current} if isinstance(入力, dict) else {"書く手順": 入力, "原本の版": current}


def _確認ページを足した月(p, 入力) -> set[str]:
    """書く手順のうち、管理表「確認ページ」へこの会社の行を足した手順の支給年月（全社の決まりの空の月は持たない）。
    手順の `タブ` は役の名（確認ページ）でも Drive の名でもよい（書く口が結ぶ前の手順を渡すため両方を見る）。"""
    plans = 入力 if isinstance(入力, list) else next((入力[k] for k in ("書く手順", "手順", "残りの手順")
                                                  if isinstance(入力, dict) and isinstance(入力.get(k), list)), [])
    tabs = {"確認ページ", 表.Driveのタブ("確認ページ")}
    return {支給年月(r["支給年月"]) for x in plans if isinstance(x, dict) and x.get("する") == "行を足す" and x.get("タブ") in tabs
            for r in (x.get("値") if isinstance(x.get("値"), list) else [])
            if isinstance(r, dict) and str(r.get("支給年月") or "").strip() and 同じ会社か(r.get("顧客ID"), p.get("顧客ID"))}


def 書込みの根拠(口, p, ym, kind, 入力) -> dict:
    """標準の台帳書込が成功した後、原本名と指紋だけを再開記録へ残す。

    書込みの手順の数値・原文を管理表や履歴へ重ねて保存しない。別月の候補を同期する
    場合はその月の原本を書いた手順だけを見る。管理表「確認ページ」へその月の行を足した書込みは
    確認事項の送付を書いた工程にする（新しい確認ページで前の完了を組み直す）。共通の状態更新は、ここで成功した工程の欄だけをその工程の読む口で組み直す。
    """
    from 月次 import 月の根拠 as 根拠
    facts = {"書いた工程": ["確認事項の送付"]} if ym in _確認ページを足した月(p, 入力) else {}
    月たち = _原本の行の名(入力)
    if ym not in 月たち:
        return facts
    names = 月たち[ym]
    expected = 入力.get("原本の版") if isinstance(入力, dict) else None
    if not names or not names <= set(expected or {}):   # 名の無い行・その月の届いた物に無い名は取込の根拠にしない
        return {**facts, "成功した工程": ["業務の保存"]}
    parent = 根拠.原本の置き場(口, p, ym)
    files = 口.子を並べる(parent) if parent else []
    byname = {f["name"]: f for f in files}
    if len(byname) != len(files) or any(n not in byname for n in names):
        raise 表.拒む("取り込んだ原本を月の届いた物から一つに特定できない")
    if any(根拠.原本の指紋(口, byname[n]) != expected[n] for n in names):
        raise 表.拒む("保存中に原本の内容が変わった（台帳は保存済み・原本の読取を再確認する）")
    return {**facts, "取り込んだ原本": {n: {"版": expected[n],
                                    "根拠": 口.リンク(byname[n]["id"])} for n in sorted(names)},
            "成功した工程": ["原本読取・台帳取込", "業務の保存"]}


締め直しの工程 = ("勤怠集計・確定", "給与計算", "成果物作成", "給与ソフト取込", "最終納品")


def 締め直しの行の指紋(行):
    """締め直しの保存行を、月の表記と台帳の値の字だけそろえて照合する。"""
    from 月次 import 台帳の形
    from 月次 import 月の根拠 as 根拠
    if not isinstance(行, dict):
        raise 表.拒む("締め直しの保存行の形を確認できない")
    x = {str(k): str(台帳の形.値の字(v)) for k, v in 行.items()}
    x["支給月"] = 支給年月(x.get("支給月"))
    return 根拠.指紋(x)


def 保存した変更を照らす(口, p, ym, kind, 入力):
    """未記録の締め直しだけを、同じ会社・月・人の現在の開いた最終行で復旧する。"""
    change = 入力.get("保存した変更", 入力) if isinstance(入力, dict) else None
    fields = {"顧客ID", "支給年月", "回", "工程", "対象の鍵", "理由", "保存した行の版"}
    if not isinstance(change, dict) or not fields <= set(change) or set(change) - fields - {"実行ID"}:
        raise 表.拒む("失敗した締め直しが返した保存した変更のJSONを渡す")
    _実行IDを確かめる(change)
    if (kind != "月" or change.get("回") != "月" or
            not isinstance(change.get("顧客ID"), str) or not change["顧客ID"] or
            change["顧客ID"] != p.get("顧客ID") or
            not isinstance(change.get("支給年月"), str) or change["支給年月"] != ym):
        raise 表.拒む("保存した変更の会社・支給年月・回が復旧先と一致しない")
    stages, keys, hashes = change.get("工程"), change.get("対象の鍵"), change.get("保存した行の版")
    if (not isinstance(stages, list) or any(not isinstance(v, str) for v in stages) or
            len(stages) != len(締め直しの工程) or set(stages) != set(締め直しの工程) or
            not isinstance(keys, list) or not keys or
            any(not isinstance(n, str) or not n or n.strip() != n for n in keys) or len(keys) != len(set(keys)) or
            not isinstance(hashes, dict) or set(hashes) != set(keys) or
            any(not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes.values()) or
            not isinstance(change.get("理由"), str) or not change["理由"].strip()):
        raise 表.拒む("保存した変更の工程・対象者・保存行の版・理由の形を確認できない")
    inp = 入力の根拠(口, p, ym, kind)
    rows = inp.get("この月の台帳", {}).get("締まった勤怠")
    if not isinstance(rows, list):
        raise 表.拒む("締め直しの現在の台帳を確認できない")
    latest = {str(r.get("NO", "")).strip(): r for r in rows}
    for n in keys:
        row = latest.get(n)
        if (not row or row.get("締めの状態") != "開いた" or not str(row.get("締め直しの理由") or "").strip() or
                支給年月(row.get("支給月")) != ym or 締め直しの行の指紋(row) != hashes[n]):
            raise 表.拒む("保存した変更が現在の開いた最終行と一致しない（締め直しを繰り返さず保存結果を確認する）")
    return deepcopy(change)


def 保存した根拠を照らす(口, p, ym, kind, 入力):
    """再開記録すら保存できなかった返りを、現在の保存済み実物と照らす。"""
    from 月次 import 月の根拠 as 根拠
    facts = 入力.get("保存した根拠", 入力) if isinstance(入力, dict) else None
    if not isinstance(facts, dict) or not facts:
        raise 表.拒む("失敗した処理が返した保存した根拠のJSONを渡す")
    _実行IDを確かめる(facts)
    if set(facts) - {"工程", "出した物", "取り込んだ原本", "成功した工程", "旧版の整理", "必要な成果物", "答えの跡", "実行ID", "変更", "書いた工程"}:
        raise 表.拒む("この再開口は保存済みの成果物・勤怠確定・原本取込の根拠と、書いた口の返した変更だけを受ける")
    from 管理表 import 月の状態 as 状態
    for c in _変更の並び(facts.get("変更")):   # 書いた口が返した変更（変えた人の工程を戻す）＝形だけ照らす（戻し過ぎは次の回で埋まる）
        try:
            状態.影響する工程(c, ym)
        except 状態.根拠の誤り as e:
            raise 表.拒む(f"保存した根拠の変更の形を確認できない（{e}）") from None
    inp = 入力の根拠(口, p, ym, kind)
    place = inp.get("置き場") or p
    files = []
    from 初期設定 import 型の口
    for parent in set(place.get(型の口.名(k)) for k in ("出す物", "履歴")) - {None, ""}:
        files.extend(口.子を並べる(parent))
    for x in facts.get("出した物") or []:
        hit = [f for f in files if f["name"] == x.get("名") and 口.リンク(f["id"]) == x.get("url")]
        if len(hit) != 1 or not x.get("保存した内容の版") or 根拠.原本の指紋(口, hit[0]) != x["保存した内容の版"]:
            raise 表.拒む("保存した成果物の名・リンク・内容が実物と一致しない（再生成せず実物を確認する）")
    for stage, f in facts.get("工程", {}).items():
        if stage not in ("給与計算", "成果物作成", "勤怠集計・確定"):
            raise 表.拒む("保存済みとして再開できる工程ではない")
        if stage in ("給与計算", "成果物作成") and not facts.get("出した物"):
            raise 表.拒む("計算・成果物の保存済みの根拠には実際に保存した成果物が要る")
        if stage == "勤怠集計・確定":
            closed = {str(r.get("NO")) for r in inp.get("この月の台帳", {}).get("締まった勤怠", [])
                      if r.get("締めの状態") == "締めた"}
            done = set(根拠.鍵たち(f.get("完了の鍵")))
            if not done <= closed:
                raise 表.拒む("保存した勤怠確定の根拠が現在の台帳と一致しない")
    if facts.get("取り込んだ原本"):
        current = 原本の版を読む(口, place, ym)
        sources = {str(r.get("原本の名前")) for n in 根拠.原本を持つ台帳
                   for r in inp.get("この月の台帳", {}).get(n, [])}
        if any(n not in sources or current.get(n) != f.get("版") for n, f in facts["取り込んだ原本"].items()):
            raise 表.拒む("保存した原本取込の根拠が現在の原本・台帳と一致しない")
    if not facts.get("出した物") and not facts.get("取り込んだ原本") and not facts.get("工程", {}).get("勤怠集計・確定") \
            and not facts.get("変更"):
        raise 表.拒む("再開できる保存済みの根拠が無い")
    return facts


def main(argv=None) -> int:
    import 口の引数
    import drive口
    from drive口 import 置き場 as 置
    from 出口 import 出す
    ap = 口の引数.引数の読み(description="月の現在の状態の同期と実施記録（計算・締め・成果物の再生成をしない）")
    ap.add_argument("する", choices=("同期", "記録", "原本の版"))
    復旧 = ap.add_mutually_exclusive_group()
    復旧.add_argument("--保存した根拠", action="store_true")
    復旧.add_argument("--保存した変更", action="store_true")
    ap.add_argument("--会社", required=True)
    支給年月の引数(ap)
    ap.add_argument("--回", default="月")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名")
    a = ap.parse_args(argv)
    facts = change = None
    try:
        ym, kind = 引数の支給年月(a.支給年月), 回(a.回)
        根 = a.根 or os.environ.get(drive口.根の変数名の既定)
        if not 根:
            raise 表.拒む("事務所の根を渡す")
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        p = 置.会社の置き場(口, 根, a.会社)
        if (a.保存した根拠 or a.保存した変更) and a.する != "同期":
            raise 表.拒む("--保存した根拠・--保存した変更 は同期でだけ使う")
        if a.する == "原本の版":
            print(json.dumps({"原本の版": 原本の版を読む(口, p, ym)}, ensure_ascii=False, indent=1))
            return 0
        facts = (実施記録を組む(口, p, ym, kind, json.load(sys.stdin)) if a.する == "記録" else
                 保存した根拠を照らす(口, p, ym, kind, json.load(sys.stdin)) if a.保存した根拠 else None)
        change = 保存した変更を照らす(口, p, ym, kind, json.load(sys.stdin)) if a.保存した変更 else None
        # 書いた口が返した変更は 事実 と分けて渡す（変えた人の工程を戻す）。月の無い変更は済み切っていない月にだけ渡す
        # 月の無い変更を受けるかは 状態を更新する が錠の中で決め、受けなかった物は 渡さなかった変更 に返す
        事実 = {k: v for k, v in (facts or {}).items() if k != "変更"}
        out = 状態を更新する(口, p, ym, kind, 事実=事実 if set(事実) - {"実行ID"} else None,
                           変更=[*_変更の並び(change), *_変更の並び((facts or {}).get("変更"))] or None)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    except (Exception, KeyboardInterrupt) as e:
        out = {"管理表更新完了": False, "赤": 出す.伏せる([f"{type(e).__name__}: {e}"]),
               "再開": "月次/月の表.py 同期（同じ会社・支給年月・回を指定）"}
        if change is not None:
            out.update({"保存した変更": change, "再開": out["再開"] + " --保存した変更（返したJSONを標準入力）"})
        elif a.保存した根拠 and facts is not None:
            out.update({"保存した根拠": facts, "再開": out["再開"] + " --保存した根拠（返したJSONを標準入力）"})
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 2


if __name__ == "__main__":
    sys.exit(main())
