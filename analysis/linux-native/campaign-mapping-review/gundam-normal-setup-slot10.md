# Gundam rifle: normal confirmation save and later display/commit boundary

2026-10-18。承認済みの通常保存slot09/10/11とUI BOOT、既存生成sourceをread-onlyで調査した。新ゲーム実行・入力・capture・observer・guest変更は行っていない。以下の通常操作結果は親の報告、保存内容と制御フローは独立の静的確認として区別する。

## 結論

**slot10はGundam/Amuroのrifle対既知Dra-C62を選択し終えた、原確認入力待ちの正常保存である。** 次の独立player-first profileの開始前候補にできる。原Circleによる開始分岐が残っており、この一戦の共通計算89/04より前にある。

この保存を実戦callsiteそのものとは呼ばない。slot10の可変値を将来のadmissionへ転記せず、正常restore後にその時点のactor、action、資源、状態とcaller ownershipを再検査する。後続slot11は結果表示後・raw state commit前であり、初期化やcommit完了のfixtureとして使わない。

## 入力identityと形式確認

同じ `private/gundam-normal-setup001/saves/openbios/` 内のファイルを読み、終了時にも全体hash不変を確認した。

|file|bytes|SHA-256|
|---|---:|---|
|state_8013C000_slot09.pst|1482355|a893b2c5342236360683c84bff5461e8d89ed63636315fcc4345833949f420ec|
|state_8013C000_slot10.pst|1441121|af772b282824fe967b77f873ffcc1e23fbcc1b22ea1d28ba49c4042086e053cc|
|state_8013C000_slot11.pst|1426472|c965d50d808cce9c5dbebd7cf6159a79e79dd1cae135c5320a84e026009b7848|

PST v9 / 19 sections / RAM2MiB / CPU524bytes。既知header、section重複・flags・長さ・末尾、zlib終端・展開上限を自作のbounded readerで確認した。既存検証scriptは形式の参考として読み、実行/importしていない。

UI BOOTは `private/project/disc/SLPS_025.30`、全体SHA-256 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`。以下の限定spanはBOOTと3保存のcode/scriptが一致した。

|用途|CPU start..end exclusive|SHA-256|
|---|---|---|
|opcode52/sub0と入力branch index|8006B608..8006B7D8|ac45e02960968bf73e922201e19834705b6b8d855fc1b473f3d4af2a413f6dc9|
|VM return-class5の相対分岐|80069BFC..80069C48|60f45f0af399ce1a3c87bb2f3986aec0c4aefdb568f06663fbf46e623311e011|
|確認待ちscript|80011DC7..80011DD4|0efbecce1da879c466201bc066058cbe3a0498f61b4cf6620093a19b2db87e00|
|開始側から共通計算前後のscript|80011DFB..80011E54|36fd01ee40b6a51612477f3acd21bdf58c14cef12de6c9da727d6d574821175e|

## slot10の確認待ちをsourceで判定する

保存VMはoperand **80011DCB**、depth1、return stack `[80011375]`。CPUはVSyncの800FD010。CPUがVSyncであること単独ではmenu/戦闘時点を判定しない。以下のVM/script対応を併用する。

1. opcode80011DCAは52、subcommand0、mode0。dispatch table8011DC08は52を8006B608へ、subtable8011E054の0は8006B64Cへ結ぶ。
2. mode0はmapped held bank801557F4を選ぶ。ここはmenu51のsemantic選択handlerとは異なる。Circleはgame bank0020、Crossは0040で、scriptのbutton maskはこの組を選ぶ。元remap設定の意味を保持し、host側のbutton bit順を直接代入しない。
3. handlerは選ばれたbranch indexから `5000 | (3 + 2*index)` を返す。return class5の実table targetは80069BFC。VMはoperandにlow12のoffsetを加え、その場所のsigned16 relativeを同じ場所へ加えて次opcodeを取得する。
4. この組について次の3経路が確定する。

|原入力|relative field|signed relative|次opcode|
|---|---|---:|---|
|Circle|80011DCE|+45|80011DFB|
|Cross|80011DD0|+4|80011DD4|
|どちらもなし|80011DD2|-11|80011DC7|

無入力先11DC7はopcode0Aの待機で、次に11DCAの52へ戻る。0Aの80069FE4以降はVM wait countを扱う。従って無入力では開始側へ自然流出せず、原確認入力待ちを維持する。Circle優先を含め、元入力handlerの判断を変更しない。

Circle先11DFBは共通開始側。11E0Aのopcode03はoperand11E0Bから相対+38で11E31へ進む（handler80069D60はsigned16相対branch）。その後の原helper callsとsetupを経て、11E4Fの89/04、operand11E50の共通計算へ進む。slot10はその入力分岐より前である。helper callsやsetupを省略する提案ではない。

Cross先は11DD4で、開始側とは別の原戻る経路へ進む。今回Crossを新たに実行して検証したわけではない。

## 保存時点の選択とactor facts

slot10のselected actor bytesは `[10,62]`、selected action bytesは `[1,FB]`。rifleのUI表示4行目と実mount1は区別する。slot09は選択前の `[68,FF]` / `[1,FC]` であり、前保存のselectionを継承したとは扱わない。

3保存ともscenario1/map1/environment mode9、次のraw actor factsは同じだった。

|actor|map/row/robot/pilot|座標|raw HP/EN|L/気力|ammo map0/map1|
|---|---|---|---|---|---|
|Gundam/Amuro|10/0/1/181|(6,20)|1500/100|8/100|10/5|
|既知Dra-C|62/22/224/322|(3,19)|800/96|4/100|5/0|
|GM/Hayato|7/9/211/170|(3,20)|565/80|2/102|5/8|

Gundam→Dra-Cは距離4。Gundamを通常移動させずに選択できたという親の操作報告と一致する。同型の別actorや別pilot rowへの一般化はしない。ここでのFBは元PS1の非武器action識別値として保持し、SFCのnone/defend/evadeへ自動変換しない。

## retained resultと新しい結果を混ぜない

|保存|VM operand/depth|primary flags / commit damage|secondary flags / commit damage|
|---|---|---|---|
|slot09|80010D03 / 0|0023 / 167|0000 / 0|
|slot10|80011DCB / 1|0023 / 167|0000 / 0|
|slot11|800138B5 / 3|0002 / 564|0000 / 0|

primaryは8013C110、secondaryは8013C108。3保存とも両resultのdisplay残量(+4)は0。slot09からslot10へのresult値は完全に同じで、このGundam戦闘の結果とは認定しない。slot11ではprimaryが新しい564へ更新され、親が通常演出で確認したenemy表示236/800と一致する。

slot11のstackは `[80011375,80011E64,80013861]`。原animation rootの戻り後、11E61のmap再構成callがreturn11E64を積み、1385Eの内側callがreturn13861を積む既知経路と一致する。現在operand138B5はそのcallee内で、後段の89/05 commitより前。従ってslot11でraw enemy HPがまだ800、Gundam ammoがまだ10なのは、結果表示とraw commitを分離する原経路と整合する。

slot11は原PS1結果であり、新SFC結果ではない。先手致死profile・SFC RNG・SFC非武器応答・資源commitの成功証拠にも使わない。

## 親の通常操作報告と成立した候補

- slot05からphase進行、会話、通常防御2戦を経てslot09へ到達。Gundamは動かしていない。
- 部隊表のGundam/Amuroから通常jump→attack→rifle→既知Dra-Cを選択し、slot10を通常保存。
- previewは20秒待っても変化せず、Circle1回で原PS1戦闘開始。
- 原PS1のrifle564 damageでenemy表示800→236、Gundam1500/100。後に正常mapへ復帰、process exit0。元slot05hashも維持したと親が報告。
- slot12の保存要求は範囲0..11のため拒否され、新保存は作られていない。map復帰後のcommit済stateをこの資料が静的照合したとは主張しない。

これにより、以前の候補文書で未確定だった「通常操作でstationary rifleとexact相手62を選べる開始前保存」はslot10で具体化した。残る新source/qualification、effective response、player-first publication/致死cleanup、finite ammo一回commit、RNG/save寿命は別契約のまま。

本稿は自作分析・限定metadataのみ。ROM/BOOT/RAM/save payload、生成C、画像、原script byte列、全tableを保存していない。新license grant・GitHub書込み・原source/他worker成果変更は0。
