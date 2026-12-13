# 直す人のための決まり

payroll-pack は、2 つのアカウント（Javis＝ynishikawa-coder・UTC＝sharekeiri-gif〔共同編集者〕）の窓が直し・試し・版を出す repo です。
枝・PR・レビュー・main へ入れる・版の印の決まりは、土台 [agent-foundation-public](https://github.com/ynishikawa-coder/agent-foundation-public) の CONTRIBUTING.md（読む版は `.github/workflows/土台の版.json` の 1 か所）に従います。ここには給与のパックだけの違いを書きます。

## 1. 枝と PR
- 枝・1 枝 = 1 PR = 1 窓・PR の型は土台 §1 のとおり。PR の本文はこの repo の `.github/pull_request_template.md` の型で書く。
- 使う側に関わる変わった事（`互換が切れる:` の行を含む）の正本は、その PR の `CHANGELOG.d/` の断片 1 つ（出した版の記録は版の印の注釈＝`tag.yml` が断片の行から書く）。PR の本文は行の数と中身を写さず、断片の path も書かない（断片の名は枝の名で決まり〔`CHANGELOG.d/README.md`。`claude/<日付>-` の枝は `tests/test_骨.py` が名の違いを赤にする〕、PR の差分に在る＝本文に書くと枝の名の写しになり、打ち間違い・付け忘れを照らす所が要る。写すと断片とずれ、本文の数と実際の行が食い違う＝#359）。
- どちらのアカウントの窓も、この repo へ直に枝を push し PR を出す（fork しない）。
- 給与の誤りを直す着手では、`plugins/payroll-agent/skills/payroll-steps/SKILL.md`「直す前と再開」で原本と対象・実行版・既存の表し方を照らし、データ・設定・配布・コードのどこを変えるかを決める。直しの呼び方（データの直し・設定の直し・式を足す・仕組みの直し の 4 つの名と線、「計算できない」の 3 つの言い方、PR 本文の「種類」に書く直しの名の 1 行）の正本は同じ SKILL.md「直しの 4 つの名」。土台の既存の受入・原因記録を使い、締め直しや機能追加から始めない。

## 2. レビューと main へ入れる
- レビュー（誰が・何を確かめるか）と main へ入れる条件は、土台の核 §7 のとおり（ここに写さない）。判定の形は土台の skill `review-pr`（`plugins/checker/skills/review-pr`）。どちらのアカウントの PR も同じ。
- green の後に commit を足したら、その green で main へ入れない（土台の skill `review-pr`: `見た先端` が今の先端と違う green は無効）。main へ入れる時は、green の `見た先端` と同じ先端を GitHub の合流に渡す（`merge_pull_request` の `sha`・`gh pr merge --match-head-commit`）。先端が動いていれば GitHub が合流を断る（この repo は無料のプランの非公開 repo で、必須の検査・必須のレビューを GitHub に持たせられない＝合流の時に先端を合わせるのが機械の止め。#483 は green の後に足した commit が見直し無しで入った）。
- CI（`.github/workflows/ci.yml`）は PR では回さない。見るのは main への合流の最後の 1 回だけ（続けて合流すれば前の回は取り消す）。合流は CI を待たず、PR の確かめは手元の `bash scripts/check_all.sh` とレビューで行い、PR の `## 検証` に回した物と結果を書く。CI で見たい時は Actions の Run workflow で枝を選んで手で回す（全部の部を回す）。main の CI が赤なら、直す PR を出す（版の印は緑の commit にだけ付く＝`docs/版の出し方.md`）。
- 給与のパックだけの足し: レビューは土台の skill `review-pr` で見る所に加えて、線の正本 `docs/設計/入れてよい物.md` に照らす（PR の「種類」が製品・顧客・移行なら赤）。

## 3. 置かない物
- 入れてよい物と入れない物の線は `docs/設計/入れてよい物.md` が正本（ここに写さない）。
- **顧客の物**: 顧客の名・語・マスタ・台帳・実の勤怠は repo に置かず、各事務所の Drive に置く。試験に顧客の値を写さない。秘密を置かないことは土台の核 §1-2 のとおり（顧客の Drive の ID も秘密に数える）。

## 4. 試験
- 入口は `bash scripts/check_all.sh`（土台の公開の検査のあと `python3 -m pytest -q`）。最後の行が `緑:` なら通り、`赤:` なら落ち。pytest が落ちた時は最後の行の手前に `落ちた試験: <名>`・`出力の全部: <file>` が出る（連絡に添える）。CI（`.github/workflows/ci.yml`）も同じ入口を回す。
- **正しさは本番の Drive で回した結果で決める・repo に作り物のデータの試験を置かない**（2026-12-08 オーナーの決め）。給与の値と結果の正しさは、Drive の資料を LLM が読み出所付きで書き出した値と、出した版で月を回した結果で決める（`docs/設計/確かめと仮.md` §5）。本番 Drive の写しは、本番に残すと戻せない試しの時だけ作る（版を上げるたびには作らない）。過去の結果とは照らさない（同 §1）。
- repo の試験は作り物のデータ無しで決まる物だけ置く: 規律・道具の自分の試験（`tests/` の直下。例 `tests/test_骨.py`・`tests/test_芯の境.py`）と、コードや表の形の照らし（import の境・型.json の契約・公開版の中身など）。作り物の Drive を作って部品（月次・出す・出口・初期設定・確認ページ）を回す試験は置かない（作り物の Drive の口を使うのは `tests/drive口/` の drive口 自身の読み書きと守りの試験だけ）。作り物の社員・マスタ・勤怠を作って部品を回す試験は足さない（在る物は形の照らしに直すか畳む）。束の一覧は `tests/README.md`。
- **過去の正解に合わせる答え合わせは開発の道具に置き、芯に入れない**（`道具/` か `tests/`。`芯/` の計算は答えを見ない）。芯が標準の道具と芯の中の外を import しないことは `tests/test_芯の境.py` が見る。
- 確認ページの型と検査（土台の qa-html の `check.mjs`）は repo に写さず直に読む（窓は入った plugin docs-kit・CI は `QA_HTML_CHECK`）。試験は node と一緒に在れば当たる（手元で無ければ skip）。CI は ci.yml が土台の main の先端から取って渡し、無ければ赤（`tests/確認ページ/test_確認ページの検査の道具.py`）。

## 5. 版
- 版の出し方と印（タグ）は土台の決まりに従い、この repo の版の名と変更の記録（版の印の注釈）の形は `docs/版の出し方.md` に書く。
- 記録は PR ごとに `CHANGELOG.d/<YYYYMMDD>-<話題>.txt` を 1 つ足して書く（書き方は `CHANGELOG.d/README.md`。印を打つ時に注釈へ入る）。殻が渡す形・呼び口・型が変わる PR は、その行の頭に `互換が切れる:` を書く（両側が latest を読むので、この印で気付く。見分け方は `docs/版の出し方.md`）。
- 型の版はパックの版の印 `vX.Y.Z` の1つ（型.json は `版` を持たない）。

## 6. 設計の目次
- `docs/設計/README.md` が設計書と部品の置き場の目次。file や dir を足したら、同じ PR で目次に行を足す（行の物が無いと骨の自己検査が赤になる）。
