#!/usr/bin/env python3
"""段の関所 — 毎月の流れの段（①原本の回収〜⑥突き合わせ・納品）の入口の 1 か所と、月の表の 止まり を書く 1 か所。

管理表「月の表」（1_月の表）の 顧客ID×支給年月×回 の行の、前の段の 済んだ日 が空なら次の段へ進めない。
各段の 済んだ日 はその段の道具だけが書く（管理表.段を書く道具）。関所は 済んだ日 を書かず、止まり・止まりの訳 だけを書く。
止まり が 前の形で済み の行（前の形の管理表で済んだ月）は回さない（入る は 飛ばした を返す＝書く道具は何も書かずに終える）。

使い方:
  python3 月次/段の関所.py 入る   --段 <1-6|段の名> --会社 <顧客ID> --支給年月 <YYYYMM> --回 <月|賞与> [--根 <id>] [--鍵の変数名 …] [--代理の人の変数名 …]
  python3 月次/段の関所.py 止める --段 <1-6|段の名|止めた> --訳 <字> --会社 … --支給年月 … --回 …   # 止まり・止まりの訳 を書く
  python3 月次/段の関所.py 外す   --会社 … --支給年月 … --回 …                                      # 止まり・止まりの訳 を空にする

- 入る: 段①は行が無くても通る（行を起こすのは事務所の道具＝① か事務所の段 月の行・月の段）。②から先は行が無い・前の段の 済んだ日 が空・止まり が 止めた の時は止める。
- 根の id は --根 か環境の変数 PAYROLL_OFFICE_ROOT_ID。鍵は環境の変数の名で受ける（値は受けない・出さない）。
exit: 0＝通った（止める／外す は書いた）／2＝止めた（訳は stdout の JSON の 赤）／3＝前の形で済み で飛ばした（何もしない・待ちに数えない）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

根の場所 = Path(__file__).resolve().parents[1]
if str(根の場所) not in sys.path:
    sys.path.insert(0, str(根の場所))

import drive口  # noqa: E402
from 管理表 import 管理表 as 表  # noqa: E402
from 月次 import 月の表 as 月  # noqa: E402

前の段が済んでいない = "前の段が済んでいない"
行が無い = "月の表の行が無い"


class 止めた(Exception):
    """関所で止めた（訳は文のまま返す）。"""


class 飛ばした(止めた):
    """止まり が 前の形で済み の行＝回さない（書く道具は何も書かずに終える・待ちに数えない）。"""


def 段の名(段) -> str:
    """1〜6・①〜⑥・段の名 → 段の名（管理表.段たち の字）。"""
    s = str(段).strip()
    for i, 名 in enumerate(表.段たち):
        if s in (名, 名[:1], str(i + 1)):
            return 名
    raise 止めた(f"形: 段は 1〜6（{'・'.join(表.段たち)}）のどれか（{s!r}）")


def 調べる(行: dict | None, 段, 対象: str = "") -> dict | None:
    """読んだ月の表の行で関所を照らす（Drive を開かない・試験と 入る が通る 1 か所）。"""
    名 = 段の名(段)
    if 表.前の形で済みか(行):
        raise 飛ばした(f"{対象} は {表.前の形で済み}（回さない）")
    if 行 and str(行.get("止まり") or "").strip() == 表.止めた:
        raise 止めた(f"{前の段が済んでいない}（{対象} は 止まり が {表.止めた}・訳: {行.get('止まりの訳') or '無し'}）")
    i = 表.段たち.index(名)
    if i == 0:
        return 行
    if 行 is None:
        raise 止めた(f"{行が無い}（{対象}＝行は {表.段たち[0]} の道具 {表.段を書く道具[表.段たち[0]]} が起こす）")
    空 = [s for s in 表.段たち[:i] if not str(行.get(s) or "").strip()]
    if 空:
        raise 止めた(f"{前の段が済んでいない}（{対象} の {'・'.join(空)} の 済んだ日 が空・"
                    f"止まり: {行.get('止まり') or '無し'}・訳: {行.get('止まりの訳') or '無し'}）")
    return 行


def 入る(口, 会社の置き場: dict, 支給年月, 回, 段) -> dict | None:
    """段の入口の関所。返り: 読んだ月の表の行（段①で行が無い時は None）。前の形で済み は 飛ばした、通さない時は 止めた。"""
    名 = 段の名(段)
    行 = 月.行を読む(口, 会社の置き場, 支給年月, 回)
    return 調べる(行, 名, f"{会社の置き場.get('顧客ID', '')}・{月.支給年月(支給年月)}・{月.回(回)}")


def 止める(口, 会社の置き場: dict, 支給年月, 回, 止まり, 訳: str) -> list:
    """月の表の 止まり（段の名か 止めた）と 止まりの訳 を書く。返り: 当てた手順（前の形で済み の行は空）。"""
    値 = 表.止めた if str(止まり).strip() == 表.止めた else 段の名(止まり)
    return 月.止まりを書く(口, 会社の置き場, 支給年月, 回, 値, 訳)


def 外す(口, 会社の置き場: dict, 支給年月, 回) -> list:
    """月の表の 止まり・止まりの訳 を空にする（前の形で済み の行は書き換えない）。"""
    return 月.止まりを書く(口, 会社の置き場, 支給年月, 回, "", "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="毎月の流れの段の入口の関所と止まり（月の表）")
    ap.add_argument("する", choices=("入る", "止める", "外す"))
    ap.add_argument("--段")
    ap.add_argument("--訳", default="")
    ap.add_argument("--会社", required=True)
    from 月次 import 月の表 as _月の表
    _月の表.支給年月の引数(ap)
    ap.add_argument("--回", required=True)
    ap.add_argument("--根")
    ap.add_argument("--鍵の変数名", default=drive口.鍵の変数名の既定)
    ap.add_argument("--代理の人の変数名", help="代わりの人（委任）の宛名が入った環境の変数の名（値は渡さない）")
    a = ap.parse_args(argv)

    def 返す(out: dict, code: int) -> int:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return code
    根 = a.根 or os.environ.get(drive口.根の変数名の既定)
    if not 根:
        return 返す({"赤": [f"根: --根 か 環境の変数 {drive口.根の変数名の既定} が要る"]}, 2)
    try:
        if a.する != "外す":
            if not a.段:
                raise 止めた(f"段: {a.する} は --段 が要る")
            if a.する == "入る":
                段の名(a.段)
        if a.する == "止める" and not a.訳.strip():
            raise 止めた("訳: 止める は --訳 が要る（止まりの訳）")
        月.引数の支給年月(a.支給年月)
        口 = drive口.開く(鍵の変数名=a.鍵の変数名, 代理の人の変数名=a.代理の人の変数名)
        from drive口 import 置き場 as 置
        会社の置き場 = 置.会社の置き場(口, 根, a.会社)
        if a.する == "入る":
            行 = 入る(口, 会社の置き場, a.支給年月, a.回, a.段)
            return 返す({"通った": 段の名(a.段), "月の表": 行}, 0)
        手順 = (止める(口, 会社の置き場, a.支給年月, a.回, a.段, a.訳) if a.する == "止める"
              else 外す(口, 会社の置き場, a.支給年月, a.回))
        return 返す({"書いた": len(手順)}, 0)
    except 飛ばした as e:
        return 返す({"飛ばした": str(e)}, 3)
    except (止めた, 表.拒む) as e:
        return 返す({"赤": [str(e)]}, 2)
    except Exception as e:  # noqa: BLE001  見られない・書けない＝止める（id は伏せる）
        from 出口 import 出す as 出
        return 返す({"赤": 出.伏せる([f"{type(e).__name__}: {e}"])}, 2)


if __name__ == "__main__":
    sys.exit(main())
