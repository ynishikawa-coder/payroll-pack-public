# 変更の記録の書き方（CHANGELOG.d/）

使う側に関係する変更は、PR ごとに **この dir へ自分の file を 1 つ足す**。全部の PR が `CHANGELOG.md` の「未リリース」の末尾へ行を足すと、1 本入るたびに残りの PR が全部ぶつかり、git の自動の取り込みが行を出した版の節へ紛れ込ませる事も起きた（#249・#252）。行を同じ file の同じ所に集めない。

- 名: `<YYYYMMDD>-<話題>.txt`。自分の枝 `claude/<YYYYMMDD>-<話題>` と同じにする（1 枝 = 1 file。他の枝の file は触らない）。枝の名は GitHub の上で 1 つに決まるので、2 本の PR が同じ file を作らない。AI の窓の枝（`claude/<YYYYMMDD>-<話題>`）で足す断片がこの名でなければ赤（`tests/test_骨.py`）。
- 中身: 1 項を 1 行で `- ` から書く（1 つの file に何行でもよい）。窓が渡す形・呼び口・型が変わる行は頭を `- 互換が切れる: ` にする（見分け方は `docs/版の出し方.md`）。
- 型の版は無い（パックの版の印 1 つ）。
- 合流の後に直す時も、その file を直す（版を出すまでは断片のまま）。
- `CHANGELOG.md` の「未リリース」は決まった 1 行だけ（文の正本は `scripts/changelog.py` の `UNRELEASED_TEXT`）。行を足すと赤。
- 版を出す PR だけが `python3 scripts/changelog.py 版 vX.Y.Z YYYY-MM-DD <合図の URL>` で断片を束ね（main に入った順・新しい物が上）、`CHANGELOG.md` に版の節を作り、断片を消す（型には触らない＝型の版はこの版の印そのもの）。版の節の形・印の打ち方（`tag.yml`）は今までと同じ。
- **出す合図**: 版は、出してよいと決めた記録が在る時だけ出す（v0.58.0 は止める知らせの前に出て取り消せなかった）。記録は決定DB の 1 行で、`<合図の URL>` はその行の URL。合図が無い・Notion の行の URL の形（32 桁の id を持つ）でなければ、`版` の口は節を書かずに止め（終わりの値 1）、誰に何を聞くかを言う。渡された URL から行の id（32 桁）を取り、見出しの次の行に `出す合図: 決定DB の行 <id>` と書く（見出しの形は変えない。URL そのものは書かない＝`CHANGELOG.md` は公開の写しへ出て、公開の検査は Notion の文書の URL を置かせない）。v0.58.1 から後の節にこの行が無ければ骨の自己検査が赤（`scripts/changelog.py` の `合図の無い版の節`。v0.58.0 までの節は合図の決まりの前に出たので見ない・書き足さない）。
- **出す人は 1 人**: 決定DB の合図の行は、列 `誰が出すか`（文字・出す窓か人の名を 1 つだけ。例 `給与の親の窓`）を持つ。決めた事の欄に出す版の名（`vX.Y.Z`）を書く。`誰が出すか` に書かれた者だけが `版` を回し、ほかの窓は版を出さない（止める・待つの知らせは `誰が出すか` の者へ送る）。行が無い・`誰が出すか` が空なら出さずに版を出す持ち主（親の窓・オーナー）へ聞く。
- 版を出す PR は、束ねる前に `git merge origin/main` で今の main の断片を全部取り込む。枝を切った後に main へ入った断片が節に入らず残れば `check` が赤（`取り残し`・並びは origin/main の first-parent で比べる。照らせない手元〔浅い clone・origin/main が無い〕では照らさない）。赤なら main を取り込み、束ね直す。
- 断片が 1 つでも在る中身は版の印の中身でない（パックの版の口 `出口/版の口.py` は版の印より先の commit に `+未リリース` を付ける）。
- 形は `python3 scripts/changelog.py check` が照らす（終わりの値 0 緑・1 赤・2 道具が働けない＝結果ではない）（`tests/test_骨.py` が回す）。未リリースの行の全部は `python3 scripts/changelog.py` で読む。

## この形の前に枝を切った PR が main を取り込む時

`git merge origin/main` で `CHANGELOG.md` がぶつかったら、自分の行を自分の断片へ移す（`adopt` は「すでに在る行」を取り込む先〔既定 `origin/main`〕の `CHANGELOG.md` と断片から読む。ぶつかった途中の作業中の `CHANGELOG.md` は読まない）:

```
git fetch origin main
git show HEAD:CHANGELOG.md | python3 scripts/changelog.py adopt - CHANGELOG.d/<断片の名>.txt
git checkout origin/main -- CHANGELOG.md
python3 scripts/changelog.py check
```

- `adopt` は移した行を 1 行ずつ出す。自分の行の数と合うかを見る（0 行なら、自分の行が既に main の断片に在るか、取り込む先が違う）。
- 断片の名: 枝が `claude/<YYYYMMDD>-<話題>` なら `<YYYYMMDD>-<話題>.txt`。名に日付の無い枝（人の枝・前からの枝）は、取り込む日の日付と枝の名の最後の `/` の後を `-` でつないだ名にする（例 枝 `claude/作り物の話題` を 2099-01-02 に取り込むなら `20990102-作り物の話題.txt`。空白は `-` に替える）。
