#!/usr/bin/env bash
# payroll-pack の検査の入口。CI も手元も同じこれを回す。
# 最後の行が「緑: …」なら通り、「赤: …」なら落ち。落ちた時は手前に「落ちた試験: <名>」を 1 行ずつ出す。
# 検査は部（形・1・2・変異）に分けて並べて回す。分け方の正本は scripts/試験の分け.py（ここに file の名を書かない）。
#   PAYROLL_PART=<部>  … その部だけを回す（CI の 4 つの job）。PR の差でその部を回さない時は訳を出して緑で終わる。
#   引数なし（手元）  … 4 つの部を並べて回し、落ちた試験をまとめて出す。
#   引数あり          … その試験だけを回す。
# bash の変数の名は英字（bash は日本語の名を受けない）。
set -u
cd "$(dirname "$0")/.."

splitter=scripts/試験の分け.py
part="${PAYROLL_PART:-}"
if [ ! -f "$splitter" ]; then part=""; fi

# 部を回さない時（文書だけの直しの PR・変異の試験が守る物に触れない PR）は、その訳を出して緑で終わる。
if [ -n "$part" ]; then
  why=$(python3 "$splitter" 回すか "$part"); run_rc=$?
  echo "$why"
  if [ "$run_rc" -eq 1 ]; then
    echo "緑: 検査（$part）はこの PR では回さない（訳は上の行）"
    exit 0
  elif [ "$run_rc" -ne 0 ]; then
    echo "赤: 検査（$part）を回すかを決められない"
    exit 1
  fi
fi

# 公開の検査（土台 agent-foundation-public の public-guard/guard.py）を repo の中身の全部に当てる。
# 版の印は .github/workflows/土台の版.json の「土台」（1 か所）。本体は repo の外へ版ごとに取る。
# 顧客の語の照合は版を運ぶ時（鍵を持つ workflow）が受け持つ＝ここでは GITHUB_ACTIONS を外して回す。
af_ref=$(python3 -c 'import json; print(json.load(open(".github/workflows/土台の版.json", encoding="utf-8"))["土台"])') \
  || { echo "赤: 土台の版の印（.github/workflows/土台の版.json）が読めない"; exit 1; }
af_dir="${XDG_CACHE_HOME:-$HOME/.cache}/payroll-pack/agent-foundation-public-$af_ref"
if [ ! -f "$af_dir/public-guard/guard.py" ]; then
  rm -rf "$af_dir"; mkdir -p "$(dirname "$af_dir")"
  git clone -q --depth 1 --branch "$af_ref" https://github.com/ynishikawa-coder/agent-foundation-public "$af_dir" \
    || { echo "赤: 公開の検査の本体（土台 $af_ref）を取れない"; exit 1; }
fi

# 手元で引数なし: 4 つの部を並べて回す（部ごとにこの入口を PAYROLL_PART 付きで呼ぶ）。
if [ -z "$part" ] && [ "$#" -eq 0 ] && [ -f "$splitter" ] && [ "${GITHUB_ACTIONS:-}" != true ]; then
  dir=$(mktemp -d "${TMPDIR:-/tmp}/payroll-pack-check_all.XXXXXX")
  pids=()
  parts=(形 1 2 変異)
  for i in "${!parts[@]}"; do
    PAYROLL_PART="${parts[$i]}" bash scripts/check_all.sh >"$dir/$i.log" 2>&1 &
    pids+=("$!")
  done
  rc=0
  for i in "${!parts[@]}"; do
    if ! wait "${pids[$i]}"; then rc=1; fi
    echo "検査（${parts[$i]}）: $(tail -n 1 "$dir/$i.log")"
  done
  if [ "$rc" -eq 0 ]; then
    rm -rf "$dir"
    echo "緑: 全部の検査が通った"
  else
    cat "$dir"/*.log | grep -E '^落ちた試験: ' || true
    echo "出力の全部: $dir"
    echo "赤: 落ちた部がある"
  fi
  exit "$rc"
fi

# 公開の検査と型の検査は 形 の部（と部を分けない時）が受け持つ。
if [ -z "$part" ] || [ "$part" = 形 ]; then
  if ! env -u GITHUB_ACTIONS -u GITHUB_EVENT_PATH python3 "$af_dir/public-guard/guard.py" --repo . --files-only; then
    echo "赤: 公開の検査が通らない（上の出力を見る）"
    exit 1
  fi
  echo "公開の検査（土台 $af_ref・中身の全部）: 当たり 0"

  # 型の検査: */型.json が「版」を持つか、契約が比べる相手（PR は merge-base(origin/main, HEAD)・main への push は HEAD^）と違うのに断片に「互換が切れる」が無ければ止める。
  if ! python3 scripts/型の検査.py; then
    exit 1
  fi
fi

log=$(mktemp "${TMPDIR:-/tmp}/payroll-pack-check_all.XXXXXX")
evidence_ready=0
evidence_reused=0
if [ "$#" -eq 0 ]; then
  if [ -n "$part" ]; then
    files=$(python3 "$splitter" 試験 "$part") || { echo "赤: 検査（$part）の試験の file を決められない"; exit 1; }
    mapfile -t args <<<"$files"
    set -- "${args[@]}"
  else
    set -- tests/
  fi
  # CI の部（1・2・変異）の全件だけを証拠にする。形・入口の自分の試験・手元の部分試験は対象外。
  # 同じ repo の PR で実際に検査した木・道具と一致した main だけが使える（形 は main でも毎回回す）。
  if [ -n "$part" ] && [ "$part" != 形 ] && [ "${GITHUB_ACTIONS:-}" = true ] && [ "${PAYROLL_CHECK_ALL_NESTED:-}" != 1 ] && [ -n "${PAYROLL_CI_EVIDENCE:-}" ]; then
    if python3 scripts/ci_evidence.py prepare --part "$part" --file "$PAYROLL_CI_EVIDENCE" --guard "$af_dir/public-guard/guard.py"; then
      evidence_ready=1
      if python3 scripts/ci_evidence.py reuse --file "$PAYROLL_CI_EVIDENCE"; then
        evidence_reused=1
      fi
    fi
  fi
fi
if [ "$evidence_reused" -eq 1 ]; then
  echo "検査（$part）: PR の CI の同じ木・道具での成功を使った（pytest は回さない）" | tee "$log"
  rc=0
else
  python3 -m pytest -q -rfE --durations=30 "$@" 2>&1 | tee "$log"
  rc=${PIPESTATUS[0]}
fi
if [ "$rc" -eq 0 ]; then
  if [ "$evidence_ready" -eq 1 ]; then
    evidence_args=()
    if [ "$evidence_reused" -eq 1 ]; then evidence_args+=(--reused); fi
    if ! python3 scripts/ci_evidence.py finish --file "$PAYROLL_CI_EVIDENCE" --guard "$af_dir/public-guard/guard.py" --log "$log" "${evidence_args[@]}"; then
      if [ "$evidence_reused" -eq 1 ]; then
        rm -f "$log"
        echo "赤: 再利用した検査の条件を最後まで確認できない（成功として版を進めない）"
        exit 1
      fi
    fi
  fi
  rm -f "$log"
  if [ -n "$part" ]; then echo "検査（$part）: 通った"; fi
  echo "緑: 全部の検査が通った"
else
  if [ "$evidence_ready" -eq 1 ]; then rm -f "$PAYROLL_CI_EVIDENCE"; fi
  grep -E '^(FAILED|ERROR) ' "$log" | sed -E 's/^(FAILED|ERROR) ([^ ]+).*/落ちた試験: \2/'
  echo "出力の全部: $log"
  echo "赤: pytest が落ちた（終了の値 $rc）"
fi
exit "$rc"
