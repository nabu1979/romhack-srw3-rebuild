# 追加1交戦後の通常 save / cold-card load

**今回の有限到達範囲は成立。** [Phase67](../gm-postbattle-save-load/)は新戦闘なしの
条件で次の反撃promptに止まった歴史的試行。その記録は変更せず、別領域で
追加63↔7の1交戦だけを承認後に継続した。候補BIN / functionはPhase66と同一。

## 実際に確認したこと

- 追加actual2回は両方元PS1 fallbackへ。実入力を読み取った元算術oracleと
  damage335 / 330が一致。SFC診断への再進入0、commit1、追加交戦の再試行0。
- 既存writerでGM7 HP575→240、敵63 HP800→470、GM ammo7→6を確認。
  各HP writerは1回、ammoは0x8019BB49で1回。ENの各descriptor writerは
  同値の80 / 89を書き、すべて次命令での実値との対照が成立した。
- その後turn3の通常system menuからsave。save_pack1回、保存完了画面、
  card1内容の変更を確認。card2と元のPhase66/67 cardsは不変。
- 保存前とcardロード後の固定row照合:
  - unit7 / raw9: HP240、EN80、ammo6
  - unit62 / raw22: HP443、EN96
  - unit63 / raw21: HP470、EN94
- ロード後、RIGHT入力でmap cursorが右側の空きtileへ移動。
  上記値とcardsは不変。追加交戦終了後の全保存/ロード/map操作でactual/commit0。

EN91→96（unit62）と89→94（unit63）は交戦終了からturn3までの境界での観測。
回復条件などの意味を新たに断定しない。これはPhase66直後の575/80/ammo7を
そのまま保存した証明ではなく、追加交戦とphase進行後の実値を保存・復帰した試験。

## Cold boot の証拠境界

`12-cold-boot` は保存済みcard2枚だけを新processへコピーし、snapshot指定なしで
OpenBIOSからtitleまで起動。unit rowsはtitleで未読状態。`13-continue-highlight` と
`14-card-load` はそのcold-titleから派生したsnapshotだけを継続し、ゲーム側の
load_read（frame216）→unpack（340）を実観測した。

**単一processをsnapshotなしで通した試験ではない。** 戦闘後snapshotをrestoreして
card load成功としたものでもない。各段階のsourceラベル/hashと、cold段階に
snapshot入力がないことを集約に含め、前段だけに続くchainを検証している。

## 観測gateの限界と再確認

追加observerはPhase66の自己作成read-only observerから必要箇所だけ差分生成。
固定62↔7 exactslots、SFC label、未知補正、2回目commitで停止する。
実走はneutralのflags3/2で、精神・critical・撃墜の新枝は実走していない。

実行開始直後に受けたレビューの「ammo address/beforeをliteral固定」は新wrapperに
未反映だった。wrapperは正のammoを1減らす値だけを先に検査。一方、併用した既存
resource observerは実helperのunit7 / slot2 / mapped1 / addressの対応と
次命令での書込後実値を検査していた。終了後の独立集約で唯一の0x8019BB49、
7→6とpre/postの隣接、mappingを厳密照合した。事前literal gateがあったとは主張しない。
原試行・実行sourceを保持し、結果を有利にする再実行はしていない。

## コード、テスト、再生成

公開するのは自己作成code、集約、hashだけ。原媒体、RAM、snapshot、card、
full logs、画像はprivate。`aggregate.json`のcompleteは上記の限定範囲の成立であり、
SFC戦闘系全体の移植完了、別profileのSFC計算、実機動作を意味しない。

runnerは承認済みprivate layoutへのstagingが必要。Phase67の凍結runner/observer、
Phase66のglue/resource contract、既存resource-handoff observerを参照し、重複を避けた。
`run_stage.py`用のprivate `observer.lua`はPhase67の同名fileへのsymlink。
`build_observer.py --output-dir /fresh/private/build` は自己作成Lua derivativeを作るだけ。
媒体・guest RAMは変更しない。生成物をprivate作業領域へstageする前提であり、
public checkoutからgame runnerをそのまま起動してはならない。

builderのPython assert gateは実行後に例外型requireへ置換し、fresh出力に限定した。
初回builderはprivate保存。現在のnormal/-O生成Luaは実走Luaとbytes一致。
このhardeningでgameを再実行していない。

- 実行前Lua mock: 8 cases / 591 checks（正・負、game/native instruction実行なし）
- 最終Python集約test: normal / -O 各19件
- 最終集約: normal / -O bytes一致

集約再生成:
`python summarize_exchange.py --root /authorized/phase68 --loaded-label 14-card-load
--cursor-label 15-postload-cursor --output /fresh/aggregate.json`
既存出力を拒否する。Lua mockは既存 `../gm-native-diagnostic/run_lua_test.py`を使い、
`PHASE68_SOURCE`を生成済みprivate Luaのdirectoryに設定する。
