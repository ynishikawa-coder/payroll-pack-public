"""人数に依らず根拠を失わず保存し、同期の障害から計算なしで復旧する。全部作り物。"""
from copy import deepcopy
import hashlib
import json

import pytest

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
from 管理表 import 管理表 as 表
from 管理表 import 月の状態 as 状態
from 月次 import 月の表 as 月
from 月次 import 月の根拠 as 根拠
from 月次 import 月の根拠の保存 as 保存
import 作り物の顧客ID as 顧客

# 共通同期・管理表・関連記録・Driveは実装を通す。入力の収集だけ小さい作り物へ差し替える。
from test_月の状態同期 import 場, _facts, _row, _evidence  # noqa: F401


@pytest.fixture
def 保存場():
    d = 作り物のDrive()
    root = d.根を作る()
    p = {"顧客ID": 顧客.自社, 型の口.名("履歴"): d.フォルダを作る(root, 型の口.名("履歴"))}
    e = {"工程": {"給与計算": {"対象": 2, "完了": 1, "確認済み": True, "対象の鍵": ["1", "2"],
          "完了の鍵": ["1"], "完了の人の版": {"1": "作り物の保存版"}, "根拠": ["作り物の保存先"]}},
         "反映した記録": ["作り物の記録"], "状態更新日時": "2099-01-25T10:00:00+09:00"}
    return d, p, e


def _行(p, cell):
    return {"顧客ID": p["顧客ID"], "支給年月": "209901", "回": "月", "進捗の根拠": cell}


def _snapshot(d, p, cell):
    return d.名で引く(p[型の口.名("履歴")], json.loads(cell)["ファイル名"])


def _snapshotたち(d):
    return {fid for fid, f in d.物.items() if f["name"].startswith("月の根拠_")}


def _hash(s):
    return hashlib.sha256(s.encode()).hexdigest()


def test_完全な証拠を読戻せる小さい参照にして日時だけの再同期で本文を増やさない(保存場):
    d, p, e = 保存場
    old = deepcopy(e)
    cell = 保存.保存する(d, p, "209901", "月", e)
    ref = json.loads(cell)
    assert len(cell) < 1000 and 保存.参照か(ref)
    f = _snapshot(d, p, cell)
    raw = d.ファイルを読む(f["id"])
    assert ref["sha256"] == hashlib.sha256(raw).hexdigest() and ref["バイト数"] == len(raw)
    assert "状態更新日時" not in json.loads(raw)["証拠"]
    assert 保存.読む(d, p, _行(p, cell)) == e == old
    files = set(d.物)
    for second in range(1, 8):
        e["状態更新日時"] = f"2099-01-25T10:00:{second:02d}+09:00"
        again = 保存.保存する(d, p, "209901", "月", e)
        assert json.loads(again)["sha256"] == ref["sha256"]
        assert 保存.読む(d, p, _行(p, again)) == e
        assert set(d.物) == files


def test_旧inlineを同じ口で読み最初の同期まで書き換えない(保存場):
    d, p, e = 保存場
    before = deepcopy(d.物)
    row = _行(p, json.dumps(e, ensure_ascii=False))
    assert 月._根拠を読む(row) == e
    assert d.物 == before
    assert 月._根拠を読む(_行(p, "")) == {"工程": {}}


@pytest.mark.parametrize("字", ['{"工程":{},"工程":{}}', '{"工程":{},"不明":NaN}',
                              '{"工程":{},"不明":Infinity}', '[1]', 'null',
                              '{"工程":{"給与計算":{"対象":"不明"}}}'])
def test_曖昧なJSONを空や完了の証拠として受けない(字):
    with pytest.raises(保存.根拠の保存の誤り):
        保存.セルを確かめる(字)


@pytest.mark.parametrize("変える", ["版", "別月", "別会社", "hash", "bytes", "名前", "URL", "追加列", "消失", "二重"])
def test_参照の鍵と実物を照らし壊れた参照から完了へ戻さない(保存場, 変える):
    d, p, e = 保存場
    cell = 保存.保存する(d, p, "209901", "月", e)
    f = _snapshot(d, p, cell)
    x = json.loads(cell)
    if 変える == "版":
        x["版"] = True
    elif 変える == "別月":
        x["支給年月"] = "209902"
    elif 変える == "別会社":
        x["顧客ID"] = 顧客.他社
    elif 変える == "hash":
        x["sha256"] = "0" * 64
    elif 変える == "bytes":
        x["バイト数"] += 1
    elif 変える == "名前":
        x["ファイル名"] += ".bad"
    elif 変える == "URL":
        x["参照"] = "https://example.invalid/作り物の別ファイル"
    elif 変える == "追加列":
        x["工程"] = {"給与計算": {"完了": 2}}
    elif 変える == "消失":
        del d.物[f["id"]]
    else:
        d.ファイルを置く(p[型の口.名("履歴")], f["name"], d.ファイルを読む(f["id"]), "application/json")
    row = {**_行(p, json.dumps(x, ensure_ascii=False)), "給与計算": "完了", 表.段たち[4]: "20990125"}
    with pytest.raises((表.拒む, LookupError)):
        月._根拠を読む(row, 口=d, 置き場=p, 支給年月="209901", 回="月")


def test_同名ファイルが在っても本文のreadbackを省かない(保存場):
    d, p, e = 保存場
    cell = 保存.保存する(d, p, "209901", "月", e)
    f = _snapshot(d, p, cell)
    d.ファイルを書き換える(f["id"], b'{"different":true}')
    before = deepcopy(d.物)
    with pytest.raises(保存.根拠の保存の誤り, match="SHA256"):
        保存.保存する(d, p, "209901", "月", e)
    assert d.物 == before


@pytest.mark.parametrize("応答だけ", [False, True])
def test_本文作成の失敗と応答欠落を成功にせず再開時に同じ本文を再利用する(保存場, monkeypatch, 応答だけ):
    d, p, e = 保存場
    create = d.ファイルを置く
    def 落とす(*a, **kw):
        if 応答だけ:
            create(*a, **kw)
        raise RuntimeError("作り物の本文保存応答欠落")
    monkeypatch.setattr(d, "ファイルを置く", 落とす)
    with pytest.raises(RuntimeError, match="応答欠落"):
        保存.保存する(d, p, "209901", "月", e)
    assert len(_snapshotたち(d)) == int(応答だけ)
    monkeypatch.setattr(d, "ファイルを置く", create)
    cell = 保存.保存する(d, p, "209901", "月", e)
    assert len(_snapshotたち(d)) == 1
    assert 保存.読む(d, p, _行(p, cell)) == e


def test_長い理由と参照は表示だけ短くして完全な内容を失わない(保存場):
    d, p, e = 保存場
    reason = "作り物の未確認事項🧪" * 9000
    e["工程"]["給与計算"]["理由"] = [reason]
    e["工程"]["給与計算"]["根拠"] = ["作り物の記録🔎" * 9000]
    cell = 保存.保存する(d, p, "209901", "月", e)
    values = 保存.表示を収める(状態.評価する(e), cell)
    assert all(len(v.encode("utf-16-le")) <= 保存.表示の上限 * 2 for v in values.values() if isinstance(v, str))
    assert "続きは進捗の根拠" in values["残件"] and "続きは進捗の根拠" in values["根拠"]
    assert 保存.読む(d, p, _行(p, cell)) == e


def _大人数(d, p, inp, n=250, version=1):
    people = [str(i) for i in range(1, n + 1)]
    objects = ("取り込み", "支給控除一覧_雇用", "有給休暇管理表")
    inp.update({"対象の鍵": people, "勤怠対象の鍵": people, "人の版": {x: _hash("入力" + x) for x in people},
                "勤怠の版": {x: _hash("勤怠" + x) for x in people}, "必要な成果物": list(objects),
                "成果物対象の鍵": {obj: people for obj in objects},
                "成果物の人の版": {obj: {x: _hash(obj + x) for x in people} for obj in objects},
                "成果物の版": {obj: _hash(obj) for obj in objects},
                "この月の台帳": {"締まった勤怠": [{"NO": x, "締めの状態": "締めた"} for x in people]}})
    facts = {"工程": {}, "出した物": []}
    for obj in objects:
        name = f"{obj}_作り物_2099.01支給_v{version}"
        fid = d.ファイルを置く(p[型の口.名("履歴")], name, ("NO\n" + "\n".join(people)).encode(), "text/csv")
        facts["出した物"].append({"物": obj, "名": name, "url": d.リンク(fid), "対象の鍵": people,
           "必要対象の鍵": people, "人の版": inp["人の版"].copy(),
           "成果物の人の版": inp["成果物の人の版"][obj].copy(), "成果物の版": inp["成果物の版"][obj],
           "保存した内容の版": 根拠.原本の指紋(d, {"id": fid, "mimeType": "text/csv"}), "入力の指紋": inp["版"]})
    for stage, k in (("給与計算", "人の版"), ("勤怠集計・確定", "勤怠の版")):
        facts["工程"][stage] = {"対象": n, "完了": n, "対象の鍵": people, "完了の鍵": people,
            "確認済み": True, "保存済み": True, "人の版": inp[k].copy(), "根拠": [facts["出した物"][0]["url"]]}
    return facts


def test_250人3成果物を実同期して反復や一人の変更後もセル上限を超えず有効な249人を残す(場):
    d, p, inp = 場
    facts = _大人数(d, p, inp)
    assert 月.状態を更新する(d, p, "209901", "月", 事実=facts)["管理表更新完了"]
    row = _row(d, p)
    assert row["給与計算"] == row["成果物作成"] == "完了"
    assert len(json.dumps(_evidence(d, p), ensure_ascii=False)) > 100000
    assert len(row["進捗の根拠"]) < 1000
    assert all(len(str(v).encode("utf-16-le")) < 50000 * 2 for v in row.values())
    before = set(d.物)
    for _ in range(10):
        assert 月.状態を更新する(d, p, "209901", "月")["管理表更新完了"]
        assert set(d.物) == before
        assert _evidence(d, p)["工程"]["給与計算"]["完了"] == 250
    inp["人の版"]["1"] = _hash("作り物の一人の変更")
    月.状態を更新する(d, p, "209901", "月")
    assert _row(d, p)["給与計算"] == _row(d, p)["成果物作成"] == "要再処理"
    assert _evidence(d, p)["工程"]["給与計算"]["完了"] == 249
    assert _evidence(d, p)["工程"]["給与計算"]["再処理の人"] == ["1"]
    changed = set(d.物)
    月.状態を更新する(d, p, "209901", "月")
    assert set(d.物) == changed


@pytest.mark.parametrize("時点", ["本文保存前", "本文保存応答", "本文読戻し", "参照保存前", "参照保存応答"])
def test_250人の保存途中が失敗したら行は前のままで共通同期だけで一度ずつ保存される(場, monkeypatch, 時点):
    d, p, inp = 場
    facts = _大人数(d, p, inp)
    # 旧pointerが在る状態から、新たな実行記録を保存して業務後の管理表更新だけ落とす。
    月.状態を更新する(d, p, "209901", "月")
    before = _row(d, p)
    月.結果を記録する(d, p, "209901", "月", facts)
    create, read, write = d.ファイルを置く, d.ファイルを読む, d.表へ書く
    json_col = 表.列の字(表.見出し(表.月の表).index("進捗の根拠"))
    failed = False

    def 作成(parent, name, raw, mime):
        nonlocal failed
        if not failed and name.startswith("月の根拠_") and 時点 in ("本文保存前", "本文保存応答"):
            failed = True
            if 時点 == "本文保存応答":
                create(parent, name, raw, mime)
            raise RuntimeError("作り物の保存失敗")
        return create(parent, name, raw, mime)

    def 読戻し(fid):
        nonlocal failed
        if not failed and 時点 == "本文読戻し" and d.物[fid]["name"].startswith("月の根拠_") and fid not in snapshots:
            failed = True
            raise RuntimeError("作り物の保存失敗")
        return read(fid)

    def 表書き(sid, area, values, **kw):
        nonlocal failed
        if not failed and area.endswith(f"!{json_col}2") and 時点 == "参照保存前":
            failed = True
            raise RuntimeError("作り物の保存失敗")
        return write(sid, area, values, **kw)

    def 束書き(sid, 書く, **kw):
        # 参照保存応答: 束は全部当たり、応答だけが落ちる。
        nonlocal failed
        束 = d.__class__.表へまとめて書く
        if not failed and 時点 == "参照保存応答" and any(r.endswith(f"!{json_col}2") for r, _ in 書く):
            failed = True
            束(d, sid, 書く, **kw)
            raise RuntimeError("作り物の保存失敗")
        return 束(d, sid, 書く, **kw)

    snapshots = _snapshotたち(d)
    with monkeypatch.context() as patch:
        patch.setattr(d, "ファイルを置く", 作成)
        patch.setattr(d, "ファイルを読む", 読戻し)
        patch.setattr(d, "表へ書く", 表書き)
        patch.setattr(d, "表へまとめて書く", 束書き)
        with pytest.raises(RuntimeError, match="保存失敗"):
            月.状態を更新する(d, p, "209901", "月")
    assert failed
    partial = _row(d, p)
    # 管理表の 1 行は 1 つの束で書く（全部当たるか何も当たらない）。束が当たって応答だけ落ちた時は行が全部新しい。
    if 時点 == "参照保存応答":
        assert partial["給与計算"] == "完了" and partial["進捗の根拠"] != before["進捗の根拠"]
    else:
        assert partial == before
    assert 月.状態を更新する(d, p, "209901", "月")["管理表更新完了"]
    assert _row(d, p)["給与計算"] == _row(d, p)["成果物作成"] == "完了"
    assert _evidence(d, p)["工程"]["給与計算"]["完了"] == 250
    assert len(_snapshotたち(d)) == 2
    files = set(d.物)
    月.状態を更新する(d, p, "209901", "月")
    assert set(d.物) == files
    assert len(根拠._管理の行(d, p, "出した物", "209901", "月")) == 3


def test_壊れた現在参照は旧実行日や表示の完了で復旧したふりをせず同期を止める(場):
    d, p, inp = 場
    月.状態を更新する(d, p, "209901", "月", 事実=_facts(d, p, inp))
    row = _row(d, p)
    f = _snapshot(d, p, row["進捗の根拠"])
    d.ファイルを書き換える(f["id"], b"damaged")
    before = deepcopy(d.物)
    with pytest.raises(表.拒む, match="SHA256"):
        月.状態を更新する(d, p, "209901", "月")
    assert d.物 == before


def test_長い中断理由も実同期の表示上限に収まり反復で本文や理由を二重にしない(場):
    d, p, _ = 場
    reason = "作り物の未確認事項🧪" * 9000
    月.状態を更新する(d, p, "209901", "月", 失敗={"工程": "確認事項の送付", "理由": [reason]})
    row = _row(d, p)
    assert all(len(str(v).encode("utf-16-le")) < 50000 * 2 for v in row.values())
    assert "続きは進捗の根拠" in row["残件"]
    e = _evidence(d, p)
    assert e["直近の失敗"]["確認事項の送付"]["理由"] == [reason]
    assert e["工程"]["確認事項の送付"]["理由"] == ["直近の処理中断: " + reason]
    before = set(d.物)
    for _ in range(3):
        月.状態を更新する(d, p, "209901", "月")
        assert set(d.物) == before
