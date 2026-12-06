"""書く口の証を出す・照らすただ 1 か所（質問と回答の書く口と、設問の 月ごと と、照らす実物（月次/月の根拠.実物を読む）の読んだ証が使う）。

証は「正しい道が組んだ」印＝書く手順を当てる が 済・状態・月ごと の付いた問いの行を書いてよいかを、この印で決める。
印は手元の秘密の鍵による HMAC-SHA256＝値から式で組み直せない（前の形は公の式の sha256 で、手で組んだ手順が同じ印を
付けられた）。鍵は repo の外（`$XDG_STATE_HOME/payroll-pack/`、無ければ `~/.local/state/payroll-pack/`）に初めて
使う時に作り（所有者だけ読める）、出力・手順・記録のどこにも出さない。鍵が無い・作り直された時は前の証が全部合わない
＝手順を組み直す（既定で止める）。この file の外で証を組まない・式を写さない。
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path

_鍵の名 = "書く口の証の鍵"
_鍵たち: dict[str, bytes] = {}


def _鍵の場所() -> Path:
    根 = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(根) / "payroll-pack" / _鍵の名


def _鍵() -> bytes:
    場所 = _鍵の場所()
    if str(場所) in _鍵たち:
        return _鍵たち[str(場所)]
    場所.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(場所.parent, 0o700)   # 先に在ったフォルダにも当てる（このフォルダは鍵だけの置き場）
    try:
        fd = os.open(場所, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        st = os.stat(場所)
        if st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise RuntimeError(f"書く口の証の鍵（{場所}）が所有者の外にも読める・書ける形で在る＝鍵が漏れたかもしれない"
                               "ので使わない。この file を消して作り直す（前に組んだ手順・問いの行は組み直す）")
        鍵 = 場所.read_bytes()
    else:
        鍵 = secrets.token_bytes(32)
        with os.fdopen(fd, "wb") as f:
            f.write(鍵)
    if len(鍵) != 32:
        raise RuntimeError(f"書く口の証の鍵（{場所}）の形が崩れている＝消して作り直す（前に組んだ手順は組み直す）")
    _鍵たち[str(場所)] = 鍵
    return 鍵


def _本文(用途: str, 値たち) -> bytes:
    return json.dumps([用途, *[str(v) for v in 値たち]], ensure_ascii=False).encode("utf-8")


def 出す(用途: str, 値たち) -> str:
    """用途（タブの役など）と値たちの証。正しい道（書く口・設問・実物を Drive から読む道）だけが呼ぶ。"""
    return hmac.new(_鍵(), _本文(用途, 値たち), hashlib.sha256).hexdigest()


def 合わない時の文(何: str) -> str:
    """何＝合わなかった証の名（例「問いの行 の 月ごとの証」）。証が合わずに止まる時の文のただ 1 か所（書く口・設問の 月ごと・書く手順を当てる が出す文は全部これ）。"""
    return (f"{何} が合わない。訳は次のどちらか: 手で組んだ・書き換えた物を渡した／証の鍵が作り直された"
            "（窓が新しい入れ物で立ち直った・別の機械で打った）。戻し方: 同じ窓で、その手順か問いの行を返した口を"
            "打ち直して組み直し、返った物をそのまま渡す（前の打ちの 残りの手順・前の番の 問いの行 は使わない）")


def 合う(証たち, 用途: str, 値たち) -> bool:
    """証たちのどれかが、この用途と値たちの証か（時間で漏らさない照らし）。"""
    正 = 出す(用途, 値たち)
    return any(isinstance(s, str) and hmac.compare_digest(s, 正) for s in (証たち or ()))
