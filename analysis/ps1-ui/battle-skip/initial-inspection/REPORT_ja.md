# PS1 戦闘演出skip: □決定の初期検査

2026-10-12 UTC。対象は SLPS-02530 / boot.exe SHA256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。

## 結論

**保存済みの最初の敵攻撃に対する「反撃開始」行では、□を短く1回押しても既存actionとの競合は観測されなかった。** □を新しいskip決定に使う入力候補は成立する。ただし演出skip本体は未実装で、安全な演出入口→終了cleanup接続はまだ確定していない。

対象contextはmenu ID 11、表示row 0、semantic choice 0、script `80011D55` / parameter pointer `80011D56`。他行、プレイヤー攻撃の最終決定、別menu、長押し、同時押し、設定変更後のcontroller対応には拡張しない。「□がゲーム全体で未使用」という結論ではない。

原disc/EXE/snapshot/card・本人saveを変更せず、既存Redux build396/OpenBIOSで、同じ保存済みsnapshotの別々の使い捨てcopyから2本の120frame対照を実行した。ゲームRAM/registerの注入や書換え、新規installation、改造はしていない。

## 1. 入力maskと既存consumer

- PCSX-Redux native button numberは□=15、○=13。native status maskは□=`8000`、○=`2000`。observerのBUTTON定数はmaskそのものではない。
- 原pad処理 `8005499C` はpacket byte 2を上位、byte 3を下位へ結合する。そのため**ゲーム内のactive-high maskは□=`0080`、○=`0020`**。native maskをそのままgame consumerに加えてはいけない。
- controller packet buffer `80156440`。raw bankはedge/repeat `801557E2`、held `801557E4`、mapped bankはedge/repeat `801557F2`、held `801557F4`。`+2`は最初の押下だけでなく長押しrepeatも含む。
- 保存済みpromptの16-entry remap table `80156010` はidentity。対象script mode 0はmapped bankを読む。この設定/contextで□=`0080`と結べる。
- menu consumer `8006A72C` は○で`5002`、×で`5004`を返す。□は`&0094`の既存のその他button枝に入り、`5006`を返す。□をCPUが無視しているわけではない。

## 2. 5006の行き先と短い対照実行

VMはhandler戻り値の下位12bitをparameter pointerへ加え、その位置のsigned16相対offsetでscriptを分岐させる。

このpromptにおける□の既存routeは以下だった。

1. `80011D55` のmenu input → `5006`
2. 分岐先 `80011DA7` のbutton filter (`52/00`, group `20`) は上/下だけを検査する
3. □は上/下に当たらず`5007` → `80011D52` の1-tick待ち
4. 同じ `80011D55` のmenu inputに戻る

このscript構造をstaticで確認した後、自然controller入力でも同じVM戻りを確認した。

- 無入力: 120frame、prompt handlerは毎frame戻り0、戦闘を開始しない。
- □1回: frame30で押下、32で解除。frame30にraw/mapped edge/heldすべて`0080`。VM戻りは`5006 → 5007 → D002`。frame31には同じpromptへ戻り、32でheldも0。
- 両runとも監視した計算result store `80095758`、実HP store `80095A64`、system reset候補入口 `80069850` は到達0回。計算producer入口 `8009510C` 自体はhookしていない。各VM handlerの観測経路はprompt/filter/waitに閉じ、結果recordsは0、実HP900/800、menu11/row0/choice0を保持した。
- 2本の復元直後のfull RAM、serialized snapshot、capture pixel hashは一致。120frame後も最終capture pixel hashと全監視stateが一致した。
- **最終2MiB RAMは完全同一ではない。差分は2byteのみ**: `8015D6E7`、`8015D707` が無入力36 / □入力30。原pad処理内のbit7 repeat timer（raw/mapped各1）に対応する。これ以外のRAM byteは一致した。
- 各runで原入力hash不変を確認。元prompt snapshot/cardと使い捨て入力copy、出力cardも再照合し、変更なし。

CPUのprompt観測frameは0–119、最後のVsync sampleと終了通知はframe120。filterの `8006B7D0` hookはJR直前であり、delay-slotのORI前なのでその時点のv0は7、その後のVM戻りhookで5007を確認している。

これで、この行の短い□単押しでは既存機能の発動を観測せず、通常のmenu待ちへ戻ることを確認した。全CPU/GPU/SPU/CD内部状態や音声出力の一致、全global hotkey、長押しrepeatの安全性まで証明したものではない。reset入口の0回は、その監視点だけの結果である。

○は保存済みbattle24で既に同じpromptから通常戦闘を開始し、攻撃・反撃の2結果を生成した。その元traceは今回書き換えず再読した。□対照で別の全戦闘を追加実行していない。

## 3. skip接続候補と適用の所有者

原bytecodeの結果計算と実state確定は別commandだった。

- `89/04` → `8009426C`。対象script位置 `80011E4F`。原計算producer `8009510C` / result store `80095758/5C` を含む。これは残す必要がある。
- その後の演出を含むscript callの候補は `80011E61` → `8001385E`。保存済みbattle30/31は戻りmap再構成側の `8001388D` にも到達している。**このcall全体を描画だけと呼べない**。
- 後段 `89/05` → `800957A8`。対象script位置 `80011EEE`。原実HP確定 `8009598C → 80095A64` がこの中にある。`80095794` は別の短い初期化leafであり、このcommit入口ではない。
- 既存1交換では、battle24でdamage336/326生成、battle26/29で表示queueへ引渡し、battle31でraw HPを900→564 / 800→474へ各1回確定した。

上記command位置とhandler対応はstatic検査。既存battle observerは全VM command pointerを連続記録していないため、結果/commitの動的観測と、各script位置の実行を直接記録した証明は区別する。

**候補契約は「結果計算と確定の所有者を原engineのままにし、その間の演出進行だけを短縮する」こと。** 次の案はいずれも設計案で、採用・実装はしていない。

1. 最終「戦闘/反撃開始」行のcontextに限って□を別決定として受け、1戦闘だけのskip要求を記録する。通常○、他行の□、cancelは従来経路を維持する。要求のclearと長押し/同時押し優先順を定義する。
2. 原結果計算を同回数・同順序で実行する。入力から結果生成までのRNG呼出しや、通常決定からのscript経路を不用意に変更しない。
3. 演出の終了条件、descriptor/queue、graphics/audio resourceのcleanupを満たした通常の復帰点へ接続する。
4. 原 `89/05` を1回だけ通し、後続の報酬・event処理をそのまま実行する。

表示用result `+4`、表示queue、descriptor HPと、後段確定用result `+2`、raw HPは別field。`+4=0`はraw HP適用済みではない。skip側で先にraw HPを書き、後で原commitも実行すると二重適用になる。`80011E4F`から`80011EEE`への単純jumpや、`8001385E`全体の省略は安全な実装として承認できない。

## 4. 未解明境界と次の最小単位

入力についての今回の終了条件は達成。演出skipの要件は、**有望な入口と原logicを残す契約は特定、cleanup境界は未判定**。

残る確認:

- 演出script入口と正常終了join、map復帰用再構成、音声/SE/BGM停止・resume、graphics/resource解放の所有者
- 表示descriptor最終値・未消費queueの扱い。既存のenqueueを飛ばしても後段が必要とするflags等が失われないか
- EN、弾数、気力、経験値/資金/報酬、event、乱数消費の通常/skip同一性。今回の□対照では戦闘を開始していないため比較していない
- 撃墜、特殊攻撃/効果、吸収、支援、deathと会話のcleanup。既存1交換には撃墜・吸収成立はない
- 別の最終攻撃決定prompt、他行、非identity mapping、長押し/同時押し

次に進めるなら同じ通常1交換の演出開始/終了の短い所有検査を先に行い、計算/commit/RNG/EN/報酬/eventを変えない復帰契約を作る。ゲームpatchや人工skip状態を使った実行、全戦闘/全opcode解析は今回行っていない。

## 5. 成果物と再検査

- `inspect_initial.py` / `evidence.json`: 既存9区間、原EXE、prompt scriptの限定検査。32 instruction-shape gates、7 dispatch-pointer gates、7 span×18保存済みRAM境界の一致、37 input fileの読取り前後hashを検査。
- `test_inspect_initial.py`: 10 test methods。通常/`-O`双方合格。byte-order model全65536入力、□/○/×の優先順、signed branch計算を含む。原CPU実行試験とは別。
- `test_probe_validator.py`: 8 test methods、14の負対照variant。空event、event kind enum欠損、出典button enum欠損/部分欠損、観測PC変更、observer hash/原snapshot hash/入力列/120frame拘束の変更、repeat counter以外の差分・counter値変更/欠損を拒否。
- `test_complete_probe_contract.py`: 4 test methods、28の追加負対照variant。終端frame/writes/pending/counts、restore順序/frame、全frame観測coverage、4本のsamples、VM route/□mask/解除後復帰、capture/event/RAM state一致を検査。独立reviewで見つかった8破損も含む。合計22 methodsが通常/`-O`双方合格。synthetic bytes/eventsはvalidator単体testのみでemulatorには渡していない。
- `run_battle.py`: 既存のread-only runnerの変更なしcopy。新しいprivate output directory必須、原入力alias拒否。
- `observe_battle.lua`: 既存battle observerを拡張した自作source。prompt/VM/pad/contextをread-only観測。
- `summarize_probe.py` / `input-probe.json`: □/無入力の2runからhash・最小数値を抽出。原入力不変、2byte以外のRAM差分なし、最終state/pixel一致を検査。
- `sources.json`: controller番号・byte順の原工具sourceの固定commitと、原engine/既存traceの出典。

button enum番号は固定commitの工具sourceから確認した情報であり、今回のobserverがruntime enum値を出力したものではない。実□押下→ゲームraw/mapped `0080`は対照runで直接観測している。

独立review後は新しいゲーム実行をせず、既存生観測を使ってvalidatorを補強した。初期validatorは終端や経路の8種の破損を受理する不備があり、全120frameの順序・状態・戻り、frame120完了、0 writes/empty pending、終端counts整合、initial/final captureのRAM再読一致を必須にした。補強後も公開数値/hash出力は変わらない。

`evidence.json`内の`new_dynamic_runs=0`はstatic/保存済trace inspector自身の属性。追加2runの結果は`input-probe.json`に分離してある。

private directory内の原snapshot copy、RAM、raw event、capture、card、runtime homeは公開しない。`publication_manifest.json`のallowlistだけが公開候補。原ゲームcode列、ゲーム本文/画像、原binaryは含めない。repo/GitHub書込は行っていない。
