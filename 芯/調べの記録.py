"""調べの記録（R2）: 値を何で確かめたか（方法と出所）を 1 行ずつ残し、同じ資料の版を調べ直さないための形。

1 行 = {"項目", "会社", "人"(会社の値なら None), "値"(決まらない時 None), "方法": 書類|検算|原本|答え,
        "出所": {"資料", "場所", "原文", "照らした月"(検算の時だけ・2 か月以上)}, "日付", "資料の版"}
- 置き場（マスタの列か別のタブか）は未確認（L17）＝芯は行の形だけを持つ。入口・出口の形は知らない。
- 形の外の行は ValueError（黙って読み飛ばさない）。
"""
from __future__ import annotations

方法たち = ("書類", "検算", "原本", "答え")
行の鍵 = ("項目", "会社", "人", "値", "方法", "出所", "日付", "資料の版")
出所の鍵 = ("資料", "場所", "原文")
照らした月の鍵 = "照らした月"
照らした月の少なさ = 2


def _字か(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def 行を照らす(行) -> None:
    """1 行の形を照らし、外れていれば ValueError（訳を全部並べる）。"""
    if not isinstance(行, dict):
        raise ValueError("調べの記録の行が表（dict）でない")
    訳: list[str] = []
    無い = [k for k in 行の鍵 if k not in 行]
    余り = [k for k in 行 if k not in 行の鍵]
    if 無い:
        訳.append(f"鍵が無い: {'・'.join(無い)}")
    if 余り:
        訳.append(f"知らない鍵: {'・'.join(map(str, 余り))}")
    for k in ("項目", "会社", "日付", "資料の版"):
        if k in 行 and not _字か(行[k]):
            訳.append(f"{k} が空か字でない")
    if "人" in 行 and 行["人"] is not None and not _字か(行["人"]):
        訳.append("人 は字か None")
    方法 = 行.get("方法")
    if "方法" in 行 and 方法 not in 方法たち:
        訳.append(f"方法「{方法}」が {'|'.join(方法たち)} の外")
    if "出所" in 行:
        訳 += _出所の訳(行["出所"], 方法)
    if 訳:
        raise ValueError("調べの記録の行が形の外: " + "／".join(訳))


def _出所の訳(出所, 方法) -> list[str]:
    if not isinstance(出所, dict):
        return ["出所 が表（dict）でない"]
    訳 = [f"出所.{k} が空か字でない" for k in 出所の鍵 if not _字か(出所.get(k))]
    余り = [k for k in 出所 if k not in (*出所の鍵, 照らした月の鍵)]
    if 余り:
        訳.append(f"出所に知らない鍵: {'・'.join(map(str, 余り))}")
    if 方法 == "検算":
        月 = 出所.get(照らした月の鍵)
        if not isinstance(月, list) or not all(_字か(m) for m in 月) or len(set(月)) < 照らした月の少なさ:
            訳.append(f"検算の出所.照らした月 は {照らした月の少なさ} か月以上の重ならない月の並び")
    elif 照らした月の鍵 in 出所:
        訳.append("出所.照らした月 は検算の時だけ")
    return 訳


def 調べ直すか(記録の行たち, 項目: str, 会社: str, 人: str | None, 資料の版: str) -> bool:
    """その項目・会社・人を、その資料の版で調べた行が在れば False（調べ直さない）・無ければ True。
    記録の行は全部照らす（形の外の行が 1 つでも在れば ValueError）。"""
    在る = False
    for 行 in 記録の行たち:
        行を照らす(行)
        if (行["項目"], 行["会社"], 行["人"], 行["資料の版"]) == (項目, 会社, 人, 資料の版):
            在る = True
    return not 在る
