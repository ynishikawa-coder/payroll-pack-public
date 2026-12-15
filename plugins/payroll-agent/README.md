# payroll-agent — 給与エージェントの部分（plugin）

計算のパック（この repo の残りの全部）を使って給与の仕事をするエージェントの、手順と決まりと照らし。両側の窓が同じ物を窓を開く前に入れて使い、片方だけが育たないようにする。各社の側に残すのは環境の設定と、`口の一覧.md` の口だけ。パックは Drive の口を持ち、鍵と置き場の根の id は給与の窓が環境から渡す（repo に置かない）。出す物と管理表はパックの 1 命令（出口/出す.py）で書く。

## 置く物

| 物 | 中身 | 窓に届く道 |
|---|---|---|
| `決まり.md` | 給与の窓が常に守る線（月の表と 9 工程・管理表だけの同期・保存した根拠、直す前と再開、直しの 4 つの名、窓を立てる頼みを含む） | `scripts/差し込む.py inject` を SessionStart の hook が呼んで差し込む（hook の登録は同じ plugin の hooks の dir に置く） |
| `skills/payroll-torikomu/SKILL.md` | 取り込む（埋める・会社を始める・マスタと年の台帳・原本の 1 次と 2 次・値を調べて埋める・段 6 の値の直し）。月の表・直す前・直しの名・窓の頼みは `決まり.md` を指すだけで写さない | skill（呼び名 `payroll-agent:payroll-torikomu`） |
| `skills/payroll-shimeru/SKILL.md` | 締める（締める前のそろい・検品・確定した勤怠のシート・締めの 1 命令・答えを書いた後の締め直し） | skill（呼び名 `payroll-agent:payroll-shimeru`） |
| `skills/payroll-toi/SKILL.md` | 問いを出す（決まりを聞き切る・開いた問いを調べ直し・確認ページを 1 回送る・答えの書き戻し） | skill（呼び名 `payroll-agent:payroll-toi`） |
| `skills/payroll-keisan/SKILL.md` | 計算する・済み（締まった勤怠があり答え待ちの値が無い人。出す・最終納品） | skill（呼び名 `payroll-agent:payroll-keisan`） |
| `口の一覧.md` | 各社の側が満たす口（名・渡す物・返す物・守る事） | 手順と決まりが口の名で指す |
| `hooks/` | 起動時の差し込みの登録（SessionStart だけ） | hook |
| `scripts/差し込む.py` | 決まりを差し込む口 | hook が呼ぶ |

## 届け方と版
- marketplace はこの repo の根の `.claude-plugin/marketplace.json`（名 `payroll-pack`）。土台の plugin と同じ届け方で、窓の環境の setup script が版の印を決めて user scope に入れる（手順は `docs/版の出し方.md` の「給与エージェントの plugin」）。
- 版はパックの版の印そのもの。`.claude-plugin/plugin.json` と根の `.claude-plugin/marketplace.json` に版を書かない（2 か所に版を持たない）。
- 公開版へはこの dir も `.claude-plugin/` もそのまま載る（公開版へ出す道具の持っていかない物に入れない・試験 tests/test_公開版へ出す.py が見る。その道具と試験は公開版へ載らないので、ここでは path を引かない）。

## 線
- 中に製品の名・側の名・環境の道具の名・置き場の在り処を書かない。線の正本は `docs/設計/入れてよい物.md`（レビューで照らす）。
- 計算の設計を写さない。手順は計算のパックの docs と部品の README を指すだけ。
