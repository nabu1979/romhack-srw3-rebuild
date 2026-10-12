# 限定EFFECT索引cacheのnative A/B

## 結果

**同じ媒体条件・入力・停止点の限定native A/Bは通過した。load windowは実native処理込みで48 VSync短縮、header読込は4→1。全game安全性や全RAM同一の証明ではない。**

|測定|control07|candidate07|短縮|
|---|---:|---:|---:|
|load window|539 VSync|491 VSync|48 VSync / 27,091,986 guest cycles|
|black-focusまで|377 VSync|329 VSync|48 VSync / 27,087,720 cycles|
|focus後sound待ち|162 VSync|162 VSync|4,266 cycles、VSync差0|
|window読込|16 requests / 213 sectors|13 / 210|3 requests / 3 sectors|
|coldboot→最初のmap-loop＋1 VSync|12,284 VSync|12,204 VSync|80 VSync / 45,151,839 cycles|

coldboot総差には固定frame入力の到着位相と後続待ちを含む。80 VSync全部をloaderだけの効果とはしない。host wall timeは観測/audio出力を含み、性能指標には使わない。値は固定Reduxのguest cyclesで、実機速度の保証ではない。

12 decode・277,353 Bは全byte一致。削除した3 header以外のpayload要求、VM/sound/BGM順序、25 units、4境界各7,656 Bのgameplay領域が一致した。global tableへの書込とhost cache/code/data書込は0。表示側の既存geometry6 Bとfade44 word操作/80 changed-byte操作は両run同一で別計数する。

## 起動・native処理の費用

candidateはSYSTEM移設とBOOT追加1 sectorも含む自然coldbootである。元EXE entry到達は対照より607,939 cycles遅い。全BOOT payload完了は564,430 cycles遅く、元entryまでの残差43,509 cyclesにはbootstrap14,559 cyclesを含む。これらは実境界差で、個別CD動作の一定費用への分解ではない。

- bootstrap→元entry：14,559 cycles（copy6,720、FlushCache7,815を含む）
- post-heap init：426 cycles
- scope：14,945 calls / 866,884 inclusive cycles
- async adapter：27 calls / 2,666 cycles、sync：15 / 984
- fill hook：15 calls / 1,845 cycles
- 最大追加stack：fill48 B、他24 B

これらの処理を実際に実行した総時間で上記差を測った。inclusive call countersを単純加算してend-to-end差の代用にはしない。

## 実装と媒体の限定

予約は `[8015D974,8015E174)` の2,048 Bのみ：metadata64 B、helper1,832 B＋padding88 B、guard64 B。heap operand D970→E170でbase/sizeを同時変更し上端801F8004を維持。元BSS `[8013BE70,8015D970)` は不変（BE70は符号拡張）。

EXE末尾8013C000へcarrier2,048 Bを追加。bootstrap76 Bが480 wordをcopyし、実incoming SP/RAを保持してFlushCache→元80054274へ戻る。global tableを書かず、wrapper内local s0/t0だけを選択する。mode17/EFFECT189成功headerと限定VM windowだけを対象とし、unknown/reentry/reset/ownerはfail-closed。window開始は実host traceに合わせmap255/selector1、map1開始は負例とした。

BOOT始点230042を維持し601→602 sectors。SYSTEM.CNF61 Bだけを230643→232455へ移し、root22のBOOT size/SYSTEM LBA両endianを更新。元BOOT最終230642のsubmode89→08、移動先232455は00→89、新最終230643は既存89を保持する。

差分は9 raw sectors、2,334 raw bytes、既存EXE44 bytes＋追加2,048 B。EDC/P/Qは独立実装で照合。他file bytes/LBA、root/path-table layout、volume size、CUE、他tail149 sectors、pregap/audioを保持し、tail232604の既存parity不一致も修復しない。

選択sectorはzero payload、形式/parity、ISO allocation、限定参照scan、固定BIOSのdirectory解決を確認した。未割当だけを根拠にしていない。candidateの自然bootで移動後SYSTEM61 Bと全EXE、copy/FlushCache/BSS保持、実heap引数を検証した。ただし全sceneのowner不在は証明していない。公開媒体集約はmedia-summary.jsonのみ。

## owner・割込の観測範囲

全期間の予約2,048 B CPU/read/write/execとDMA範囲検査を維持した。helper/padding/guardとglobal tableは規定どおり保持され、window終了でstate2/valid0になった。

BIOSは割込時にEPC命令を4 B読む。従来logの「Read::2048」は登録breakpoint範囲であり、2,048 Bの転送ではなかった。固定BIOS列、実効address＝v1＝EPC、alignment、helper命令域と期待wordを照合し、metadata/padding/guard読取を拒否した。[vectors.s](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/vectors.s)、[Redux debug.cc](https://github.com/pcsx-redux/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc)

元memory-card/SIO fast IRQは既定のreturnFromExceptionを通らず、別tailでTCBからEPCをloadしてjr/RFEする。trampoline68 Bは原EXEと、tail52 Bは固定BIOS/controlと一致。expected BIOS bytesは非公開manifestだけに置いた。[cardfasttrack.s](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/sio0/cardfasttrack.s#L161-L174)、[guest patch detector](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/patches/patch_card_2.c#L84-L93)

**実観測32件は全てhelper入口callback前・active0。card_fast return32、normal return0、active helperへのk0更新0。実helper内部IRQを通過確認したとは主張しない。**

保存契約はhelper自身のregister保存＋固定BIOS由来k0変更の個別同定である。BIOSはk0を復帰PCに使うため「割込前後の全GPR不変」とは呼ばない。他GPR/SP/HI/LOは従来条件を維持し、IRQなしではk0不変を要求する。active helper/default return対応のコード・host testと、今回の実行coverageを区別する。

## 未解消の差

whole RAMは7境界で1,963〜2,877 B異なる。native code/metadata、stack、heap/other未分類を含む差を消したり安全扱いしたりしていない。gameplay領域の一致は別の限定確認であり、whole-RAM同等性ではない。所有者の追加分類も、それだけで安全性の免除にはならない。

固定coarse分類には、RAM末端ちょうどのexclusive endをmaskして24 B stack ownerが空区間になるlabel誤りがある。差分は旧stack categoryに保持され総数は不変。元analyzer/比較結果を保持し、独立RAM分類報告で境界と分類遷移を訂正する。

coldboot媒体整合、target windowの実MSF/payload/sector、end-to-end cyclesは別に扱う。非対象DMAは要求長上限の範囲検査に留め、非対象音声streamのsector進行は未検証。全起動の厳密sector/byte節約値を主張しない。観測SDK要求/Setloc開始に未知tailはないが、非対象stream継続の全進行まで検証したとは呼ばない。

audio PCMと画面captureは存在するが、sample-exact/主観的同等性は未証明。入力位相、random/frame、音声生成state、stack等の限界も保持する。retail BIOS、実機、reset/reload/save-state、全gameへの保証はない。

## 検査と保存履歴

独立model17 tests、860 ABI paths、生成477命令、build4 tests。最終observer113 checksは通常/-Oで同一。固定LuaJIT2.1.1785598229の82 host casesも通過、最大54 upvalues。比較analyzerも通常/-Oで全文一致した。synthetic割込modelの仮定を実IRQ一般の証明には使わない。

|試行|結果|
|---|---|
|control01|frame1232。起動SDKへのcached MSF誤適用を実Setloc primaryへ訂正|
|control02|frame1272。SDK prefix12 B→payload2,048 Bの監視を訂正|
|control03|frame2793。非対象XAをdataと誤分類した監視scopeを縮小|
|control04|process1/guest観測0。LuaJIT60 upvalues制限でcompile停止|
|control05/06|完了。対照値は一致|
|candidate05|frame5477。未許可BIOS readerで停止|
|candidate06|同frame。exact reader通過、未観測fast returnを拒否|
|control07/candidate07|同条件の限定A/Bを完了|

計10 game-trial processes（guest観測開始9）。compiler-onlyは別計数5 processes、全てguest cycles0→0。05初回compilerのprivate fixture誤記も保持し、修正後に再検査した。既存host A/Bの4起動履歴と今回の全freeze/source/traceを保持する。native helper/mediaはbuild02から変えていない。

公開はPUBLIC_SHA256SUMS.jsonのallowlistに限定する。自作source/tests、集約、hash、報告のみ。game/BIOS原bytes、image、RAM/raw/per-call/per-frame trace、画像/音声、絶対private path/Drive URLを含めない。runtime再現には非公開入力が必要。入力なしの独立modelは `python test_native_cache.py` と `python -O test_native_cache.py` で実行できる。
