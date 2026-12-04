"""同じ repo の PR CI の証拠だけを、同等の main で使う。GitHub は小さい作り物。"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


根 = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ci_evidence", 根 / "scripts/ci_evidence.py")
証拠 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(証拠)
A, B, C, T = (c * 40 for c in "abct")


@pytest.mark.parametrize("引数", [["prepare"], ["知らない操作", "--file", "evidence.json"],
                                  ["prepare", "--file", "evidence.json", "--知らない旗"]])
def test_証拠のCLIも使い方の誤りは64で何も書かない(tmp_path, 引数):
    p = subprocess.run([sys.executable, str(根 / "scripts/ci_evidence.py"), *引数],
                       cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert p.returncode == 64 and "usage:" in p.stderr, (p.returncode, p.stderr)
    assert not (tmp_path / "evidence.json").exists()


@pytest.fixture
def 組():
    環境 = {"python": ["CPython", "3.12.0"], "packages": [["pytest", "9.0"]], "node": "v22.0.0",
            "system": ["Linux", "x86_64"], "runner": {"ImageOS": "作り物"}, "qa_html": {"commit": A}, "guard": {"commit": B}}
    今 = {"format": 1, "repository": "example/pack", "run_id": 22, "attempt": 1, "event": "push",
          "checkout": C, "tree": T, "part": "1", "command": 証拠.command("1"), "environment": 環境, "result": "pending"}
    前 = {**copy.deepcopy(今), "run_id": 11, "event": "pull_request", "checkout": B, "result": "full_success",
          "pr": {"number": 7, "head": A, "base": C, "repository": "example/pack", "base_ref": "main"},
          "summary": "12 passed in 1.0s"}
    pr = {"number": 7, "merged_at": "2099-01-01", "merge_commit_sha": C,
          "head": {"sha": A, "repo": {"full_name": "example/pack"}}, "base": {"ref": "main"}}
    workflow = {"id": 11, "run_attempt": 1, "event": "pull_request", "conclusion": "success", "status": "completed",
                "head_sha": A, "path": ".github/workflows/ci.yml", "repository": {"full_name": "example/pack"},
                "head_repository": {"full_name": "example/pack"}}
    return 今, 前, pr, workflow


def test_同じ木と道具の全件成功だけが合う(組):
    assert 証拠.matches(*組)


@pytest.mark.parametrize("場所, 値", [
    (("tree",), "別の木"), (("result",), "pending"), (("result",), "reused_success"),
    (("repository",), "example/public"), (("run_id",), 99), (("attempt",), 2), (("checkout",), "main"),
    (("event",), "workflow_dispatch"), (("command",), ["pytest", "tests/芯/"]),
    (("part",), "2"), (("part",), "形"), (("part",), None),
    (("summary",), "12 passed, 1 skipped in 1.0s"), (("summary",), ""),
    (("pr", "number"), 8), (("pr", "head"), C), (("pr", "repository"), "example/fork"), (("pr", "base_ref"), "作業"),
    (("environment", "qa_html", "commit"), C), (("environment", "guard", "commit"), C),
    (("environment", "python"), ["CPython", "3.13.0"]), (("environment", "packages"), [["pytest", "9.1"]]),
    (("environment", "node"), "v23"), (("environment", "runner", "ImageOS"), "別の環境"),
    (("environment", "system"), ["Linux", "aarch64"]),
])
def test_木や環境や出所や範囲が違えば使わない(組, 場所, 値):
    今, 前, pr, workflow = 組
    d = 前
    for k in 場所[:-1]:
        d = d[k]
    d[場所[-1]] = 値
    assert not 証拠.matches(今, 前, pr, workflow)


def test_照らしにカーネルと画像の版を入れない(monkeypatch):
    """runner の機ごとにカーネルの版が、週ごとに画像の版（ImageVersion）が違い、PR の証拠を main で使えなかった。"""
    for k in ("ImageOS", "ImageVersion", "RUNNER_OS", "RUNNER_ARCH", "QA_HTML_CHECK"):
        monkeypatch.setenv(k, "作り物")
    for k in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(証拠, "run", lambda *a, **k: "v22.0.0")
    monkeypatch.setattr(証拠, "tool", lambda path: {"commit": A})
    値 = []
    for 版, 画像 in (("7.0.0-1020-azure", "20261122.9.1"), ("6.11.0-1018-azure", "20261129.15.1")):
        monkeypatch.setattr(証拠.platform, "release", lambda 版=版: 版)
        monkeypatch.setenv("ImageVersion", 画像)
        値.append(証拠.environment(Path("作り物")))
    assert 値[0] == 値[1]
    assert not any(版 in json.dumps(値[0]) for 版 in ("azure", "20261122", "20261129"))
    assert 値[0]["system"] == [証拠.platform.system(), 証拠.platform.machine()]


class 偽GitHub:
    def __init__(self, 組, *, 実際の木=T, 親=A):
        self.今, self.前, self.pr, self.workflow = 組
        self.実際の木, self.親 = 実際の木, 親
        self.読んだ = []

    def get(self, path):
        self.読んだ.append(path)
        if path == f"commits/{C}/pulls":
            return [self.pr]
        if path.startswith("actions/workflows/ci.yml/runs?"):
            return {"workflow_runs": [self.workflow]}
        if path == f"git/commits/{B}":
            return {"tree": {"sha": self.実際の木}, "parents": [{"sha": self.親}]}
        raise AssertionError(path)

    def evidence(self, run_id, attempt, part):
        assert (run_id, attempt, part) == (11, 1, "1")
        return self.前


def test_合流したPRの成功と実際の合成木を照らす(組, monkeypatch):
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    api = 偽GitHub(組)
    result = 証拠.reusable(組[0], api)
    assert result["run_id"] == 11 and result["checkout"] == B
    assert f"git/commits/{B}" in api.読んだ


@pytest.mark.parametrize("違い", ["木", "親", "合流", "元repo", "赤", "別workflow"])
def test_記録が合ってもGitHubの実物が違えば使わない(組, monkeypatch, 違い):
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    api = 偽GitHub(組, 実際の木=A if 違い == "木" else T, 親=C if 違い == "親" else A)
    if 違い == "合流":
        api.pr["merge_commit_sha"] = A
    if 違い == "元repo":
        api.workflow["head_repository"]["full_name"] = "example/fork"
    if 違い == "赤":
        api.workflow["conclusion"] = "failure"
    if 違い == "別workflow":
        api.workflow["path"] = ".github/workflows/別.yml"
    assert 証拠.reusable(組[0], api) is None


def test_合流元のPRのCIが走っている間は終わるまで待ってから照らす(組, monkeypatch, capsys):
    """PR の CI が終わる前に合流すると、main の CI が成功を見つけられず全件を回し直していた。"""
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    api = 偽GitHub(組)
    走っている = dict(api.workflow, status="in_progress", conclusion=None)
    待った = []
    元のget = api.get

    def get(path):
        if path.startswith("actions/workflows/ci.yml/runs?") and "status=success" not in path and not 待った:
            api.読んだ.append(path)
            return {"workflow_runs": [走っている]}
        return 元のget(path)

    monkeypatch.setattr(api, "get", get)
    monkeypatch.setattr(証拠.time, "sleep", 待った.append)
    result = 証拠.reusable(組[0], api)
    assert 待った == [証拠.POLL_SECONDS] and result["run_id"] == 11
    assert "終わるのを待って" in capsys.readouterr().out


def test_PRのCIが待てる時間を過ぎても終わらなければ待つのをやめる(組, monkeypatch):
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    api = 偽GitHub(組)
    api.workflow.update(status="in_progress", conclusion=None)
    時刻 = iter([0, 証拠.WAIT_SECONDS + 1])
    monkeypatch.setattr(証拠.time, "monotonic", lambda: next(時刻))
    monkeypatch.setattr(証拠.time, "sleep", lambda s: None)
    assert 証拠.reusable(組[0], api) is None


def test_PRは他の成功を探さず今回全件を回す(組, monkeypatch):
    monkeypatch.setenv("GITHUB_REF", "refs/pull/7/merge")
    組[0]["event"] = "pull_request"
    api = 偽GitHub(組)
    assert 証拠.reusable(組[0], api) is None and api.読んだ == []


def test_APIが読めなくても再利用せず全件へ戻す(組, tmp_path, monkeypatch, capsys):
    p = tmp_path / "evidence.json"
    証拠.write(p, 組[0])
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    def 読めない(*a):
        raise OSError("作り物の故障")
    monkeypatch.setattr(証拠.GitHub, "get", 読めない)
    assert 証拠.main(["reuse", "--file", str(p)]) == 1
    assert json.loads(p.read_text())["result"] == "pending"
    assert "既存の全件成功としては使わない" in capsys.readouterr().out


def test_検査中に道具が変わった時は成功の証拠を残さない(組, tmp_path, monkeypatch):
    p = tmp_path / "evidence.json"
    証拠.write(p, 組[0])
    後 = copy.deepcopy(組[0])
    後["environment"]["qa_html"]["commit"] = C
    monkeypatch.setattr(証拠, "snapshot", lambda *a: 後)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert 証拠.main(["finish", "--file", str(p)]) == 1
    assert not p.exists()


def test_全件成功を記録する時はコマンドと結果が残る(組, tmp_path, monkeypatch):
    p, log = tmp_path / "evidence.json", tmp_path / "pytest.log"
    証拠.write(p, 組[0])
    log.write_text("...\n12 passed, 1 warning in 1.0s\n", encoding="utf-8")
    monkeypatch.setattr(証拠, "snapshot", lambda *a: copy.deepcopy(組[0]))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert 証拠.main(["finish", "--file", str(p), "--log", str(log)]) == 0
    結果 = json.loads(p.read_text())
    assert 結果["result"] == "full_success" and "12 passed" in 結果["summary"]
    assert 結果["command"] == 証拠.command("1") and 結果["part"] == "1"


@pytest.mark.parametrize("summary", ["", "0 passed in 1.0s", "12 passed", "12 passed, unknown result",
    "12 passed in 1.0s\n1 skipped in 1.0s",
    "12 passed, 1 failed in 1.0s", "12 passed, 1 error in 1.0s", "12 passed, 2 errors in 1.0s",
    "12 passed, 1 skipped in 1.0s", "12 passed, 1 deselected in 1.0s", "12 passed, 1 xfailed in 1.0s",
    "12 passed, 1 xpassed in 1.0s"])
def test_不完全な結果を全件成功の証拠にしない(組, tmp_path, monkeypatch, summary):
    p, log = tmp_path / "evidence.json", tmp_path / "pytest.log"
    証拠.write(p, 組[0]); log.write_text(summary + "\n", encoding="utf-8")
    monkeypatch.setattr(証拠, "snapshot", lambda *a: copy.deepcopy(組[0]))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert 証拠.main(["finish", "--file", str(p), "--log", str(log)]) == 1
    assert not p.exists()


def test_長い全件の結果の時刻表示も読める():
    assert 証拠.complete_summary("7531 passed in 2528.67s (0:42:08)")


def test_追加選択があるpytestを全件の証拠にしない(monkeypatch):
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k 一部")
    with pytest.raises(ValueError, match="追加設定"):
        証拠.environment(Path("使わない"))


def test_PRの先端と実際のcheckoutを分けて残す(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    def g(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", *args],
                              cwd=repo, check=True, capture_output=True, text=True).stdout.strip()
    g("init", "-q", "-b", "main")
    (repo / "README.md").write_text("作り物", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "作り物")
    head = g("rev-parse", "HEAD")
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"number": 7, "pull_request": {
        "head": {"sha": A, "repo": {"full_name": "example/pack"}}, "base": {"sha": B, "ref": "main"}}}), encoding="utf-8")
    for k, v in {"GITHUB_ACTIONS": "true", "GITHUB_SHA": head, "GITHUB_EVENT_NAME": "pull_request",
                 "GITHUB_REPOSITORY": "example/pack", "GITHUB_RUN_ID": "11", "GITHUB_RUN_ATTEMPT": "1",
                 "GITHUB_EVENT_PATH": str(event)}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(証拠, "environment", lambda *a: {"作り物": True})
    value = 証拠.snapshot(Path("作り物"), "1", repo)
    assert value["checkout"] == head and value["tree"] == g("rev-parse", "HEAD^{tree}")
    assert value["pr"]["head"] == A
    monkeypatch.setenv("GITHUB_SHA", A)
    with pytest.raises(ValueError, match="checkout"):
        証拠.snapshot(Path("作り物"), "1", repo)
    monkeypatch.setenv("GITHUB_SHA", head)
    (repo / "README.md").write_text("未記録", encoding="utf-8")
    with pytest.raises(ValueError, match="記録済み"):
        証拠.snapshot(Path("作り物"), "1", repo)


def test_部の証拠は同じ部の同じ試験の一覧の時だけ合う(組):
    """部ごとの証拠: 別の部の成功・試験の一覧が今の分けと違う成功は使わない（分けが変われば全件を回す）。"""
    今, 前, pr, workflow = 組
    assert 証拠.matches(今, 前, pr, workflow)
    for 部 in ("2", "変異"):
        別 = {**copy.deepcopy(今), "part": 部, "command": 証拠.command(部)}
        assert not 証拠.matches(別, 前, pr, workflow)
        assert 証拠.matches(別, {**前, "part": 部, "command": 証拠.command(部)}, pr, workflow)
    古い = {**前, "command": 証拠.command("1")[:-1]}
    assert not 証拠.matches({**今, "command": 古い["command"]}, 古い, pr, workflow)
    with pytest.raises(ValueError):
        証拠.command("形")


@pytest.mark.parametrize("部, 再利用, 終了, 期待rc, 試験", [
    ("1", "0", "0", 0, "tests/test_a.py"), ("1", "0", "1", 0, "tests/test_a.py"),
    ("1", "1", "0", 0, None), ("1", "1", "1", 1, None),
    ("形", "1", "0", 0, "tests/test_a.py"),          # 形 は証拠を使わず毎回回す
    ("", "1", "0", 0, "tests/"),                    # 部が無い（分けの道具が無い小さい repo）は全件・証拠を使わない
])
def test_入口は条件不明なら全件で再利用後の条件崩れは赤(tmp_path, 部, 再利用, 終了, 期待rc, 試験):
    # 本物の check_all.sh の分岐を小さい道具で回す。給与や全試験は回さない。
    repo, bin_ = tmp_path / "repo", tmp_path / "bin"
    (repo / "scripts").mkdir(parents=True); bin_.mkdir()
    (repo / "scripts/check_all.sh").write_bytes((根 / "scripts/check_all.sh").read_bytes())
    if 部:
        (repo / "scripts/試験の分け.py").write_text("", encoding="utf-8")
    cache = tmp_path / "cache/payroll-pack/agent-foundation-public-v0.0.0/public-guard"
    cache.mkdir(parents=True); (cache / "guard.py").write_text("", encoding="utf-8")
    fake = bin_ / "python3"
    fake.write_text('''#!/usr/bin/env bash
case "$1" in
  -c) echo v0.0.0 ;;
  scripts/試験の分け.py)
    case "$2" in
      回すか) echo "検査（$3）: 回す" ;;
      試験) echo tests/test_a.py ;;
    esac ;;
  scripts/ci_evidence.py)
    echo "$*" >> "$FAKE_EVIDENCE_LOG"
    case "$2" in
      reuse) [ "$FAKE_REUSE" = 1 ] ;;
      finish) exit "$FAKE_FINISH" ;;
    esac ;;
  -m) printf '%s\\n' "$*" > "$FAKE_PYTEST_LOG"; echo '1 passed in 0.01s' ;;
esac
''', encoding="utf-8")
    fake.chmod(0o755)
    log, ev = tmp_path / "pytest-args", tmp_path / "evidence-args"
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "XDG_CACHE_HOME": str(tmp_path / "cache"),
           "GITHUB_ACTIONS": "true", "PAYROLL_CHECK_ALL_NESTED": "", "PAYROLL_CI_EVIDENCE": str(tmp_path / "evidence.json"),
           "PAYROLL_PART": 部, "FAKE_REUSE": 再利用, "FAKE_FINISH": 終了, "FAKE_PYTEST_LOG": str(log),
           "FAKE_EVIDENCE_LOG": str(ev)}
    p = subprocess.run(["bash", "scripts/check_all.sh"], cwd=repo, env=env, capture_output=True, text=True)
    assert p.returncode == 期待rc, p.stdout + p.stderr
    assert p.stdout.splitlines()[-1].startswith("緑:" if 期待rc == 0 else "赤:")
    if 試験 is None:
        assert not log.exists() and "pytest は回さない" in p.stdout
    else:
        assert 試験 in log.read_text().split()
    if 部 == "1":
        assert "prepare --part 1" in ev.read_text()
    else:
        assert not ev.exists()
