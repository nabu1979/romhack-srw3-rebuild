# GM native 後の通常 save/load: 有限試験

結果は **未到達**。通常セーブ・cold bootからのカードロード・ロード後の
cursor操作は実行していない。snapshot復元成功をゲームカードロード成功と
しては扱わない。

## 実行した範囲

- Phase66 `battle31-map-return` のsnapshotと使い捨てcard2枚をhash確認し、
  別名のPhase67作業領域へコピーした。
- 同じ公式Redux396/OpenBIOS、同じ候補BIN/functionで1プロセス、300 frames。
  通常CROSS入力をframe30で押し、40で離した。入力調整・再試行なし。
- 画面は次の敵の反撃選択（反撃開始 / 武器 / 回避 / 防御）。system save
  menuには到達せず、次の戦闘の確定入力を送らずに止めた。
- 新actual caller 0、新commit 0、非actual damage入口15。後者は既存のcaller
  区別による予測呼出の集計で、今回それぞれのfallback算術は追加検証していない。
- 固定unit7/raw9はHP575、EN80、ammo7。unit62/raw22はHP443、EN91。
  出発時・終了時とも一致。後で再利用されるactor globalsを照合に使っていない。
- guestの1652-byte候補function SHA256、追加hookの元命令、原本、Phase66入力、
  source observer、card2枚は不変。カードはPhase66戦闘前に保存済みのもの。
  今回save_pack/load_read/unpackはすべて0で、postbattle保存は成立していない。

`aggregate.json`が公開可能なscalar/hash集約。原bytes、RAM、snapshot、cards、
画像、full logsと絶対private pathを含むprovenanceはprivateにのみ保持する。
privateの最終画像は実画面をRGB555から表示用PNGに復号し、目視確認した。

## コードと再現

`run_slice.py`と`observer.lua`は今回実行したものと同一。runnerは自分の親を
private rootとする既存配置契約を持つ。**実行する場合は承認済み私用作業領域の
`phase67-gm-postbattle-save-load/`へstageする必要がある。** 公開checkoutから
そのまま起動してはならない。`../gm-native-diagnostic/base_phase.lua`の既存実装を
privateのPhase66配置で参照し、重複コピーしない。新ソフト導入はない。

observerはread/stopだけ。既知actual入口・新commit・code不一致で停止する。
実ゲームではその停止hookを発火させず、300-frame上限で正常終了して目視停止。
Lua mockでactual/commit/code不一致のbefore-instruction停止を確認した。

通常saveへ行くための追加戦闘はこの試験の範囲外で、再開は別の有限案を要する。
今回の有限条件は恒久的な戦闘禁止という意味ではない。

集約の再生成は `python summarize.py --run /authorized/01-open-system
--output /fresh/aggregate.json`。既存出力とruntime evidence内への出力を拒否する。
この出力保護だけを実行後に追加し、privateに初回集約sourceを保持。
normal / `-O` / 初回集約のbytesは一致した。追加game実行なし。

Tests: `python -m unittest -v test_summary` と `python -O -m unittest -v test_summary`
で各13件。Lua table mockは既存 `../gm-native-diagnostic/run_lua_test.py` を使い、
`PHASE67_SOURCE` をこのdirectoryへ設定して `test_observer.lua` を読む。
6 cases / 60 checks。mockはgame/native instructionsを実行しない。
