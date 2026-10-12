# □skip native搬入・所有権の限定比較

2026-10-12 UTC。read-only source/既存trace検査と自作算術model。媒体生成・新game実行・host RAM注入・外部writeなし。

## 結論

**次の小fixtureへ渡せる最小契約は「新しい小PS-X EXE wrapper＋別aux、原BOOT/carrierを保持、成功時だけheap上端とskip hooksを公開」である。まだ実装・採用・安全認定した案ではない。**

最新の縮小候補は具体assemblyで得たcode3908 B＋state64 B、16 B丸め3984 B。ここではそのassembly/modelを再評価せず、搬入上はCD転送を含む4096 Bを専用ownerとして数える。旧5680 B案も比較に残した。

- 現heap-headの最大928 Bにはどちらも入らない。
- BIOS malloc API自体は存在する。しかしgameの固定bufferを避けるallocation ownerの証拠にはならない。fresh OpenBIOS allocationは既知battle固定copyと衝突する。
- heap尾を3984/4096 Bだけ削る案も、既存mapのstack temporaryと衝突する。
- **8192 Bだけheap上端を下げ、下端4096 Bだけをhelper ownerにする案**は、ここで確定した既存writerを避ける。未知writer、実stack high-water、IRQはまだ証明していない。
- tail149 sectors、root directory残652 Bには小wrapper＋auxを追加する容量がある。元fileのLBA移動、EXE延長、一般re-layoutは不要。新extentの全owner排除、媒体生成・自然bootは次段階。

## 1. allocatorを使う案

固定nugget commit `7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30` のA0 tableで、33=malloc、34=free、37=calloc、38=realloc、39=InitHeapを確認。A0 handlerはt1×4でtableを引く。stub不存在とAPI不存在を混同しない。

原/統合EXEのcanonical stub scanでは、この集合に属するものは8010B130のInitHeapだけ。認識した直接callerは80054300の一つ。t1=33/34/38の他候補はB0のfile/misc stubであり、A0 allocatorではなかった。近接定数によるvector構築も追加読取し、別malloc/free接続は同定しなかった。非標準・table経由・computed callerの不存在、全sceneのheap reset不存在までは証明していない。

OpenBIOS alloc.cはretail BIOSとは別allocatorであると明記されている。同版は8 B alignment/headerを使う。現base8015E304をInitHeapへ渡した直後、まだ他allocationがないという条件なら、最初の3984 B mallocの返却範囲は `[8015E310,8015F2A0)`、旧5680 Bなら `[8015E310,8015F940)`。いずれも原固定copy `[8015E6AC,801606AC)` と重なる。実ゲームでmallocを呼んで観測した結果ではない。

したがって「正規malloc成功だから安全」は採らない。battle lifetimeだけのalloc/freeにも、resident dispatcher、free前の新規受付停止・active終了、generation、再InitHeapによる全allocation失効、同address再利用のABA対策が別途必要。今回はそのAPI/ownerを作る方向へ拡大しない。

## 2. heap尾とstackの具体的な反例

既存title-to-map traceのmap_init entry SPは801FFF80。原map frameは0xC60 B、80086BD8/C0C/C40は800788D8を直接呼ぶ。後者は0x8028 B frameを取り、`sp+16`から0x8000 Bをmemsetする。これらのsource spanは統合EXEでも原版と同じ。

- sourceから計算したnested SP: 801F72F8
- sourceから計算したmap temporary書込範囲: `[801F7308,801FF308)`
- 既存trace全体で実際に観測した最小main-region SP: 801F72F8

二つのSP値は一致するが、source boundと観測値は別証拠である。未hookのcallee、別scene、IRQの最下端を確定した意味ではない。従来のcache保持期間だけの最小SP801F7F28より後のmap場面まで、同じ保存済みtraceを調べた。

- 尾3984 B owner `[801F7074,801F8004)` はtemporaryと3324 B衝突。
- 尾4096 B除外＋3984 B使用も3212 B衝突。
- 尾8192 B除外＋旧5680 B使用は812 B衝突。
- 尾8192 B除外＋3984 B使用 `[801F6004,801F6F94)` はこのtemporaryと非重複。
- 実CD転送を含め4096 B owner `[801F6004,801F7004)` とすると、既存観測SPまで756 B、既知temporaryまで772 B。これを安全余裕の保証値とはしない。

候補のheapはbase8015E304を維持、size99D00→97D00、end801F8004→801F6004。startupのstack-reserve operand80124408を8000→A000とする算術で成立する。実SPは動かさない。除外した上側4096 Bはstack側の隔離幅であり、新helperのzero guardや所有codeに数えない。

ここでのendは引数の和。固定OpenBIOS `user_initheap` はheadを8 B切上げ、block sizeを `ALIGN_TO(size-8)` にする。従って実head8015E308＋97CF8=**実free-block end801F6000**となり、aux開始801F6004より4 B手前。この4 Bを追加codeへ数えない。retail allocatorの内部終端を同一とする証拠はない。

## 3. 媒体とloader比較

現BOOTはLBA230042、602 sectors、次はZ_SMAPで延長不可。現SYSTEMは232455。root sector22の24 recordsは1396 B、残652 B。短い `WRAP.EXE;1` と `SKIP.BIN;1` は各44 Bの標準ISO recordにでき、OpenBIOSの40-entry/1-sector root探索の容量内に収まる。既存record内容/LBAを保持し、名前順で挿入するためのrecord位置変更は別の限定diff契約にする。

具体的な**容量上限案**:

- wrapper: PS-X EXE header2048＋text4096=3 sectors
- aux:4096 B=2 sectors
- 候補extent `[232456,232461)` の5 sectors。原file LBA、CUE、track境界、PVD volume、path tables、directory extentは動かさない
- SYSTEMのBOOT filenameのみ新wrapperへ変更。STACK/TASK/EVENTは保持。短い名前で本文長が変わる場合は同一sector内のfile sizeを両endian更新する

選定5 sectorsの現在のpayload/subheaderはzeroで、前のmedia auditが見た末尾候補内。これは「ISO未割当だからfree」の主張ではない。新用途のowner宣言、直接LBA reader検査と局所cold-boot監視、EDC/P/Q生成・他sector不変監査が必要。既存parity例外232604は触れない。

### 避ける経路

- title400 carrierをloaderに転用するとtitleをauxへ移す必要があり、aux失敗時に既存title機能を保持しにくい。wrapper案なら現title400/cache1920/boot128を保持できる。
- 800543A0 readerの下位にはBREAK I/O veneerがあり、BIOS CD readerとして使わない。先行口頭報告でのBIOS reader分類は訂正した。
- 本物のB0 file stubsは8010B280/290/2A0/2C0にあるが、原BOOT読込み前には未ロード。wrapperは自分の小B0:32 open、34 read、36 close stubを持つ。新CD engineは作らない。
- A0:42 Loadはheader readを調べる一方、本文read戻り値を無視して成功を返す。返却1だけをcode公開根拠にできない。
- A0:51 LoadExecはload/exec間のpatch地点がなく、失敗時のBOOT再実行は新wrapperへ戻り得る。今回は使わない。
- A0:43 Exec単体は正常な代替だが、保存header構造とreturn先をgameが再利用する一時領域へ置いたままにはできない。永久return stub/contextの追加、または異常return停止契約が必要。最小fixtureは下記の直接handoffを先に検査できる。

## 4. 初期値と直接handoffの根拠

原EXE: PC80054274、GP0、text `[80010000,8013C000)`、header SP801FFFF0、stack_size0、header BSS addr/size0。

統合EXE: PC8013C000、GP0、text `[80010000,8013C800)`、header SP801FFFF0、stack_size0、header BSS addr/size0。

固定OpenBIOS mainはSYSTEM.CNFのSTACK=801FFF00をheaderへ上書きし、argc=1/argv=NULLでExecする。ExecはGPをheader値へ設定し、SP/FPをstack設定へ置き、a0/a1へargc/argvを渡し、jalrでBIOS内return RAを作る。headerの801FFFF0を実entry SPとして仮定しない。

既存統合bootstrapはincoming SP/RAを保存復元し、cache/titleをcopy、FlushCache、元entry80054274へjumpする。元entryはBSS `[8013BE70,8015D970)` をclearして、自らSP=80200000、FP=SP、GP=8013BCF0を設定し、InitHeap後mainへJALする。元entry/既存bootstrapはincoming argc/argvをconsumerへ渡さないが、wrapperはそれを変更する理由にせず実entry値を保存復元する。

直接handoffでは**実incoming SP/RA/GP、a0/a1、callee-saved s0..s8**を維持する。wrapperから原entryへJALしてreturn先を一時codeへ向けない。FlushCache後、wrapper frameを完全解放して保存contextを戻し、8013C000へjumpする。原startupのmain後は8005431CのBREAKで、通常のreturn経路はない。異常なmain帰還/entry帰還はfixture/runtime失敗として停止対象にし、一時wrapperへ復帰して処理を続ける設計にはしない。

これは指定source/統合entryへの契約であり、任意のEXEやretail BIOS全般のhandoff保証ではない。

**IRQ条件を省略しない。** 固定mainのgameMainThunkはenterCriticalSection後にExecする。一方、BIOS CD helperはDNE/ERR eventをwaitするため、wrapperはincoming critical-stateを保存し、BIOS I/O中はそのevent処理が進む状態へ既存APIで移し、patch公開/元entry前に実entry状態へ戻す必要がある。無条件にentryのIRQ-disabled状態で読込を始める案ではない。遷移方法は小fixture/局所実測で検証する。CD helperの一部errorはsyscall_exception経由で返らないため、下記fallbackはAPIが返した失敗/short read/内容不一致の扱いであり、BIOS例外からの独自回復を追加しない。

## 5. 最小のphase owner・公開順

住所は静的fixture用候補。実loaderをassembleする前の容量上限であり、空きRAM認定ではない。

1. **temporary wrapper text `[801E8000,801E9000)`**。新EXE headerでBIOSへ明示ロードさせる。前半2048 Bがwrapper/code/data budget、後半 `[801E8800,801E9000)` は原BOOT header scratch。BIOSの初回user-memory clearはwrapper読込みより前。元text/BSS、既存cache/title、aux、起動期stack境界と非重複。
2. **bootstrap stack検証境界 `[801F8000,80200000)`**。実incoming SPを使い、新wrapper自身のframe上限を別途assemblyで固定する。BIOS内nested frameが境界を破らないことは未実測。恒久的なgame stack下端とは扱わない。
3. **permanent helper owner `[801F6004,801F7004)` 4096 B**。aux転送paddingも全て含む。code3908＋state64＋padding124 Bの所有を明記する。意味不明なgapに別ownerを作らない。
4. helper successならheapを8192 B縮小。一時wrapperは原entryへの引渡し後、一切参照/実行しない。以後は元game heap/scene ownerへ譲る。helper failureならheap縮小もskip hookも公開せず、部分aux bytesは未参照のまま元gameへ譲る。

順序:

1. 原BOOTをB0でopen。headerをexact2048 B読み、PC/GP/text/BSS/stack fieldsと想定長を検査。
2. 同fdのbodyを元addressへexact12C800 B読み、close。負値、short read、範囲異常は未完成BOOTを実行しない。
3. auxを別fdでexact4096 B読み、常にclose。version、code/data layout、固定build identity、entry range、転送完了を検証。検証方法とloader命令数は次fixtureで決める。
4. aux失敗で原BOOTが完全なら、元heap/skip5hookを未変更のままentry contextを復元して現BOOTを起動する。既存title/cache code/carrierは無変更。**原BOOT自体のread失敗はこのfallbackに含めず、未完成codeを実行しない。** BIOS failure-return後のDMA完了/idleも受入条件。
5. successではrequest/phase/prefix/token/readyを0へ初期化し、build/version/canaryを設定する。全patch対象の元wordを先に照合してから、heap operandと5hookを一括の公開段階で更新。途中にgame consumerを走らせない。
6. code/state/copy/patch完了後にFlushCache。incoming contextを戻して8013C000へ渡す。既存cache/title copy→FlushCache→原BSS clear→InitHeap→既存cache初期化の順を維持する。

再InitHeap、VM root再初期化、fixture外sceneへの遷移では、pendingを先に失効し、generation/occurrenceを新しくし、同じpointerだけで要求を復活させない。第二のInitHeapは検出するだけで安全と扱わない。heap limitが同じでもcode保持とtoken初期化は別である。旧build snapshot/native state巻戻しを自動検知できる保証もなく、snapshot互換性は別条件。

## 6. 次fixture/局所実測の受入条件

- 小自作fixture: exact read、-1/0/short read、close、原BOOT未完成の実行拒否、aux失敗のheap/5hook未公開、元word不一致、公開前失敗、FlushCacheとentry register/stack復元を検査。
- native loader assembly後: temporary前半2048/stack frame budget、MIPS-I delay slots、callee ABI、critical-section状態・BIOS read完了、partial publicationがないことを検査。
- 自然bootはcoldboot→既存opening/title/map→対象最終確認→戦闘→cleanup/map復帰の一本に限定。helper4096 Bの全CPU/DMA read/write/exec、temporary引渡し後の参照0、全transfer/copy hash、旧carrier保持を監視。
- main/IRQの最小SPと128 B adapter内nested stackを記録する。既存756 B間隔を保証としない。helper ownerへ一つでも未承認write/execがあれば不合格。
- 元○/unsupportedは要求0、loader失敗時はskip hook未公開。消費前admissionと原consumer開始後の二重fallback禁止は既存skip契約を維持。
- 全heap・全scene監視、実機/全BIOS互換性、任意snapshot対応へ拡大しない。

## 検証・成果物

`inspect_loading.py` はPython標準libraryのみ。通常/-Oでmodel7件合格、両evidence JSONはbyte一致。19 source gates、原/統合6 source spans、固定upstream blob、既存trace、root metadataと5候補sectorを読む。whole-disc hash再計算/新parity生成/loader assemblyは行っていない。元入力不変。

成果物は本文、自作inspect script、集約JSON。固定upstream C/assembly sourceはMIT noticeを保ってprivateに置き、読むだけで実行していない。原game/BIOS binary、raw trace、画像、snapshotは成果物へ複製していない。

一次source:

- [A0/B0 tableとABI](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/handlers.c)
- [OpenBIOS allocator](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/alloc.c)
- [Load/LoadExec](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/psxexe.c)
- [Exec register/BSS/stack semantics](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/psxexec.s)
- [Cold bootとSYSTEM stack](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/main/main.c)

再生成: `inspect_loading.py --test` は元入力不要の7算術model。実sourceの検査は `--base` にprivate検証root、`--upstream` に固定upstream source directoryを渡す。既存EXE・統合媒体・traceは集約JSONのhashで固定され、repoには含まれない。公開repoだけで実入力検査が完了したとはしない。具体helperの[容量検査](../native-plan/budget/REPORT_ja.md)は別に元入力なしで再現できる。
