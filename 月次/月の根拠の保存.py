"""月の完全な進捗根拠を履歴へ保存し、管理表の1セルには検証できる参照だけを置く。

旧inline JSONは読める。新しい根拠は内容のSHA256を名前にした不変のJSONへ保存し、
生のbytesを読戻してから参照を返す。同じ内容の再同期・応答欠落後の再開では同じ
ファイルを再利用する。読み直した時刻だけはセル側のメタデータとし、読み戻す時に
復元する（時刻しか変わらない同期で業務根拠のファイルを増やさない）。
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import re

参照の形式 = "月の進捗の根拠参照"
本文の形式 = "月の進捗の根拠"
版 = 1
参照の列 = {"形式", "版", "顧客ID", "支給年月", "回", "sha256", "バイト数", "ファイル名", "参照"}
参照の任意の列 = {"状態更新日時"}
参照の上限 = 4096  # URLや鍵が異常に長い時も、セル制限を破る参照を返さない。
表示の上限 = 20000  # UTF-16単位。表示は短くし、完全な根拠は履歴に保持する。


class 根拠の保存の誤り(ValueError):
    """参照・保存先・本文の不一致。空の証拠として回復したふりをしない。"""


def _JSON(v) -> str:
    try:
        return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as e:
        raise 根拠の保存の誤り("進捗の根拠をJSONとして保存できない") from e


def _JSONを読む(字):
    def 数の外(_):
        raise ValueError("有限でない数")
    def 重なる鍵を拒む(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("JSONの鍵が重なる")
            out[k] = v
        return out
    try:
        return json.loads(字, parse_constant=数の外, object_pairs_hook=重なる鍵を拒む)
    except (TypeError, ValueError, UnicodeError) as e:
        raise 根拠の保存の誤り("進捗の根拠のJSONが読めない（元の記録を確認してから同期する）") from e


def _鍵(顧客ID, 支給年月, 回):
    if not isinstance(顧客ID, str) or not 顧客ID.strip() or 顧客ID != 顧客ID.strip():
        raise 根拠の保存の誤り("進捗の根拠の会社の鍵が読めない")
    if not isinstance(支給年月, str) or not re.fullmatch(r"\d{4}(0[1-9]|1[0-2])", 支給年月):
        raise 根拠の保存の誤り("進捗の根拠の支給年月が読めない")
    if 回 not in ("月", "賞与"):
        raise 根拠の保存の誤り("進捗の根拠の回が読めない")
    return {"顧客ID": 顧客ID, "支給年月": 支給年月, "回": 回}


def _名(鍵, digest):
    # 実行記録の「月の状態_」とは分ける（再開処理が本文を実行記録として再生しない）。
    return f"月の根拠_{鍵['顧客ID']}_{鍵['支給年月']}_{鍵['回']}_{digest}.json"


def 参照か(x) -> bool:
    return isinstance(x, dict) and x.get("形式") == 参照の形式


def 参照を確かめる(x, 期待の鍵=None) -> dict:
    """移行の乾いた検査でも使える、参照の形と行キーの純粋な検証。"""
    if not 参照か(x) or type(x.get("版")) is not int or x["版"] != 版:
        raise 根拠の保存の誤り("進捗の根拠の参照形式・版が読めない")
    if not 参照の列 <= set(x) or set(x) - (参照の列 | 参照の任意の列):
        raise 根拠の保存の誤り("進捗の根拠の参照の列が合わない")
    key = _鍵(x.get("顧客ID"), x.get("支給年月"), x.get("回"))
    if 期待の鍵 is not None and key != 期待の鍵:
        raise 根拠の保存の誤り("進捗の根拠の参照が別の会社・月・回を指している")
    if not isinstance(x.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", x["sha256"]):
        raise 根拠の保存の誤り("進捗の根拠のSHA256が読めない")
    if type(x.get("バイト数")) is not int or x["バイト数"] <= 0:
        raise 根拠の保存の誤り("進捗の根拠のバイト数が読めない")
    if x.get("ファイル名") != _名(key, x["sha256"]):
        raise 根拠の保存の誤り("進捗の根拠のファイル名と鍵・SHA256が合わない")
    if not isinstance(x.get("参照"), str) or not x["参照"].startswith("https://"):
        raise 根拠の保存の誤り("進捗の根拠の参照URLが読めない")
    if "状態更新日時" in x and not isinstance(x["状態更新日時"], str):
        raise 根拠の保存の誤り("進捗の根拠の状態更新日時が読めない")
    if len(_JSON(x).encode("utf-16-le")) > 参照の上限 * 2:
        raise 根拠の保存の誤り("進捗の根拠の参照が長すぎる")
    return key


def _証拠を確かめる(e):
    from 管理表 import 月の状態
    if not isinstance(e, dict) or "形式" in e or not isinstance(e.get("工程", {}), dict):
        raise 根拠の保存の誤り("進捗の根拠の本文の形が読めない")
    try:
        月の状態.評価する(e)
    except (TypeError, ValueError) as ex:
        raise 根拠の保存の誤り("進捗の根拠の工程・数を現在の型で読めない") from ex
    return e


def セルを確かめる(字, 期待の鍵=None):
    """inlineと参照の両方を検査する。参照先の実物の確認は読むが行う。"""
    if not str(字 or "").strip():
        return {"工程": {}}
    x = _JSONを読む(字)
    if 参照か(x):
        参照を確かめる(x, 期待の鍵)
        return x
    return _証拠を確かめる(x)


def _親(p):
    from 初期設定 import 型の口
    parent = p.get(型の口.名("履歴"))
    if not parent:
        raise 根拠の保存の誤り("進捗の根拠を保存・確認する履歴の登録が無い")
    return parent


def _本文を読む(口, p, ref, *, 工程まで=True):
    """工程まで=False は 工程を問わず読む の時だけ（旧い工程を持つ本文も読む・形・鍵・SHA256 は同じに確かめる）。"""
    key = 参照を確かめる(ref)
    f = 口.名で引く(_親(p), ref["ファイル名"])
    if not f or f.get("mimeType") != "application/json":
        raise 根拠の保存の誤り("進捗の根拠のファイルが登録された履歴に無い")
    if 口.リンク(f["id"]) != ref["参照"]:
        raise 根拠の保存の誤り("進捗の根拠のURLと履歴のファイルが合わない")
    raw = 口.ファイルを読む(f["id"])
    if not isinstance(raw, bytes) or len(raw) != ref["バイト数"] or hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise 根拠の保存の誤り("進捗の根拠の本文が保存時のSHA256・バイト数と合わない")
    body = _JSONを読む(raw)
    if (not isinstance(body, dict) or set(body) != {"形式", "版", "対象", "証拠"} or
            body.get("形式") != 本文の形式 or type(body.get("版")) is not int or body["版"] != 版 or
            body.get("対象") != key):
        raise 根拠の保存の誤り("進捗の根拠の本文と参照の形式・鍵が合わない")
    evidence = body.get("証拠")
    if 工程まで:
        evidence = _証拠を確かめる(evidence)
    elif not isinstance(evidence, dict) or "形式" in evidence or not isinstance(evidence.get("工程", {}), dict):
        raise 根拠の保存の誤り("進捗の根拠の本文の形が読めない")
    if "状態更新日時" in evidence:
        raise 根拠の保存の誤り("進捗の根拠の読取り時刻が本文に重なっている")
    return evidence


def 読む(口, p, 行, *, 支給年月=None, 回=None) -> dict:
    """行の根拠を復元。参照の会社/月/回・履歴内の実物・SHA256を全部検査する。"""
    row = 行 or {}
    ref = セルを確かめる(row.get("進捗の根拠"))
    if not 参照か(ref):
        return ref
    if 口 is None or not p:
        raise 根拠の保存の誤り("参照形式の根拠を読むには履歴の読み口と置き場が要る")
    key = _鍵(str(p.get("顧客ID") or ""), 支給年月 or row.get("支給年月"), 回 or row.get("回"))
    参照を確かめる(ref, key)
    rowkey = {k: row.get(k) for k in key}
    if any(rowkey.values()) and rowkey != key:
        raise 根拠の保存の誤り("進捗の根拠を読む月行と指定の会社・月・回が合わない")
    e = deepcopy(_本文を読む(口, p, ref))
    if "状態更新日時" in ref:
        e["状態更新日時"] = ref["状態更新日時"]
    return e


def 工程を問わず読む(口, p, ref) -> dict:
    """パックの本筋は呼ばない: 参照・履歴の実物・SHA256・鍵は読む と同じに確かめ、工程の名だけは今の型で照らさない
    （畳んだ工程を持つ保存済みの本文を移すため）。読取り時刻は本文に戻さない。"""
    return deepcopy(_本文を読む(口, p, ref, 工程まで=False))


def 本文を組む(key, 証拠) -> tuple[bytes, str, str]:
    """保存する本文の bytes・SHA256・ファイル名（組み方の正本はここ 1 か所・ほかは写さず呼ぶ）。"""
    body = {"形式": 本文の形式, "版": 版, "対象": key, "証拠": 証拠}
    raw = _JSON(body).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    return raw, digest, _名(key, digest)


def 保存する(口, p, 支給年月, 回, 証拠) -> str:
    """完全な根拠を保存・読戻ししてから小さい参照JSONを返す。Sheetはまだ書かない。"""
    key = _鍵(str(p.get("顧客ID") or ""), 支給年月, 回)
    e = deepcopy(_証拠を確かめる(証拠))
    日時 = {"状態更新日時": e.pop("状態更新日時")} if "状態更新日時" in e else {}
    raw, digest, 名 = 本文を組む(key, e)
    parent = _親(p)
    f = 口.名で引く(parent, 名)
    if f is None:
        from 月次 import 書く手順を当てる as 書く   # Drive へ書くのは 当てる の 1 口
        try:
            fid = 書く.作った物のid(書く.手順を当てる(口, p, [{"する": "ファイルを置く", "親のid": parent, "名": 名,
                                                              "中身": raw, "mime": "application/json"}]), 1)
        except 書く.当てられない as e:
            raise 根拠の保存の誤り(f"進捗の根拠を置けない（{e}）") from None
    else:
        fid = f["id"]
    ref = {"形式": 参照の形式, "版": 版, **key, "sha256": digest,
           "バイト数": len(raw), "ファイル名": 名, "参照": 口.リンク(fid), **日時}
    # 作成応答だけを保存成功にしない。既存の同名も不変の同じ本文か確かめる。
    actual = _本文を読む(口, p, ref)
    if _JSON(actual) != _JSON(e):
        raise 根拠の保存の誤り("進捗の根拠の保存後の本文が予定と違う")
    return _JSON(ref)


def 表示を収める(値: dict, 参照JSON: str) -> dict:
    """長い残件・参照も1セルへ詰め込まない。完全な理由は参照先の証拠に残る。"""
    ref = セルを確かめる(参照JSON)
    if not 参照か(ref):
        raise 根拠の保存の誤り("表示を収める前に完全な根拠の保存が要る")
    out = dict(値)
    続き = "\n（続きは進捗の根拠: " + ref["参照"] + "）"
    for k, v in out.items():
        if k == "進捗の根拠" or not isinstance(v, str):
            continue
        raw = v.encode("utf-16-le")
        if len(raw) > 表示の上限 * 2:
            length = max(0, 表示の上限 * 2 - len(続き.encode("utf-16-le")))
            out[k] = raw[:length // 2 * 2].decode("utf-16-le", errors="ignore") + 続き
    out["進捗の根拠"] = 参照JSON
    return out
