# Campaign mapping review: static evidence and the next bounded unit

2026-10-18。既存比較資料と現在の自作Linux部品を読んだ分析。今回の追加実測は、私有の原版/UI BOOTの少数範囲の一致検査、SFC第1話の既知Amuro登録・配置の再確認だけ。原ゲーム/CPU/Reduxの実行、runtime観測・logger、元入力/生成Cへの変更、GitHub書込みは行っていない。

## 結論

1. 現行の実装済み `sfc-id-mapping-proposal` は原版revisionの **2 actor tuplesだけ**。全campaignの対応率は算定できない。table slot数は登場entity数の分母ではない。
2. 既存資料はこれより広い。Gundamの3 mounted weapons、第1話のAmuro/Bright/Kai、初期Mazingerの限定対応がある。古い資料の未決欄だけでこれらを無視しない。
3. 最小の追加実装は **PS1 selector1 / robot1 / pilot181 / weapon1,2,3 / slot0,1,2 → SFC scenario0 / unit39 / pilot3 / weapon52,56,362 / slot0,1,2** の条件付きlookup。呼出側から渡された正確なtupleへのcombat-source選択とし、PS1人物ID/rosterを書き換えない。自然spawn到達・全使用資格・最終戦闘結果は別の判定。
4. PS1 pilot151/181/10が別人という証拠はない。**旧能力の差・ゼロbase・同値だけを理由にSFC化の可否を決めない。** 181を先に扱える理由は、第1話の配置key、両版の名前consumer、Gundamの機体/装備対応が重なるため。151/10の利用場面とID切替は未確認なので全域alias化しない。
5. Mazingerの36/37は、第1話初期rosterなら36に解けている。ただし `scene1/85/30/120/slot0` だけで任意の後続状態も36へ結べる根拠はまだない。今回の通常lookupへ追加せず、初期phaseの証明または後続variant遷移の閉鎖を次の条件とする。

ユーザーの現行方針はSFC能力・登場level・成長・機体改造・武器射程/消費/属性等を正本にし、PS1 scenario/map/配置/visualを維持すること。PS1戦闘ごとの手動反撃選択は明示例外として維持する。古い資料の「方針未決」を再質問しない。技術的に未対応な箇所をPS1値・neutral値・架空値で埋めない。

## 1. 対応の棚卸し

|対象|既得PS1 → SFC|確定する範囲|まだ確定しないもの|
|---|---|---|---|
|GM / Hayato / spray|211/170/784 → 115/20/178|原版exact actor association。現UI固定一戦は別のowned trialで利用|全campaign、乗換え、別武器、一般状態|
|Dra-C / DC soldier / saber|224/322/825 → 135/{161,169}/51|2 SFC pilot IDは同一能力record。元alias集合を保持|campaign人物IDの単一選択、全soldierの一括対応|
|Gundam / saber, rifle, vulcan|unit1 / weapons1,2,3 → unit39 / 52,56,362|名前consumer＋実搭載。両版選択mountはslot0,1,2。現UI5武器比較にも含む|他のGundam mount、全武器slot同値則、全使用規則|
|Amuro|scene1 declared pilot181 → scene0 pilot3|両版full nameと第1話の配置・機体文脈。条件付きcombat sourceの次候補|151/10の全場面用途、全campaign alias、PS1通常rootから配置命令までの実行経路|
|Bright / White Base|scene1 pilot152 / robot52 candidate → scene0 pilot18 / unit176|両版短名と初期sceneの文脈、PS1 CA/01配置keyは確定|C7候補までのCFG、選択武器の対応、一般戦闘入力|
|Kai / Guncannon|scene1 pilot159 / robot16 candidate → scene0 pilot19 / unit68|同上|同上|
|Koji / Mazinger / freeze|saved PS1 85/30/120/slot0 → SFC初期45/36/34/slot4|初期SFC rosterと過去PS1保存観測を結ぶ限定identity|任意phaseの36/37選択、現UI全依存、通常SFC使用資格|

既存pure lookupに実装済みの2 tuple、既存比較で確認済みの5 mounted-weapon pairs、今回追加対象の3 conditional tuplesは異なる数え方。足し算して「何体対応」とは呼ばない。PS1 capability pointer tableの408 robot slots / 400 pilot slots / 1331 weapon slotsも、実際の登場人物・機体・全遭遇数とは違う。alias、未使用、条件付きmount、登場phase等の全体分類がまだない。

### 既存部品の一般化能力と実データ網羅は別

- `sfc-growth-input`: 明示した5 packed spanとdisplayed L1..99の算術。一般pilot ID/初期level lookupではない。LはSFCでL項、PS1でL−1項。levelを±1補正しない。
- `sfc-mech-input`: 明示SFC装甲raw・limitと各stage0..7、parts absent・special neutralの算術。HP/EN、価格、menu、保存段階、parts合成は含まない。
- `sfc-prepared-input`: 明示したpilot/unit/weapon/terrainの14入力化。名前対応・live状態・中立状態を自動証明しない。
- `sfc-owned-trial`: 固定GM/DCのraw tuple・level・状態・選択action・source・結果寿命を検査する一往復。guardを外して一般戦闘対応と呼べない。

## 2. Amuro variantsの未確認点は何か

### 確認済み

- PS1 stat IDs151/181/10は、同じfull name「アムロ＝レイ」を表示する。SFC pilot3は「アムロ レイ」。版間表記差だけで別人扱いしない。
- 151と181は能力table上の異なる住所。今回、既知23byte prefixを比較すると相違は+0/+1/+2だけ。既存資料の7 base値とgrowth modesは等しい。
- pilot10の7 base値が全0という既得事実は、そのrecordがdummy/portrait専用/未使用/別人だという証明ではない。
- PS1 roster登録 `800B4974` は渡されたpilot keyを12byte行+0へ保存する（writer `800B49CC`）。`800B4B78` はそのu16をexact比較し、116行を上限に検索する。したがって151/181/10はその検索では別key。これは「物語上の別人物」を証明しない。
- PS1 selector1のCA/01配置にはkey181が明示される。151/10への置換を意味するfieldではない。SFC scenario0はpilot3をunit39へ登録し、pilot3を配置・冒頭event話者へ結ぶ。

### 不足しているのは次の証拠

1. **151/10の利用経路**: 検証済み命令境界上でどの登録/配置/ID変更commandがこのkeyを使うか。単なるu16/byte列検索のヒットはscript命令の証明にならない。
2. **版内の関係**: 151↔181↔10を変換するscript/producer、同じrosterを置換する経路、同時に独立entityとして使用する条件。これがあれば「同一人物の別campaign/profile record」という分類を裏付けられる。
3. **非能力field**: 相違する+0/+1/+2のconsumer。現資料はこれをname IDと呼ぶことを否定しており、portrait/speaker/人物IDへ勝手に命名できない。全技能tailや他属性の意味も別。
4. **全域mappingのscope**: 対応するSFC側に時期・所属・技能・形態の別profileがあるか。旧PS1能力差は置換され得るが、未解釈の身份/形態を近似で消さない。

この不足は151/10の一括alias化を止める理由であり、明示的な181の条件付きsource selectionを止める理由にはしない。内部PS1 keyを3へ書き換える必要もない。visual・event・roster keyはPS1のまま、戦闘sourceのSFC pilotだけを3にする。

## 3. C7候補のCFGと通常adapterを分ける

既存PS1第1話資料はC7候補file0x3356にpilot181/robot1/L8があると確認したが、entry2からその位置までを実行命令として確定していない。残る具体箇所は:

|位置|命令/consumer|必要な静的確認|
|---|---|---|
|file0x326B|A2/03, 800EF85C|条件ごとのargument advance6001/6007|
|file0x3270|A0/08, 800EF118|signed-byte relative loopの行先と境界|
|file0x3273|12, 8006A23C|state-indexed relative branch table|
|file0x32CA以降|A3|表示payloadの終端/長さとVM命令との分離|
|file0x32F0等|B3/B4, 800CA978等|common-script call/returnと継続PC|
|通常root→entry4|VM root/continuation|呼出とE9再開pointerの選択|

これらは既存consumerと元scriptを読み取って有限CFGを作る方向で追跡可能。ただし今回その全CFGを解いたわけではなく、停止中の実行観測を再開する必要もない。

**通常adapterの入力が実actorのunit/pilot/weapon/slotとsceneを既存callsiteから検証して渡すなら、spawn CFGはそのlookupの前提ではない。** 「このtupleが来ればこのSFC sourceを選ぶ」という条件付き関数は、自然な到達を先に証明しなくても実装できる。一方、起動から必ずそのactorが現れること、登録writerを書き換えること、初期levelを設定することの完了主張には、この到達/初期化経路が別途必要。

SFC初期Amuroのlevelは既知rosterの8であり、今回同じ原本でpilot3/L8/unit39を再確認した。SFC登場level準拠は方針決定済み。L8を全戦闘で固定したり、既存PS1成長後levelを初期levelとして上書きする提案ではない。初期化→経験値更新→保存の所有を分ける。

## 4. 次の実装単位と拒否境界

新しい `../scene1-actor-mapping/` のpure lookupだけを対象にする。旧 `sfc-id-mapping-proposal` の原版限定・UI拒否契約は保全する。

- key: source revisions、PS1 scene selector1、unit1、pilot181、選択weapon、実mount slot。全fieldを版/役割別の型にする。
- exact accepted pairs: weapon1/slot0→SFC52/slot0、weapon2/slot1→56/slot1、weapon3/slot2→362/slot2。SFC unit39/pilot3/scenario0。
- PS1 original/current UIは今回確認済みの対象metadataに限る。revision tagは実ファイルhash検証ではない。callerがidentityを先に検証する。
- 151/10、別scene、別unit、IDだけ同じ別slot、cross-product、unknown revision、範囲外値は拒否。全失敗はoutput不変。
- tuple成立は武器使用合法性・live binding・中立status・RNG/最終result・資源commit・saveの保証ではない。runtime接続前に各入力の根拠を別途閉じる。
- 確率/能力/資源をこのlookupのtableへ埋め込まない。SFC入力は私有原本からbounded decoderで読む。

### Mazingerをこのkeyでまだ追加しない理由

`mazinger-scene-conditions/REPORT-variant.md` は旧 `mazinger-base-en/README-mapping.md` より先の証拠。初期roster11件ではunit36が1件、37が0件で、pilot45/L6/unit36を明示する。したがって「36/37は何も分からない」と戻してはいけない。

しかし同資料は後続event・形態変更未確認、PS1 run46と同じ進行時点のSFC状態未確認と明記する。scene番号だけでこの差を消せない。次に必要なのは、初期roster-bindingを保持する明示scope/phase、または対象sceneの変形/機体置換経路が36を保つという静的証明。加えて、冷凍ビームは既得対象maskで敵候補を拒否する例があり、identityを解いたことは使用可能battleの追加を意味しない。

## 5. 危険な自動同定

- name alone、short name alone、同値base/growth、同じEN、同slotをidentityキーにする。
- pilot key、roster row、map slot、speaker/portrait key、capability IDを混同する。
- stat record先頭low9をname IDとみなす。既存実UI consumerはtable IDを使う。
- 151/181の数値が等しいからrecord全体/加入/技能が同じ、とする。10のbase0を理由に未使用とする。
- SFC161/169の同一能力pointerからcampaign人物を一本化する。
- SFC同名サーベル51/52/53/54/55/107を一武器へまとめる。Gundam52とDra-C51は別source。
- PS1 slotとSFC slot、弾数group、IDを一律同じにする。Dra-C saberはPS1 slot1/SFC slot0。
- PS1 tile24→SFC class24とする。既存は限定candidate係数合意でexact classはnull。
- 5武器の射程上限/base資源一致から、最小距離/移動後可否/target mask/特殊消費まで同じとする。
- SFC化で使わないPS1旧能力を比較し続け、同一人物の明示combat-source対応まで永久に止める。旧能力互換性とidentity根拠は別。

## 6. 今回のread-only再照合

入力pin:

- 原版PS1: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- 現UI PS1: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- SFC: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`

両PS-X EXEのmagic/load addressを検査し、file offset=`CPU−0x80010000+0x800`で読み取った。

|pilot ID|record file|次pointerまでの格納区間bytes|原版/UI一致|
|---|---|---:|---|
|10|0x18E6B|27|23byte prefix、区間、full/short名すべて一致|
|151|0x1A456|61|同上|
|181|0x1A9B8|61|同上|

この格納区間は次pointerで区切った範囲であり、可変長record/skill tailの完全semantic decodeではない。full名3件は同じ既得hash。151/181のshort名は一致するが、10のshort名hashは違うため今回同じshort名と転記しない。prefixの版内151/181差分は+0/+1/+2だけで、意味は未割当。

追加code span4件は原版/UIが全件一致:

|CPU start..end-exclusive|bytes|SHA-256|
|---|---:|---|
|800B4974..800B4AC4|336|1633a3c47d68070039d2db287de8561839ed82e520d7f8337e4c816c7a8c7ad4|
|800B4B78..800B4BCC|84|ac136ca88f72e98518beb6e02ccc0568196131bfe1a2aab19e5e8eab3a3bfe03|
|800B4F00..800B4F68|104|99b884656bd0802fc760e46135ce66bb2b191dbdbe0bbe5377a49b25a56bf2ae|
|800B7F88..800B80E8|352|ba2e7f145216c5f5d538755b82292fe95897c2cbb5420b875e5f1f248052a9c2|

SFCはfile0x302E8の既知rosterでpilot3/L8/unit39、file0x30314の既知配置でpilot3を確認。全入力の処理後hashは一致した。新しいPS1 scenario archive読取り、全script CFG解析、font画像再生成、旧プログラム実行は0。ゲームbytes、完全table、script、生成C、画像、RAM、saveは本成果に含めない。

## 7. 主な出典

`source_provenance.json` は今回読んだGitHub文献のexact blob SHAとlocal資料のhashを記録する。リンクは読取り用で、publicationを行ったものではない。

- [PS1 first scenario](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/first-scenario/REPORT.md): 配置key、C7候補、未閉鎖CFG。
- [SFC first scenario](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/first-scenario/REPORT_ja.md): pilot3→unit39→配置→話者、初期level。
- [PS1 name mapping](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/name-mapping/REPORT.md) / [SFC name mapping](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/name-mapping/REPORT_ja.md): actual name consumerとGundam実搭載。
- [Mazinger initial variant](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/mazinger-scene-conditions/REPORT-variant.md): 初期限定36の証明と後続phaseの限界。
- [Current scope](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md): 2026-10-18の方針更新とPS1手動反撃例外。
