# SFC通常攻撃の最終damage境界

## 結果

提供SFC ROMの原命令を既存bsnes研究用coreで実行し、限定77ケースすべて一致した。内訳は最終算術・HP境界63、critical選択10、既存prepared coreからの接続4。通常・最適化Pythonのhost testは各12件。再実行の77件は追加coverageに数えない。

この成果は通常攻撃の中立経路の契約であり、PS1実ゲームへの常設patchではない。原ROMと既存saveは変更しない。最終結果は `final-runtime-results.json`、範囲hashと少量命令根拠は `final-evidence.json`。

## 1. coreと最終処理を分ける

既存core `$009D1E–009E1A` は、準備済み入力から次を計算する。

1. `W=floor(weapon_power×weapon_terrain/100)`
2. `A=(pilot_attack_scaled+W)×attack_terrain×attack_morale`
3. `D=defense_value×defense_terrain×defense_morale`
4. `core=floor(max(0,A−D)/10000)`
5. `core=floor(core×tile_damage/100)`

中立・命中の場合の後段は次の順序。CPU/data widthsは除算済みcoreとdamageがu16、命中とcriticalの比較がu8。

1. 原caller `$02D13F` がcore `$0EE7` を作業damage `$0E92` に移す。
2. 防御が選ばれた場合、`$02D6C2` が `floor(core/2)` にする。当否とcriticalより前。
3. 当否判定。missは `$0E92=0`、miss flag0020を立ててreturnし、以後の最小値処理を通らない。
4. 命中時、criticalまたは熱血なら、同じ枝で一度だけ `min(9999,2×damage)`。16bit ASLのcarry発生時も9999を選ぶ。
5. `$02DB3B` がdamage=0だけ1にする。最小10ではない。
6. 特殊武器・防御能力を無効にした今回の中立経路では、`$02DBBD` 以後が現在HPでcapする。cap前damageが現在HP以上ならresult flag8000。同値も含む。

非critical経路にはこの9999capがない。確立済みcore domain内の最大10200は、HPに余裕があれば非criticalで10200のまま。HP0の人工入力では、命中時も最後に0へcapされる。

この「最終」は通常resolution routineの出力 `$0E92` まで。HPの書込み、表示、アニメーション、戦闘後処理まで通した証明ではない。fixtureでも現在HPが不変であることを毎回検査した。

## 2. 入力・係数と今回の通常例

既存名前対応で選ばれたアムロ/ガンダム/ビームライフルの人工L8対称入力を使う。二体のアムロが実際に配置されるという意味ではない。

- pilot攻撃34×10=340、武器power550
- 防御項 `装甲raw12×10 + min(操縦47,限界145) + min(反応73,限界145) = 240`
- 両者気力100、武器/攻防/tile係数100、サイズ100を人工注入
- 命中入力: 武器100、攻撃側277、防御側320。core命中57
- 原coreのdamage650を実際に作業damageへ渡す。core結果の代わりにliteral650を入れた接続試験ではない
- HP1500、攻防反応73・限界145、命中抽選raw56、自然critical抽選raw1

4接続の実測値:

|条件|core / hit|通常resolutionのdamage|
|---|---:|---:|
|中立|650 / 57|650|
|防御|650 / 57|325|
|熱血|650 / 57|1300|
|防御＋熱血|650 / 57|650|

元ROMの係数表は、機体+pilot地形rank和0〜14→30,35,…100、武器rank0〜7→0,40,50,60,70,80,90,100、サイズ80/100/120/140。今回の100係数は意図した人工入力であり、PS1の実tile/移動modeをSFCのどのslotに対応させるかは未確定。

武器準備 `$009C66–009CC8` は入力IDの下位10bitでpointer `$04AF21` を引き、record+5のbyteを10倍して `$0EE2` に置く。確認したこの経路にはPS1の「武器改造stage3」を加算する入力はない。上位6bitもID選択時に捨てられる。PS1の改造段階を無根拠にSFC武器powerへ足さない。SFC全UIや全経路で武器改造が存在しない、という広い証明はしていない。

## 3. criticalと熱血

`$02DAD4–02DB1E` の順序:

- 攻撃側statusword4000なら直ちに共通×2枝へ。精神ID8→setter `$02E9BD`→名前 `$06F578` と原font2文字をつないで「熱血」と確認した。glyph画像は私有のみ。実UI連続操作はしていない。
- 熱血がなければ、`delta=max(0,min(攻撃側反応,限界)−min(防御側反応,限界))`。
- 攻撃側raw flag `$1306+slot & 0100` が立つとdeltaをfloor半分にする。このflagのUI名称は新たに同定していない。
- u8 `delta+1` がwrapして0ならcritical確定し、critical抽選はしない。それ以外はraw PRNG wordの下位byteがthresholdより小さい場合だけcritical。mod100ではない。

熱血は自然critical抽選そのものを飛ばす。同じ×2枝を使うので「熱血×2さらにcritical×2」の×4にならない。raw0なら自然criticalになる反応同値入力でも、熱血ありは同じ1302で止まり、critical用乱数を消費しない。命中抽選は別途1drawある。

独立実測した反例・境界:

- core3＋防御＋critical → 2。先に×2して後から半分なら3となり誤り
- core1＋防御＋critical → 1。floor半分0→×2=0→命中最小1
- core4999＋critical → 9998、core5000＋critical → 9999
- core10200 → 非critical10200、critical9999
- core32768/65535＋critical → carry経路でも9999。これらはcore domain外の人工u16境界
- core650・HP649/650/651 → damage649/650/650、kill flagあり/あり/なし
- miss＋HP0 → damage0・kill無し。防御付きmissもkill無し
- raw RNG256のcritical比較は下位byte0。mod100=56で判定する実装とは異なる

## 4. 未解決の境界

- 防御/回避を選ぶAIとpolicy入口は今回呼んでいない。既存の原防御sliceを選択済みとして直接呼ぶ。AIの致死予測にあるceil半分とは別物
- 特殊flag2000のdamage0上書き、flag1000の不足HPcap分岐は静的範囲に含まれるが、今回のordinary modelへ推測で取り込まない
- 選んだビームライフルrecordには属性bit20がある。防御側能力flagを0にして後続効果を発生させない。全特殊武器/能力の再現ではない
- 反撃側 `$02DC4A` 以後にも対応する×2・最小1・HPcapがあることは静的確認のみ。この77件を反撃全体の独立検証と数えない
- live adapterの機体/pilot/level/武器/気力/地形/現在HP/statusとresult consumerへの接続、PS1の予測・AIとの共有範囲、RNG所有と同期は別gate
- PS1 retained base tailの予測half→min10→cap65000と、outerの実防御halfは別処理。このSFC後段を単にbase tailの定数だけ変更して再現したとは言えない

## 5. 実行器・再現・公開

過去のgame-probe binaryは現環境になかった。既存の固定公式bsnes由来・研究用object0.o〜32.oへ、新しい小型LoROM frontendだけをcompile/linkした。coreの再build、download、installはしていない。既存coreには研究用計測追加があるためstock無改変coreとは表現しない。

- CPUには既存read-only cycle accessor、SA-1にはcycle/start/end計測hookがある
- 新frontendはSA-1搭載cartridgeを拒否し、researchEnabled=falseを設定。実行JSONで両方を確認
- FastMath/PPU Fast/DSP Fast/Hotfixes/DelayedSync=false、CPU100%、Entropy=Noneを設定しgetterでreadback。失敗なら実行しない
- 1CPU、20frame上限、30秒timeout。最終77件は3framesで完了
- 自作64byte SMP loop。商用BIOSなし。save/card/stateの読み書きなし
- reset入口、追加bootstrap、同bank JSR/RTL adapterのみ私有copyに追加。core・防御・通常当否からHPcapまで・math/RNG helperは元bytesのまま、範囲hashを検査
- 初回は自作完了markerを誤ったbankに保存しvalidation失敗。以後はWRAM long addressへ修正。元routineの変更ではない。履歴は `validation.json`

frontendはGPL-3.0-only。ライセンス全文は既存 [sfc/frontend/COPYING](../../../sfc/frontend/COPYING)。実行binary/core/object/ROM/WRAM/glyph画像は公開しない。自作sourceと数値/hash結果だけを `publication_manifest.json` のallowlistで扱う。

```sh
python3 -B inspect_final.py --rom /owned/exact.sfc --output /new/evidence.json
python3 -B build_frontend.py --objects-dir /existing/bsnes/build \
  --upstream-dir /existing/bsnes/upstream --output-dir /new/private-build
python3 -B run_final.py --rom /owned/exact.sfc \
  --frontend /new/private-build/final-probe \
  --work-dir /new/private-run --results /new/results.json
SFC_ROM=/owned/exact.sfc python3 -B -m unittest -v test_final_damage
SFC_ROM=/owned/exact.sfc python3 -B -O -m unittest -v test_final_damage
```

公開model/extractorはPython標準libraryのみ。保存済み77件の検査はROMもemulatorも不要。正確なROMを渡したtestはextractor/fixture hashも再現する。frontend buildには明示した既存objectsとAPI hashが必要で、欠ける場合に自動取得しない。
