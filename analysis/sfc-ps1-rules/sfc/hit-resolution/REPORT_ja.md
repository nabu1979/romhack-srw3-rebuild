# SFC当否判定: PS1の履歴/bucket方式と比較する限定追跡

## 結論

SFCの通常攻撃・反撃の当否sliceは、共有PRNGの16bit出力を100で割った余りと補正後命中値を比較する。`random_word % 100 < adjusted_hit` なら命中。追跡した当否sliceに、army別hit/miss履歴、確率bucket、命中数補正のtable参照はない。

ただし「毎回統計的に独立な乱数」とは言わない。PRNGは64wordの状態を持つ決定的なXOR系列で、他の機能も同じ生成器を使う。前段の特殊能力や命中後のcritical判定が追加で乱数を消費するため、ゲーム全体で「攻撃1回につき乱数を必ず1回だけ消費」とも言えない。

独立bsnesで240ケースを実行し、240/240一致した。今回の対象はRNG生成・剰余・当否分岐までであり、ゲーム全体のRNG同期やセーブロード再現性へは拡張していない。

## 1. coreから当否への経路

### 通常攻撃

- `$02D13B`（file `$01513B`）が前phaseで同定した `$009CD1` coreを呼ぶ。
- `$02D145–D14B` はcore結果 `$0EE9` の下位byteを `$0E96` に渡す。
- `$02D157` の `$02D666` は相手の防御/回避行動に関連する前処理。例として `$02D6CC` は `$0E96` を右shiftする。これは元core値をそのまま最後に比較していない理由の一つ。
- `$02D15A` は `$02DA6C` を呼ぶ。
- `$02DA6C–DAAD` は特殊能力/状態flagに応じて命中値を0や100に変える場合がある。flag名のUI対応は今回確定していない。
- `$02DAAF`: `LDA #$0064`（M16）
- `$02DAB2`: `JSL $00AE2F`
- `$02DAB6`: `SEP #$30`（M/X8）
- `$02DAB8`: `CMP $0E96`
- `$02DABB`: `BCC $02DAD4`。乱数の余りが命中値より小さいとhit branchへ。
- それ以外は `$0E84` にbit `$20` を立て、`$0E92` のダメージを0にしてreturn。

### 反撃

同じ構造が `$02DBE2` から始まる。`$02DC25` で100を指定し、`$02DC28` で `$00AE2F`、`$02DC2E` で `$0E97` と比較、`$02DC31` のBCCがhit。missなら `$0E86` bit `$20` を立て、`$0E94` を0にする。

命中値0は必ずmiss。値100以上なら余り0〜99より大きいので必ずhit。この局所比較に5%床や95%天井の分岐はない。前段補正、他の攻撃経路、特殊効果まで一律に保証する主張ではない。

## 2. PRNGと参照state

生成器: CPU `$00ADCF–00AE05` / file `$002DCF–002E05`。

- ring buffer: WRAM `$7E:1F00–1F7F`、64個のlittle-endian u16。
- ring pointer: direct-page `$0083–0084`、有効値は偶数0〜126（byte offset）。
- temporary: `$0000–0001` 出力、`$0002–0003` X保存。

一歩の処理:

1. `raw = word[(pointer − $6E) & $7E] XOR word[(pointer − $30) & $7E]`
2. `word[pointer] = raw`
3. `pointer = (pointer + 2) & $7E`
4. Aへrawを返す

word indexで見ると55word前と24word前のXOR。現pointerに書き戻す。今回のモデルは正しい偶数pointerと64word状態のみ受け付ける。

初期化は `$00AD98` にあり、SRAM `$70:0030` とROM `$02:8000/$8100/$8200` の加算を使い、256回生成器を進め、最後の値をSRAMへ保存している。初期carryや起動・再初期化時期を含む全同期は今回再現していない。ROM全体の動作を「seed値だけで完全説明できた」とは扱わない。

## 3. 100未満への変換

CPU `$00AE2F–00AE59` / file `$002E2F–002E59` はAでmodulusを受ける。A=100の呼出では16bit生成器を1回呼び、16stepのshift/subtract除算でAに余りを返す。modulus0の別経路はrawをそのまま返すが、通常/反撃の当否callsiteは明示的に100を設定する。

100への剰余なので、仮に16bit rawが一様でも数学的な剰余biasはゼロではない。ただし本検証は生成系列の分布・周期・統計的公平性を実測しておらず、確率の厳密な一様性は主張しない。

## 4. 独立bsnes検証

既存承認済み `game-probe` を使用。新規install/buildなし。通常LoROM、1CPU、30frames、observer off、FastMath等hack off、自作SMP無限loop。元の `source.sfc` は変更せず、私有fixtureのみを生成した。

- 直接mod100: raw 0,1,99,100,101,65535の6件。
- 当否: 通常/反撃それぞれ、命中値0,1,5,6,50,95,99,100,255とraw 0,1,4,5,49,50,94,95,98,99,100,101,65535の組合せ。234件。
- ring pointer0/126を交互に使い、+2進行とwrapも検査。
- 毎caseで二つのtap値を人工的に設定し、望むrawが出るようにした。実ゲーム由来seedを再現したtestではない。
- 全caseでraw書戻し、next pointer、miss flag、miss時damage0/命中時未変更を検査。
- WRAM完了markerとcase count240を確認。

fixtureはreset trampoline、追加bankの自作bootstrap、同bankのJSR/RTL adapterを置く。通常hit branch入口 `$02DAD4` と反撃hit branch入口 `$02DC4A` だけにreturnを置き、critical以降へ進めない。両方の「入口から当否比較・miss returnまで」の元bytes、PRNG本体、剰余helperはSHA-256不変を確認した。hit後の切断は明示的なtest境界であり、元ゲームがその場でreturnするという意味ではない。

`bsnes_results.json` にcaseごとのexpected/actual、hash、改変範囲を保存。240/240 PASS。

## 5. 比較のための読み方

SFC体験を保存したい場合、PS1側のarmy別bucketや履歴依存処理をそのまま使い、表示命中率だけSFC式にする変更では、同じ当否構造を再現したとは言えない。SFCで今回確認した範囲は「補正後値に対する共有PRNG剰余のstrict比較」である。

一方、SFCにもPRNGの状態・呼出順依存がある。PS1の仕組みを「履歴あり」、SFCを「状態なし」と二分する説明は不正確。異なるのは当否判定のための履歴/bucket調整がこのSFC sliceに見つからない点である。

## 成果物と公開範囲

- `hit_rules.py`: 状態更新とstrict比較の自作model。
- `build_and_run.py`: 私有fixture生成・既存bsnes実行器。
- `test_hit_rules.py`: 状態更新、境界、独立実行log整合の4 tests。
- `bsnes_results.json`: 240caseの数値結果とhash。
- `evidence.json`: オフセット・state・compare siteの小要約。
- `REPORT_ja.md`, `tests.txt`: 本資料とtest結果。

`private-bsnes/` 全体はROM/state/WRAM/PPMを含むため公開対象外。phase1の[改造・成長・core資料](../REPORT_ja.md)とは検証対象を分けている。Web/ROM/BIOS取得、UI操作、全ゲームRNG追跡は行っていない。再実行は[再現入口](../REPRODUCTION.md)を参照。
