"""回帰の見張り: 前の名のタブとフォルダを今の型の名へ付け直す 部品（道具/移しを当てる.py --部品 名の付け直し）。
値は全部作り物（顧客ID は X001…・id は作り物の口が振る字）。本番へは書かない。"""
import importlib.util
import json
from pathlib import Path

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口

根 = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("名の付け直し", 根 / "道具" / "移し" / "名の付け直し.py")
付 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(付)

_当s = importlib.util.spec_from_file_location("移しを当てる_名の付け直しの部品", 根 / "道具" / "移しを当てる.py")
_当 = importlib.util.module_from_spec(_当s)
_当s.loader.exec_module(_当)
def _部品(argv, *, 口, 今=None):
    """部品は 道具/移しを当てる.py --部品 名の付け直し でだけ回る（形を書く命令は 1 つ）。"""
    return _当.main(["--部品", "名の付け直し", *argv], 口=口, 今=今)


def _字(d):
    return json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=str)


def _前の事務所():
    """前の名のタブ・フォルダ・置き場の物の字を持つ作り物の事務所。"""
    d = 作り物のDrive()
    r = d.根を作る("給与計算")
    マ = d.シートを作る(r, 型の口.Driveの名("マスタ"))
    d.物[マ]["タブ"] = {前: [["見出し", 前]] for 前, _ in 付.タブの対("マスタ")}
    d.物[マ]["タブ"]["4_支給控除の項目"] = [["項目"]]
    for 本 in 付.別の本たち("マスタ"):   # 別の本（マスタの変更の記録）のタブも付け直す
        x = d.シートを作る(r, 本)
        d.物[x]["タブ"] = {前: [["見出し", 前]] for 前, _ in 付.タブの対("マスタ", 本)}
    会社たち = d.フォルダを作る(r, "10_会社")
    会社 = d.フォルダを作る(会社たち, "A")
    月 = d.フォルダを作る(会社, 付.前のフォルダの名["月ごと"])
    確 = d.フォルダを作る(会社, 付.前のフォルダの名["確認事項"])
    d.ファイルを置く(確, "確認事項_A_2099.10_v1.html", b"<p>x</p>", "text/html")
    台 = d.シートを作る(会社, "台帳_2099")
    d.物[台]["タブ"] = {前: [["見出し", 前]] for 前, _ in reversed(付.タブの対("台帳"))}
    管 = d.シートを作る(r, 型の口.Driveの名("管理表"))
    頭 = 型の口.見出し("管理表", "置き場")
    i物, iID = 頭.index("物"), 頭.index("ID")

    def 行(物, id_):
        x = [""] * len(頭)
        x[頭.index(型の口.顧客IDの列())], x[i物], x[iID] = "X001", 物, id_
        return x
    置 = [頭, 行("会社の根", 会社), 行(付.前のフォルダの名["月ごと"], 月), 行(付.前のフォルダの名["確認事項"], 確), 行("台帳_2099", 台)]
    d.物[管]["タブ"] = {前: [["見出し"]] for 前, _ in 付.タブの対("管理表")}
    d.物[管]["タブ"][付.前のタブの名["管理表"]["置き場"]] = 置
    d.物[管]["タブ"]["7_段"] = [["古い"]]
    所 = 型の口.Driveの版の所()   # 前の版の印と写しの印（移しの命令だけが前の版の Drive を通す）
    d.物[管]["タブ"][付.前のタブの名["管理表"]["既定"]] = [
        型の口.Driveの見出し(所["シート"], 所["タブ"]), [所["項目"], "v0.0.1", ""], [所["写しの項目"], "写し（作り物）", ""]]
    return d, r, {"マスタ": マ, "管理表": 管, "台帳": 台, "月": 月, "確": 確, "会社": 会社}


def test_乾いた回しは書かずに並べる(capsys):
    d, r, _ = _前の事務所()
    前 = _字(d)
    assert _部品(["--根", r], 口=d) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["乾いた回し"] and out["問い"] == []
    assert len(out["付け直す"]["タブ"]) == 1 + 8 + 7 + 7
    assert {(f["前"], f["今"]) for f in out["付け直す"]["フォルダ"]} == {(付.前のフォルダの名["月ごと"], "2_月ごと"), (付.前のフォルダの名["確認事項"], "3_確認ページ")}
    assert _字(d) == 前
    assert r not in json.dumps(out, ensure_ascii=False)  # id を出さない


def test_当てると今の名と型の並びになりフォルダの_id_は変わらない(capsys):
    d, r, i = _前の事務所()
    assert _部品(["--根", r], 口=d) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    assert _部品(["--根", r, "--当てる", "--印", 印], 口=d) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["当てた"] == {"タブ": 23, "並べ替えた本": 2, "フォルダ": 2, "置き場の物": 2}
    for 役 in ("マスタ", "管理表", "台帳"):
        並び = d.タブを並べる(i[役])
        assert 並び[:len(付._型の並び(役))] == 付._型の並び(役)
        assert not any(前 in 並び for 前, _ in 付.タブの対(役))
    assert "7_段" in d.タブを並べる(i["管理表"])  # 型に無いタブは残す（付け直しは消さない）
    assert d.物[i["マスタ"]]["タブ"]["1_会社の事実"] == [["見出し", 付.前のタブの名["マスタ"]["会社"]]]  # 中身は動かない
    assert d.物[i["月"]]["name"] == "2_月ごと" and d.物[i["確"]]["name"] == "3_確認ページ"
    assert [x["name"] for x in d.子を並べる(i["確"])] == ["確認事項_A_2099.10_v1.html"]  # 送り済みの名は変えない
    置 = d.物[i["管理表"]]["タブ"][型の口.タブの名("管理表", "置き場")]
    物 = [x[型の口.見出し("管理表", "置き場").index("物")] for x in 置[1:]]
    assert 物 == ["会社の根", "2_月ごと", "3_確認ページ", "台帳_2099"]
    assert [x[型の口.見出し("管理表", "置き場").index("ID")] for x in 置[1:]] == [i["会社"], i["月"], i["確"], i["台帳"]]


def test_回し直しても何も変わらない(capsys):
    d, r, _ = _前の事務所()
    assert _部品(["--根", r, "--当てる"], 口=d) == 0
    capsys.readouterr()
    後 = _字(d)
    assert _部品(["--根", r, "--当てる"], 口=d) == 0
    out = json.loads(capsys.readouterr().out)
    assert "当てた" not in out
    x = out["付け直す"]
    assert x["タブ"] == [] and x["フォルダ"] == [] and x["置き場の物"] == [] and x["並べ替える本"] == []
    assert len(x["済み"]) == 1 + 8 + 7 + 7
    assert _字(d) == 後


def test_前の名と今の名の両方が在れば問いで止めて何も書かない(capsys):
    d, r, i = _前の事務所()
    今の確定 = 型の口.タブの名(型の口.名("台帳"), "確定した勤怠")
    d.物[i["台帳"]]["タブ"][今の確定] = [["別"]]
    d.フォルダを作る(i["会社"], "2_月ごと")
    前 = _字(d)
    assert _部品(["--根", r, "--当てる"], 口=d) == 3
    out = json.loads(capsys.readouterr().out)
    assert len(out["問い"]) == 2
    assert any(付.前のタブの名["台帳"]["確定した勤怠"] in q and 今の確定 in q for q in out["問い"])
    assert any(付.前のフォルダの名["月ごと"] in q and "2_月ごと" in q for q in out["問い"])
    assert _字(d) == 前


def test_印が違えば書かない(capsys):
    d, r, _ = _前の事務所()
    前 = _字(d)
    assert _部品(["--根", r, "--当てる", "--印", "0" * 16], 口=d) == 3
    assert _字(d) == 前


def test_前の名の字はこの道具の中だけに在る():
    """前のタブとフォルダの名の字は 名の付け直し.py だけが持つ（他の file は型から今の名を引くか役の名で書く）。
    外すのは変更の記録（CHANGELOG）と、前の版の Drive を直した時の記録（道具/寄せ/直し/）だけ。"""
    import subprocess
    前 = set(付.前のフォルダの名.values())
    for 表 in 付.前のタブの名.values():
        前 |= set(表.values())
    # 置き場の物の名の前の頭（例 確認ページの前の頭）も、型の字（<組> など）を続けた形で文書に残さない
    型 = json.loads((根 / "初期設定" / "型.json").read_text(encoding="utf-8"))
    for 形 in (v for v in 型.get("名の形", {}).values() if isinstance(v, dict)):
        前 |= {f"{頭}_<" for 頭 in 形.get("前の頭", [])}
    files = subprocess.run(["git", "ls-files", "-z"], cwd=根, capture_output=True, text=True, check=True).stdout.split("\0")
    外 = []
    for f in files:
        if not f or f == "道具/移し/名の付け直し.py" or f.startswith(("CHANGELOG", "道具/寄せ/直し/")):
            continue
        try:
            字 = (根 / f).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        外 += [f"{f}: {名}" for 名 in sorted(前) if 名 in 字]
    assert 外 == []


def test_9_履歴の控えのタブも今の名へ付け直し中身は残す(capsys):
    """控え（9_履歴 の 控え_<時>_<元の名>）は前の名のタブのまま残る。読む側（道具/移しを当てる の 前の形のマスタの控え）は
    今の名だけを知るので、控えのタブもこの道具が今の名へ付け直す（前の名はこの道具の中だけ）。"""
    d, r, _ = _前の事務所()
    履 = d.フォルダを作る(r, 型の口.名("履歴"))
    控 = d.シートを作る(履, f"控え_2099-01-02_030405_{型の口.Driveの名('マスタ')}")
    d.物[控]["タブ"] = {前: [["控え", 前]] for 前, _ in 付.タブの対("マスタ")}
    他 = d.シートを作る(履, "寄せ表_2099-01-02")
    d.物[他]["タブ"] = {"x": [["x"]]}
    assert _部品(["--根", r], 口=d) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    assert _部品(["--根", r, "--当てる", "--印", 印], 口=d) == 0
    タブ = d.物[控]["タブ"]
    assert set(タブ) == {今 for _, 今 in 付.タブの対("マスタ")}
    assert {今: タブ[今] for _, 今 in 付.タブの対("マスタ")} == {今: [["控え", 前]] for 前, 今 in 付.タブの対("マスタ")}
    assert d.物[他]["タブ"] == {"x": [["x"]]}
    assert 型の口.タブの名(型の口.名("マスタ"), "会社") in タブ


def test_置き場の物の名は1度のまとめた書きで直し_確かめと読み返しも1度ずつ(capsys):
    d, r, _ = _前の事務所()
    assert _部品(["--根", r], 口=d) == 0
    印 = json.loads(capsys.readouterr().out)["印"]
    d.呼びを数え直す()
    assert _部品(["--根", r, "--当てる", "--印", 印], 口=d) == 0
    数 = d.呼びの数()
    assert 数.get("表へまとめて書く") == 1 and 数.get("表へまとめて書く の塊") == 1 and not 数.get("表へ書く") and not 数.get("表へ足す")   # 置き場の物 2 つでも 1 度
    assert not 数.get("表へ書く") and not 数.get("表へ足す")
