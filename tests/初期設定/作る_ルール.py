"""試験の作り物のマスタを、毎月の段が読む形（締めのルール・計算のルール の縦の行）へ寄せる試験の道具。

試験は会社・勤務の型・社員 の横の列で値を書くと読みやすいので、その書き方のまま、項目の値を
段＝会社／勤務の型／人 のルールの行へ移す（会社の事実・社員の事実の列は元のタブに残す）。事務所 は毎月の段が読まない＝落とす。
本番の移しは 道具/移し/ の仕事（ここは試験の入力を作るだけ）。
"""
import importlib.util
import sys
from pathlib import Path

根 = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(根))
_spec = importlib.util.spec_from_file_location("初期設定_段の解決_作る_ルール", 根 / "初期設定" / "段の解決.py")
_段 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_段)
_辞書 = {it["項目"]: it for it in _段.口.項目たち()}
_タブ = {v: k for k, v in _段.ルールのタブ.items()}   # 仕事 → タブ


def ルールの行(c: str, 段: str, 対象: str, 名: str, 値, 適用開始: str = "", 出所: str = "") -> tuple[str, dict]:
    """(タブの名, 行)。タブは項目の 仕事 から（辞書に無い名は 計算のルール＝解く が知らない名として知らせる）。"""
    タブ = _タブ.get((_辞書.get(名) or {}).get("仕事"), "計算のルール")
    行 = {"会社": c, "段": 段, "対象": 対象, "項目": 名, "値": 値, "適用開始": 適用開始}
    if 出所:
        行["出所"] = 出所
    return タブ, 行


def 縦へ(**タブ) -> dict:
    """横の列で書いた試験のマスタ → 毎月の段が読む形（値はルールのタブの行）。渡された物を書き換えない。"""
    タブ = dict(タブ)
    タブ.pop("事務所", None)
    縦 = {"締めのルール": list(タブ.get("締めのルール", ())), "計算のルール": list(タブ.get("計算のルール", ()))}

    def 足す(*a, **k):
        t, 行 = ルールの行(*a, **k)
        縦[t].append(行)

    会社 = []
    for r in タブ.get("会社", ()):
        名 = str(r.get("項目", ""))
        if 名 in _段.会社の事実:
            会社.append(r)
        else:
            足す(r.get("会社", ""), "会社", "", 名, r.get("今の値", ""), str(r.get("適用開始", "") or ""))
    型 = []
    for r in タブ.get("勤務の型", ()):
        残す = {}
        for 名, v in r.items():
            if "." in str(名) and v not in ("", None):
                足す(r.get("会社", ""), "勤務の型", str(r.get("型の名", "")), 名, v)
            elif "." not in str(名):
                残す[名] = v
        型.append(残す)
    社員 = []
    for r in タブ.get("社員", ()):
        残す = {}
        for 名, v in r.items():
            if ("." in str(名) and 名 not in _段.社員の事実 and 名 not in _段.年度つきの名
                    and v not in ("", None)):
                足す(r.get("会社", ""), "人", str(r.get("NO", "")).strip(), 名, v)
            elif "." not in str(名) or 名 in _段.社員の事実 or 名 in _段.年度つきの名:
                残す[名] = v
        社員.append(残す)
    if "会社" in タブ:
        タブ["会社"] = 会社
    if "勤務の型" in タブ:
        タブ["勤務の型"] = 型
    if "社員" in タブ:
        タブ["社員"] = 社員
    return {**タブ, **縦}


def 縦で解く(段, 支給月, /, **タブ) -> dict:
    """横の列で書いた作り物のマスタを、毎月の段が読むルールのタブの行（会社→勤務の型→人）へ寄せて 段.解く へ。
    段 は呼ぶ試験が読んだ 段の解決 の module（試験が待つ 段の誤り などの型をその module の物に揃える）。"""
    return 段.解く(支給月, **縦へ(**タブ))
