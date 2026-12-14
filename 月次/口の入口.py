"""判断の口（殻が `python3 <file> <口> < 入力.json` で呼ぶ物）の入口の 1 つ。拒むの約束をここだけが持つ。

約束: 返りは JSON 1 つ。入力が JSON でない・形が崩れた・口の中で読めない物に当たった時は、どの例外でも
{"拒む": 訳} と終わりの値 2（殻は訳のまま止める）。traceback と終わりの値 1 で抜ける道を持たない。
口の名が無い・知らない（知らない口）は使い方の誤り＝{"拒む": 訳} と終わりの値 64（人に聞かず命令を直す）。
パックの誤り（口の引数.パックの誤りか＝読む名が無い・import できない など）は {"拒む": 訳（型・起きた所）} と終わりの値 70
（入力を直さず、パックを直すか版を戻す。入力の崩れの 2 に混ぜない）。
判断の赤は口が {"赤": [...]} で返す（終わりの値 0）。

  from 月次.口の入口 import 拒む, 回す
  if __name__ == "__main__":
      回す(_口)
"""
import json
import sys

import 口の引数


class 拒む(Exception):
    """入力の形が崩れた（判断の赤ではない）。"""


class 知らない口(拒む, 口の引数.知らない口):
    """口の名が無い・知らない＝使い方の誤り（終わりの値 64）。"""


def 拒む訳(e: BaseException) -> str:
    """例外を拒むの訳に。口が決めた 拒む は訳のまま、それ以外は形が崩れた訳に型の名を添える。"""
    if isinstance(e, 拒む):
        return str(e)
    if isinstance(e, json.JSONDecodeError):
        return f"入力が JSON でない（{e.msg}・{e.lineno} 行 {e.colno} 字）"
    if 口の引数.パックの誤りか(e):
        所 = 口の引数.起きた所(e)
        return f"パックの誤り＝入力を直しても通らない（{type(e).__name__}: {e}{'・' + 所 if 所 else ''}）"
    return f"入力の形が崩れた＝読めない（{type(e).__name__}: {e}）"


def 回す(口, 名たち, argv=None, stdin=None, stdout=None) -> int:
    """argv[1] の口を stdin の JSON で回し、返りを stdout へ。拒む時は終わりの値 2、口の名が無い・知らない時は 64、
    パックの誤りは 70 で抜ける。
    口の名は stdin を読む前に 名たち と照らす（打ち間違いの名に空・崩れた stdin が来ても 2 でなく 64）。"""
    argv = sys.argv if argv is None else argv
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    try:
        if len(argv) != 2:
            raise 知らない口("口の名を 1 つ渡す: python3 <file> <口> < 入力.json")
        if argv[1] not in 名たち:
            raise 知らない口(f"知らない口: {argv[1]}（{'・'.join(名たち)}）")
        out = 口(argv[1], json.load(stdin))
        text = json.dumps(out, ensure_ascii=False, indent=1)
    except Exception as e:   # 既定で止める＝どの崩れも拒むの約束で返す
        json.dump({"拒む": 拒む訳(e)}, stdout, ensure_ascii=False)
        stdout.write("\n")
        sys.exit(口の引数.使い方の誤り if isinstance(e, 知らない口)
                 else 口の引数.パックの誤り if 口の引数.パックの誤りか(e) else 2)
    stdout.write(text + "\n")
    return 0
