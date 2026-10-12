# □skip reduced-v2候補媒体 build-02

2026-10-12 UTC。別候補build-02の生成と静的監査を完了。この媒体工程ではgame／emulatorを起動せず、外部write、新規tool導入、saveへのアクセスも行っていない。

## 成果物と保持

- candidate BIN: 579,191,760 B、SHA256 `ec08e5a826a16582c7faa33c8dbeb55bd4cfa763376c5790aa4fdf144ada9ada`
- WRAP.EXE: 6,144 B、SHA256 `b290fd7faee11de08eedaa6c4bfaa5bf2e04e5cf9135cf9465dcb4d5633fff7b`
- SKIP.BIN: 4,096 B、SHA256 `9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf`
- CUE: 128 B、元とbyte一致、SHA256 `461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0`
- private manifest SHA256: `42a26a707c332a5224f8d541dcaa146e36fbfe4c131e1e1496d33a1c2afd0d43`

既存full候補build-01とその全file、凍結builder/test/report/evidence/hash表、元full loader、reduced-v1 loaderは固定hashで不変を確認した。v1媒体は生成していない。公開対象は新しい自作source/diff/test、本文、集約evidenceのみ。mediaと全contractはprivateに保持する。

## source派生

凍結 `build_media.py` を変更せず、別名 `build_reduced_media.py` を作成した。差分は `builder-reduced-source.diff`。

変更点:

- 使用generatorを別保存のreduced-v2に固定。SHA256 `f104d2e9f1f9f14043b2f3eb92580d4e023e8affcceea7ca168d88620115400d`
- `guard_mode='reduced'` を明示。元full defaultも同contractから生成し、既存full wrapperと全byte一致するSHAを確認
- 新previewのSHA／1,244 B／publication labelを固定し、earlyとpublication前の二つのpreimage比較branchが実生成命令上で診断停止へ向くことを確認
- 正常targetでhelper open/read/CRCだけが失敗した経路は、元targetへのcontext復元handoffを維持。close失敗等の従来diagnostic-stopをfallbackへ広げない
- 元full成果物の前後hash保護、full候補との全sector比較、変更範囲／runtime制限の明示を追加

v2 wrapper code/dataはfullの1,200→1,244 B。body CRC呼出し／比較40 Bを除き、early gate84 Bを追加し、publication前gateの不一致先を変更した。address再配置を含むWRAP全fileの実差分は756 bytesであり、単純な40 B削除ではない。EXE全長6,144 B、text4,096 B、header scratch2,048 B、wrapper frame80 Bは同一。

## exact媒体差分

基底統合媒体との差分は前候補と同じ7 sectors: LBA22、232455、232456..232460。他246,248 raw sectorsはbyte一致。

full build-01との差分は、WRAP.EXEの3-sector extentのうちcodeを含むLBA232457の一つだけ。他246,254 raw sectorsはbyte一致。wrapper headerとscratch、root、SYSTEM、coreはfull候補と同一。

rootは既存record bytesと相互順序を保持し、SYSTEM長fieldだけを変更して新record二つを挿入。使用1,484 B／26 records。SYSTEMはBOOT filenameだけ変更して58 B、TCB／EVENT／STACK不変。PVD、path tables、既存全file LBA、track境界、CUE、例外232604は保持。

候補上の元BOOT SHA256は `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`。元BOOTと既存intro／frame／title／cacheを媒体上で変更していない。

## 検証

- 媒体synthetic28 testsが通常／Python -Oで合格。元24 testを凍結sourceから再利用し、reduced mode／full default互換／両preimage停止branch／helper失敗handoff等の検査を追加
- read-only dry-runが通常／-Oで一致。生成後の別-O全読戻しも通常結果と一致
- 全ISO ownerとの新extent非重複、追加5 sectorsのzero payload/subheaderと元parityを生成直前に再確認
- 変更7 sectorsは固定patcherによるEDC/P/Q生成後、独立bitwise CRC／長除算P/Qと一致。読戻し時も確認
- 独立二つのISO parserが元25／候補27 entriesで一致。既存全extentのraw hashとpayload projectionはSYSTEM以外すべて不変。XA/audio等ではraw-sector不変を根拠とする
- BOOT／WRAP／SKIP全fileと全discをSHA読戻し。fullとの比較も全disc streamで行い、唯一の変更LBA232457を確定
- fresh output／--execute必須。既存output再利用と実行flag欠落を拒否。元媒体、旧候補、凍結sourceはいずれも不変

再現は `python -B battle-skip/native-build/media/public/test_reduced_media.py` と `python -B battle-skip/native-build/media/public/build_reduced_media.py`。後者はdry-run。生成には `--execute --output <media/private直下の新規directory>` が必要で、build-02を上書きしない。

## 制限と次のruntime前提

runtimeでは全body CRCを行わない。hook対象以外のbody破損を網羅検出しないという制限を明示的に受け入れ、完全body/媒体SHAは生成時検証へ置く。header CRC、header/body/helper exact read count、helper CRC、全11wordのearly/公開前gate、init/IRQ/context/FlushCacheは維持。CRCは悪意ある改変のauthenticity保証ではない。

省略するfull body CRCは88,621,063 generated instructions。時間の比較は別cold-boot測定の結果を使い、この媒体工程だけから起動時間短縮を実測済みとは言わない。

次はcold bootでread/DMA idle、二gate、11 patch、helper転送/init hash、IRQ/context/SPを確認する。その後のopening/title/map・□skip・cleanupでは、helperのCPU/DMA owner、code/padding不変、state正当write、InitHeap上端、main/IRQ/BIOS/original-callee nested stackを別途監視する。

旧reportの「wrapper引渡し後は一切参照0」は、正確には「引渡し後のwrapper code/controlへの依存・実行0」。解放された同addressへの正当なgame heap再利用は別ownerとして扱い、一律に不正参照としない。

媒体build合格はRAM lifetime、未知直接LBA reader不存在、全scene／実機／全BIOS／snapshot互換、戦闘動作の合格を意味しない。
