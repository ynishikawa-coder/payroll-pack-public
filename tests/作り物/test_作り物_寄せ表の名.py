"""名の寄せ表の名（段3 の名の寄せで当てる値の置き場）。

- 寄せの手順（道具/寄せ/直し/20261130-名の寄せ.json）が読む「寄せ表」は、Drive の型に名も置き場も無かった（手順が置き場の無い所を指した）。
- 名と置き場の正本は docs/設計/Drive の型.md §2「窓が Drive に置く物」の 名の寄せ表 の行、名を組むのは drive口/置き場.py の 寄せ表の名 の 1 か所。
作り物の日付だけ。Drive を開かない。"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

根 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(根))
from drive口 import 置き場 as 置き場の口  # noqa: E402
from 芯 import 字 as 芯の字  # noqa: E402

今 = datetime(2099, 3, 10, 9, 30, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
型 = (根 / "docs" / "設計" / "Drive の型.md").read_text(encoding="utf-8")


def _行():
    行たち = [x for x in 型.splitlines() if x.startswith("| 名の寄せ表")]
    assert len(行たち) == 1
    return [c.strip() for c in 行たち[0].strip("|").split("|")]


def test_寄せ表の名は_Drive_の型の表の行の形():
    物, 置き場, 名, 口 = _行()
    assert 置き場 == "`事務所の根/9_履歴/`"
    形 = re.findall(r"`(寄せ表_[^`]*)`", 名)
    assert 形 == ["寄せ表_<YYYY-MM-DD>"]
    assert "`drive口/置き場.py` の `寄せ表の名`" in 口
    式 = re.escape(形[0]).replace(re.escape("<YYYY-MM-DD>"), r"\d{4}-\d{2}-\d{2}")
    返り = 置き場の口.寄せ表の名(今)
    assert re.fullmatch(式, 返り) and 返り == "寄せ表_2099-03-10"
    # 写しの名でも、消してよい物（消す_）でもない＝置き場の検査に外されない残す物
    assert not 芯の字.写しの名か(返り) and not 返り.startswith("消す_")


def test_寄せ表の名を組む字はパックで1か所():
    頭 = re.compile(r"""(?<![\w])["']寄せ表_""")
    持つ = sorted(str(p.relative_to(根)) for p in 根.rglob("*.py")
                if "tests" not in p.relative_to(根).parts and 頭.search(p.read_text(encoding="utf-8")))
    assert 持つ == ["drive口/置き場.py"]


def test_名の寄せの手順は表の置き場を指す():
    d = json.loads((根 / "道具" / "寄せ" / "直し" / "20261130-名の寄せ.json").read_text(encoding="utf-8"))
    どこ = d["値の元"]["どこ"]
    assert "事務所の根/9_履歴/寄せ表_<YYYY-MM-DD>" in どこ and "寄せ表の名" in どこ
    assert "寄せ表_<YYYY-MM-DD>" in 型.split("## 12.")[1]   # §12 の名を寄せる段落も同じ名を指す
