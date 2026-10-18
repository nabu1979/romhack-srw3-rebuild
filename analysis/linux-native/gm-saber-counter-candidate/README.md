# GM saber manual-counter candidate

2026-10-18。新規の自作設計資料。既存の固定trial、source decoder、生成C、私有入力は変更していない。ゲーム/runtime実行・新動的観測は0。このdirectoryは実装済みprofileでも実行許可でもない。

## 次の実ゲーム候補

**最初の既知Dra-C→GM一戦で、本人がGMのビームサーベルを手動選択した場合だけを追加する。** 新actor対応ではなく、同じactor組に対する追加actionである。次のtuple全体を独立profileへ結ぶ。

- incoming: 既存 map62 / row22 / PS1 robot224 / pilot322 / weapon825 / slot1 → SFC unit135 / pilot能力record alias集合{161,169} / weapon51 / slot0。
- counter: 既存 map7 / row9 / PS1 robot211 / pilot170 / **weapon783 / slot1** → SFC unit115 / pilot20 / **weapon51 / slot1**。
- 現UI BOOT限定、既存scene nibble9、既存初回のlevel4/2・morale100・HP800/900・EN91/80・座標・space・neutral/no-parts/no-variant/no-machine-upgrade条件を保持。
- PS1 manual counterが選択元。SFC policy00/40の武器AIを導入しない。攻撃開始側へGMを入れ替える、別slot/別相手/別scene、後続戦闘、guard/evade/linked/特殊actionはこの候補に含めない。

新profileの仮名は `fixed_pair_gm_saber_counter_v1`。旧profileのenum/名称を別意味へ変更せず、`sfc-fixed-exchange::selections` を書き換えない。

## 1. 名前・mount・source境界

現物の全体hashを検証してから、選択recordと終端付きmount listだけを読み取った。SFC saber51は既存Dra-Cと同じrecordだが、GM側のmount/actorは別に認証する。Gundam saber52へのaliasではない。

|役割|PS1 UI|SFC|
|---|---|---|
|機体 / pilot context|211 / 170|115 / 20|
|武器 / mount slot|783 / 1|51 / 1|
|resource group|0（非管理）|8（非管理）|
|mount条件|条件bitsなし|条件bitなし|
|weapon record file|0x20E16|0x23479|
|mount file|0x158CA|0x21F29|

両nameは既知サーベル終端込みhashと一致。これは既知機体対応＋実mount＋選択名の複合根拠であり、全同名武器を同一化する規則ではない。

PS1 source pointer entryはCPU8002C998、self-relative値3C7E、参照先80030616。選択physical storageは次recordまで17bytes。現在のbridgeが検証するspray784の80030627/17bytesだけでは783を認証できない。

sourceから読むものは、既存pilot20/unit115の成長・装甲・限界・適性と、weapon51のbase power/unsigned accuracy/属性/射程/資源/資格/対象適性。値をhistorical damage定数で置き換えない。PS1旧能力・weapon-stage加算をSFC prepared値へ混ぜない。

## 2. 最初の一戦に限った使用資格

### 手動counterをSFC候補判定へ結ぶ

既存 `sfc-special-defense/default_policy_weapon_selection.json` の02D8A6候補生成は、装備・属性・閾値・距離・対象適性・弾数/ENを判定してからAI用scoreへ進む。**この候補合法性と、その後のpolicy40による選択優先度/2発条件は別。** 手動選択されたsaberだけを候補合法性へ通し、AI winnerと一致することは要求しない。

- 実GM mount51/slot1の一意性と無条件性。
- incoming saber51の通常counterを阻害する属性bit80がclear。
- counter saber51自身の特殊候補属性bit80もclear。
- 同じ確定actor組・占有/row/faction/通常action・リンクなしを既存raw bindingから維持する。
- 原固定unit wordsの座標は敵(3,19)、GM(3,20)。入力座標を保持してManhattan距離1を検証する。元PS1で武器選択できたことから距離を推定しない。
- source weapon+4上限1なので、この距離はSFC counter候補の上限を満たす。一般的なSFC最小射程を0/1へ新たに定義する必要はない。別座標/重複座標/未知mapは拒否する。
- 既存の明示space意味対応を保持する。target環境mask0038とsaberの対応packed rank7は交差する。PS1 tile24をSFC class24へ同定し直さない。
- group8はammoを迂回し、weapon+8基本EN0、+9閾値0はそれぞれの非zero検査を迂回する。

普通攻撃menuの00979A→0098C7→0099EFと、既知攻撃者を直接対象にする02D8A6 counter経路を混ぜない。前者の移動座標比較・全候補の関係mask列挙を、そのままcounterの「行動済み禁止」条件と呼ばない。今回のsource追跡範囲は後者の固定counterだけであり、全campaignで移動/行動制約が存在しないという主張ではない。

具体的には、通常producer02D10CのD157からD666へ入り、候補呼出し3経路D6D6/D72A/D7A3がそれぞれincoming属性80を検査してD8A6へ進む。D8A6は反撃対象0E8Cを使用し、D90B..D912で選択武器属性80、D914..D91Bで非zero閾値、D929..D949で距離、D952..D973で対象適性、D99A以後でmanaged ammo、D9BD..D9C4で非zero ENを判定する。score計算前のこの候補判定を再利用する。

既存の通常target除外bit4000を「行動済み」と命名しない。009077ではそのbitにより1386 low6の別actor位置をたどるため、リンク状態との関係がある。今回の固定profileは既存のリンクなし制約を保持する。

source-state projection、caller、counterを許す通常結果文脈もadmissionの必須条件。純関数へ `eligible=true` を渡すだけではlive証明にならない。

使用資格だけのために現在EN/気力を新たに要求する必要はないが、現在ENはcommitの不変検証、気力はSFC damage入力に引き続き必要である。0 cost/閾値を理由にその別用途を削除しない。

## 3. 両方向のEN/ammo境界

### SFC側

両選択weaponは51で属性0040。両source unitのcapability+7は0。既存neutral/status契約を保持すれば、調査済みランダム回避04、beam無効化80/吸収08、incoming beam20、primary effect10はいずれも無資格。source基本EN0に加えてbarrier result2000由来の追加20も発生しない限定条件になる。

0 costはこの二方向・この状態の証明であり、全サーベル/全actorの総EN0を宣言しない。原sourceのcost構築・飽和・commit順は変更しない。source capability0だけで精神/parts不在を推定しない。

### 残すPS1側writer

現UI生成sourceのread-only追跡:

1. 8007CC54は実map→roster→robotとraw weapon stagesから800B81A4へ渡す。map出力bufferは実stack内。
2. 800B81E4..81FCが18byteのmapをFFへ初期化。800B841Cはgroup0なら800B8428のgroup−1 storeを迂回する。GM783/slot1はFFのまま。
3. 80079FC4は8007CC54でmapを再構築。8007A024..A034で選択slotのmapFFなら弾数store8007A068を迂回。
4. 元commitの80095A94/95A98はweapon引数へbit80を付ける。8007A06Cはこのbitでhelper内EN store8007A0A8も迂回。
5. 後段の元commitはdescriptor+16/+1Aから別途ENを処理する。新profileでも全関連descriptorの+16/+18/+1Aが0であることをpublication前とcommit境界で検証し、実raw ENが保存されることを検証する。

map slot7/62はbit80を含まない。7CC54からB81A4へ渡るunit引数に補充要求bit80が立たない条件も維持する。helperを置換せず、SFC側から追加の弾数/EN減算を行わない。

**新profileにspray弾数8という使用資格を残さない。** saberは非管理であり、spray現在弾数はこのcounterを合法/違法にしない。一方、その既存finite resourceを勝手に変更しない。最初の実装では既存18byte資源rowをcaptureし、どのendpointを不変確認するかを元writer範囲に結び付ける。whole-row不変をanimation/commit後へ無根拠に持ち越さない。raw資源rowの変更をhostの補充処理で取り繕わない。

## 4. IDだけを変更してはならない箇所

現 `sfc-owned-lethal-trial` はsource・profile・prepared bufferの各層でspray固定である。

|境界|旧GM spray|新GM saberで必要な扱い|
|---|---|---|
|PS1 selected slot / weapon|2 / 784|1 / 783を全caller・snapshot・commitに保持|
|PS1 static source|80030627 / 17bytes|80030616 / 17bytesと対応pointer/mountを認証|
|PS1 stage0 effective power|420|350。source由来の整合assertだけに用いる|
|prepared+32 bit100|1|0。800B85E4..85F8のsource bit抽出|
|prepared+39|0|1。800B865C..8668のsource byte2&3F。弾数ではない|
|SFC weapon / attributes|178 / 0120|51 / 0040|
|SFC source hit / ordinary core|86 / 357|sourceから再構築。旧assertを流用しない|
|GM finite ammo domain|1..8、初回8|選択saberは非管理。別武器の状態を消費しない|

PS1選択weapon-stage nibbleもslot1から読む。最小初回候補は明示stage0のみ受理し、到達を仮定しない。PS1のeffective威力はvisual/元descriptor整合の検証用で、SFC威力の入力ではない。

静的sourceに基づく既存計算資料では新counterのordinary core294・hit96、incomingは325・99。これはsource再計算の照合値であり埋込み結果ではない。reaction/limitが同じなので既存neutral critical閾値3/1は変わらない。両方向を毎回再計算し、初回HP800/900に対して全critical上限588/650がそれぞれ厳密に下回ることをfinalizerで検証する。これにより最初のcandidateは新しい死亡cleanupを必要としない。現在HPを任意に広げる場合、この根拠は使えない。

## 5. 実装担当への最小handoff

1. **別source/profile部品**: exact tuple/revision/scene/role/mountを認証し、同じpilot/unitと新weapon51を原本からdecode。旧fixed sourceのselectionを拡張しない。既存純growth/mech/prepared/core/resolution/packetの算術は再利用できる。
2. **action admission**: 上記固定相手・座標1・space・属性・source資源を検査。受理前に両方向を構成し、不明/不正入力はoutput/RNG/guest不変で全体拒否。
3. **bridge/profile接続**: authored sourceを別revisionに複製する実装担当が、静的span、selected slot、prepared三field、GM ammo条件、source属性/hit assertをまとめて変更。単一guardの削除や旧scopeへの暗黙追加はしない。
4. **既存ownerを維持**: P0で全pair RNGを一度commit、P1はcached、元result stores→animation→原commit→既知cleanupという順序を保持する。本文は新commit writer/新seed/新保存方式を提案しない。
5. **最初はnonlethal初回だけ**: 旧初回のHP/morale/level/状態を維持し、手動でsaberを選んだ時だけ追加profileへ入る。後続2戦・死亡後reference・新actor・汎用menuを同時に広げない。

完了判定はhostの人工検証件数ではなく、実装された新profileが元の手動選択を受け、sourceから新counter値を生成し、元writerの資源/HP/cleanup契約を保ったか。native試験は親担当であり、この資料では未実施。

## 6. 境界と出典

今閉じたのは追加actionの静的identity、source/base resource、限定counter候補、および元writerへ接続する設計。実live選択slot1・stage0での自然到達、prepared値、実writer endpoint、map復帰は未検証。一般使用資格・購入/補充/保存・SFC初登場level・全campaignを完了扱いしない。

- `../sfc-special-defense/default_policy_weapon_selection.json`: GM実mount、51のsource値、02D8A6候補とpolicy40の分離。
- `../sfc-special-defense/README.md` §§2–7: source capability/属性、追加EN、normal/counterの差。
- `../sfc-owned-trial/README.md`: 元固定caller、P0/P1、preparedとcommit契約。
- `../sfc-owned-lethal-trial/runtime_owner.cpp` / `trial_model.cpp`: 現profileの固定guard。本文作成中も別workerが後続lifecycleを改善中であり、これらへ変更していない。
- `../sfc-owned-lethal-trial/admission-turn-audit.md`: 既得GM782/783/784のname/mount整理。今回の静的再照合は追加の自然観測ではない。
- GitHub `integration/sfc-resource-chain/README.md` blob e1117b0c4646cd38c719bce82b7961244cf40426。
- GitHub `integration/ps1-ammo-chain/README.md` blob 41f988b253578044300e5237ee4a3e1a7c4cc2c7。
- GitHub `integration/ps1-en-chain/README.md` blob 57a709b0e1504c0d502d9b68cb90be669b0ec673。
- GitHub `integration/freeze-selection/README.md` blob c13abfa6e31667ea8648e1cbf64a80f0aef5a366（普通攻撃候補との区別だけに使用）。

source pinsと選択metadataは `evidence.json`。原binary、完全table、script、生成C、RAM、save、画像はこの成果へ複製しない。新license grantは追加しない。
