# 通常1戦闘のlive能力・地形入力境界

2026-10-11。対象は所有素材PS1単品SLPS-02530と既存の自然GM/ハヤト戦（battle24）。新しいゲーム実行、インストール、patch、原本・save変更は行っていない。既存2MiB RAMとevent記録を読み、原命令のdataflowを自作Pythonで再構成した。これは実戦中のdamage入口registerを新規観測した結果ではなく、保存済み開始状態からの静的再構成である。

## 結果

- 両側のmap slot→機体work→pilot work→能力record→選択武器まで、名前空間を分離して接続できた。
- PS1本来の基礎damageを **攻撃336 / 反撃326** と再計算し、既存eventの最終result amountと一致した。これだけで全特殊分岐やlive SFC接続を証明したとはしない。
- 原UIの地形ラベルと出力順から **PS1「宇」slot3→SFC「宇宙」slot1** を確定した。PS1の数値rank4や120%をそのまま移さず、SFC同定recordのrankから敵95%・GM90%、武器双方100%を作る。
- PS1 tile24は原map popupで **宇宙空間**。SFC「宇宙」候補class24/36/37/38は全件hit/damage100/100。exact classは未選択（null）で残し、同じ意味の候補全件が一致する係数だけを採用する。任意のneutral100注入ではない。
- 本人の明示方針により、敵味方とも武器改造をSFC側から除外する。原PS1のstage3は監査値として保持し、target powerはSFC base350/420。準備済みSFC **damage core325 / 357、hit core99 / 86** を得る。
- final damage、当否、盾等の最終flags、実ゲームへの接続は未完成。**325/357をSFC最終damageや自然ゲーム実行の観測値とは呼ばない。**

## 1. live ID連鎖と値

ポインタは保存RAMから読み、EXE既定値を固定代入していない。

|項目|先行攻撃側|反撃側|
|---|---:|---:|
|画面上の対象|ドラッツェ / DC兵士|GM / ハヤト＝コバヤシ|
|UNIT_WORK map slot|62|7|
|UNIT_WORK address|8019A5F8|8019A288|
|ROBOT_WORK row slot|22|9|
|ROBOT_WORK address|8019AEBC|8019AD36|
|PS1 robot stat ID|224|211|
|PILOT_WORK slot|22|9|
|PILOT_WORK address|8019A7C0|8019A724|
|PS1 pilot stat ID|322|170|
|実level / 気力|4 / 100|2 / 100|
|開始HP / EN|800 / 91|900 / 80|
|選択weapon slot / stat ID|1 / 825|2 / 784|
|武器名|ビームサーベル|ビームスプレーガン|
|武器base / 改造stage / 加算 / effective|350 / 3 / 150 / 500|420 / 0 / 0 / 420|
|機体HP/EN/装甲/限界/運動の改造stage|全0|全0|
|機体variant code / parts IDs|0 / 全0|0 / 全0|
|UNIT_WORK+8|0000FFFF|0000FFFF|
|active pilot特殊能力|60（シールド防御L1）|なし|

`UNIT_WORK=u32(8013BD28)=8019A218`、stride16。`+2 byte`がROBOT_WORK slot。

`ROBOT_WORK=u32(8013BD34)=8019AC28`、stride30。`+0 u16`が機体ID、`+16 byte`がPILOT_WORK slot、`+22 u16`が現HP、`+24 u16`が現EN。

`PILOT_WORK=u32(8013BD38)=8019A6B8`、stride12。`+0 u16`がpilot ID、`+2 byte`がlevel、`+9 byte`が気力。slot/ID/name IDを同じ整数として扱わない。

武器段階は機体改造5項目と別storage。ROBOT_WORK `+7+floor(weapon_slot/2)` の偶数slotは上位nibble、奇数slotは下位nibble。敵slot1の3段を「機体が無改造だから武器も0」と読み落とすと、自然入力が変わる。`800B8A14`のnibble consumer、`800B84B8`からの系列lookup、`[80033D78]+20*type`を照合。該当系列1の先頭3増分は50/50/50。

## 2. 実際の入力構築経路

通常result builder `8009510C` は `8013BFFC+[side]` からmap slot、`8013C0AC+[side]`からweapon slotを取り、`8009527C`で共有damage `8007B598`を呼ぶ。保存RAMのこの二組は `[62,7]` / `[1,2]`。

共有damage内:

1. `8007B61C` / `8007B63C` → robot builder `800B627C`。map slotのwork+2からroster rowへ進む。
2. `8007B678` / `8007B6B4` → pilot builder `800B3E90`。robot row+16を12byte pilot rosterのslotとして読む。
3. robot builder `800B6E94` → weapon-list builder `800B81A4` → `800B83AC`からweapon stat builder `800B84B8`。
4. list entryの下位11bitがweapon ID、上位5bitがweapon slot。選択したentryの条件flag上位2bitは双方0。
5. damage内で武器と両pilot/robot適応、気力、tile補正を作り、`8007B994–BACC`で算術を行う。

共有damageには通常結果以外にも直接callerがある: `8007C694`, `8008D5A0`, `80093F04`, `8009402C`, `8009527C`。自然入力adapterを接続する場合、forecast/counter/AIもSFC入力で一貫させるかを明示する必要がある。今回そのcallerをpatchしていない。

副作用についてもpure functionとは扱わない。元builderは特殊能力・weapon処理・作業用global等を扱う。今回のPython抽出器は自分のmemoryだけで計算し、元builderをCPU上で実行していない。

## 3. native336/326の再構成と観測の限界

敵L4の選択攻撃能力76、GM L2の選択攻撃能力84。native適応は双方robot4/pilot4→floor平均4→120%。武器適応は双方rank3→100%。tile damage100%。装甲はGM100、敵80。

- 敵: `500→500→380→380→456`。防御 `100→100→120`。差336。
- GM: `420→420→352→352→422`。防御 `80→80→96`。差326。

nativeは各乗算段で100除算する。例えばGMの`420*84/100`を352と切り捨ててから120%を掛ける。複数乗算を最後にまとめて丸めない。

既存battle24 event seq44/87、PC80095758でresult amount336/326、flags3/2を確認する。critical bit4、kill bit8、absorb bit400はいずれも0。この一致は保存状態・同定・丸め順の強い整合確認だが、damage入口を新規に採取したCPUログではない。盾抽選が常に無効、全result modifierが恒久的にneutral、という結論にはしない。

原result+2/+4の所有は既存handoffのまま。表示後のraw HP commitをPS1側が担当する既存契約に、この抽出器は変更を加えていない。

## 4. SFC同名recordの限定解決

両版のUI ID consumer→辞書pointer→原fontの選択glyphを辿った。辞書全件・font画像を公開しない。

|対象|PS1|SFC候補|一意性の扱い|
|---|---:|---:|---|
|ドラッツェ|robot224|unit135|今回の同名候補は1件|
|GM|robot211|unit115|今回の同名候補は1件|
|DC兵士|pilot322|pilot161 / 169|2 IDとも同一能力record file20E58。roster/加入variantは統合しないが、今回の能力入力は一意record|
|ハヤト＝コバヤシ|pilot170|pilot20|SFCは空白区切り「ハヤト コバヤシ」。short名ハヤトだけでGetter側等を選ばない|
|ビームサーベル|weapon825|weapon51|SFC同名武器は複数。unit135の実装備listとの交差で51|
|ビームスプレーガン|weapon784|weapon178|unit115の実装備listから178|

SFCの同定済み機体listは、PS1の選択slotと同じ順序ではない。敵サーベルはPS1 slot1、SFC listではslot0。この順序差からも、weapon slotをSFC weapon IDとして使えない。

実PS1 levelをSFC成長関数へ**診断として**渡す。SFCはL個、PS1はL−1個の増分を加える。初期levelを製品仕様としてどちらに揃えるか、ここで選んでいない。

|SFC準備値|DC兵士 L4 / ドラッツェ|ハヤト L2 / GM|
|---|---:|---:|
|操縦 / 命中 / 攻撃 / 反応 / SP|34 / 61 / 17 / 59 / 58|33 / 54 / 16 / 54 / 54|
|直感 / 限界|160 / 115|165 / 105|
|装甲raw / 戦闘scale|8 / 80|10 / 100|
|防御合成 = armor×10 + min(操縦,限界)+min(反応,限界)|173|187|
|命中準備 = min(命中,限界)+直感|221|219|
|回避準備 = min(操縦,限界)+min(反応,限界)+直感|253|252|
|武器base / unsigned命中|350 / 130|420 / 120|
|宇宙joint / 武器適応|95 / 100|90 / 100|
|size係数|100|100|

sizeはSFC unit record+4の`&30`を009C45–5Aが用いる。record lookup009683は+4を返す。`mask>>3`を009C5Eのu16表へ足し、両機体は100。PS1 sizeコードを流用していない。

## 5. 地形の意味変換

詳しいsource address/hash、glyph hash、限定validatorは `terrain-semantics/`。

PS1:
- tile address = `u32(80150CF0)+64*y+x`、movement = `(u32(UNIT_WORK)>>27)&3`。
- 自然状態はglobal byte29（low mode9）、双方movement1、tile24、class81。
- status template80035241の順は空/陸/海/宇。出力selectorは2/0/1/3。selector3のprinterがrobot+24のbit21、pilot+28のbit9を読む。
- mode9のjoint/weapon selectorはslot3。攻撃側jointの環境はweapon category1なら防御側、その他は攻撃側。サーベルは1、スプレーガンは0。今回双方同じspace環境でも、この条件を削除しない。
- damage tile係数は防御movement≠0、hit tile係数は防御movement1またはmode9で適用する。native table pairはdamage→hitの順。

SFC:
- status template file1CE47–1CE69の空/陸/海/宇宙に対してproducer01C996–C9BEはslot0/2/3/1を出力。
- 従って宇宙はslot1。jointは`30+5*(pilot_rank+robot_rank)`、weaponはrank0..7→0/40/50/60/70/80/90/100。
- 009CD1–9D1Bの選択はY=`7-((unit state byte>>1)&7)`、mode3でY≠7ならY4へ変更、decoded slot=Y−3。今回space対応はUIの意味からslot1と定める。SFC mode3をgeneric宇宙modeとは認定しない。
- tile class候補24/36/37/38の語はすべて宇宙、hit/damage表は全件100/100。SFC pair順はhit→damageで、PS1と逆。

SFCのpopupはclassを`&3F`で表示する一方、combatはfull byteで係数を引く。この差を無視せず、参照する原第1scenario0/tileset2に限りproducer domainを検証した。file30002のlow nibble2が01B8AA–B8B0で0E9Bへ入り、01B92C–B978が05FAAEのpointerからRLE05FB1C（file2FB1C–2FB3E）を選ぶ。256byteの展開値は0..49でhigh bitなし、4つの宇宙classはいずれも含まれる。01BD99–BDABの別置換はclass20だけを0..33へ変え、4候補を変えない。このsource-defined canonical domainに限って表示とcombatの候補を一致させる。他のtilesetや任意のraw-byte aliasは証明していない。

**推論鎖**は、PS1原popupがtile24を宇宙空間と表示→SFC原popupがclassを宇宙と表示する候補を全件列挙→候補の係数対がすべて一致→係数のみ100/100を使う、というもの。PS1 tile24とSFC class24を同ID対応にしていない。exact class IDはnullのまま。異なる候補係数があれば合意係数を返さず停止する。

## 6. SFC coreの契約とready状態

`W=対応後のeffective武器power`、`P=SFC攻撃byte`、`A=前節の防御合成値`。

1. `weapon_component=floor(W*Tw/100)`
2. `attack=(10*P+weapon_component)*Ma*Ta`
3. `defense=A*Md*Td`
4. `pre_tile=floor(max(0,attack-defense)/10000)`
5. `damage_core=floor(pre_tile*Ttile/100)`

敵攻撃は改造を除いたbase350で`(170+350)*100*95 −187*100*90 =3,257,000`。10000除算で325。GM反撃は`(160+420)*100*90 −173*100*95 =3,576,500`。10000除算で357。同定したspace tile係数100の適用後も325/357となる。

hit coreは`max(0,weapon_accuracy+attacker_accuracy-defender_evasion)`にsize/100、tile_hit/100を順番に掛け、各段floor、最後255cap。敵99、GM86。これらは表示率/実際の当否の完成値とは限らず、SFC当否RNG・前後の特殊処理は別契約。

|段階|先行攻撃|GM反撃|
|---|---|---|
|SFC能力/宇宙適応/サイズ/地形係数|準備可|準備可|
|SFC damage core（武器改造除外）|325|357|
|SFC hit core|99|86|
|SFC final damage/flags|未完成|null、未完成|
|当否/RNG/結果適用/実ゲーム接続|未実施|未実施|

既存MIPS core案の入力位置へ渡す場合は、選択attack byte `sp+37E/37F`に同じSFC単一attack値を与え、`sp+1DE`にはnative装甲ではなくSFC防御合成187/173を与える。W、武器係数s0、攻守適応sp+3D0/3D1、気力sp+379/3A9、tile係数s7も同じ意味に合わせる必要がある。PS1 builderを残して式だけを変える接続ではこの契約を満たさない。今回はこれらstack/registerを書き換えていない。

## 7. 残る最小の境界

1. **武器改造の除外方針は決定済み、ゲーム本体実装は未実施。** 本人の明示指示により、敵味方の武器改造加算・menu・費用支払い・関連表示を除外し、報酬を調整しない。今回のadapterでは加算を不参照にしSFC base350/420を使う。PS1原入力のstage3/native350+150=500は削除・変更せず監査値として保持する。機体改造は別範囲で変更しない。本体menu/cost/displayの削除、既存saveとの安全な互換処理はこのread-only調査では実装していない。
2. **シールド防御L1と最終処理。** skill60のUI→FD1C→辞書entry28→原glyphまで確定。双方の機体はrecord+9 bit4が1で、prepared+198 bit27の盾資格がある。敵pilotだけactive60。98140は60..68を読み、60の係数1と乱数で成功時半減する。今回反撃326が減っていないのはこの1回の結果で、能力の不存在ではない。SFC側の既知半減防御actionは同じ能力だと認定できず、別gateを残す。
3. **最終flags/RNG/所有。** coreの命中値・damage値が揃っても最終flags、critical、盾、当否RNG、資源副作用、result/HP所有の接続は完了しない。兄弟のfinal-boundary試験と合成して評価する必要がある。
4. **範囲外。** exact SFC宇宙class ID、参照scenario0/tileset2以外のrawclass producer domain、他のmode/tile、第五slot、全同名variant、MAP/吸収/撃墜、save変換等は未証明。今回の係数を全mapへ一般化しない。

## 8. 再現と公開検証

標準libraryだけで動く。原EXE/ROM、RAM、snapshot、画像、font、disc、saveは同梱しない。

- `python -m unittest -v test_live_adapter.py`
- `python -O -m unittest -v test_live_adapter.py`
- `python verify.py` は公開scalarのmodel再計算・不変条件・未解決gateを検査する。手元に存在しない原素材を検証したとは表示しない。
- `python verify.py --exe OWNED_EXE --ram EXISTING_BATTLE24_INITIAL_RAM --rom OWNED_SFC_ROM --events EXISTING_BATTLE24_EVENTS` はexact-sourceを再読し、公開JSONと完全比較する。
- `python live_adapter.py --exe OWNED_EXE --ram EXISTING_BATTLE24_INITIAL_RAM --rom OWNED_SFC_ROM --events EXISTING_BATTLE24_EVENTS --output NEW_JSON` は新規fileへだけ抽出する。既存path、symlink、hardlink上書きを拒否する。
- `terrain-semantics/`の検査は意味ラベルと係数合意の独立入口。

EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`、SFC `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、既存battle24開始RAM `80b650dc73976f26c4b113fcafabd72c03f2ed916a2227f4718c4bddbd512878`。異なるrevision/snapshotは拒否する。EXE由来の読取箇所は保存RAMとbyte比較し、source前後hashも比較する。

mainの17 tests、terrainの4 testsを通常/`-O`の両方で実行し、公開scalar再検証とexact-source再抽出を別々に実行した。検査結果は付属JSON/TXTを正本とする。公開検証とsource検証、Python再構成と原CPU実行、core準備と最終battle接続を区別したまま、代表1戦闘の調査をここで閉じる。
