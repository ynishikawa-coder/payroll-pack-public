"""月の現在状態を補い、本番開始前の月を管理表から外す共通の移行。

列は「マスタのタブと列」が型から足す。この部品は追加後の実物を読み、
空の現在状態を記録未確認にする。旧六段の日・止まりの訳・利用者の列は保持し、
過去の出力や旧日付から送付・照合・納品を完了にしない。
本番開始支給月は会社の明示値だけを使い、空なら月を外さない。
削除案は標準runnerの全冊控え・前値比較・下から削除・読戻しを通る。
"""
from __future__ import annotations

from drive口 import 範囲
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 管理表 import 月の状態 as 状態
from 月次 import 月の根拠の保存 as 根拠の保存


def _字(v) -> str:
    return "" if v is None else str(v).strip()


def 組む(格子: list, 会社の格子: list) -> dict:
    """読んだ表から書くセル・外す行・解釈できない箇所を返す。Drive は開かない。"""
    out = {"書く": [], "外す": [], "問う": []}
    try:
        一覧 = 表.会社の一覧を読む(会社の格子)
        h = 表.今の見出し(表.月の表, 格子)
    except 表.拒む:
        out["問う"].append({"顧客ID": "", "行": 1, "列": "見出し", "問い": "会社と月の表の必要な列を先に型へ移す"})
        return out
    不明な会社 = set()
    for c, 会社 in 一覧.items():
        try:
            if _字(会社.get("本番開始支給月")):
                表.年月(会社["本番開始支給月"], "本番開始支給月")
        except 表.拒む:
            不明な会社.add(c)
            out["問う"].append({"顧客ID": c, "行": 会社.get("_行", 0), "列": "本番開始支給月",
                             "問い": "本番開始支給月を6桁の年月で確かめる。月を推測して除外しない"})

    初期 = 状態.評価する({})
    # 実行日時や期間は確認した証拠が無いので補わない。未知の工程と次の確認だけを置く。
    補う列 = {"全体状況", *状態.工程たち, "対象と完了数", "残件", "次にすること", "待ち先", "進捗の根拠"}
    鍵たち = {}
    for n, 生 in enumerate(格子[1:], 2):
        if not any(_字(x) for x in 生):
            continue
        row = {k: 生[i] if i < len(生) else "" for i, k in enumerate(h) if k}
        c = _字(row.get("顧客ID"))
        if c not in 一覧:
            out["問う"].append({"顧客ID": c, "行": n, "列": "顧客ID", "問い": "月の行の顧客IDを会社の一覧で確かめる"})
            continue
        if c in 不明な会社:
            continue
        try:
            ym, kind = 表.年月(row.get("支給年月"), "支給年月"), 表.回(row.get("回"))
            本番 = 表.本番対象か(一覧[c], ym)
        except 表.拒む:
            out["問う"].append({"顧客ID": c, "行": n, "列": "支給年月・回", "問い": "月の行の支給年月と回を確かめる"})
            continue
        if not 本番:
            out["外す"].append({"顧客ID": c, "行": n, "支給年月": ym, "回": kind, "読んだ行": list(生)})
            continue
        key = (c, ym, kind)
        if key in 鍵たち:
            out["問う"].append({"顧客ID": c, "行": n, "列": "鍵", "問い": "同じ会社・支給年月・回の月行が重なる。正しい行を確かめる"})
            # 重なる月については先の行も含め補わない。
            out["書く"] = [x for x in out["書く"] if x["行"] != 鍵たち[key]]
            continue
        鍵たち[key] = n
        不正 = [col for col in ("全体状況", *状態.工程たち) if _字(row.get(col)) and _字(row[col]) not in 状態.状態たち]
        if 不正:
            out["問う"].append({"顧客ID": c, "行": n, "列": "・".join(不正), "問い": "工程の状態が型の選択肢に無い。意味を確かめる"})
            continue
        if _字(row.get("進捗の根拠")):
            try:
                根拠の保存.セルを確かめる(str(row["進捗の根拠"]),
                                  {"顧客ID": c, "支給年月": ym, "回": kind})
            except (TypeError, ValueError):
                out["問う"].append({"顧客ID": c, "行": n, "列": "進捗の根拠", "問い": "進捗の根拠のJSON・工程・数を現在の型で読めない。元を確かめる"})
                continue
        for col, value in 初期.items():
            if col not in 補う列 or col not in h or not _字(value) or _字(row.get(col)):
                continue
            out["書く"].append({"顧客ID": c, "行": n, "セル": f"{表.列の字(h.index(col))}{n}", "列": col,
                              "前": row.get(col, ""), "値": value})
    return out


def _参照先を照らす(場, sid, 格子, 会社の格子, 案):
    """旧版の移行中も、登録された会社の履歴にある完全な根拠を読むだけで検証する。"""
    if not 格子 or "進捗の根拠" not in 格子[0] or any(x["列"] == "見出し" for x in 案["問う"]):
        return
    外す行 = {x["行"] for x in 案["外す"]}
    問う行 = {x["行"] for x in 案["問う"]}
    rows = []
    for n, 生 in enumerate(格子[1:], 2):
        if n in 外す行 | 問う行:
            continue
        row = {k: 生[i] if i < len(生) else "" for i, k in enumerate(格子[0]) if k}
        try:
            ref = 根拠の保存.セルを確かめる(row.get("進捗の根拠"))
        except (TypeError, ValueError):
            continue  # 形の問う物は組むが出す。会社・見出しの不明も版更新を止める。
        if 根拠の保存.参照か(ref):
            rows.append((n, row))
    if not rows:
        return
    # 会社の置き場は現行版を要求する。移行中は同じ登録の型を直接読み、
    # pointerのURLから親を推測せず、登録された履歴だけで検証する。
    try:
        g = 場.口.表を読む(sid, 範囲(型の口.タブの名("管理表", "置き場")))
        if 型の口.置き場の登録の赤(g, 会社の格子):
            raise ValueError("置き場の登録を確かめる")
        登録, 欠け = 型の口.登録の表を読む(g, "置き場")
        if 欠け:
            raise ValueError("履歴の登録の列が無い")
        履歴 = {r["顧客ID"]: r["ID"] for r in 登録 if r["物"] == 型の口.名("履歴")}
    except Exception:  # noqa: BLE001 — 読めない参照を成功や空の証拠へ変えず問う物へ残す。
        履歴 = {}
    for n, row in rows:
        try:
            p = {"顧客ID": row["顧客ID"], 型の口.名("履歴"): 履歴.get(row["顧客ID"])}
            根拠の保存.読む(場.口, p, row)
        except Exception:  # noqa: BLE001 — 元を残し、標準の版更新を止める。
            案["書く"] = [x for x in 案["書く"] if x["行"] != n]
            案["問う"].append({"顧客ID": row["顧客ID"], "行": n, "列": "進捗の根拠",
                             "問い": "登録された履歴の参照先・本文・SHA256を読戻せない。元の根拠を確かめる"})


def 照らす(場) -> None:
    """標準の移しを当てるが適用する案だけを返す。業務の未了は移行失敗にしない。"""
    点, r = 場.点, 場.結果
    本 = 型の口.Driveの名("管理表")
    if 本 not in 場.物:
        return
    sid = 場.物[本]
    ts = 場.口.タブを並べる(sid)
    D, C = 表.Driveのタブ(表.月の表), 表.Driveのタブ("会社")
    if D not in ts or C not in ts:
        return  # 構造の部品が不足タブを補う。
    g = 場.口.表を読む(sid, 範囲(D))
    companies = 場.口.表を読む(sid, 範囲(C))
    案 = 組む(g, companies)
    _参照先を照らす(場, sid, g, companies, 案)
    for x in 案["問う"]:
        c = x["顧客ID"] or 点.事務所
        r.誤り(c, "月の状態の移行で読めない", f"{x['列']}（{x['行']}行）")
        r.案(c, "問う物", {"本": 本, "タブ": C if x["列"] == "本番開始支給月" else D,
                           **{k: v for k, v in x.items() if k != "顧客ID"}})
    for x in 案["書く"]:
        r.誤り(x["顧客ID"], "月の現在状態が空", f"{x['列']}（{x['行']}行）")
        r.案(x["顧客ID"], "書く物", {"本": 本, "タブ": D, **{k: v for k, v in x.items() if k != "顧客ID"},
                                   "訳": "旧日付から完了を推測せず、現在の根拠を確認する状態へ移す"},
             点._セルの当て(sid, D, x["セル"], g))
    for x in 案["外す"]:
        r.誤り(x["顧客ID"], "本番開始前の月の行", f"{x['支給年月']} {x['回']}")
        r.案(x["顧客ID"], "消す物", {"本": 本, "タブ": D, "行": x["行"], "支給年月": x["支給年月"], "回": x["回"],
                                   "訳": "会社に明示された本番開始支給月より前。管理表を履歴に控えてから月行を除外する"},
             点._行の当て(sid, D, {"_行": x["行"], "_生": x["読んだ行"]}))
