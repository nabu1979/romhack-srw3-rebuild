# 限定EFFECT索引cache：native接続計画

## 結論

推奨は、**global tableを変更しないlocal-pointer trampoline＋明示2 KiB heap-head予約＋1 sectorの一時EXE carrier**。これは設計であり、native build・媒体作成・実行はまだ行っていない。

最大の残件は媒体上のcarrier配置。現在のdata track内でEXEだけを別のcontiguous extentへ移す条件では、必要602 sectorsに対しISO上の未割当候補は最大150 sectorsしかない。元位置で1 sector伸ばすとSYSTEM.CNFに衝突する。音声pregap、audio track、volume内という理由だけの領域は使わない。この条件ではnative A/Bへ進めない。

## 重要な訂正：BSS始点

startupのLUI `8014` とADDIU `BE70` は、符号拡張により **8013BE70** を作る。8014BE70ではない。BSS clearは `[8013BE70,8015D970)`、元EXEのloaded endは8013C000なので、最後の400 BはすでにBSS clear区間に入っている。image終端とBSS始点の間に未所有の隙間がある、という説明は誤り。

この訂正はheap end、64 B host予約、成功したhost A/Bの実測値を変えない。今回の検査は原EXEと既存native payloadの28命令gate、およびsigned-immediate計算を確認する。

## 1案に限定したcode/data owner

- 明示予約：`[8015D974,8015E174)`、2048 B
- 管理＋3 pair：先頭64 B。現在のpair位置 `8015D998..8015D9B0` は維持
- native helper：`8015D9B4` 始点、上限1920 B、終端上限8015E134
- 末尾64 B：新予約に含めるguard領域。既存UI tailを使う意味ではない
- startup 800542C8：即値D970→E170。既存subtractionがsizeを同時に2048 B減らす
- 新InitHeap引数：base8015E174、size00099E90、和801F8004は元と同じ
- 元BSS clearと4 B gap `[8015D970,8015D974)` は変更しない
- 近傍の既知固定copy先8015E6ACまで1336 B残るが、全writer不在の証明ではない
- opening callback416 BとUI pool tail67 Bの既存契約を変更しない

1920 Bはまだassembled sizeではなく上限。全helper、定数、trampoline、初期化、fail-closed処理を数え、上限内を確認できなければこの案を再承認なしに拡大しない。

### 実際に命令を届ける手順

1. EXE payloadへ2048 Bだけ追加。新loaded sizeは0012C800、temporary carrierは `[8013C000,8013C800)`。全体file sizeは1,232,896 B、602 sectors。
2. EXE entryを8013C000のbootstrapへ変更。先頭128 B以内にcopy/FlushCache/元entry復帰を収め、続く最大1920 Bをhelper carrierにする。
3. bootstrapがhelperを8015D9B4へcopyし、既存A0:44 stub8010B140でinstruction cacheをflushしてから元entry80054274へjumpする。初期SPの値を仮定せず、起動時に実際に渡されたSPに対して少量のtemporary stackを使い、元SPとentry RAを保存・復元する。EXE headerのSP値は起動時の設定ファイル/BIOSで上書きされ得るため、header値を実測SPと同一視しない。GPを前提にせず、copyのload delayも守る。
4. 元BSS clearがtemporary carrierを消す。実行中のbootstrapは既に戻っており、copied helperはclear終端より後なので残る。
5. InitHeap復帰後80054308で64 B metadataをnative初期化。valid=0を先に置き、magic/canary/stateを設定してから元RA復元命令と80054310へ戻る。予約しただけで命令やmetadataが現れるとは扱わない。

元BSS内carrierの消去を許すのは、copied helperへの転送・FlushCache・元entry復帰を検証した後だけ。runtime hostのmemory writeで代用すればnative loadingの証明にならない。

### 媒体容量の確定した障害

既存BOOT extentは230042..230643の601 sectorsで、次はSYSTEM.CNF。全directory extentとsystem/path-table領域を除いたdata-track内候補は232455..232605の150 sectorsのみ。data trackは232605で終わり、232605..232755はaudio pregap、以後は音声。PVDのvolume size246255はdata trackの空き容量を意味しない。

EXE-only relocationには602連続sectors必要で452 sectors不足する。元EXEの601 sectorsを解放しても、その隣の既存fileを保つ条件では602連続sectorsにならない。さらに「ISO未割当」は任意owner不在の証明ではない。成立する場合に必要になるroot entryのLBA/size両endian更新、EXE header変更、Mode2/Form1 EDC/P/Q再生成、BOOT埋込みhashと他file LBA保持の検証も未実施。別fileの移動、全disc再配置、track長変更は今回の案へ追加しない。

### 次に判断が必要な最小レイアウト変更（未実施）

既存CUEはtrack02 INDEX00=51:41:30（232605）、INDEX01=51:43:30（232755）。既存ISO inventoryの最後のdata file終端232455と合わせると、候補150 sectorsは**track01末尾のISO未割当区間**であり、audio pregapそのものでもvolume外でもない。ただしfilesystem外の参照やpadding用途がないという証拠はまだない。

次の別判断としては、EXEを元extentのまま1 sector伸ばし、衝突する61 BのSYSTEM.CNFだけをこの末尾候補内の1 sectorへ移す変更が最小候補になる。必要変更はBOOT payload/header・root BOOT recordのsize、SYSTEM.CNFの新sectorとroot SYSTEM.CNF recordのLBA（両endian）、変更sectorのEDC/P/Q。同一root directoryのfileだけを動かすならpath table、directory extent、SYSTEM.CNF本文、他file LBA、PVD volume size、CUE/track境界を変える必要は通常ないが、これらを実出力で不変検証する必要がある。

末尾候補sectorの形式・現在の内容/owner・CD直接LBA参照、BIOSのSYSTEM.CNF探索、旧SYSTEM.CNF sectorをEXEへ組み込んだ際の各file読み出しを確認していない。この記載は移動やnative実験の承認ではない。全disc再配置を探索せず、ここで閉じる。

## 既存400 B carrierの追加判定

`[8013BE70,8013C000)` の400 Bはclear前限定carrierという新ownerにできる可能性があり、空きpaddingとは呼ばない。しかし本設計の素直なpreserved-ABI実装は収まらない。

- copy/FlushCache bootstrapの具体的な19命令配置：76 B
- 共通guardを呼ぶ2本のadapter：各22命令、合計176 B
- mode/index/table/magic/epoch/valid/length/canaryと戻りだけの共通guard下書き：42命令、168 B
- ここまでで420 B。origin照合、checksum、fillと3 pairのbounds検査、metadata初期化、VM scope処理はまだ含まない

この420 Bは`instruction-budget.json`の一命令一wordの配置計数。assemblerやnative binaryは生成していない。400 B案を本設計では棄却する根拠であり、任意の高度な最適化が絶対不可能という下界証明ではない。無理な圧縮や追加領域探索は行わない。

## hook境界とMIPS-I ABI

### wrapper：global tableへのstoreは0

async80058DFCの2命令を `j async_adapter; lw s0,0(v1)`、sync80059044を `j sync_adapter; lw t0,0(v1)` に置換する。delay slotには元table loadだけを置く。adapterの最初の命令はSP調整なので、そのloadの結果をすぐ使わない。

guard成功時だけ、そのwrapperのs0またはt0へbias pointer8015D400を返す。失敗時は先ほど読み込んだ元pointerをそのまま返す。80058E04/8005904Cへのjump delay slotで元の `v0=-1` を再現する。元の比較branchとstride shift delay slotは移動しない。`8011D0FC` は一度も書かない。

adapterはJALを使わず、利用scratchのt6..t9/v1を24 Bの追加stack frameへ保存・復元。live a0..a3、他t/s register、GP、元SP/RA、HI/LO、COP0を壊さない。共通guardが同一ABIを守ることと、全return pathのSP釣り合いをinstruction modelで確認する。元wrapperのstack引数位置を変更しない。

exact mode17、unsigned index179..181、元table=-1、初期化/one-shot epoch/valid、archive identity、canaryとpair checksumを全て要求。別mode/stride/endian/indexや既存full-index pointerは元経路へ戻す。asyncでは元job生成がoffset/sizeを数値copyするため生pointerをjobに渡さない。今回の実測hitはasync3件であり、sync hitの実行確認にはしない。

### fillとVM scope

- fill site800589BCはbranch命令なので、元branchのdelay slotをそのまま新jumpへ付けてはならない。`j fill_adapter; nop` とし、wait resultを保存して判定した後、元 `beq v0,s3,80058894` の条件を評価し、両経路で元 `sllv v0,s2,s4` 相当のshiftを一度だけ実行する。元word02921004のrs=s4、rt=s2をgateし、表記揺れでoperandを逆転させない。成功側は800589C4、元failure側は80058894へ戻す。
- 成功した同期EFFECT189のみ。v0=0、s3=-1、s5=17、s2=189、s4/s6=3、s7=801C0000、directory identity、当該windowを要求。24 Bをcopyして全3組のunsigned overflow/archive boundsを検査。書き戻し照合の後にvalid=7を最後のstoreでpublishする。
- VM fetch80069D30は `j scope_adapter; lbu v1,0(v0)` にする。元v0のscript pointerで80010BE9開始/80010C77終了を判定し、selector=1・開始時map=255と初回のみを確認（旧計画のmap=1は下記訂正）。元v0加算を一度だけ再現して80069D38へ戻る。lbuのload delayを保つ。
- failed header、directory identity mismatch、window endはvalidを先に0へ。window終了後は同じ起動で再armしない。metadataの元saved-table wordはlease復元には不要になり、origin fingerprint等へ明示的に再定義できる。

### IRQ・寿命の限定

partial pointerがglobalへ出ないのでIRQが別indexで読む危険なlease区間はなくなる。valid公開後のpairは当該起動中に書き換えず、失効はvalid/stateだけを落とす。helperはsleep、CD API call、IRQ mask変更、shared temporary pointerを使わない。IRQを挟むreaderが見たpairをinvalidationが消したり再fillで交換したりしない。

これはIRQ handler自体のregister保存やreset/reload対応を新たに証明したことではない。reentry/IRQ時にscopeやsource ownerが変わるケース、EXE再入、二度目のheap init、未知reset/ownerは観測で検知して限定runを失敗にする。常設の全scene機能にはしない。実装時のnegative/model testsには、各publish前後の割込み点、失効後の既取得local pointer、すべてのfallbackと元branch結果を含める。

## overhead込みA/Bの測定契約

媒体ownerとABI設計をreviewし、native build/実行を明示的に許可された後だけ進む。

- Aは元wrapper/元load size/元heap契約のnative control、Bはnative carrier/copy/init/guard/fill/invalidationまで有効。成功host試作と同じ表示条件・入力・BIOS/Redux設定・card複製・停止条件を使う。
- carrierを積み、fillまで走らせた「hit無効」controlとの比較だけではnative導入総費用を測れない。必要ならそれは切り分け用の追加条件と明記する。
- cold boot→最初のmap-loop＋1 VSyncの総guest cycles/VSync、startup copy/FlushCache/init、window開始→終了、black-focus、後続sound waitを別々に報告。boot CD追加sector/seekも数える。load-window差だけをend-to-end改善と呼ばない。
- helperの各入口/出口の回数・guest cycles・code bytes・最大追加stack深度をread-only observerで数える。host側cache fill/guard/pointer書換えは禁止。既存表示patchのhost作用は両run同一として分離する。
- header4→1、CD requests/sector差3、残るpayload ranges、12 decode/277353 B、BGM dispatch/state、25 unit placements、VM順、semantic gameplay領域を再照合する。元host値の48 VSync短縮は今回のnative予測値にしない。
- CPU read/write/execとDMA owner検査を64 Bから予約2048 B全体へ広げる。helper実行・認めたmetadata writer・pair readerを明示whitelist。既存MDEC2定数table transactionの制限はそのまま。全RAM差分を再分類し、大きなmaskでheap/timing差を隠さない。
- codeの実ロード、copy直後hash、FlushCache後の命令fetch、BSS後helper保持、InitHeap実引数、global table書換え0を実証する。extra予約1984 Bぶんのheap差も独立に検査する。

残件は、(1)容量不足を解消する媒体変更範囲の別判断、(2)1920 B以内の実assemblyとABI/delay/割込みモデル検査、(3)拡大owner監視のreview、(4)明示承認後の自然boot A/B。現在は(1)で止まっており、native効果や実機速度は未測定。

## 今回の検証

`inspect_native_plan.py`はread-onlyの原/native命令gate、BSS符号計算、heap予約算術、carrier区間、ISO allocation容量を検査する。5 synthetic testsを通常Pythonと`-O`で実行し、両モードのevidence JSONは同一。入力hash不変、emulator起動0、game binary出力0、RAM/media書込0、新規install/download0。公開対象は自作source、設計、集計、hashのみ。

## 後続native実装前の開始条件訂正

当初計画はwindow開始をmap=1と記したが、完了済host A/Bの両traceでは開始とheader取得時はmap=255、selector=1、state pointer=8019B9C0だった。map=1はwindow終端の状態である。旧条件のsynthetic test通過は自然経路成立の証拠にならないため、native開始guardを255へ訂正し、map1開始拒否と開始→fill→map1終端→再arm拒否を追加した。訂正前buildは未実行のまま保持し、次の候補へ混在させない。詳細は[後続native検証](../index-cache-native/REPORT_ja.md)を参照。
