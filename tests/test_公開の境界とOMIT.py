"""OMIT（公開の写しへ持っていかない物）を指す試験は、全部 `_公開の境界` か OMIT に在る。

OMIT の物を指す試験は、公開の写しでは飛ばす・数が変わる。PR の CI は公開の写しの全部を回さず
`_公開の境界`（tests/test_公開版へ出す.py）だけを回すので、OMIT を指す試験がその外に在ると見逃す。
ここで、git に在る tests/ の *.py を字で読み、OMIT の名を含む物が境界か OMIT に入っているかを照らす。
公開の写しは scripts/public_mirror.py と tests/test_公開版へ出す.py を持っていかない（OMIT）＝在る repo でだけ見る。
"""
import importlib.util
import subprocess
from pathlib import Path

import pytest

根 = Path(__file__).resolve().parent.parent
if not (根 / "scripts" / "public_mirror.py").is_file():
    pytest.skip("public_mirror.py の無い公開の写し（OMIT を持たない）", allow_module_level=True)


def _読む(名: str, 道: Path):
    spec = importlib.util.spec_from_file_location(名, 道)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


出す = _読む("public_mirror", 根 / "scripts" / "public_mirror.py")
公開版へ出す = _読む("_境界の元_公開版へ出す", 根 / "tests" / "test_公開版へ出す.py")


def _印(omit: tuple[str, ...]) -> set[str]:
    """OMIT の 1 つごとに: その道・file の名・.py なら拡張子を除いた名（.yml の名は除かない＝"tag" は広すぎる）。"""
    印 = set()
    for o in omit:
        名 = o.rsplit("/", 1)[-1]
        印 |= {o, 名} | ({名[:-3]} if 名.endswith(".py") else set())
    return 印


def 境界の外(境界: list[str], omit: tuple[str, ...], 名と字: dict[str, str]) -> list[str]:
    """OMIT を指すのに、境界にも OMIT にも入っていない file（並べて返す）。"""
    印 = _印(omit)
    def 境界に在る(p): return any(p == b or (b.endswith("/") and p.startswith(b)) for b in 境界)
    def 持っていかない(p): return any(p == o or p.startswith(o.rstrip("/") + "/") for o in omit)
    return sorted(p for p, 字 in 名と字.items()
                  if any(t in 字 for t in 印) and not 境界に在る(p) and not 持っていかない(p))


def _試験の字() -> dict[str, str]:
    出 = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z", "tests/"],
                       cwd=根, check=True, capture_output=True, text=True).stdout
    return {p: (根 / p).read_text(encoding="utf-8") for p in 出.split("\0") if p.endswith(".py")}


def test_OMITを指す試験は全部公開の境界かOMITに在る():
    外 = 境界の外(公開版へ出す._公開の境界, 出す.OMIT, _試験の字())
    assert 外 == [], f"OMIT を指す試験が公開の境界の外に在る。tests/test_公開版へ出す.py の `_公開の境界` へ足す: {外}"


def test_境界から外すと赤になる():
    字, 境界 = _試験の字(), list(公開版へ出す._公開の境界)
    指す = 境界の外([], 出す.OMIT, 字)  # 境界が空なら、OMIT を指す物（OMIT そのものを除く）が全部出る
    assert 指す, "OMIT を指す試験が 1 つも無い＝この見張りは空で通る"
    for p in 指す:
        if 境界の外(境界, 出す.OMIT, {p: 字[p]}):
            continue  # 境界の外（上の試験が赤で示す）
        残り = [b for b in 境界 if not (p == b or (b.endswith("/") and p.startswith(b)))]
        assert p in 境界の外(残り, 出す.OMIT, 字), p


def test_境界の外の作り物():
    omit = (".github/workflows/tag.yml", "scripts/x.py")
    字 = {"tests/外.py": "tag.yml を読む", "dir/中.py": "tag.yml", "scripts/x.py": "x",
          "tests/印だけ.py": "tag を打つ", "tests/幹.py": "import x"}
    assert 境界の外(["dir/"], omit, 字) == ["tests/外.py", "tests/幹.py"]
