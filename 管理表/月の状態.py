"""月の現在の状態を、保存先を照らした根拠から評価する純な口。

入力は ``{"工程": {工程の名: 根拠}, ...}``。根拠には対象数・有効な完了数・
単位・確認済み・参照を渡す。根拠は工程を終えた口が書いた物で、まだ誰も書いていない工程（空の根拠）は未着手。ここは実行の関所ではなく、
一部の人が止まっていても残りの人を進められる状態表示である。

版は現在の意味のある入力の版、結果の版は保存済み結果が使った版。
人別のキーは呼ぶ側が今の対象に当てて数へ集める。対象や根拠を読めなかった時は
確認済みにせず、未知を0件にしない。金額・原本の写しは持たない。
"""
from __future__ import annotations

from copy import deepcopy
import json
import re

# 9 工程の並びの正本（文書は写さずここを指す）。管理表の列は名で引く＝列の並びは 管理表/型.json が持ち、この並びに頼らない
工程たち = (
    "原本受領", "原本読取・台帳取込", "勤怠集計・確定", "給与ソフト取込",
    "確認事項の送付", "回答・設定反映", "給与計算", "成果物作成", "最終納品",
)
状態たち = ("未着手", "一部完了", "完了", "不要", "要再処理", "記録未確認")
状態の列 = ("全体状況", *工程たち, "対象と完了数", "残件", "次にすること", "待ち先", "根拠", "状態更新日時", "進捗の根拠")
期間の列 = ("勤怠期間開始", "勤怠期間終了", "支給日", "納品期限")
単位の既定 = {
    "原本受領": "原本", "原本読取・台帳取込": "原本", "勤怠集計・確定": "人", "給与ソフト取込": "物",
    "確認事項の送付": "問", "回答・設定反映": "件", "給与計算": "人", "成果物作成": "物", "最終納品": "物",
}


class 根拠の誤り(ValueError):
    """根拠の数・範囲が不正。黙って丸めて完了にしない。"""


def _字(v) -> str:
    return str(v if v is not None else "").strip()


def _並び(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    if not isinstance(v, (list, tuple)):
        raise 根拠の誤り("理由・根拠・対象の鍵は文字列の並びで渡す")
    return list(dict.fromkeys(_字(x) for x in v if _字(x)))


def _数(v, 名: str) -> int | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise 根拠の誤り(f"{名}は0以上の整数か未知のNoneで渡す")
    return v


def _工程(名: str, e: dict) -> tuple[str, str, list[str]]:
    if not isinstance(e, dict):
        raise 根拠の誤り(f"{名}: 根拠を辞書で渡す")
    対象 = _数(e.get("対象"), f"{名}.対象")
    完了 = _数(e.get("完了"), f"{名}.完了")
    if 対象 is not None and 完了 is not None and 完了 > 対象:
        raise 根拠の誤り(f"{名}: 完了数が対象数を超えている")
    単位 = _字(e.get("単位")) or 単位の既定[名]
    根拠 = _並び(e.get("根拠"))
    理由 = _並び(e.get("理由"))
    確認済み = e.get("確認済み") is True
    版, 結果の版 = _字(e.get("版")), _字(e.get("結果の版"))
    古い = bool(版 and 結果の版 and 版 != 結果の版)
    再処理 = e.get("再処理") is True or 古い
    不要 = _字(e.get("不要の理由"))
    if not e:   # まだこの工程を終えた口が書いていない（状態は書いた口が書いた物だけで決める）
        状態, 理由 = "未着手", ["この工程を終えた口がまだ書いていない"]
    elif 再処理:
        状態 = "要再処理"
        if not 理由:
            理由 = ["現在の入力・版と保存済みの記録が一致しない" if 古い else "変更した対象を再処理する必要がある"]
    elif not 確認済み or 対象 is None or 完了 is None:
        状態 = "記録未確認"
        if not 理由:
            理由 = ["対象と実行記録を確認する"]
    elif 対象 == 0:
        if 不要 and 根拠:
            状態 = "不要"
        else:
            状態 = "記録未確認"
            if not 理由:
                理由 = ["対象が無いことの判定根拠と不要の理由を確認する"]
    elif 完了 > 0 and not 根拠:
        状態 = "記録未確認"
        if not 理由:
            理由 = ["保存先・実行の根拠を確認する"]
    elif 完了 == 対象:
        状態 = "完了"
    elif 完了 > 0:
        状態 = "一部完了"
        if not 理由:
            理由 = [f"{対象 - 完了}{単位}が未完了"]
    elif 根拠 and _並び(e.get("一部の根拠")):
        状態 = "一部完了"
        if not 理由:
            理由 = [f"{対象}{単位}のそれぞれが一部完了（全対象を満たす物はまだ無い）"]
    else:
        状態 = "未着手"
        if not 理由:
            理由 = [f"{対象}{単位}が未完了"]
    # 未確認の完了数や、指紋を照らしていない過去の件数を有効件数に見せない。
    有効数 = str(完了) if 完了 is not None and 確認済み and (完了 == 0 or 根拠) and not 古い else "?"
    if 再処理 and not e.get("有効数を確認済み"):
        有効数 = "?"
    数の字 = f"{有効数}/{対象 if 対象 is not None else '?'}{単位}"
    待ち数 = _数(e.get("答え待ち"), f"{名}.答え待ち")
    if 待ち数:
        待ちの字 = f"答え待ち {待ち数}問"   # 決まらない答えは答えの行を持たない＝開いた問いとして 答え待ち に入る
        数の字 += f"（{待ちの字}）"
        if 状態 not in ("完了", "不要"):
            理由 = [待ちの字, *理由]
    return 状態, 数の字, 理由


記録の確認の待ち = "事務所の担当（記録の確認）"


def _次と待ち(名, 状態, e):
    """次にすることと待ち先は組で決める。

    記録未確認は対象・根拠の記録が無い状態で、実施者の手待ちではない。根拠が
    自分の次にすることを言わない限り、待ち先は記録を確かめる事務所の担当にする
    （呼ぶ側が埋めた既定の待ちを、記録未確認の待ち先に見せない）。残件のある工程の根拠が
    待ちを持たない時は、その工程を実施する給与担当を待ち先にする（待ち先を空にしない）。
    """
    次 = _字(e.get("次"))
    if 状態 == "記録未確認":
        if 次:
            return 次, _字(e.get("待ち")) or 記録の確認の待ち
        return f"{名}の対象・根拠を確認する", 記録の確認の待ち
    return 次 or f"{名}の残件を処理する", _字(e.get("待ち")) or f"給与担当（{名}の実施）"


def 評価する(証拠: dict, 前: dict | None = None) -> dict:
    """確認した根拠 → 月の表へ書く現在の状態列（メモは返さない）。

    ``前``（今の月の表の行）は受けても読まない＝過去の完了を現在の証明に
    流用しない。保存済みの根拠を使う場合も呼ぶ側が現物と照らして証拠へ渡す。
    追加のキー（対象キー・完了キー・参照など）は返すJSONに全て保持する。
    共通同期口はこの完全な根拠を履歴へ保存し、月セルには短い参照だけを置く。
    ``状態更新日時`` は呼ぶ側が保存の時点を渡し、評価だけでは現在時刻を作らない。
    """
    if not isinstance(証拠, dict) or not isinstance(証拠.get("工程", {}), dict):
        raise 根拠の誤り("証拠と工程は辞書で渡す")
    工程 = 証拠.get("工程", {})
    知らない = set(工程) - set(工程たち)
    if 知らない:
        raise 根拠の誤り(f"知らない工程: {'・'.join(sorted(知らない))}")
    out, 数, 残り, 参照 = {}, [], [], []
    次 = 待ち = ""
    for 名 in 工程たち:
        e = 工程.get(名, {})
        状態, 数の字, 理由 = _工程(名, e)
        out[名] = 状態
        数.append(f"{名}: {数の字}")
        参照.extend(_並び(e.get("根拠")))
        if 状態 not in ("完了", "不要"):
            残り.append(f"{名}: {'・'.join(理由)}")
            if not 次:
                次, 待ち = _次と待ち(名, 状態, e)
    ss = list(out.values())
    if all(s == "不要" for s in ss):
        全体 = "不要"
    elif all(s in ("完了", "不要") for s in ss):
        全体 = "完了"
    elif "要再処理" in ss:
        全体 = "要再処理"
    elif any(s in ("完了", "一部完了") for s in ss):
        全体 = "一部完了"
    elif "記録未確認" in ss:
        全体 = "記録未確認"
    else:
        全体 = "未着手"
    try:
        記録 = json.dumps(証拠, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as e:
        raise 根拠の誤り("証拠はJSONに保存できる値で渡す") from e
    out.update({"全体状況": 全体, "対象と完了数": "・".join(数), "残件": "／".join(残り),
                "次にすること": _字(証拠.get("次にすること")) or 次,
                "待ち先": _字(証拠.get("待ち先")) or 待ち, "根拠": "\n".join(dict.fromkeys(参照)),
                "状態更新日時": _字(証拠.get("状態更新日時")), "進捗の根拠": 記録})
    for k in 期間の列:
        if k in 証拠:
            out[k] = 証拠[k]
    return out


def _年月(v, 名: str) -> str:
    s = _字(v)
    if not re.fullmatch(r"\d{4}(0[1-9]|1[0-2])", s):
        raise 根拠の誤り(f"{名}は6桁のYYYYMMで渡す")
    return s


def 影響する工程(変更: dict, 支給年月: str) -> tuple[str, ...]:
    """有効月と意味のある差から影響する工程だけを返す。実行はしない。

    種: 原本・勤怠・勤怠設定・給与設定・回答・成果物・納品先・問い。
    回答/問いの影響は ``工程`` で必要な段だけに限定できる。人の限定は
    ``変更を反映する`` が対象の鍵で行う。パックの版だけの変更と同じ指紋は無影響。
    """
    if not isinstance(変更, dict):
        raise 根拠の誤り("変更は辞書で渡す")
    ym = _年月(支給年月, "支給年月")
    if 変更.get("意味の変更") is False or 変更.get("種") in ("パックの版", "版更新", "並べ替え", "同一"):
        return ()
    before, after = 変更.get("前の指紋"), 変更.get("後の指紋")
    if before is not None and after is not None and before == after:
        return ()
    start = 変更.get("適用開始")
    end = 変更.get("適用終了")
    if start and ym < _年月(start, "適用開始"):
        return ()
    if end and ym > _年月(end, "適用終了"):
        return ()
    指定月 = 変更.get("支給年月")
    if 指定月 and ym != _年月(指定月, "変更の支給年月"):
        return ()
    指定 = 変更.get("工程")
    if 指定 is not None:
        names = _並び(指定)
        if set(names) - set(工程たち):
            raise 根拠の誤り("変更の工程に知らない名が在る")
        return tuple(s for s in 工程たち if s in names)
    後 = ("給与計算", "成果物作成", "給与ソフト取込", "最終納品")
    影響 = {
        "原本": ("原本読取・台帳取込", "勤怠集計・確定", *後),
        "勤怠": ("勤怠集計・確定", *後), "勤怠設定": ("勤怠集計・確定", *後),
        "給与設定": 後, "回答": ("回答・設定反映", *後),
        "成果物": ("給与ソフト取込", "最終納品"), "納品先": ("最終納品",),
        "問い": ("確認事項の送付", "回答・設定反映"),
    }
    種 = _字(変更.get("種"))
    if 種 not in 影響:
        raise 根拠の誤り(f"変更の種が読めない: {種!r}（影響する工程を明示してもよい）")
    return tuple(s for s in 工程たち if s in 影響[種])


def 変更を反映する(証拠: dict, 変更: dict, 支給年月: str) -> dict:
    """以前成功した根拠へ、影響する人・月・工程だけの再処理印を付ける。

    対象の鍵と完了の鍵が在れば無関係の人は触らず、有効な完了キーを残す。
    今の対象に当てた人別の証拠は、呼ぶ側がこの関数の後に載せる。
    同じ通知を繰り返しても再処理キーを重ねない。過去の結果を実行し直さない。
    """
    out = deepcopy(証拠)
    工程 = out.setdefault("工程", {})
    影響 = _並び(変更.get("対象の鍵"))
    for 名 in 影響する工程(変更, 支給年月):
        e = 工程.get(名)
        if not isinstance(e, dict):
            continue
        対象 = _並び(e.get("対象の鍵"))
        当たる = [k for k in 影響 if k in 対象] if 影響 and 対象 else 影響
        if 影響 and 対象 and not 当たる:
            continue
        完了キー = _並び(e.get("完了の鍵"))
        成功あり = bool(完了キー or (_数(e.get("完了"), f"{名}.完了") or 0) > 0 or e.get("再処理"))
        if not 成功あり:
            continue
        if "完了の鍵" in e:
            範囲 = 当たる if 影響 else list(dict.fromkeys([*完了キー, *_並び(e.get("再処理の鍵"))]))
            古いキー = [k for k in 完了キー if k in 範囲]
            if not 古いキー and not set(範囲).intersection(_並び(e.get("再処理の鍵"))):
                continue
            e["完了の鍵"] = [k for k in 完了キー if k not in 範囲]
            e["完了"] = len(e["完了の鍵"])
            e["有効数を確認済み"] = True
            e["再処理の鍵"] = list(dict.fromkeys([*_並び(e.get("再処理の鍵")), *古いキー]))
            if e.get("実施の版"):
                e["再処理の実施"] = {**e.get("再処理の実施", {}),
                    **{k: e["実施の版"].get(k, "") for k in 古いキー}}
        else:
            e["有効数を確認済み"] = False
        e["再処理"] = True
        訳 = _字(変更.get("理由")) or f"{変更.get('種') or '入力'}の変更がこの工程に効く"
        e["理由"] = list(dict.fromkeys([*_並び(e.get("理由")), 訳]))
        e["明示再処理の理由"] = list(dict.fromkeys([*_並び(e.get("明示再処理の理由")), 訳]))
    return out
