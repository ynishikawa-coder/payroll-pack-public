#!/usr/bin/env python3
"""月の表の共通更新口。会社×支給年月×回について保存済みの根拠から10工程を同期する。

業務の結果保存・再開記録・現在の実物の照合・管理表保存と読戻しを区別する。
同期だけで給与計算・勤怠の締め・成果物生成は行わない。旧①〜⑥の日付は履歴で、
現在の完了条件ではない。成果物を作っただけで旧⑥や最終納品を記録しない。
純な口の旧実行日の頼み、手動停止、旧形式の解除は互換の入口として残す。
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

頼みのする = "月の表の済んだ日"
回の名 = {"給与": "月", "月": "月", "賞与": "賞与"}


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
    （argparse で止めると命令の赤の形が崩れる）。月の引数を持つ命令はここを通す（tests/作り物/test_作り物_月の引数は6桁.py が見る）。"""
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


def 頼み(段: str, 支給年月の字, 回の字, *, 対象年月=None) -> dict:
    """純な道具が書く手順に入れる 済んだ日 の頼み（当てるのは 月次/書く手順を当てる.py）。段は 管理表.段たち の 1 つ。"""
    if 段 not in 表.段たち:
        raise 表.拒む(f"段 {段!r} は {'・'.join(表.段たち)} のどれか")
    x = {"する": 頼みのする, "段": 段, "支給年月": 支給年月(支給年月の字), "回": 回(回の字)}
    if 対象年月:
        x["対象年月"] = 支給年月(対象年月)
    return x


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


def 済んだ日を書く(口, 置き場: dict, 支給年月の字, 回の字, 段: str, *, 今日の字: str | None = None, 対象年月=None) -> list:
    """月の表のその段の 済んだ日 を書く（済んだ日が在れば書き直さない・前の形で済み の行は書かない）。返り: 当てた手順。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字), "段": 段,
          "今日": 今日の字 or 今日()}
    if 対象年月:
        入力["対象年月"] = 支給年月(対象年月)
    return _当てる(口, 置き場, 表.済んだ日(入力))


def 頼みを当てる(口, 置き場: dict, x: dict, *, 今日の字: str | None = None) -> list:
    """書く手順の 頼み（する: 月の表の済んだ日）→ 済んだ日を書く。"""
    return 済んだ日を書く(口, 置き場, x.get("支給年月"), x.get("回"), str(x.get("段") or ""), 今日の字=今日の字,
                     対象年月=x.get("対象年月"))


def 止まりを書く(口, 置き場: dict, 支給年月の字, 回の字, 止まり: str, 訳: str = "", *, 今日の字: str | None = None) -> list:
    """月の表の 止まり・止まりの訳 を書く（段の関所だけが呼ぶ・空の 止まり は外す）。返り: 当てた手順。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字),
          "止まり": 止まり, "止まりの訳": 訳, "今日": 今日の字 or 今日()}
    return _当てる(口, 置き場, 表.止まり(入力))


def 前の形を外す(口, 置き場: dict, 支給年月の字, 回の字, *, 今日の字: str | None = None) -> tuple[list, dict]:
    """月の表の 前の形で済み の行の 止まり・止まりの訳 を空にする（段の関所の 前の形を外す だけが呼ぶ・済んだ日 は書かない）。
    返り: (当てた手順, 前の値)。"""
    入力 = {**_置き場の入力(置き場, _読む(口, 置き場)), "支給年月": 支給年月(支給年月の字), "回": 回(回の字), "今日": 今日の字 or 今日()}
    手順, 前 = 表.前の形を外す(入力)
    return _当てる(口, 置き場, 手順), 前


def 本番対象か(置き場: dict, 支給年月の字) -> bool:
    """管理表の会社の設定で本番の範囲を判断する。対象年月・勤怠の日付では除かない。"""
    一覧 = 表.会社の一覧を読む(置き場.get("会社の一覧の格子") or [])
    c = 一覧.get(str(置き場.get("顧客ID") or ""))
    if c is None:
        raise 表.拒む("本番対象の会社を会社の一覧から特定できない")
    return 表.本番対象か(c, 支給年月(支給年月の字))


@contextmanager
def 同期の錠(置き場: dict):
    """同じ実行環境の管理表の更新を直列にする。別環境・手編集は前値と読戻しで検出する。

    月の無い行を足す時も同じ表の錠を取る（会社の違う同時appendも直列）。Sheetsの
    前値比較を原子的とは扱わない。同じ事務所への自動書込はこの実行経路へ集約する。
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


def 入力の指紋(口, 置き場: dict, 支給年月の字, 回の字) -> str:
    return 入力の根拠(口, 置き場, 支給年月の字, 回の字)["版"]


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


def _記録を置く(口, p, ym, kind, 事実, 変更, 失敗):
    # 新しい業務実行と、同じ実行の応答欠落後の再開を区別する。
    # 呼んだ側にも印を残すので、保存自体が失敗しても返却JSONから同じ印で再開できる。
    for v in (事実, 変更, 失敗):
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
    fid = 口.ファイルを置く(親, 名, json.dumps(中身, ensure_ascii=False, sort_keys=True).encode(), "application/json")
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
        if k in ("工程", "出した物", "関連記録", "実行ID", "実施日時"):
            continue
        if k in ("取り込んだ原本", "日の回答の反映根拠"):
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
            前の版 = (前.get("完了の人の版") if "完了の人の版" in 前 else 前.get("人の版")) or {}
            今の版 = f.get("人の版") or {}
            f["完了の鍵"] = sorted(set(前済んだ) | set(今済んだ))
            f["再処理の鍵"] = sorted(set(鍵たち(前.get("再処理の鍵"))) - set(今済んだ))
            f["完了の人の版"] = {**前の版, **{n: 今の版[n] for n in 今済んだ if n in 今の版}}
            f["根拠"] = list(dict.fromkeys([*(前.get("根拠") or []), *(f.get("根拠") or [])]))
        工程[名] = {**前, **f}
    if (事実 or {}).get("出した物"):
        保存時 = (事実.get("工程", {}).get("給与計算") or {}).get("人の版") or {}
        for x in 事実["出した物"]:
            old = out.get("成果物の根拠", {}).get(x["物"], {})
            version = lambda s: int(m.group(1)) if (m := re.search(r"_v(\d+)(?:\.[^.]+)?$", str(s))) else -1
            if version(old.get("版")) > version(x["名"]):
                continue
            人の版 = x.get("人の版") or 保存時
            out.setdefault("成果物の根拠", {})[x["物"]] = {
                "版": x["名"], "対象の鍵": x.get("対象の鍵"),
                "必要対象の鍵": x.get("必要対象の鍵"),
                "人の版": {n: 人の版[n] for n in (x.get("対象の鍵") or []) if n in 人の版},
                "成果物の人の版": deepcopy(x.get("成果物の人の版") or {}),
                "成果物の版": x.get("成果物の版", ""),
                "保存した内容の版": x.get("保存した内容の版", ""),
                "入力の指紋": x.get("入力の指紋", ""), "根拠": x["url"]}
    return out


def _関連を登録する(口, p, ym, kind, 事実):
    from 出口 import 出す
    from 月次.月の根拠 import 指紋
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
            版数 = lambda s: int(m.group(1)) if (m := re.search(r"_v(\d+)(?:\.[^.]+)?$", str(s))) else -1
            if 前 and 版数(前.get("今の版")) > 版数(x["名"]):
                continue  # 古い応答の再開で、後から保存した版を巻き戻さない。
            行たち.append({"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind, "物": x["物"],
                           "今の版": x["名"], "リンク": x["url"], "入力の指紋": x.get("入力の指紋", ""),
                           "対象の鍵": json.dumps(x.get("対象の鍵") or [], ensure_ascii=False), "更新日": 今日()})
        if 行たち:
            出す.管理表へ当てる(口, p[出す._管理表の鍵()], 表.書く({"タブ": "出した物", "今の値": g,
                "会社の一覧": p["会社の一覧の格子"], "受け持つ組": p.get("組", ""), "行たち": 行たち}))
    for x in 事実.get("関連記録") or []:
        名 = x.get("タブ")
        if 名 not in ("出した物", "突き合わせの記録", "確認ページ"):
            raise 表.拒む("月の実施記録は出した物・突き合わせの記録・確認ページへ書く")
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


def 状態を更新する(口, 置き場: dict, 支給年月の字, 回の字, *, 事実=None, 変更=None, 失敗=None) -> dict:
    """保存結果→再開記録→現在の根拠を再読→変更セルだけ保存→読戻し。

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
        if 事実 or 変更 or 失敗:
            _記録を置く(口, p, ym, kind, 事実, 変更, 失敗)
        入力 = 入力の根拠(口, p, ym, kind)
        p = 入力.get("置き場") or p
        # 前値の競合は新しい値を読んで組み直す。元の業務処理は繰り返さない。
        for 試行 in range(3):
            if 試行:
                入力 = 入力の根拠(口, p, ym, kind)
                p = 入力.get("置き場") or p
            g = _読む(口, p)
            rows = 表.行の辞書(表.月の表, g)
            key = {"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind}
            i = 表._探す(表.月の表, rows, key)
            前 = rows[i] if i is not None else None
            e = _根拠を読む(前, 口=口, 置き場=p, 支給年月=ym, 回=kind)
            済んだ = list(e.get("反映した記録") or [])
            初回 = {}
            for 名, x in _未反映の記録(口, p, ym, kind, 済んだ):
                if x.get("変更"):
                    e = 状態.変更を反映する(e, x["変更"], ym)
                f = x.get("事実") or {}
                _関連を登録する(口, p, ym, kind, f)
                e = _事実を重ねる(e, f)
                for n, fact in (f.get("工程") or {}).items():
                    if fact.get("保存済み"):
                        e.setdefault("直近の失敗", {}).pop(n, None)
                for n in f.get("成功した工程") or []:
                    e.setdefault("直近の失敗", {}).pop(n, None)
                if f.get("出した物") and "必要な成果物" not in f:
                    e["必要な成果物"] = sorted({a["物"] for a in f["出した物"]})
                for n, old in (("勤怠集計・確定", 表.段たち[3]), ("給与計算", 表.段たち[4])):
                    fact = f.get("工程", {}).get(n) or {}
                    if fact.get("保存済み") and fact.get("完了の鍵") and not (前 or {}).get(old):
                        初回.setdefault(old, x["記録日時"][:10])
                if x.get("失敗"):
                    fail = x["失敗"]
                    n = fail.get("工程") or "業務の保存"
                    e.setdefault("直近の失敗", {})[n] = {"日時": x["記録日時"],
                        "理由": fail.get("理由") or ["直近の処理が中断した"]}
                済んだ.append(名)
            _旧版の整理を確かめる(口, e)
            e = 根拠.保存済みを照らす(e, 入力)
            try:
                e = 根拠.原本を照らす(口, p, ym, e, 入力)
            except Exception as ex:
                for n in 状態.工程たち[:2]:
                    e.setdefault("工程", {})[n] = {"対象": None, "確認済み": False,
                        "理由": [f"原本の記録未確認: {type(ex).__name__}: {ex}"]}
            e["質問評価が現在"] = bool(根拠.原本取込が現在(e) and
                e.get("質問評価の版") == 根拠.確認事項評価の版(e, 入力))
            for 読む関数, 名たち in ((根拠.関連記録を読む, 状態.工程たち[6:]), (根拠.問いを読む, 状態.工程たち[2:4])):
                try:
                    e = (読む関数(口, p, ym, kind, e, 入力) if 読む関数 is 根拠.関連記録を読む else 読む関数(口, p, ym, e, 入力))
                except Exception as ex:
                    for n in 名たち:
                        e.setdefault("工程", {})[n] = {"対象": None, "確認済み": False,
                                                        "理由": [f"根拠の記録未確認: {type(ex).__name__}: {ex}"]}
            for n in 状態.期間の列:
                if 入力.get(n):
                    e[n] = 表.日(入力[n], n)
                elif (前 or {}).get(n) and n not in e:
                    e[n] = 前[n]
                if e.get(n):
                    e[n] = 表.日(e[n], n)
            e["反映した記録"] = list(dict.fromkeys(済んだ))
            e["状態更新日時"] = _今()
            for n in 状態.工程たち:
                e.setdefault("工程", {}).setdefault(n, {}).setdefault("待ち", "給与担当（実施者・記録の確認）")
            for n, fail in e.get("直近の失敗", {}).items():
                if n in 状態.工程たち:
                    f = e.setdefault("工程", {}).setdefault(n, {})
                    f["理由"] = list(dict.fromkeys([*(f.get("理由") or []),
                        *(f"直近の処理中断: {v}" for v in fail["理由"])]))
            値 = {**key, **初回, **状態.評価する(e, 前)}
            if e.get("直近の失敗"):
                中断 = [f"{n}: {'・'.join(f['理由'])}" for n, f in e["直近の失敗"].items()]
                値["残件"] = "直近の処理中断: " + "／".join(中断) + "／" + 値["残件"]
            # 完全な根拠を履歴へ保存・読戻ししてから、最後のセルに短い参照を置く。
            # 途中失敗では旧参照と未反映の実行記録から、業務を繰り返さず再開する。
            from 月次 import 月の根拠の保存 as 保存
            値.pop("進捗の根拠")
            commit = 保存.保存する(口, p, ym, kind, e)
            値 = 保存.表示を収める(値, commit)
            手順 = 表.書く({"タブ": 表.月の表, "今の値": g, "会社の一覧": p["会社の一覧の格子"],
                          "受け持つ組": p.get("組", ""), "行たち": [値], "今日": 今日(),
                          "_状態の口": True, "_段の口": True, "_起こす": i is None})
            try:
                _当てる(口, p, 手順)
                後 = 行を読む(口, p, ym, kind)
                if 後 is None or any(str(後.get(k) or "") != str(v or "")
                                    for k, v in 値.items() if k not in 初回):
                    raise drive口.版が違う("月の状態の読戻しが予定と違う")
                readback = _根拠を読む(後, 口=口, 置き場=p, 支給年月=ym, 回=kind)
                if json.dumps(readback, ensure_ascii=False, sort_keys=True) != json.dumps(e, ensure_ascii=False, sort_keys=True):
                    raise drive口.版が違う("月の状態の参照先の読戻しが予定と違う")
                return {"管理表更新完了": True, "書いた": len(手順), "全体状況": 後["全体状況"],
                        "次にすること": 後["次にすること"], "状態更新日時": 後["状態更新日時"],
                        "再開": "月次/月の表.py 同期（給与計算・出力を繰り返さず管理表だけ同期）"}
            except drive口.版が違う:
                if 試行 == 2:
                    raise
        raise 表.拒む("月の状態の更新が競合した")


def 実施記録を組む(口, p, ym, kind, 記録: dict) -> dict:
    """実施済みの送付・ソフト取込・照合・納品を、既存の履歴表の行へ変換する。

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
    facts = {"関連記録": [], **meta}
    if 名 == "原本受領":
        必要 = 記録.get("必要な原本")
        if not isinstance(必要, list) or any(not isinstance(x, str) or not x.strip() for x in 必要) or len(set(必要)) != len(必要):
            raise 表.拒む("必要な原本は重複の無いファイル名の並びで渡す（未受領の原本も含む）")
        if not 必要 and not 記録.get("不要の理由"):
            raise 表.拒む("原本が不要なら確認した不要の理由を渡す")
        return {**meta, "原本の対象": [{"名": n} for n in 必要], "原本対象の根拠": [根拠],
                "原本不要の理由": 記録.get("不要の理由", ""), "成功した工程": ["原本受領"]}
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
    if 名 in ("給与ソフト取込", "最終納品"):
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
                if 記録.get("目的") not in ("最終納品", "照合用") or not 記録.get("納品先"):
                    raise 表.拒む("送付目的（最終納品・照合用）と納品先が要る")
                if (base.get("納品版"), base.get("納品目的"), base.get("納品先")) == (v, 記録["目的"], 記録["納品先"]) and not 古い実施:
                    keys |= set(鍵たち(base.get("納品対象の鍵")))
                row.update({"納品日時": 日時, "納品版": v, "納品目的": 記録["目的"], "納品先": 記録["納品先"], "納品根拠": 根拠,
                            "納品対象の鍵": json.dumps(sorted(keys), ensure_ascii=False)})
            facts["関連記録"].append({"タブ": "出した物", "行": row})
    elif 名 == "給与ソフトとの照合":
        keys = 鍵たち(記録.get("対象の鍵"))
        if not keys or not 記録.get("給与ソフト出力"):
            raise 表.拒む("照合対象の鍵と給与ソフト出力の参照が要る")
        for k in ("差の行", "外した人", "突き合わせた人"):
            if isinstance(記録.get(k), bool) or not isinstance(記録.get(k), int) or 記録[k] < 0:
                raise 表.拒む(f"{k} は0以上の実測した整数で渡す")
        if 記録["突き合わせた人"] != len(keys):
            raise 表.拒む("突き合わせた人数と、実際に照合した対象の鍵の数が違う")
        facts["関連記録"].append({"タブ": "突き合わせの記録", "行": {"支給年月": ym, "回": kind,
            "照合日時": 日時, "照合版": json.dumps(list(版.values()), ensure_ascii=False), "照合根拠": 根拠,
            "給与ソフト出力": 記録["給与ソフト出力"], "対象の鍵": json.dumps(keys, ensure_ascii=False),
            **{k: str(記録[k]) for k in ("差の行", "外した人", "突き合わせた人")}, "更新日": 今日()}})
    else:
        raise 表.拒む("記録できる工程は原本受領・確認事項の評価・確認事項の送付・給与ソフト取込・給与ソフトとの照合・最終納品")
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


def 原本の版を照らす(口, p, 入力, 支給月=None):
    """読取前の原本の版が付いた手順だけ、書く前にも同じ内容か確認する。"""
    if not isinstance(入力, dict) or "原本の版" not in 入力:
        return
    expected = 入力["原本の版"]
    if not isinstance(expected, dict) or any(not isinstance(n, str) or not re.fullmatch(r"[a-f0-9]{64}", str(v)) for n, v in expected.items()):
        raise 表.拒む("原本の版は読取前の口が返した {原本の名: 内容の指紋} を渡す")
    if not 支給月:
        raise 表.拒む("原本の版を照らす支給年月を指定する")
    current = 原本の版を読む(口, p, 支給年月(支給月))
    if any(current.get(n) != v for n, v in expected.items()):
        raise 表.拒む("読取後に原本の内容が変わった（現在の原本を読み直して手順を作る）")


def 書込みの根拠(口, p, ym, kind, 入力) -> dict:
    """標準の台帳書込が成功した後、原本名と指紋だけを再開記録へ残す。

    書込みの手順の数値・原文を管理表や履歴へ重ねて保存しない。別月の候補を同期する
    場合はその月の原本を書いた手順だけを見る。実物の再読は共通の状態更新が行う。
    """
    from 月次 import 月の根拠 as 根拠
    facts = {}
    if kind == "月" and isinstance(入力, dict) and 入力.get("期待する勤怠"):
        resume = 入力.get("日の回答の再開入力") or {}
        proofs = 根拠.日の回答の根拠を組む(口, p, ym, 入力["期待する勤怠"], 確認ID=resume.get("実行ID"))
        if proofs:
            facts["日の回答の反映根拠"] = proofs
            facts["成功した工程"] = ["業務の保存"]
            if resume.get("実行ID"):
                facts["実行ID"] = resume["実行ID"]
    plans = 入力 if isinstance(入力, list) else next((入力[k] for k in ("書く手順", "手順", "残りの手順")
                                                  if isinstance(入力, dict) and isinstance(入力.get(k), list)), [])
    names = set()
    relevant = False
    from 月次 import 台帳へ書く
    for x in plans:
        tab = str(x.get("タブ") or "")
        if not any(n in tab for n in 根拠.原本を持つ台帳):
            continue
        logical = next((n for n in 根拠.原本を持つ台帳 if n in tab), None)
        headers = 台帳へ書く.形.見出し(logical) if logical else []
        for r in x.get("値") if isinstance(x.get("値"), list) else []:
            if isinstance(r, list):
                if not str(x.get("範囲", "")).startswith("A"):
                    continue
                r = dict(zip(headers, r))
            if not isinstance(r, dict) or not r.get("支給月"):
                continue
            if r.get("支給月") == "支給月":
                continue
            if 支給年月(r["支給月"]) != ym:
                continue
            relevant = True
            if r.get("原本の名前"):
                names.add(str(r["原本の名前"]))
    if not relevant:
        return facts
    expected = 入力.get("原本の版") if isinstance(入力, dict) else None
    if not expected or not names <= set(expected):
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


def 日の回答の再開入力(p, ym, kind, 期待, *, 実行ID=None):
    """業務処理前に、正規生成された期待値だけを未照合の再開入力へ包む。通常履歴には保存しない。"""
    from 月次 import 答えの書き戻し as 書
    if not isinstance(期待, list) or not 期待:
        raise 表.拒む("日の回答の期待勤怠を渡す")
    月たち = {支給年月(x.get("効く月")) for x in 期待 if isinstance(x, dict)}
    ym = 支給年月(ym) if ym else next(iter(月たち)) if len(月たち) == 1 else None
    if kind != "月" or not ym or 月たち != {ym} or any(not 書.期待する勤怠の証が合う(x, p["顧客ID"], ym) for x in 期待):
        raise 表.拒む("日の回答の原本・月・正規生成の証が合わない")
    out = {"顧客ID": p["顧客ID"], "支給年月": ym, "回": kind,
           "実行ID": 実行ID or uuid.uuid4().hex, "期待する勤怠": deepcopy(期待)}
    _実行IDを確かめる(out)
    return out


def 日の回答の再開入力を読む(p, 入力, *, ym=None, kind="月"):
    """外部JSONの対象と署名を検証する。実物の読取りも業務の書込みもしない。"""
    x = 入力.get("保存した日の回答", 入力) if isinstance(入力, dict) else None
    if (not isinstance(x, dict) or set(x) != {"顧客ID", "支給年月", "回", "実行ID", "期待する勤怠"}
            or not 同じ会社か(x.get("顧客ID"), p.get("顧客ID"))
            or not isinstance(x.get("支給年月"), str) or not re.fullmatch(r"\d{6}", x["支給年月"])
            or (ym is not None and x.get("支給年月") != ym) or x.get("回") != kind):
        raise 表.拒む("保存した日の回答の会社・月・回が復旧先と合わない")
    _実行IDを確かめる(x)
    return 日の回答の再開入力(p, ym or x["支給年月"], kind, x["期待する勤怠"], 実行ID=x["実行ID"])


def 保存した日の回答を照らす(口, p, ym, kind, 入力):
    """証拠生成前の読取中断を、同じ署名付き期待と保存済み実物の読合わせだけで再開する。"""
    from 月次 import 月の根拠 as 根拠
    x = 日の回答の再開入力を読む(p, 入力, ym=ym, kind=kind)
    proofs = 根拠.日の回答の根拠を組む(口, p, ym, x["期待する勤怠"], 確認ID=x["実行ID"])
    return {"日の回答の反映根拠": proofs, "成功した工程": ["業務の保存"], "実行ID": x["実行ID"]}


締め直しの工程 = ("勤怠集計・確定", "給与計算", "成果物作成", "給与ソフト取込", "給与ソフトとの照合", "最終納品")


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
    if set(facts) - {"工程", "出した物", "取り込んだ原本", "日の回答の反映根拠", "成功した工程", "旧版の整理", "必要な成果物", "答えの跡", "実行ID"}:
        raise 表.拒む("この再開口は保存済みの成果物・勤怠確定・原本取込の根拠だけを受ける")
    inp = 入力の根拠(口, p, ym, kind)
    place = inp.get("置き場") or p
    if facts.get("日の回答の反映根拠"):
        if kind != "月":
            raise 表.拒む("日の回答の反映根拠は月の勤怠だけに使う")
        根拠.日の回答の根拠を照らす(口, place, ym, facts["日の回答の反映根拠"])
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
            if not done <= closed or any(not (f.get("人の版") or {}).get(n) or
                    not (inp.get("勤怠の版") or {}).get(n) or
                    (f.get("人の版") or {}).get(n) != (inp.get("勤怠の版") or {}).get(n) for n in done):
                raise 表.拒む("保存した勤怠確定の根拠が現在の台帳と一致しない")
    if facts.get("取り込んだ原本"):
        current = 原本の版を読む(口, place, ym)
        sources = {str(r.get("原本の名前")) for n in 根拠.原本を持つ台帳
                   for r in inp.get("この月の台帳", {}).get(n, [])}
        if any(n not in sources or current.get(n) != f.get("版") for n, f in facts["取り込んだ原本"].items()):
            raise 表.拒む("保存した原本取込の根拠が現在の原本・台帳と一致しない")
    if not facts.get("出した物") and not facts.get("取り込んだ原本") and not facts.get("日の回答の反映根拠") and not facts.get("工程", {}).get("勤怠集計・確定"):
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
    復旧.add_argument("--保存した日の回答", action="store_true")
    ap.add_argument("--会社", required=True)
    支給年月の引数(ap)
    ap.add_argument("--回", default="月")
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名")
    a = ap.parse_args(argv)
    facts = change = day_resume = None
    try:
        ym, kind = 引数の支給年月(a.支給年月), 回(a.回)
        根 = a.根 or os.environ.get(drive口.根の変数名の既定)
        if not 根:
            raise 表.拒む("事務所の根を渡す")
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        p = 置.会社の置き場(口, 根, a.会社)
        if (a.保存した根拠 or a.保存した変更 or a.保存した日の回答) and a.する != "同期":
            raise 表.拒む("--保存した根拠・--保存した変更・--保存した日の回答 は同期でだけ使う")
        if a.する == "原本の版":
            print(json.dumps({"原本の版": 原本の版を読む(口, p, ym)}, ensure_ascii=False, indent=1))
            return 0
        facts = (実施記録を組む(口, p, ym, kind, json.load(sys.stdin)) if a.する == "記録" else
                 保存した根拠を照らす(口, p, ym, kind, json.load(sys.stdin)) if a.保存した根拠 else None)
        if a.保存した日の回答:
            day_resume = json.load(sys.stdin)
            facts = 保存した日の回答を照らす(口, p, ym, kind, day_resume)
        change = 保存した変更を照らす(口, p, ym, kind, json.load(sys.stdin)) if a.保存した変更 else None
        out = 状態を更新する(口, p, ym, kind, 事実=facts, 変更=change)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    except (Exception, KeyboardInterrupt) as e:
        out = {"管理表更新完了": False, "赤": 出す.伏せる([f"{type(e).__name__}: {e}"]),
               "再開": "月次/月の表.py 同期（同じ会社・支給年月・回を指定）"}
        if change is not None:
            out.update({"保存した変更": change, "再開": out["再開"] + " --保存した変更（返したJSONを標準入力）"})
        elif (a.保存した根拠 or a.保存した日の回答) and facts is not None:
            out.update({"保存した根拠": facts, "再開": out["再開"] + " --保存した根拠（返したJSONを標準入力）"})
        elif day_resume is not None:
            out.update({"保存した日の回答": day_resume.get("保存した日の回答", day_resume) if isinstance(day_resume, dict) else day_resume,
                        "再開": out["再開"] + " --保存した日の回答（返したJSONを標準入力）"})
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 2


if __name__ == "__main__":
    sys.exit(main())
