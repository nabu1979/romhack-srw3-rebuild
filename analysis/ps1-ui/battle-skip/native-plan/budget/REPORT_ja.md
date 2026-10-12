# □skip native helperの実assembly容量とguard切分け

2026-10-12 UTC。配置・搬入は選ばず、自作sourceをhost memory上でassemblyし、生成命令を自作MIPS-I subset modelで検査した。ROM/BIOS命令実行、game実行、媒体生成、外部write、新規tool導入なし。

## 結論

**安全条件を分けた縮小候補はcode3,908 B、state64 B、16 B丸めowner3,984 B。928 Bには3,056 B不足。** 既存padding128 Bにはcodeだけでも3,780 B不足する。二つの既存余白へ押し込む方式は採用しない。

これは具体的な一実装のサイズであり、最適下限ではない。一つの4 KiB枠なら算術上は収まるが、そのRAM/source carrierの所有権・loader・lifetimeを意味しない。本directoryに配置/搬入実装は含めない。

## 実測budget

| 自作変種 | code | state | ownerを16 B丸め | adapter自身のstack | 928 Bに対する不足 |
|---|---:|---:|---:|---:|---:|
| 全診断入り、明示load nop | 5,616 B | 64 B | 5,680 B | 160 B | 4,752 B |
| 全診断入り、独立命令へloadをschedule | 4,908 B | 64 B | 4,976 B | 160 B | 4,048 B |
| 実行時/外部観測の切分け、明示load nop | 4,480 B | 64 B | 4,544 B | 128 B | 3,616 B |
| 切分け＋load schedule | 3,908 B | 64 B | 3,984 B | 128 B | 3,056 B |

5 hookの元EXE内置換は別に40 B。helper側の原命令再実行・戻りはcode量に含む。小hookのstackは各64 B、outgoing argument area16 Bを各frameに含む。original calleeのnested stack量は別で、今回確定したのは新helper自身の160/128 Bまで。callee stubはspを保持するため、このmodelのstack high-waterを実game全体の最大stackとは呼ばない。

code、stateのlink base `81000000` / `81010000` は意図的にPS1 RAM外へ置いた**symbolic test address**。実機上の予約案ではなく、そのhook metadataを媒体へ適用してはいけない。

## runtimeに残すもの

- 5 hookすべて: 入力8006A7A4、dispatch80069AD4、return80069AF4、adapter800D5660、VM root再初期化80069850。既存cacheの80069D30 hookは変更しない。初期化entryは用意したが、その呼出元/loaderは未選定
- 元synthetic clearとlocal OR、○/×優先branch、dispatchのopcode load、return branchとdelay slot、reset先頭load、adapter fallback先頭a2設定を保持
- released済みfresh □単押し、mode0、identity remap、raw/mapped整合、synthetic0、menu/row/semantic、parameter/opcode、captureした6-word prefix、depth、generation/token、原5002→5001→join→animationの一回state machine
- 未初期化stateのmagic/phase範囲、再入、root reset、owner mismatch時clear。clear後の古いprefix byteは切分け版では残るが、phase/armed/owner generation/request tokenを無効化するため読まれず、次occurrenceで全6wordを上書きする
- consumer前の全ordinary-pair admission: flags3/2、side word1、counter用descriptor+6=0、既知raw pointer/row owner、result tail0、3queue/counter初期zero、両loaded70/0E・1/1、両者のdamage>0、display result=commit result、damage<current HP、raw/descriptor HP整合、current HP<=maxHP。336/326、900/800など結果値を定数化していない
- 原callee列、動的3queue zeroまでのdrain、最大96drain診断境界、両70/20の500B/5001分岐。副作用を起こした後に原演出へfallbackする枝はない
- 全caller-clobbered register、使用するcallee-saved register、k0/k1、HI/LOの保存。切分け版で使わないs2–s7/gp/fpは、原callee-saved契約により不変で、新helperも触らない。省略したのは不変registerの重複退避だけ
- 元計算・raw HP・damage+2・RNG/時計の所有権。新helperからのgame memory storeは原synthetic clearと一時VM引数pointerのみ。その他は専用state/自身のstackだけ

## 外部observerへ移せる診断

以下はunsupported戦闘を受け入れるためのguardではなく、固定原callee/owner契約の検証。切分け版は元source/hash・boot/copy・callee ABI・限定fixture試験が成立する条件でのみ候補にできる。未分類writerがある状態で検査を捨てる承認ではない。

1. 各原callee直後のraw HP、damage+2、flags、VM depth再検査。これを54回nativeから繰り返す代わりに、検証observerがcallee前後とwriterを確認する。原calleeは引き続き同じものを呼ぶ
2. 原70/0Eがlimit1/1をstoreし6003を返すこと、70/13がphaseを切り替え6001を返すことの反復assert。固定source、前段operand guard、モデルと実行observerに残す
3. enqueue後FF counter、result+4消費完了、70/20後queue/counter zeroとside値の再確認。queue zeroを待つ制御自体と70/20の返値分岐はruntimeに残す
4. code/metadata canary、70/05のsignal/table初期化再確認。hookは原初期化後にしか置かず、固定dispatch先・初期化命令gate・copy/hash・writer監視で確認する。切分け版でもstateのmagicとphase範囲はruntimeに残す

診断版が保持した全GPR/HI/LO結果は、切分け版でも同じ値へ復元される。callee-saved契約の逸脱や元code破損を正常動作として許すものではない。短縮しても、全scene互換性を得たことにはならない。

## load/branch delayと負例

切分け版では143個のload後nopを除去した。直後の命令がload先GPRをreadもwriteもしない場合だけで、label付きnopとbranch delay内のnopは除去しない。全label/branch/jump fixupを再配置する。元のnopの待ちを消すのではなく、無関係な命令で1命令load delayを満たす。RA restore後はsp復元がdelayを満たす。

自作modelはload delay、branch delay、GPR/HI/LOを扱う。原consumerは契約stubで、caller-savedとHI/LOを意図的に破壊して保存を試す。元game/BIOSをemulateしたものではなく、MIPS-I全命令、multiply/divide pipeline、IRQ実機挙動の網羅証明でもない。

4変種×12 test methodsが通常/-Oで合格。両JSONはbyte一致。検査は、初期化/reset、release→fresh、preheld/repeat/chord15種/synthetic/remap/context負例、owner/semantic取消、消費前fallbackと書込み制限、原戻りABI、動的damage/HP4組、消費後異常の原演出fallback禁止を含む。モデルの既知336/326例では54calls/42drains、別の3組もresultを固定せず通る。これはhost試作を新しくgame上で再実行した数値ではない。

消費後の予期しない不変条件違反は診断BREAKと停止labelへ進む。これは実験用の異常検出であり、製品の復旧UI/方針を新しく決定していない。この点もnative候補の実行・配布判断前に扱う必要がある。

## 再現と成果物

`python -B verify_budget.py` と `python -B -O verify_budget.py` をこのdirectoryで実行すると、generated-instruction modelの検査と4変種budget JSONを出力する。Python標準libraryと既存自作assembler sourceだけを使う。実game入力は不要。

`native_square.py` が全自作helper、`budget_model.py` は既存自作modelからの局所派生、`test_native_square.py` がsynthetic負例。`variants.json`、`budget.json`、自作sourceとhash表を保存する。通常/-Oの重複出力、2種symbolic assembly listing、test logはprivate検証領域に保持する。掲載sourceからmodelとbudgetを再生成でき、元game入力は不要。公開用の変更は既存assemblerのrepo内配置を解決するpath fallbackだけで、生成命令とbudgetは一致を再検査した。配置の決定、allocator変更、媒体再配置、追加loader、game実行へは進んでいない。

搬入・所有権の後続判断は[限定比較](../../native-loading/REPORT_ja.md)を参照。symbolic test addressを媒体へ適用しない。
