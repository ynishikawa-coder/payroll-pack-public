"""前の本の既定・会社・置き場を管理表へ写す移し（道具/移し/ の 1 度きりの道具）の作り物の試験。本当の Drive へは何も回さない。"""
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from drive口.作り物 import 作り物のDrive
from 初期設定 import 型の口
import 作り物の顧客ID as 顧客  # noqa: E402
from 作り物のDriveの版 import 版を置く  # noqa: E402

根 = Path(__file__).resolve().parents[2]
_名 = Path(__file__).stem.removeprefix("test_作り物_移し_")   # 試す道具の名は file の名から（前の本の名を試験に書かない）
_spec = importlib.util.spec_from_file_location("移し_試験", 根 / "道具" / "移し" / f"{_名}.py")
移 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(移)

_当s = importlib.util.spec_from_file_location(f"移しを当てる_{_名}の部品", 根 / "道具" / "移しを当てる.py")
_当 = importlib.util.module_from_spec(_当s)
_当s.loader.exec_module(_当)
def _部品(argv, *, 口, 今=None):
    """部品は 道具/移しを当てる.py --部品 <名> でだけ回る（形を書く命令は 1 つ）。"""
    return _当.main(["--部品", _名, *argv], 口=口, 今=今)

今 = datetime(2026, 11, 30, 12, 0, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
タ = lambda t: 型の口.タブの名("管理表", t)  # noqa: E731
二社目 = 顧客.自社[:-1] + ("9" if 顧客.自社[-1] != "9" else "8")   # 作り物の 2 社目


def _事務所():
    d = 作り物のDrive()
    r = d.根を作る()
    前 = d.シートを作る(r, 移.前の本の名)
    d.物[前]["タブ"] = {
        "1_既定": [["項目", "今の値", "適用開始"], ["作り物の項目", "作り物の値", "2026-04"]],
        "2_会社の一覧": [["顧客ID", "会社", "組", "担当", "状態"],
                       [顧客.自社, "作り物A", "作り物の組", "作り物の担当", "毎月"],
                       [二社目, "作り物B", "作り物の組", "作り物の担当", "立ち上げ"]],
        "3_置き場": [["顧客ID", "会社", "組", "物", "ID"], [顧客.自社, "作り物A", "作り物の組", "作り物の物", "作り物のid"]],
    }
    管 = d.シートを作る(r, 型の口.Driveの名("管理表"))
    d.物[管]["タブ"] = {
        タ("会社"): [["顧客ID", "会社", "組", "選んだ部品"], [顧客.自社, "作り物A", "作り物の組", "作り物の部品"]],
        タ("置き場"): [list(型の口.見出し("管理表", "置き場"))],
    }
    版を置く(d, 管)   # パックと同じ版の Drive（版が違えば 事務所の物 が止める）
    return d, r, 前, 管


def _版の行を除く(格子):
    """既定の格子から「Drive の版」と「写し」の印の行（作り物の事務所に置いた行）を除く。"""
    所 = 型の口.Driveの版の所()
    return [x for x in 格子 if not (x and x[0] in (所["項目"], 所["写しの項目"]))]


def _回す(d, r, *args, capsys):
    rc = _部品(["--根", r, *args], 口=d, 今=今)
    out = capsys.readouterr().out
    return rc, (json.loads(out) if out.strip() else None)


def _写し(d):
    return json.dumps(d.物, ensure_ascii=False, sort_keys=True, default=str)


def test_乾いた回しは何も書かない(capsys):
    d, r, 前, 管 = _事務所()
    前の姿 = _写し(d)
    rc, out = _回す(d, r, capsys=capsys)
    assert rc == 0 and out["乾いた回し"] is True and out["印"]
    assert out["管理表へ"][タ("会社")]["足す列"] == ["担当", "状態"]
    assert _写し(d) == 前の姿


def test_当てるだけで印が無ければ止める(capsys):
    d, r, 前, 管 = _事務所()
    前の姿 = _写し(d)
    rc, out = _回す(d, r, "--当てる", capsys=capsys)
    assert rc == 2 and out is None
    assert _写し(d) == 前の姿


def test_印が違えば書かない(capsys):
    d, r, 前, 管 = _事務所()
    前の姿 = _写し(d)
    rc, _ = _回す(d, r, "--当てる", "--印", "0" * 16, capsys=capsys)
    assert rc == 3 and _写し(d) == 前の姿


def test_当てると控えてから写し記録を置き前の本は残す(capsys):
    d, r, 前, 管 = _事務所()
    _, 乾 = _回す(d, r, capsys=capsys)
    控えの時の管理表 = {}
    元の複製 = d.ファイルを複製する

    def 複製を見る(file_id, 親id, 名):   # 控えた時の管理表の会社タブ（まだ担当・状態が無い＝書く前に控えた）
        控えの時の管理表["会社"] = [list(x) for x in d.物[管]["タブ"][タ("会社")]]
        return 元の複製(file_id, 親id, 名)
    d.ファイルを複製する = 複製を見る
    rc, out = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0, out
    assert 控えの時の管理表["会社"][0] == ["顧客ID", "会社", "組", "選んだ部品"]
    履歴 = d.名で引く(r, 型の口.名("履歴"))
    名たち = [x["name"] for x in d.子を並べる(履歴["id"])]
    assert out["写した"]["控え"] in 名たち and out["写した"]["控え"].startswith("控え_")
    assert out["写した"]["記録"] in 名たち
    assert d.名で引く(r, 移.前の本の名) is not None   # 前の本は消さない
    既定 = _版の行を除く(d.物[管]["タブ"][タ("既定")])
    assert ["作り物の項目", "作り物の値", "2026-04"] == 既定[1][:3]
    置き場 = d.物[管]["タブ"][タ("置き場")]
    assert 置き場[1][:4] == [顧客.自社, "作り物A", "作り物の組", "作り物の物"]


def test_会社は担当と状態を足し在る列を残し無い会社を足す(capsys):
    d, r, 前, 管 = _事務所()
    _, 乾 = _回す(d, r, capsys=capsys)
    rc, _ = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0
    会社 = [r_ for r_ in d.物[管]["タブ"][タ("会社")] if any(r_)]
    頭 = 会社[0]
    assert 頭 == ["顧客ID", "会社", "組", "選んだ部品", "担当", "状態"]
    行 = {x[0]: dict(zip(頭, x + [""] * (len(頭) - len(x)))) for x in 会社[1:]}
    assert 行[顧客.自社]["選んだ部品"] == "作り物の部品"   # 在る列は残す
    assert 行[顧客.自社]["担当"] == "作り物の担当" and 行[顧客.自社]["状態"] == "毎月"
    assert 行[二社目]["会社"] == "作り物B" and 行[二社目]["状態"] == "立ち上げ"
    # 2 度目は写す物が無い（同じ値は書かない）
    _, 二度目 = _回す(d, r, capsys=capsys)
    assert all(t["埋めるセル"] == 0 and t["足す行"] == 0 and not t["足す列"] for t in 二度目["管理表へ"].values())


def test_既定は適用開始ごとの行を写し同じ鍵の違いは並べて書かない(capsys):
    d, r, 前, 管 = _事務所()
    d.物[前]["タブ"]["1_既定"] = [["項目", "今の値", "適用開始"],
                               ["作り物の項目", "前の値", "2026-04"], ["作り物の項目", "今の値", "2026-10"],
                               ["作り物の項目", "別の値", "2026-10"]]
    rc, 乾 = _回す(d, r, capsys=capsys)
    assert rc == 0, 乾
    assert 乾["管理表へ"][タ("既定")]["足す行"] == 2
    assert 乾["管理表へ"][タ("既定")]["違い（書かない）"] == [{"鍵": "作り物の項目・2026-10", "列": "今の値"}]
    rc, out = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0, out
    assert [x[:3] for x in _版の行を除く(d.物[管]["タブ"][タ("既定")])[1:]] == [["作り物の項目", "前の値", "2026-04"],
                                                            ["作り物の項目", "今の値", "2026-10"]]


def test_空のタブには見出しから書き鍵の無い行は数を見せる(capsys):
    d, r, 前, 管 = _事務所()
    d.物[前]["タブ"]["3_置き場"].append(["", "作り物A", "作り物の組", "作り物の物", "作り物のid"])
    d.物[管]["タブ"][タ("置き場")] = []
    rc, 乾 = _回す(d, r, capsys=capsys)
    assert rc == 0 and 乾["管理表へ"][タ("置き場")]["鍵の無い行（写さない）"] == 1
    rc, out = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0, out
    置き場 = d.物[管]["タブ"][タ("置き場")]
    assert 置き場[0] == list(型の口.見出し("管理表", "置き場")) and 置き場[1][0] == 顧客.自社


class _結果:   # 移しの点検 の 結果 と同じ口（誤り）だけを持つ作り物
    def __init__(self):
        self.誤り達 = []

    def 誤り(self, 顧客ID, 種, 訳=None):
        self.誤り達.append((顧客ID, 種, 訳))


_ps = importlib.util.spec_from_file_location("移しの点検_事務所の設定の試験", 根 / "道具" / "移しの点検.py")
点 = importlib.util.module_from_spec(_ps)
_ps.loader.exec_module(点)


def _場(d, r):   # 本番と同じ 部品の場（口は 読む口 に包まれる＝読む面に無い名を呼べば落ちる）
    return 点.部品の場(口=d, 根id=r, 結果=_結果(), 点=点)


def test_照らすは写す物が残る間だけ誤りに出し写した後と前の本が無い時は出さない(capsys):
    d, r, 前, 管 = _事務所()
    前の姿 = _写し(d)
    場 = _場(d, r)
    移.照らす(場)
    assert {種 for _, 種, _ in 場.結果.誤り達} == {"事務所の設定 から写す物が残る"}
    assert _写し(d) == 前の姿   # 照らすは書かない
    assert not any(前 in str(訳) or 管 in str(訳) for _, _, 訳 in 場.結果.誤り達)   # 訳に id を入れない
    _, out = _回す(d, r, capsys=capsys)
    rc, _ = _回す(d, r, "--当てる", "--印", out["印"], capsys=capsys)
    assert rc == 0
    場 = _場(d, r)
    移.照らす(場)
    assert 場.結果.誤り達 == []
    d.物[管]["タブ"][タ("会社")][1][1] = "作り物C"   # 管理表で直した値は前の本と違う＝違いとして出す（書かない）
    場 = _場(d, r)
    移.照らす(場)
    assert [種 for _, 種, _ in 場.結果.誤り達] == ["事務所の設定 と管理表の値が違う"]
    del d.物[前]   # 前の本をオーナーが消した後は何も出さない
    場 = _場(d, r)
    移.照らす(場)
    assert 場.結果.誤り達 == []


def _最初の表の書きで落とす(d, 頭):
    """最初の表の書きの時に 9_履歴 の記録（頭で引く）を写して落とす作り物 → 写しの dict（"記録": [記録の中身]）。"""
    見た = {}
    for m in ("表へまとめて書く", "表へ書く", "表へ足す", "タブを足す", "行を消す", "式を書く", "格子を広げる"):
        def 落ちる(*a, **k):
            見た.setdefault("記録", [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)])
            raise RuntimeError("作り物の落ち")
        setattr(d, m, 落ちる)
    return 見た


def _記録たち(d, 頭):
    return [json.loads(x["中身"]) for x in d.物.values() if x["name"].startswith(頭)]


def test_最初の書きの前に控えの名つきの当て中の記録が在り_落ちたら同じ記録を止まったにする(capsys):
    d, r, 前, 管 = _事務所()
    _, 乾 = _回す(d, r, capsys=capsys)
    見た = _最初の表の書きで落とす(d, 移.記録の頭)
    rc, _ = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc != 0
    assert len(見た["記録"]) == 1 and 見た["記録"][0]["状態"].startswith("当て中")
    assert 見た["記録"][0]["控え"].startswith("控え_")
    後 = _記録たち(d, 移.記録の頭)
    assert len(後) == 1 and 後[0]["状態"] == "止まった" and 後[0]["控え"] == 見た["記録"][0]["控え"]


def test_当てるは管理表へ1度のまとめた書きで写し_確かめと読み返しも1度ずつ(capsys):
    d, r, _, _ = _事務所()
    _, 乾 = _回す(d, r, capsys=capsys)
    d.呼びを数え直す()
    rc, out = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0, out
    数 = d.呼びの数()
    assert 数.get("表へまとめて書く") == 1 and 数.get("表へまとめて書く の塊") == 1 and not 数.get("表へ書く") and not 数.get("表へ足す")   # 既定・会社・置き場の 3 タブでも 1 度
    assert not 数.get("表へ書く") and not 数.get("表へ足す")


def test_見出しや値に空白の残る管理表でも書く前の値は読んだままの字で照らして写す(capsys):
    """前の値を空白を落とした字で渡すと、照らし（空白を落とさない）が毎回「読んだ後に変わった」と止まる。"""
    d, r, _, 管 = _事務所()
    d.物[管]["タブ"][タ("会社")] = [["顧客ID", "会社 ", "組", "選んだ部品"], [顧客.自社, " 作り物A", "作り物の組", ""]]
    _, 乾 = _回す(d, r, capsys=capsys)
    rc, out = _回す(d, r, "--当てる", "--印", 乾["印"], capsys=capsys)
    assert rc == 0, out
    会社 = [x for x in d.物[管]["タブ"][タ("会社")] if any(x)]
    assert 会社[0][:2] == ["顧客ID", "会社 "] and 会社[0][4:6] == ["担当", "状態"]   # 在る見出しの字は書き直さない
    行 = {x[0]: x for x in 会社[1:]}
    assert 行[顧客.自社][4:6] == ["作り物の担当", "毎月"] and 行[二社目][1] == "作り物B"
