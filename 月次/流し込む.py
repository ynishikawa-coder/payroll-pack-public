#!/usr/bin/env python3
"""流し込む — LLM が作った並びを、会社のマスタと年の台帳（台帳_<支給年>）のタブへ字のまま（RAW）書き、書いた所を取り出して同じ字か見る 1 つの命令。
中身は見ない（検品は 月次/検品する.py・必ず流し込みの後に別に回す）。docs/設計/流し込みと検品.md §2・§4.1。

使い方:
  python3 月次/流し込む.py --会社 <顧客ID> [--根 <id>] [--鍵の変数名 GOOGLE_DRIVE_SA_JSON] [--代理の人の変数名 <変数名>] < 並び.json

- 標準入力: {"並び": [ {"タブ","ID","列","値","問いの番号"?} | {"タブ","行","問いの番号"?} , … ]}（形は 月次/流し込み.py の頭）。
  値の字が空（空白だけも）の行は 問いの番号 が要る。無い行は 書けなかった になり、その行は書かない（後から検品しない）。
- 書く: その ID の行が在ればそのセル・無ければ後ろに行を足す。もう同じ字ならそのセルは書かない。
  書く前に読んだ値と今の値を比べ、違えば書かない（別の窓が書いた＝読み直して打ち直す）。書く窓の札は drive口.開く が持つ。
  台帳のタブの行は支給月の年の台帳へ書く。その年の台帳が無ければ会社の根に型のタブ全部（見出しだけ）で作り、
  管理表「置き場」へ足してから書く（年の台帳の引き継ぎ＝流し込みと検品.md §5.1）。在る台帳に型のタブが欠けていれば
  型の名でタブを足し見出しだけを書く（在るタブは触らない）。
- 返り: {"流し込んだ", "会社", "書いたセル", "足した行", "同じだった", "入った字が違う": [{タブ（台帳は 台帳_<年>/タブ）, セル, 渡した字, 入った字}],
         "書けなかった": [{何番目, タブ, 行の ID, 列, 訳}], "道具の都合": [訳…],
         "替わった行": [{タブ, 年（マスタは null）, 行: {内の列: 値}}]（値が本当に替わった行の書いた後の形）}
  替わった行 が在れば、そのまま 月次/口.py 流し込みで替わった人を開く へ渡す（もう締めた人を 開いた にする＝締め直す。§5）。
  書けなかった＝置き場の誤り（タブ・列・ID の列が無い・ID の行が 2 つ・同じセルへ違う値）と、問いの番号の無い空欄。
  空欄以外は中身を理由に断らない。問いの番号はセルへ足さない。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。サービスアカウントの認証情報は環境の変数の名で受ける（値は受けない・出さない）。

exit: 64＝使い方の誤り（入力が JSON でない等）／0＝流し込んだ（書けなかった行が在っても 0。数を見る）／
      2＝道具の都合（別の窓が書いている・書く前に値が変わった・上限・途中まで書いた）か置き場が引けない。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ここ = Path(__file__).resolve().parent
根の場所 = ここ.parent
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))
import 口の引数  # noqa: E402
import drive口  # noqa: E402
from drive口.根を伏せる import idの形を伏せる as 伏せる  # noqa: E402
from 初期設定 import 型の口  # noqa: E402


def _並びを受ける(字: str) -> list:
    d = json.loads(字)
    if not isinstance(d, dict) or not isinstance(d.get("並び"), list):
        raise ValueError("標準入力は {\"並び\": [...]} の JSON")
    return d["並び"]


def main(argv: list[str] | None = None, 入力: str | None = None) -> int:
    ap = 口の引数.引数の読み(description="並びを会社のマスタへ字のまま流し込む（中身は見ない・検品は別の命令）")
    ap.add_argument("--会社", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 出す(code, out):
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code

    try:
        並び = _並びを受ける(sys.stdin.read() if 入力 is None else 入力)
    except ValueError as e:   # JSONDecodeError も ValueError
        return 出す(64, {"流し込んだ": False, "赤": [f"入力: {e}"]})

    from drive口 import 置き場 as 置
    from 月次 import 流し込み
    段 = "根を受け取る"
    try:
        根 = 置.根を受け取る(a.根)
        段 = "Drive を開く"
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        段 = "会社を引く"
        会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        段 = "タブを読む"
        場たち = list(流し込み.場たち(並び))
        if any(年 is not None and 型の口.台帳の名(年) not in 会社の置き場 for _, 年 in 場たち):
            作った = [_台帳を作る(口, 会社の置き場, 年) for 年 in dict.fromkeys(年 for _, 年 in 場たち if 年 is not None)
                    if 型の口.台帳の名(年) not in 会社の置き場]
            段 = "台帳を置き場へ登録する"
            _置き場へ足す(口, 根, 会社の置き場, 作った)
            会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        格子たち, シートid, タブの名 = {}, {}, {}
        在る: dict[str, list[str]] = {}
        for p in 場たち:
            sid, 名 = _場を引く(口, 会社の置き場, p, 在る)
            シートid[p], タブの名[p] = sid, 名
            格子たち[p] = 口.表を読む(sid, drive口.範囲(名))
    except Exception as e:  # noqa: BLE001  置き場が引けない＝流し込みの行は何も書いていない
        return 出す(2, {"流し込んだ": False, "赤": 伏せる([f"{段} で止まった: {type(e).__name__}: {e}"])})

    組 = 流し込み.組む(並び, 格子たち, 会社の置き場["顧客ID"])
    道具の都合: list[str] = []
    渡した: list[tuple] = []          # (場, 行, 列, 字)＝読み直して比べるセル
    書いたセル = 足した行 = 0
    替わった: list[dict] = []       # 書けた本の値が替わった行（締めた人を開く口へ渡す）
    for sid in dict.fromkeys(シートid[p] for p in list(組["書く"]) + list(組["足す"])):
        書く, 前の値, ここで渡した = [], [], []
        広げる: dict[str, tuple[int, int]] = {}
        この本の場 = [p for p in 場たち if シートid[p] == sid]
        for p in この本の場:
            名 = タブの名[p]
            for n, c, v, 前 in 組["書く"].get(p, []):
                書く.append((drive口.範囲(名, f"{drive口.列の字(c)}{n}"), [[v]]))
                前の値.append([[前]] if 前 else [])
                ここで渡した.append((p, n, c, v))
            行たち = 組["足す"].get(p, [])
            if 行たち:
                始め = len(格子たち[p]) + 1
                幅 = len(格子たち[p][0])
                書く.append((drive口.範囲(名, f"A{始め}:{drive口.列の字(幅)}{始め + len(行たち) - 1}"), 行たち))
                前の値.append([])
                広げる[名] = (始め + len(行たち) - 1, 幅)
                ここで渡した += [(p, 始め + k, j + 1, v) for k, r in enumerate(行たち) for j, v in enumerate(r)]
        try:
            if 広げる:
                大きさ = 口.格子を読む(sid)
                for 名, (行, 列) in 広げる.items():
                    今の行, 今の列 = 大きさ.get(名, (0, 0))
                    if 行 > 今の行 or 列 > 今の列:
                        口.格子を広げる(sid, 名, max(行, 今の行), max(列, 今の列))
            口.表へまとめて書く(sid, 書く, 前の値=前の値)
        except Exception as e:  # noqa: BLE001  道具の都合はそのとおりの言葉で返す（中身の誤りではない）
            道具の都合.append(_都合の言葉(e))
        else:
            替わった += [{"タブ": p[0], "年": p[1], "行": r} for p in この本の場 for r in 組["替わった行"].get(p, [])]
            書いたセル += sum(len(組["書く"].get(p, [])) for p in この本の場)
            足した行 += sum(len(組["足す"].get(p, [])) for p in この本の場)
        渡した += ここで渡した

    違う = []
    if 渡した:   # 書けたか書けなかったかに関わらず、書いた所を取り出して渡した字と比べる
        try:
            範囲たち = [drive口.範囲(タブの名[p], f"{drive口.列の字(c)}{n}") for p, n, c, _ in 渡した]
            読んだ = []
            for sid in dict.fromkeys(シートid[p] for p, *_ in 渡した):
                idx = [i for i, (p, *_) in enumerate(渡した) if シートid[p] == sid]
                格 = drive口.まとめて読む(口, sid, [範囲たち[i] for i in idx])
                読んだ += [(i, (g[0][0] if g and g[0] else "")) for i, g in zip(idx, 格)]
            字 = [s for _, s in sorted(読んだ)]
            違う = 流し込み.比べる([(_場の字(p), n, c, v) for p, n, c, v in 渡した], ["" if s is None else str(s) for s in 字])
        except Exception as e:  # noqa: BLE001
            道具の都合.append("書いた所を取り出せない: " + _都合の言葉(e))
    out = {"流し込んだ": not 道具の都合, "会社": 会社の置き場.get("会社"), "書いたセル": 書いたセル, "足した行": 足した行,
           "同じだった": 組["同じだった"], "入った字が違う": 違う, "書けなかった": 組["書けなかった"], "道具の都合": 伏せる(道具の都合),
           "替わった行": 替わった}
    return 出す(2 if 道具の都合 else 0, out)


def _場の字(p) -> str:
    t, 年 = p
    return t if 年 is None else f"{型の口.台帳の名(年)}/{t}"


def _場を引く(口, 会社の置き場, p, 在る) -> tuple[str, str]:
    """場（タブ, 年|None）→ (シートの id, Drive のタブの名)。年の台帳に型のタブが欠けていれば足して見出しを書く。"""
    from drive口 import 置き場 as 置
    from 月次 import 台帳の形 as 形
    t, 年 = p
    if 年 is None:
        シート = 型の口.名("マスタ")
        本 = 型の口.タブの本(シート, t)
        if 本 not in 会社の置き場:
            raise 置.引けない(f"事務所の根 に「{本}」が無い")
        sid = 会社の置き場[本]
        名たち = 在る.setdefault(sid, 口.タブを並べる(sid))
        名 = 型の口.タブの名(シート, t)
        if 名 not in 名たち:
            raise 置.引けない(f"{本} に「{名}」タブが無い")
        return sid, 名
    sid = 会社の置き場[型の口.台帳の名(年)]
    名たち = 在る.setdefault(sid, 口.タブを並べる(sid))
    名 = 形.在るタブの名(t, 名たち)
    if 名 not in 名たち:   # 前の版の形の台帳（型のタブが欠けた）＝型の名でタブを足し見出しだけを書く（在るタブは触らない）
        名 = 形.Driveのタブの名(t)
        口.タブを足す(sid, [名])
        _見出しを書く(口, sid, 名, 形.見出し(t))
        名たち.append(名)
    elif not 口.表を読む(sid, drive口.範囲(名, "1:1")):   # 足した後で見出しを書く前に止まった空のタブ
        _見出しを書く(口, sid, 名, 形.見出し(t))
    return sid, 名


def _見出しを書く(口, sid, 名, 見出し) -> None:
    if len(見出し) > drive口.新しいタブの格子[1]:
        口.格子を広げる(sid, 名, 1, len(見出し))
    口.表へ書く(sid, drive口.範囲(名, "A1"), [list(見出し)])


def _台帳を作る(口, 会社の置き場, 年: int) -> dict:
    """会社の根に 台帳_<年> を型のタブ全部（見出しだけ）で作る → 置き場の行の値（行は流し込みで書く＝ここは型の空のタブだけ）。"""
    from 月次 import 台帳の形 as 形
    from 月次 import 流し込み
    名たち = [形.Driveのタブの名(k) for k in 流し込み.台帳のタブたち()]
    名 = 型の口.台帳の名(年)
    sid = 口.シートを作る(会社の置き場["会社の根"], 名, 名たち)
    for k, t in zip(流し込み.台帳のタブたち(), 名たち):
        _見出しを書く(口, sid, t, 形.見出し(k))
    return {型の口.顧客IDの列(): 会社の置き場["顧客ID"], "会社": 会社の置き場["会社"], "組": 会社の置き場["組"], "物": 名, "ID": sid}


def _置き場へ足す(口, 根, 会社の置き場, 値) -> None:
    """作った年の台帳を管理表「置き場」へ足す（始めた会社を当てる と同じ 書く手順を当てる の「行を足す」）。"""
    from drive口 import 置き場 as 置
    from 月次 import 書く手順を当てる
    物 = 置.事務所の物(口, 根)
    code, out = 書く手順を当てる.当てる(口, 物, {"手順": [{"する": "行を足す", "ファイル": 型の口.道("事務所", 型の口.管理表の役),
                                               "タブ": 型の口.タブの名(型の口.管理表の役, "置き場"), "値": 値}]})
    if code != 0:
        raise 置.引けない("作った台帳を管理表「置き場」へ足せない（書く手順を当てる が "
                        f"{code} で止めた）: " + "／".join(map(str, out.get("赤") or [])))


def _都合の言葉(e: BaseException) -> str:
    from drive口.書く窓の札 import 札が取れない
    if isinstance(e, 札が取れない):
        return "別の窓が書いている最中（書く窓の札が取れない）＝その窓が終わってから打ち直す"
    if isinstance(e, drive口.版が違う):
        return "書く前に値が変わっていた（読んだ後に別の手が書いた）＝何も書いていない。打ち直す（読み直して組み直す）"
    if isinstance(e, drive口.途中まで書いた):
        return f"途中まで書いた（{e.塊の数} 塊のうち {e.済んだ数} 塊を書いた）＝打ち直す（書けた所は 同じだった になる）"
    if isinstance(e, drive口.上限):
        return f"Sheets の上限に当たった（{e}）＝間を置いて打ち直す"
    if isinstance(e, drive口.読み直しが違う):
        return "書いた後に読み直した値が渡した字と違う（入った字が違う の行を見る）"
    return f"{type(e).__name__}: {e}"


if __name__ == "__main__":
    sys.exit(main())
