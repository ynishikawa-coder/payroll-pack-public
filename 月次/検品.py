"""検品の命令（マスタ）: 流し込んだ後のマスタのセルを全部見て、不合格を全部返す（1 つ目で止めない・書かない・計算しない）。

順番（docs/設計/流し込みと検品.md §2）: LLM が並びを作る → 流し込み → この検品 → 不合格を LLM が直して流し込みへ戻る。
1 つのセルは 字の段（芯/検品.字の訳＝書き方の表の 1 つか）→ 中身の段（段の解決.セルの誤り＝計算が読むのと同じ形・範囲・読み手）
の順に見る。行は ID の段も見る（項目が置けるタブ・段・対象の ID・適用開始・同じ ID の行の重なり）。

見るタブ（段 2 の範囲）: 会社（今の値）・締めのルール と 計算のルール（値）・事務所の既定（今の値）。
空の値は数えない（その値が要る人が居るかは計算の手前の止めが人ごとに見る）。

不合格の 1 行: {人, タブ, 行の ID, 列, 値, 段, 訳, 書き方}。人は 人の段の行の NO（ほかは空＝会社の全員に効く行）。
"""
from __future__ import annotations

from 初期設定 import 型の口 as 口
from 初期設定 import 段の解決 as 段
from 芯 import 検品 as 芯の検品
from 芯 import 設定
from 芯.字 import 会社の照らし字

ID段 = "ID"   # 行の ID の不合格の段の名


def _空(v) -> bool:
    return v is None or not str(v).strip()


def _行(人, タブ, 行のID, 列, 値, 段名, 訳, 書き方="") -> dict:
    return {"人": 人, "タブ": タブ, "行の ID": 行のID, "列": 列, "値": 芯の検品.字(値),
            "段": 段名, "訳": 訳, "書き方": 書き方}


def _表に在る名か(名: str) -> bool:
    try:
        return 設定.名を確かめる(名) is not None
    except 設定.表に無い名:
        return False


def _中身の訳(名: str, v) -> str:
    """表に在る名は 段の解決.セルの誤り（書き込みの確かめの正本）・表に無く 項目.json に在る名は選べる値だけを見る。
    中身を見る途中で落ちたセルも不合格の 1 行にする（1 つのセルで命令を止めず、残りのセルを見続ける）。"""
    try:
        if _表に在る名か(名):
            return 段.セルの誤り(名, v, 形の決まらない名も止める=True)
        外 = 口.選べる値の外(名, v)
        return str(外) if 外 else ""
    except Exception as e:  # noqa: BLE001  中身の段が読めない字＝その値の不合格（命令の失敗にしない）
        return f"中身を見る途中で落ちた（{type(e).__name__}: {e}）＝書き方どおりに書き直す"


def セルの検品(名: str, v) -> tuple[str, str, str] | None:
    """1 つのセル → 合格なら None・不合格なら (段, 訳, 書き方)。空は None。"""
    if _空(v):
        return None
    if _表に在る名か(名):
        r = 芯の検品.一つを検品(名, v, _中身の訳)
        return (*r, 芯の検品.書き方の字(名)) if r else None
    s = 芯の検品.字(v)   # 表に無い名（会社の製品の項目・項目.json だけの名）は 1 行の字
    if s != s.strip() or "\n" in s or "\r" in s:
        return 芯の検品.字の段, "前か後ろの空白か改行がある", "改行の無い 1 行の字"
    訳 = _中身の訳(名, v)
    return (芯の検品.中身の段, 訳, "") if 訳 else None


def _適用開始の訳(v) -> str:
    return 設定.鍵の列で読めない訳("適用開始", v, 空でよい=True)


def _ID(*xs) -> str:
    return "/".join(str(x or "").strip() for x in xs)


def _重なり(タブ: str, 行たち: list[dict], 行のID) -> list[dict]:
    数: dict[tuple, list[dict]] = {}
    for r in 行たち:
        k = 段.マスタの行の鍵(タブ, r)
        if k is not None:
            数.setdefault(k, []).append(r)
    return [_行("", タブ, 行のID(rs[0]), "", "", ID段, f"同じ ID の行が {len(rs)} つある（1 つにする）")
            for rs in 数.values() if len(rs) > 1]


def _会社のタブ(行たち: list[dict]) -> list[dict]:
    out = []
    置ける = set(口.会社のタブの項目())

    def ID(r):
        return _ID(r.get("項目"), r.get("適用開始"))
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名:
            continue
        if 名 not in 置ける:
            out.append(_行("", "会社", ID(r), "項目", 名, ID段,
                           f"会社のタブに置かない項目（置けるのは {'・'.join(sorted(置ける))}。決まりは 締めのルール・計算のルール へ）"))
            continue
        if 訳 := _適用開始の訳(r.get("適用開始")):
            out.append(_行("", "会社", ID(r), "適用開始", r.get("適用開始"), ID段, 訳))
        if x := セルの検品(名, r.get("今の値")):
            out.append(_行("", "会社", ID(r), "今の値", r.get("今の値"), *x))
    return out + _重なり("会社", 行たち, ID)


def _ルールのタブ(タブ: str, 行たち: list[dict], 型の名: set, NOたち: set) -> list[dict]:
    out = []

    def ID(r):
        return _ID(r.get("段"), r.get("対象"), r.get("項目"), r.get("適用開始"))
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名:
            continue
        d, t = 段.段の鍵(r.get("段"), r.get("対象"))
        人 = t if d == "人" else ""
        id_ = ID(r)
        try:
            仕事のタブ = 口.ルールのタブ[口.仕事(名)]
        except (KeyError, ValueError):
            out.append(_行(人, タブ, id_, "項目", 名, ID段, "項目.json に無い項目（名を項目.json の名に直す）"))
            continue
        if 仕事のタブ != タブ:
            out.append(_行(人, タブ, id_, "項目", 名, ID段, f"{名} は {仕事のタブ} に置く項目"))
            continue
        if d not in 段.ルールの段:
            out.append(_行(人, タブ, id_, "段", r.get("段"), ID段, f"段は {'・'.join(段.ルールの段)} のどれか"))
            continue
        if 訳 := 口.ルールの行の段の外(d, 名):
            out.append(_行(人, タブ, id_, "段", d, ID段, 訳))
        if d == "会社" and str(r.get("対象") or "").strip():
            out.append(_行(人, タブ, id_, "対象", r.get("対象"), ID段, "会社の段の行は対象を空にする"))
        if d == "勤務の型" and t not in 型の名:
            out.append(_行(人, タブ, id_, "対象", t, ID段, f"勤務の型のタブに無い型の名（在るのは {'・'.join(sorted(型の名)) or '無し'}）"))
        if d == "人" and t not in NOたち:
            out.append(_行(人, タブ, id_, "対象", t, ID段, "社員のタブに無い NO"))
        if 訳 := _適用開始の訳(r.get("適用開始")):
            out.append(_行(人, タブ, id_, "適用開始", r.get("適用開始"), ID段, 訳))
        if x := セルの検品(名, r.get("値")):
            out.append(_行(人, タブ, id_, "値", r.get("値"), *x))
    return out + _重なり(タブ, 行たち, ID)


def _事務所(行たち: list[dict]) -> list[dict]:
    out = []
    for r in 行たち:
        名 = str(r.get("項目") or "").strip()
        if not 名 or 口.Driveの版の行か(r):
            continue
        id_ = _ID(名, r.get("適用開始"))
        if not _表に在る名か(名):
            try:
                口.項目(名)
            except KeyError:
                out.append(_行("", "事務所", id_, "項目", 名, ID段, "項目.json にも 芯/設定の表.json にも無い項目"))
                continue
        if x := セルの検品(名, r.get("今の値")):
            out.append(_行("", "事務所", id_, "今の値", r.get("今の値"), *x))
    return out


def _会社の行(行たち, 会社: str | None) -> list[dict]:
    行たち = 段.行たち(行たち or [])
    if not 会社:
        return 行たち
    c = 会社の照らし字(会社)
    return [r for r in 行たち if 会社の照らし字(r.get("会社")) == c]


def マスタの検品(マスタ: dict, 会社: str | None = None) -> list[dict]:
    """{タブ: 行} → 不合格の行の並び（全部・1 つ目で止めない）。会社 を渡せばその会社の行だけ見る（事務所の既定は全部）。
    Drive の読み（出口/出す.py の マスタのタブを読む）は会社で絞った後の行を渡す。"""
    m = {t: _会社の行(マスタ.get(t), 会社) for t in ("会社", "勤務の型", "社員", "締めのルール", "計算のルール")}
    型の名 = {str(r.get("型の名") or "").strip() for r in m["勤務の型"]} - {""}
    NOたち = {str(r.get("NO") or "").strip() for r in m["社員"]} - {""}
    out = _会社のタブ(m["会社"])
    for タブ in ("締めのルール", "計算のルール"):
        out += _ルールのタブ(タブ, m[タブ], 型の名, NOたち)
    out += _事務所(段.行たち(マスタ.get("事務所") or []))
    return out
