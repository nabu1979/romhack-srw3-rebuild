# 通常戦闘1回の結果・表示・実HP handoff

2026-10-11。PS1単品 SLPS-02530、既存PCSX-Redux build396 / OpenBIOS。原discを自然起動し、新規cardのsave/Continueから通常controller入力だけで到達した1戦闘（攻撃＋反撃）を観測した。本体・原本・本人saveは変更していない。実装方式A/B/Cは未選択。

## 結果

**この1戦闘では、結果生成→表示残量への引渡し→表示HPの減算→map復帰時の実HP確定、という順だった。** 実HPを先に確定してから表示する順ではなかった。

|対象|計算damage|表示HP|実HP確定|result field|
|---|---:|---|---|---|
|GM / ハヤトが受ける攻撃|336|900→564|900→564、1回|result0 `8013C110`|
|敵が受ける反撃|326|800→474|800→474、1回|result1 `8013C108`|

result flagsはそれぞれ3 / 2。命中mask `0x0002`あり、撃墜mask `0x0008`・吸収mask `0x0400`なし。通常enqueue候補だった`80064578`を両側で自然に通り、`+4`を表示残量へ渡すことを確認した。`+2`は後段の実HP確定まで保存され、確定後も336 / 326のまま残る。

前の[局所所有検査](../result-ownership/REPORT.md)は、計算済み入力と人工的な表示残量で二重適用条件を試したものだった。今回、その表示だけの局所契約と、実ゲームの通常handoffを接続できた。ただし、全戦闘のexactly-once保証や方式B全体の合格ではない。

## 1. 到達と1戦闘の境界

以前保存した自然起動→第1話→新規card save→Continueの18区間を同一工具で再現した。122/122 capture pixel hash、1,074/1,074 named RAM range hash、488/488固定subslice hashは前回と一致した。serialized snapshotのhashは前回と異なるので、全内部状態の厳密同一性とは呼ばない。

その後はmapの通常操作、冒頭の敵撤退会話、フェイズ終了、ガンダムの移動/待機を経て、最初の敵攻撃確認へ進んだ。画面でGM / ハヤト、HP900、反撃命中99%を確認し、「反撃開始」を1回選択した。battle01–23では結果producer・HP commitの監視点に到達していない。battle24で攻撃/反撃の2結果が生成され、battle31でその2結果が確定した。

battle31の最終画像でmap表示への復帰を確認し、そこでゲーム実行を停止した。敵phaseの続きに入り得るため、次の戦闘やプレイヤー操作phase復帰は試していない。1戦闘は攻撃と反撃を含む1交換であり、2つの別戦闘と数えない。

## 2. 実際の順序とfield所有

順序は `(run番号, event seq)` で比較する。各runでframe/seqは0から再開するため、異なるrunのframe番号だけを並べない。

1. **表示初期値と計算結果** — battle24 frame32。`80094E14`がdescriptorへ初期HPをコピーし、`80095758/5C`がDをresult `+4/+2`へ保存する。敵descriptor800の準備→攻撃結果336→GM descriptor900の準備→反撃結果326、という順に観測した。全descriptorを一括準備してから全結果を計算する形ではない。
2. **最初のenqueue** — battle26 frame284。通常`80064578`の現在回数0 / 上限1からQ=336を得て、`80064650`がresult0+4を336→0、`80064668`が表示残量`u16(80157428)`を0→336へ更新する。
3. **最初の表示消費** — battle26/27。`800D0C84`が残量を消費し、`800D0CE0`が独立descriptor `8015D948+E`のHPを900→564へ進めた。21 stepで残量0。
4. **反撃のenqueue/表示消費** — battle29 frame116から。`800645FC`がresult1+4を326→0、`80064668`が残量0→326。descriptor `8015A428+E`が21 stepで800→474へ進む。
5. **実HP確定** — battle31 frame185。`8009598C`がresult+2を読み、`80095A64`がraw HPへ負差分を加える。live raw pointerは`8019AC28`。byte index9→row `8019AD36` / HP `8019AD4C`、index22→row `8019AEBC` / HP `8019AED2`をそれぞれ確認した。store直前900 / 800、`80095A68`で確認した直後564 / 474。表示後のraw書込みは各1回だった。

結果の`+2`、`+4`、表示残量、descriptor HP、raw HPは別fieldである。`+4=0`は「既に実HPへ適用済み」の意味ではなく、この観測では表示側へ渡し終えた後も実HP確定はまだ先だった。

通常enqueueの原命令は、一般にはN=`(limit-current)&FF`で残りDを割り、Qだけ渡す。今回の両側はN=1なので全量が1回で渡った。複数installmentの実ゲーム検証はしていない。N=3等の算術modelテストは、この動的観測と別扱い。

## 3. 二重適用検査との対応

- 自然経路でも`+2`は適用しただけでは消えない。前のfixtureで同じcommitを反復すると二重減算になることと矛盾しない。
- 今回は表示descriptorの減算中、対象raw HPへのCPU write通知はなく、各snapshot境界でも900 / 800を保った。最後に原commitが各1回だけ確定した。
- 「表示sliceがraw HPを触らない」と「一連のbattle処理がraw HPを一度だけ確定する」は別の契約。前者の局所試験と後者の今回の代表観測を区別する。
- 既存吸収leaf`800DBC5C`には両側各1回入ったが、吸収flagは立っておらず、そのleafのenqueue/消去writerは到達しなかった。入口に到達しただけで吸収実行とは判定しない。
- battle12のphase切替には対象raw HPへの同値storeが各1回あった。今回の「各1回」はbattle24–31のdamage適用であり、準備全体の全store回数とは違う。

## 4. 観測強度と限界

CPU write通知はstore前。期待register値だけで済ませず、必須の結果・残量・表示HP・実HP storeは実行後のPCで値を再読した。`800D0CE0`はjump delay slotなので、直後はCE4ではなくCE8として採取している。

31区間の30接続で、前区間final snapshot SHAと次入力SHAが一致し、全2MiB RAM境界もbyte/hash一致した。これでsnapshot復元による観測の切れ目を検査した。各区間の原CUE/BIN/OpenBIOS/snapshot/card入力は前後hash不変で、battle側では新規cardコピーへの変更もなかった。

[独立検証](REPORT_ja.md)では、802 CPU write通知のうち548に直後pairがあり、254にはない。後者は116行の範囲外250件と制御byteのdelay-slot store4件で、公開した意味上の必須field 144件は全件after pairを持つ。初期RAMとCPU store意味から2,238 state sampleを再構築し、5 code span×31区間の前後、計310 SHA照合も一致した。公開JSON validatorの25 unit test（負対照20を含む）は通常/最適化実行とも合格。

一方、全write通知を「全てafter取得」とは扱わない。未知delay-slotの制御byte store等は後継PCを決め打ちせず、pre通知だけ残している。raw byte indexの診断監視は256候補を覆うが、116行以後は別stateと重なり得るため、対象row9/22以外を無条件にraw-unit HPとは分類しない。

この実行ではCPU通知のみでDMA通知はなかった。[APIの既知制限](../phase-trace/OBSERVER_API.md)どおり、全DMA・host memcpy・全命令経路の監査ではない。原disc自然実行と公開observerはゲームRAM/registerを書き換えていないが、通知がないことだけで任意の未通知書込みを完全否定することはできない。今回のraw HP不変は、対象のwriter観測・store後再読・snapshot境界を合わせた限定的な確認である。

## 5. A/B/C方式への意味

- **A: 既存処理の個別変更。** 今回の通常経路では、SFC互換の結果を`+2/+4`へ渡し、既存側に実HP確定を任せる接続候補が具体化した。flags、丸め、他の戦闘種別、副作用、容量/速度の整合は別の未確認。実装を採用・着手したわけではない。
- **B: 表示演出＋SFC互換logic。** 「SFC側で最終HPを書いた上で、PS1の一連のbattle処理をそのまま実行する」契約は、後段のraw commitが残るため二重適用になる。SFC側またはPS1側のどちらを確定の所有者にするかを明示し、表示用の初期HPと結果、raw commit以外の副作用を分ける必要がある。自然経路では表示が先という順序もadapter設計の条件になった。
- **C: PS1上の別実装。** 旧commitを使う義務はないが、結果・表示・実stateの所有は新たに定義する必要がある。今回の旧engineの1経路だけで、新engineの必要性や成立が決まるものではない。

今回の終了条件だった「通常結果から表示へ渡り、実HPをいつ誰が確定するかを1戦闘で判定」は達成した。全戦闘、撃墜/吸収/支援、EN/気力/経験値、save整合、実機PS1、RAM/timing、最終方式の採否は未証明。未知を理由に次の戦闘や全opcode解析へ自動的に広げない。

## 再現入口

`run_battle.py`は自然生成した私有snapshotを必須とし、存在しない新規出力directoryでだけ実行する。公開`runtime-manifest.json`のactionsを順に与える。原画像、RAM、snapshot、card、game archiveは私有のままにする。

`summarize_battle.py PRIVATE_DIRECTORY --output NEW_PUBLIC_DIRECTORY`は数値/hashだけを抽出する。公開データ単体の検証手順、静的EA監査、テスト結果は付属sourceと検証JSONを参照。新しい固定fixture CPUケースは増やしていない。
