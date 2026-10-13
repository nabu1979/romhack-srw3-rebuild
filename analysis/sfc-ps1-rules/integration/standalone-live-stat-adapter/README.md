# 独立通常戦闘adapter: 新owner再assembly・startup局所host gate

後続の[単体媒体・監視・有限実行結果](native-gate/README.md): 起動搬入は成立したが、未対応GPU→RAM DMAで一戦前に停止した。本書の「実行0」はこのhost検証時点の記録である。

2026-10-13。[単体owner紙上案](../standalone-owner-plan/README.md)を自作codeと有限host試験にした。原版のみを基にする通常戦闘診断であり、title/cacheとの統合や新媒体は作らない。

## 結果

**元関数1540/1652 B・外部820/832 Bを保ったまま元heap先頭へ再assemblyし、以前の797条件を新住所で再実行した。bootstrapは紙上76 Bに対し実寸も76 B。通常/-O各38 tests合格、詳細と集約のvalidationはそれぞれbyte一致。**

- owner [8015D974,8015DCB4)、table 8015DC80。既知固定copy 8015E6ACまで2552 B
- heap base 8015DCB4、size 9A350、end 801F8004。800542C8の計画下位operandは元delay ADDI +4より前の8015DCB0
- 元関数active1540 B＋padding112 B、外部guard/移譲780 B＋table40 B＋padding12 B
- 元[split版](../split-live-stat-adapter/README.md)との差は元関数のbridge J 1wordと、外部table pointerのORI下位4wordのみ。source表、元関数mapping、元fallback312 Bは同一
- EXE/patch/native payloadのファイル出力0、媒体生成0、ゲーム/エミュレータ実行0、原入力write0

新住所のspan hash（padding含む）:
- 元関数1652 B: 7c77648f34915a330c09fa999e98a4c304a7a33f4034014311872a576c1749e3
- 外部832 B: b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c
- layout digest: 12dfe8958b997130c998a51b4b76ad5ccabff977dda543a2cf5ce59b8bd5066c

layout digestの定義は旧splitと同じ。各spanのlittle-endian uint32(start,reserved bytes)とそのspan bytesを順にSHA256へ入れる。bytesは実行中メモリ内だけに置き、成果物にはcode生成元とhashを保存する。

## 新住所で確認した戦闘契約

3つの実Jは8007B8AC→8015D974、8015DC70→8007B8B4、8015DC78→8007B930。いずれもopcode2、delay NOPでRA/SPへ書かない。580命令のmulti-span CFGを再構築し、table/padding/gapへ到達せず、conditional rejectは外部内の近いthunkへ戻ることを確認した。元次helper entry 8007BC0Cは移動せず、元helper順・store ABI、load/branch/HI-LO delayも再検査した。

旧test fixtureをそのまま使い、新しい条件やprofileを加えていない。

- SFC算術224件、negative profile61件。敵L4/GM L2・気力100で325/357
- whole host797件: SFC229、fallback568。既知5caller×100の対象外scalar500件を含む
- helper順/宣言引数、builder read列/GPR（relocated RAを除く）、全store、最終RA/SP/callee-save復帰が一致
- raw level変更負対照: opaque builder内でGM L2→L5としてもpost-builder guardは5を読んでreject。元/候補とも336、SFC core不採用

能力・地形の対応は既存2機体/2pilot/2武器、宇宙、L1〜4のみ。pilot161/169は同一record aliasのままでcampaign個体を選んでいない。weapon改造はSFC base420/350へ反映しない。予測、当否/RNG、元HP/EN/ammo/result writer、特殊、未対応profileの一般化は今回の仕事ではない。

## 76 B bootstrap

[bootstrap.py](bootstrap.py)は既存同型の自作copy手順を参考に、単体の固定19命令を独立生成する。title/cache codeやmetadata hookはimportしない。

1. 新entry8013C000でloaderのSPから24 Bを一時確保し、incoming RAをframe+20へ保存
2. source [8013C080,8013C3C0) の208 wordsをownerへ順番にcopy
3. 元FlushCache stub8010B140をJALで1回呼ぶ
4. incoming RA/SPを復元し、元entry80054274へJ。元clear/stack/heap startupの実行はここでは行わない

GPへの依存は0。copyのLWとSWの間には独立したsource incrementがあり、BNE delayでdestinationを進める。最後の208回目にもincrementし、source/destinationは各半開区間のend、残countは0でFlushCacheへ渡る。RAのLWと最終Jの間にも独立したSP restoreがある。実寸76 Bで128 B枠に52 B残る。

bootstrap SHA256: 52b6d43463d75e19e3085d7e0bd713a3bb3bbe3e4d284668e6e5b23cf0a6a314

局所modelは命令wordをdecodeし、pending load/branchを明示して実行する。実guard832 Bと4種類のsynthetic payload、12組のSP/RA/GP、およびFlushCache caller-saved破壊/引数home領域4word書込みを試した。shim自身のstoreはowner208回＋saved RA 1回だけ。opaque serviceの4storeは別カウントであり、実BIOSの観測ではない。shimは1261命令をretireして元entryへ到達した。

境界sentinel、全read/store順、FlushCache時点の全832 B一致、最後のpointer/count、SP/RA/callee-save/GP復元を確認。短い/長いcopy、load delayを壊す並べ替え、destination delay欠落、RA restore欠落、copyより先にcarrierをclearする負対照はいずれも検出した。

未対応layout/count、非bytes/長さ違い、model対象外SP/RA、未対応opcode、padding fetchはhost側で拒否する。この入力検査は**native shimにあるruntime guardではない**。実loader SP、実BIOSがABIを満たすことやreal cycleの証明にはならない。

## 元startupを保つ計画の照合

[contract_audit.py](contract_audit.py)はhash固定の元EXEをread-onlyで確認する。既知clear/stack-heap/post-heapと16 B FlushCache stubのhashを再照合した。stubがBIOS A0(44h)へdispatchする形も確認したが、BIOS bodyは実行していない。

元clear [8013BE70,8015D970)にはcarrier全体が入る一方、ownerはその終端より4 B後にある。copy→FlushCache→元entryの順が必要である。既知clear範囲を用いたhost上のzero化投影では、先にcopyしたownerを維持しsourceだけを失う。これは原startupのCPU実行との照合ではない。

800542C8の下位operand計算だけをmemory内で算出し、signed16と元ADDI +4を合わせ、heap上端801F8004が保たれることを確認した。元80054308以降は変更しない計画のまま。今回はEXE bufferを編集しておらず、将来の媒体gateで許可site以外が同一であることを改めて検証する必要がある。

## 限界と次のgate

この成果で成立したのは新住所assembly・有限host ABI/算術・自作copy局所modelである。**原CPU/BIOS実行、実loader搬入、cache整合の実効果、owner全phase寿命は未照合。native適用成功ではない。**

helperは従来どおりcallee-save/宣言引数を守るopaque modelであり、元helper body、実HP/資源commitの同値証明ではない。raw変更負対照はbuilder内の1変更だけで、guard読取途中IRQに対するatomic snapshotを保証しない。

ownerの2552 B余裕は既知copyとの算術距離であり、未知CPU/DMA/IRQ/stackアクセス、reset/re-entry、save/load、heap実使用余裕、retail BIOS/実機を保証しない。今後も別名媒体の整合gateと、自然coldbootでの全832 B搬入/不変/CPU・DMA coverageを満たす必要がある。未知アクセスや監視欠落、未対応入力なら停止する。停止中TIM/parser/helper配置/native skip解析は再開・接続しない。

## 再現と保存

PHASE65_REPOに既存repo root、PHASE65_PRIVATEに許可済みinput rootを設定し、このdirectoryで実行:

- python -B -m unittest -v test_source_stats test_candidate test_bootstrap
- python -O -B -m unittest -v test_source_stats test_candidate test_bootstrap
- python -B generate_candidate.py
- python -B host_validation.py --aggregate
- python -O -B host_validation.py --aggregate

test内訳はsource10、adapter13、bootstrap15。[validation.json](validation.json)はper-case行とsource-derived full tableを除いた集約。原binary・個別命令dump・RAM・private URL/pathは公開成果に含めない。全出力はこの有限host単位の新directoryにだけ保存し、既存repo/旧split/inputsの保護387ファイルは前後hash差分0だった。

## 原版transport再照合と監視契約

[原版transport検査](verify_original_transport.py)で、原BIN全hash、埋込BOOT全1230848 B一致、SYSTEM61 B、既存232455のzero padding sectorを再確認した。[集約](transport-evidence.json)は通常/-O一致。最初は通常data-file用validatorがpadding submode0を拒否したため、過去と同じ独立zero-sector EDC/P/Q参照に切り替えて照合した。validator自体は緩めていない。媒体生成は0。

[所有epochと監視coverage](OWNER_OBSERVATION_PLAN.md)はbootstrap entry→固定一戦後mapに限定する。既存CPU全span BPに加えGPU chain/OTC補助が必要で、GPU→RAMとMDEC decode等の未対応modeは失格停止候補。元のcache ready gateを持ち込まず、コピー前から監視を有効にする。これは未実装の条件であり、局所38 testsの成功に含めない。実測は未確認のまま、最小observer正負testと別名媒体整合を次gateとする。
