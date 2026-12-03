"""根の id を出す字の全部から伏せる（drive口/根を伏せる.py）の試験。根の値は作り物。"""
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from drive口 import 根を伏せる

根 = Path(__file__).resolve().parents[2]
作り物の根 = "0Abc_DEFghijKLMNOpqrsTUVwxyz-1234"


def _走らせる(code, *argv, env_root=None):
    env = {k: v for k, v in os.environ.items() if k != "PAYROLL_OFFICE_ROOT_ID"}
    if env_root:
        env["PAYROLL_OFFICE_ROOT_ID"] = env_root
    return subprocess.run([sys.executable, "-c", code, *argv], cwd=根, env=env, capture_output=True, text=True)


@pytest.mark.parametrize("渡し方", ["環境", "引数", "引数=", "受け取る"])
def test_受けない例外のtracebackと標準出力に根のidを出さない(渡し方):
    code = (
        "import sys, os\n"
        "import drive口\n"
        "from drive口 import 置き場\n"
        "r = 置き場.根を受け取る(None, 根の変数名='作り物の根の変数') if 'X' in os.environ.get('作り物の根の変数', '') else None\n"
        f"print('根は', {作り物の根!r}, '中ほど', flush=True)\n"
        f"sys.stdout.write({作り物の根!r}[:5]); sys.stdout.write({作り物の根!r}[5:] + '\\n')\n"
        f"print('止める訳', {作り物の根!r}, file=sys.stderr)\n"
        f"raise RuntimeError('引けない: ' + {作り物の根!r})\n"
    )
    argv, env_root = [], None
    if 渡し方 == "環境":
        env_root = 作り物の根
    elif 渡し方 == "引数":
        argv = ["--根", 作り物の根]
    elif 渡し方 == "引数=":
        argv = [f"--根={作り物の根}"]
    env = {k: v for k, v in os.environ.items() if k != "PAYROLL_OFFICE_ROOT_ID"}
    if 渡し方 == "受け取る":
        env["作り物の根の変数"] = "X" + 作り物の根
        code = code.replace(repr(作り物の根), repr("X" + 作り物の根))
        p = subprocess.run([sys.executable, "-c", code], cwd=根, env=env, capture_output=True, text=True)
        秘密 = "X" + 作り物の根
    else:
        p = _走らせる(code, *argv, env_root=env_root)
        秘密 = 作り物の根
    assert p.returncode == 1
    assert 秘密 not in p.stdout and 秘密 not in p.stderr
    assert p.stdout.count(根を伏せる.伏せた印) == 2
    assert "止める訳 " + 根を伏せる.伏せた印 in p.stderr
    assert "Traceback" in p.stderr and "引けない: " + 根を伏せる.伏せた印 in p.stderr


def test_根が無ければ何も替えない():
    p = _走らせる("import drive口\nprint('0Abc_DEFghijKLMNOpqrsTUVwxyz-9999')")
    assert p.returncode == 0 and p.stdout == "0Abc_DEFghijKLMNOpqrsTUVwxyz-9999\n"


def test_書きかけの尾は次の書きか流すまで持ちほかの字はそのまま出す(monkeypatch):
    monkeypatch.setenv("PAYROLL_OFFICE_ROOT_ID", 作り物の根)
    buf = io.StringIO()
    f = 根を伏せる.伏せて書く(buf)
    f.write("前 " + 作り物の根[:10])
    assert buf.getvalue() == "前 "
    f.write(作り物の根[10:] + " 後 1RKf-ほかのid")
    f.write("終わり " + 作り物の根[:3])
    f.flush()
    assert buf.getvalue() == f"前 {根を伏せる.伏せた印} 後 1RKf-ほかのid終わり {作り物の根[:3]}"


def test_包むは何度呼んでも1回だけ包む():
    元 = sys.stdout, sys.stderr
    try:
        根を伏せる.包む()
        a = sys.stdout
        根を伏せる.包む()
        assert sys.stdout is a and isinstance(a, 根を伏せる.伏せて書く) and not isinstance(a._元, 根を伏せる.伏せて書く)
    finally:
        sys.stdout, sys.stderr = 元


def test_パックの命令の止める訳にも根のidを出さない():
    """鍵の無い環境で根を引数に渡した命令（出口/出す.py）。どの訳にも根の値が入らない。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PAYROLL_OFFICE_ROOT_ID", "GOOGLE_DRIVE_SA_JSON"))}
    p = subprocess.run([sys.executable, "出口/出す.py", "--根", 作り物の根, "--会社", "作り物の会社", "--月", "2026-11"],
                       cwd=根, env=env, capture_output=True, text=True, input="{}")
    assert 作り物の根 not in p.stdout + p.stderr
