# Linux戦闘接続: 所有境界と次の実装単位

2026-10-18。既存文献・保存済み数値・現Linux AOT sourceの**読取り専用確認**に基づく設計資料。
ここにある元関数アドレスは接続候補を識別するための根拠であり、patch命令・実行許可・全経路の安全証明ではない。
旧停止live adapter／Redux／observer／native skip実験を再開しない。

## 結論と現段階

最小の順序は、純計算core → 明示SFC値の準備 → previewと解決済み結果の分離 → 表示とcommitの単一所有契約、である。

- `sfc-core` は準備済み14入力の算術と、明示的な歴史的通常最終補正profile。
- 新しい `sfc-prepared-input` は中立profileの明示SFC値を14入力へ構成する純C++部品。ID／RAM／成長／地形選択を解釈しない。
- 以下の `BattlePacket`／表示・commit契約は**次候補であり、この資料で実装済みとはしない**。
- 現資料だけで自然戦闘へ書き戻せる完全なadapterは未成立。core325／357を、そのまま解決済み最終damageと扱わない。

## 1. 今すぐ自作できるものと、追加確認が必要なもの

| 単位 | 新しいhostコードで扱える部分 | まだ必要な証拠 |
| --- | --- | --- |
| 数値準備 | attack×10、armor×10と個別limit cap、命中・回避の合成、明示係数の範囲検査 | live ID対応、成長／改造／partsの適用、どの地形を選ぶか、精神・特殊補正 |
| preview | 明示snapshotからcoreを計算。RNG／消費／結果recordを変更しない型 | forecast、反撃判断、武器AIの全consumerとcache無効化 |
| 解決済み結果 | 不変exchange ID、固定actor binding、開始値、final値、flags出典の検査 | 当否・critical・特殊結果とSFC→PS1 flag変換 |
| 表示／commit | 表示残量とcommit量を別に持ち、直列host stateで一回だけ確定 | 実writerの排他、特殊枝、crash／保存復帰／並行処理 |
| 武器改造禁止 | base-only数値、購入拒否transaction、資金／row不変の負対照 | 自然menu退出、全reader、preview副作用、保存・読込との接続 |

`PreparedInputBuilder`は解決済みterrain係数の明示タグを要求する。タグはcallerの契約であり、実際のmap対応を自動証明するものではない。
未知profile／未解決terrain／範囲外は出力不変で拒否する。武器stage引数を設けず、SFC record+5相当の明示base scalar×10だけを使う。
機体値は既に解決されたSFC scaleで受け取るため、機体改造を廃止する決定やその保存方式を含まない。

数値準備の根拠:

- `analysis/sfc-ps1-rules/sfc/REPORT_ja.md` §3: `$009B18`、`$009BA7`、`$009C66`の準備。
- `integration/amuro-pure-fixture/fixture.py::prepare_named_fixture`。
- `integration/live-stat-adapter/source_stats.py::defense_value/apply_packed_growth/row_for`。ここでは静的文献としてのみ使用し、旧programを実行しない。

## 2. 結果producer、preview、表示、HP確定の所有権

### 結果生成は純計算returnだけではない

原版 `8009426C → 8009510C` は命中scheduler、critical、基礎damage、精神・防御・特殊補正、HP上限／撃墜判定まで扱う。
最後に `80095758/8009575C` が同じdamageをresult `+4/+2`へ保存する。
通常2側のrecordは `8013C110/8013C108`。同じ初期値でもfieldの寿命は異なる。

PS1の代表flagsは命中`0002`、critical`0004`、撃墜`0008`、防御等`0030`、吸収`0400`。
未命名の後段条件も残る。SFC reference flagsを同じ整数型のままコピーしてはならない。

### 表示と実HPは別owner

原版の通常1往復では:

1. descriptorへ表示前HPを準備。
2. `80064578`の通常enqueueがresult`+4`を表示残量へ移す。
3. `800D0B98`側で残量とdescriptor HPを段階的に更新。
4. 最後に `800957A8`内の `80095A64`がresult`+2`をraw HPへ一度適用。

`+4=0`は表示側へ渡し終えた意味であり、HP確定済みではない。`+2`はcommit後も残るので、既存commitの再呼出しは冪等ではない。
通常1往復の実測は全戦闘のexactly-once保証ではない。

### commitはHP専用APIではない

`800957A8`にはEN、弾数helper、pilot／unit状態、撃墜側callee等もある。
既得EN0例はHP2、弾数1、primary EN2、secondary EN2の7store。
別の正常EN5例はprimaryが175→170、secondaryは170→170。secondaryは同primary descriptorのextraを使い、別secondary-role descriptorのtotalと同義ではない。

HP／EN対象はloopの相手j、弾数helperは行動側i。map復帰時のglobal actorは次候補へ再利用されるため、遅いglobal再読から書戻し先を決めない。

### 最小の将来接続候補

最初は「新C++側は結果だけを生成し、既存commitを唯一のwriterに保つ」候補が比較的小さい。
ただしflags・資源・特殊枝を解決するまでは採用／適用しない。
host側で先にHPや資源を減らした後に旧commitも動かす構成は二重適用になる。
host側をownerへ移す場合は旧writer抑止だけでなく、残す必要のある副作用全体を分ける必要があり、作業は大きくなる。

preview／反撃側には `8009B248`、`8007C654`、`80093C88`、`8007C33C`がある。
共有 `8007B598`の変更を実damageだけの変更と呼ばない。SFC反撃判断のceilと実防御damageのfloorも別規則。

根拠:

- [結果境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/result-boundary/REPORT.md)
- [自然1往復の所有順序](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/battle-handoff/REPORT.md)
- [資源対象とwriter](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md)
- [正EN5の限定観測](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/positive-en-handoff/README.md)
- `ps1/counter-action/REPORT.md`、`ps1/counter-policy/REPORT.md`。

## 3. 次の不変BattlePacket／host状態契約

実装案は次の境界に限定できる。

- `PreviewResult`: core damage／内部hit値。RNG、資源、commit機能を持たない。
- `ResolvedBattlePacket`: exchange ID、固定actor token、unit→raw対応、選択slot、開始HP、final damage、flagsのdomain／出典を保持。
- 未enqueue量、表示queue残量、表示HP、不変commit量、確定stateを分離。
- 表示中は確定stateを変更せず、表示完了と開始revision一致後に一度だけ新state／receiptを返す。
- 異なる出典の混在、未解決final、古いstate、重複結果、別target、順序逆転、payload差替えを拒否。
- 未確認の資源量を0にして成功させず、ゲーム出力を用意しない。

旧host契約の根拠は `integration/shadow-handoff/handoff.py` の `HPResult.validate`、`Handoff.queue/tick_display/commit_shadow/native_output`、および `display_math.py::enqueue/drain`。
`integration/resource-shadow/resource_shadow.py` は固定EN0／EN5観測のbindingとwriter契約の参考であり、任意SFC資源処理へ一般化しない。
これらを実行せず、新しいC++契約に必要な仕様だけを参照する。

直列host APIの台帳は、PS1 save形式の採用案でも、thread競合・crash・保存復帰を含む一回保証でもない。

## 4. prepared入力と最終結果に残る未解決項目

- 全actor／武器／搭載対応。AmuroのPS1同名151／181／10は一括変換できない。
- 既知GM tupleはPS1 `211/170/784`→SFC `115/20/178`。
  既知敵tupleはPS1 `224/322/825`→SFC `135/(161,169)/51`。敵pilot aliasは同じ能力recordだがcampaign人物IDを選択した意味ではない。
- 宇宙PS1 slot3↔SFC slot1などの限定根拠を全地形へ拡張しない。exact SFC tile classが非一意でも係数合意が成立する場合を区別する。
- 成長はSFC L項、PS1 L−1項。初期level、機体改造、partsの統合と保存は別判断。
- 武器の攻撃stat選択、攻守どちらの環境を使うか、使用資格、射程や状態依存。
- 集中相当+50と255cap、盾・精神・特殊status、当否／critical・全flags。新builderは中立profileだけでこれらを実装しない。
- SFC弾数FFの未初期化sentinel、group8以上の非管理、PS1のslot/mapとの対応。
- SFC基本EN0でも特殊追加EN等があり、最終消費0とは限らない。SP／気力／報酬／eventは未完了。
- 結果scriptにも共有PRNG入口のcallがある。skipによる演出draw差を戦闘RNGへ漏らさない設計が必要。
- 通常core10200／倍化9999などの観測を自動的に製品仕様へ採用したり、根拠なく修正したりしない。

根拠: `integration/amuro-space-table/README.md`、`amuro-weapon-fields/README.md`、`sfc-resource-chain/README.md`、`combat-boundary/REPORT.md`、`requirements/RECONSTRUCTION_PRINCIPLES.md`。

## 5. 武器改造除外はmenuからsaveまで一組

| 領域 | 同定された入口／consumer | 完了条件・追加gate |
| --- | --- | --- |
| 段階読取り | getter`800B8A14`の既知direct参照6件 | 未知／間接／overlay読者も含めた範囲確認。raw保存値を残しても効力は0 |
| 威力・装備 | builder`800B84B8`、読取`800B8550`、加算`800B859C→800B8B9C`、list`800B81A4` | base-onlyを全予測／AI／statusへ。SFC base対応とPS1 base維持は別 |
| menu選択／可否 | A9/1B=`800A99A0`、1C=`800A9A08` | 通常／特殊入口を除外し、top menuのlabel／index／退出を確認 |
| 支払い | A9/1D=`800A9AA8`、1E=`800A9ADC` | 最初の引落し`800A9B4C`より前で禁止。cost0だけ・stage store停止だけでは不可 |
| 関連row | 同期store`800A9D74/800A9E30` | 全row／資金不変を検査。分類による別同期経路は追加確認 |
| preview | renderer58=`800AE944`、59=`800AED20` | 段階／増分／価格表示と一時stage書込みを除外。通常武器名／base表示は保持 |
| 機体改造 | A9/06・07・08、別cost table | 共通currency／flag68／builderを一括停止しない。別購入の正対照を維持 |
| 保存・読込 | raw武器9byte、既存pack/unpack | 旧非0stage saveでもSFC入力同一、購入不能、資金／機体／弾数保持、cold loadを確認 |

### 購入とpreviewの注意

元commitは自身で資金／上限を再確認せず、費用cacheを引いてからstageと関連rowを更新する。
旧fixtureの6001無操作returnは成功後scriptを続ける契約で、取消ではない。5003も任意位置で使える取消codeではない。
既存cleanupへredirectする案も自然UI／VM stack整合が未確認。

通常previewは `800AEADC`でraw nibbleを一時変更し、`800AEB50`で復元する。特殊previewには人工条件で復元blockを迂回する枝がある。
原robot固定table408recordではstage11依存flag80 entryは0件だったが、script/custom listやコード除外漏れを否定しない。

### 保存互換の候補

raw武器段階は `row+7+slot/2`、effective側は `row+6+slot/2`。偶数slotは上位nibble、奇数は下位。9byteのcopyがある。
最小候補はrawを保ち全readerで無効化する方式。作業copy正規化との採否は未決で、原本／本人saveを変更しない。

pack `8006C9C0`は固定copyと詰め直しを持つ。raw-unit copyは`D98h`、state copyは`10Ch`。
unpack `8006C5A4`、checksum `80057F20`まで整合が必要。新しいhost RNG／台帳／stateは自動的には保存されない。

回帰対象はstage0／3／10／11、資金不足／丁度／十分、通常／特殊、取消／再選択、関連row、機体購入、旧save／新save／cold load。
単独host成功を自然UI／save完成へ言い換えない。

根拠:

- [reader・装備生成](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/weapon-upgrade/consumers/README.md)
- [menu・支払い・preview](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/weapon-upgrade/routes/REPORT.md)
- [保存境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/save-boundary/REPORT.md)
- `integration/WEAPON_UPGRADE_EXCLUSION.md`。

## 6. Linux入力identityとskip参考を混同しない

### 古いSFC接続文献

上記戦闘／改造／保存アドレスの多くは原版EXE SHA-256
`c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
に固定されている。現Linuxの主入力はUI統合版なので、対象code spanとcallsiteの同一性、AOT関数境界、overlay所有を別途照合する。
同じアドレス名だけで登録しない。

### skip文献には現UI入力基準もある

`analysis/ps1-ui/battle-skip/native-build/core/candidate-manifest.json` の
`expected_base_boot_sha256` は
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`。
これは現主入力BOOTのread-only SHA-256確認と一致する。
したがって「全旧資料が原版基準」という一括扱いは誤り。
ただしhash一致は候補の配置・実行・統合成功を意味せず、旧実験の停止を解除しない。

現AOTの静的確認では:

- `800D5660`は独立関数ではなく、`func_800D5638`内の継続点。
  私有生成source名は`SLPS_025.30_full_158.c`。
- `8006A72C`は独立関数（`SLPS_025.30_full_123.c`）。
- `8009510C`、`800957A8`は独立関数（`SLPS_025.30_full_137.c`）。

生成game source／binaryは公開しない。上記は境界の静的記録だけで、hookを追加・実行していない。

psxrecomp pin `53a057f548cd1f93f1b4d8300caaeded72f4160d` の `docs/HLE_EXECUTION.md` と
`cmake/psx_execution_profile.cmake::psxrecomp_add_implementation` は、実caller ABI、code identity、observable副作用を契約にし、REFERENCE／ENHANCEDをbuild時に選ぶ方式を提供する。
将来の接続はこの新Linux契約として扱う。これはSFC adapterの実装済み認定でも、旧RAM配置・Redux・observer経路を再試行する根拠でもない。
