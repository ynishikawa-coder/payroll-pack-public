"""「この読みで進めます」の一覧（`docs/設計/設問の作り方.md` §10）。資料から読めた事・閉じた問い・
前任の未決のうち決定済みの物を、問いにせず 1 枚の一覧（項目・値・出所）で返す。事務所の担当者が目で見て、違えば直す。

受ける口は全部 `{項目, 値, 出所}` の辞書の列（閉じる段の返す一覧もこの形で渡す）。出所の無い行は受けない（止める）。
出所は字か {資料, 場所, 原文}（LLM の読み＝`閉じる読み` が `設問.閉じる` の 3 つ目の閉じ方として受ける形）。
同じ項目が幾つかの元から来れば先の元が勝ち、後の元は `ほかの出所` に並べる（黙って捨てない）。
"""
from __future__ import annotations

元の順 = ("資料から読めた", "閉じた問い", "前任の未決で決定済み")
根拠の欄 = ("資料", "場所", "原文")   # LLM の読みの出所（どの資料のどこに、何と書いてあったか）


def _出所の字(出所) -> str:
    """出所（字か {資料, 場所, 原文}）→ 一覧に見せる 1 行の字。dict は 3 欄が揃わなければ空（＝受けない）。"""
    if isinstance(出所, dict):
        v = [str(出所.get(k) or "").strip() for k in 根拠の欄]
        return f"{v[0]} {v[1]}「{v[2]}」" if all(v) else ""
    return str(出所 or "").strip()


def 閉じる読み(読み) -> dict[str, dict]:
    """`設問.閉じる` の 3 つ目の閉じ方（LLM が他の資料から読んだ値）の受け口。
    読み＝[{項目, 値, 出所: {資料, 場所, 原文}}] → {項目: {項目, 値, 出所(字), 根拠}}。
    出所の 3 欄の 1 つでも空・値が空・仮の行・同じ項目に違う値の行は受けない（ValueError＝読みで閉じずに止める）。"""
    out: dict[str, dict] = {}
    for x in 読み or ():
        if not isinstance(x, dict):
            raise TypeError(f"読み: 行は {{項目, 値, 出所}} の dict で渡す: {x!r}")
        名 = str(x.get("項目") or "").strip()
        if not 名:
            raise ValueError(f"読み: 項目 の無い行: {x!r}")
        出所 = x.get("出所")
        if not isinstance(出所, dict) or not _出所の字(出所):
            raise ValueError(f"読み: {名} の 出所 に {'・'.join(根拠の欄)} が揃っていない（出所の無い読みで閉じない）")
        if x.get("値") is None or str(x.get("値")).strip() == "":
            raise ValueError(f"読み: {名} の 値 が空（空の読みで閉じない）")
        if x.get("仮"):
            raise ValueError(f"読み: {名} は仮の読み（仮で閉じない）")
        r = {"項目": 名, "値": x["値"], "出所": _出所の字(出所),
             "根拠": {k: str(出所[k]).strip() for k in 根拠の欄}}
        if 名 in out and str(out[名]["値"]) != str(r["値"]):
            raise ValueError(f"読み: {名} に違う値の読みが 2 つある（{out[名]['値']}・{r['値']}）")
        out.setdefault(名, r)
    return out


def _行(x, 元: str) -> dict:
    if not isinstance(x, dict):
        raise TypeError(f"{元}: 行は {{項目, 値, 出所}} の dict で渡す: {x!r}")
    名, 出所 = str(x.get("項目") or "").strip(), _出所の字(x.get("出所"))
    if not 名:
        raise ValueError(f"{元}: 項目 の無い行: {x!r}")
    if not 出所:
        raise ValueError(f"{元}: {名} に 出所 が無い（出所の無い読みで進めない）")
    return {"項目": 名, "値": x.get("値"), "出所": 出所, "元": 元, "仮": bool(x.get("仮"))}


def 一覧(資料から読めた=(), 閉じた問い=(), 前任の未決で決定済み=()) -> list[dict]:
    """→ [{項目, 値, 出所, 元, 仮, ほかの出所}]（項目の初めて出た順）。仮＝事務所の見当で閉じた等、まだ決まっていない読み
    （閉じる段の 仮 をそのまま持つ。落とすと見当が決まった値に見える）。"""
    out: dict[str, dict] = {}
    for 元, xs in zip(元の順, (資料から読めた, 閉じた問い, 前任の未決で決定済み)):
        for x in xs or ():
            r = _行(x, 元)
            if r["項目"] in out:
                out[r["項目"]]["ほかの出所"].append({"値": r["値"], "出所": r["出所"], "元": 元, "仮": r["仮"]})
            else:
                out[r["項目"]] = {**r, "ほかの出所": []}
    return list(out.values())


def 会社の値から(会社の値: dict | None) -> list[dict]:
    """始める の入力 `会社の値`（{項目: {値, 書類の名}}）→ {項目, 値, 出所} の列。"""
    return [{"項目": 名, "値": v.get("値") if isinstance(v, dict) else v,
             "出所": f"書類 {v.get('書類の名')}" if isinstance(v, dict) and v.get("書類の名") else ""}
            for 名, v in (会社の値 or {}).items()]
