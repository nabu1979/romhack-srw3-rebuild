# 限定EFFECT索引cacheのnative試作

## 結果

**native A/Bは未成立。速度改善・target load同等性・予約owner安全性を結論にしない。**

control05/06はfirst map-loop＋1 VSyncまで完了した。candidate05の未許可readerを限定監視したcandidate06もframe5477、target window前に停止した。本記録の時点では06以後の追加起動・07作成は行っていない。

candidateでは媒体からの全EXE load、bootstrap、480 word copy、FlushCache呼出し/復帰、元BSS後のhelper保持、heap base/size、初期metadata/guardまで通過した。停止時も予約2,048 B全体は初期化直後と完全一致、global tableはFFFFFFFFだった。これは起動処理の部分検証であり、3 header skip、12 decode/277,353 B、VM/BGM/25 units、gameplay境界のnative比較は未到達である。

## 具体的な停止理由

PC00002708はOpenBIOS割込入口の `lw v0,0(v1)`。直前にCP0 Cause/EPCを取得し、EPCの命令をCOP2/GTE判定に使った後、復帰PCを保存する。保存RAMの当該codeも固定BIOS ROMと一致した。[固定OpenBIOS vectors.s](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/vectors.s)

実命令は4 B readである。runtime logの「Read::2048」は登録breakpointの範囲表示で、2,048 Bのguest転送ではない。固定Reduxのdebuggerは実効address/widthをcallbackへ渡す。[固定debug.cc](https://github.com/pcsx-redux/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc)

05では実効address/live EPCが未記録だった。06では実効address＝v1＝EPC＝scope entry、read4 B、期待helper命令、Causeの割込種別、固定BIOS命令列を実確認した。これはentry callback前の割込で、active helperは0だった。

06はその後同じscope entryへ戻ったが、監視した既定BIOS復帰点2900/2988を通らずpending IRQを拒否した。原memory-card/SIO fast-trackは35D8でTCBのresumePCをloadし、35E0/35E4のjr/RFEで戻る。trampoline68 Bは原EXEと、fast tail52 Bは固定BIOS・control06と一致した。保存TCBのresumePC、card counter＋1、buffer pointer＋1もこの経路と整合する。ただしfast return PC自体は06で直接計測していない。[固定cardfasttrack.s](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/sio0/cardfasttrack.s#L161-L174)

OpenBIOSの対応patch detectorは元guest codeの実行を維持する。この結果をRedux HLE最適化による復帰省略とは呼ばない。[固定patch_card_2.c](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/patches/patch_card_2.c#L84-L93)

停止はscopeの最初の命令より前であり、helper自身のABI違反や予約破壊の実証ではない。一方、未観測復帰を自動的に安全扱いして続けてもいない。次の最小修正範囲は、この52 Bの固定tail metadataとsaved-EPC load/jumpの限定監視だけである。

06の保存契約は、helper自身のregister保存＋固定BIOS由来k0変更の個別同定である。BIOSはk0を復帰PCに使うため「割込前後の全GPR不変」とは呼ばない。他GPR/SP/HI/LOは従来条件を維持し、IRQなしではk0不変を要求する。原BIOS expected bytesは非公開manifestだけに格納する。

## 変更範囲と静的検査

- 予約 `[8015D974,8015E174)` の2,048 Bのみ：metadata64 B、helper1,832 B＋padding88 B、guard64 B
- heap起動operand D970→E170。baseとsizeを同時に変更し、上端801F8004を維持
- 元BSS `[8013BE70,8015D970)` は不変（BE70は符号拡張）
- EXE末尾8013C000へcarrier2,048 Bを追加。bootstrap76 Bがhelperをcopyし、実incoming SP/RAを保持してFlushCache→元80054274へ戻る
- global tableへのnative storeは0。jump adapterがwrapper内local s0/t0だけを選ぶ
- mode17/EFFECT189成功headerと限定VM windowだけを対象とし、unknown/reentry/reset/ownerはfail-closed
- host実traceに合わせwindow開始はmap255/selector1。map1開始は負例。旧map1 buildは未実行

独立命令modelは17 tests、860 ABI paths、生成477命令を検査した。通常/-Oで同一。build tests4件、最終observer checks102件も両modeで通過した。同じRedux LuaJIT2.1.1785598229によるcompileと71 host callback casesも通過し、最大54 upvalues、guest cyclesは0→0だった。modelの失効割込みはregister保持を仮定するsynthetic検査で、今回未検証となった実IRQを保証しない。

## 最小媒体変更

BOOTの始点230042を維持し601→602 sectors、61 BのSYSTEM.CNFだけを230643→232455へ移す。root22のBOOT size/SYSTEM LBA両endianを更新。元BOOT最終230642のsubmode89→08、移動先232455は00→89、新最終230643は既存89を保持する。

差分は9 raw sectors、2,334 raw bytes、既存EXE44 bytes＋追加2,048 B。EDC/P/Qを独立実装と照合した。他fileのbytes/LBA、root/path-table layout、volume size、CUE、他tail149 sectors、pregap/audioは保持。tail232604の既存parity不一致も修復しない。

選択sectorはzero payload、形式/parity、ISO allocation、限定参照scan、固定BIOSのdirectory解決と読込を確認した。未割当という理由だけで採用していない。candidateの自然bootで移動後SYSTEM61 Bと全EXEを実確認した。ただし全sceneのowner不在は証明していない。公開はmedia-summary.jsonだけとし、詳細のmedia-evidence.jsonは公開対象外。

## 実行履歴

|試行|結果|
|---|---|
|control01|frame1232。起動SDKにwindow用cached MSFを誤適用。実Setlocをprimaryへ修正|
|control02|frame1272。全DMA単発2,048 Bの仮定が誤り。元SDKのprefix12 B→payload2,048 Bを区別|
|control03|frame2793。非対象XA ReadS/mode C8をdata transactionと誤分類。監視scopeを縮小|
|control04|process起動1、guest観測開始0。LuaJITの60 upvalues制限でcompile停止|
|control05|完了。既存display contractと全control gate通過|
|candidate05|初回native起動。frame5477で上記BIOS readerを拒否。未完了|
|control06|完了。元対照値と全gate一致|
|candidate06|exact readerは通過。元fast IRQ returnの未観測でframe5477停止|

計8 game-trial processes（guest観測開始7）と、別計数のcompiler-only processes4。05のcompiler-only初回はprivate fixture誤記で後段testが止まり、2回目に全42件通過。06はprivate BIOS metadata分離前後で各1回、最終71件通過。既存host A/Bの4起動履歴と今回の全freeze/source/traceは保持した。

control05/06のwindowは16 requests/213 sectors、header4、539 VSync/304,124,422 guest cycles。black-focusは377 VSync/212,690,496 cycles。これは対照値のみでnativeの節約値ではない。

## 検証境界・公開物

全期間の予約CPU/exec/DMA owner検査を維持する。coldboot媒体整合、target windowの実MSF/payload/sector、end-to-end cyclesは別に扱う。非対象DMAは要求長上限の範囲検査に留め、非対象音声streamのsector進行は未検証。全起動の厳密sector/byte節約値は主張しない。未知tail開始は拒否するが、非対象stream継続の全進行を検証したとは呼ばない。

nativeの7境界whole-RAM比較は成立していない。既存host A/BのRAM/stack/音声生成state/入力位相/random・frame差の限界も解消していない。音声・画面captureの存在を同等性や主観評価としない。retail BIOS、実機、reset/reload/save-state、全gameへの保証はない。

公開対象はPUBLIC_SHA256SUMS.jsonのallowlistに限定する。自作source/tests、集約、hash、報告のみ。game image/原bytes、RAM/raw/per-call/per-frame trace、画像/音声、絶対private path/Drive URLは含めない。履歴・runtime検証には非公開入力が必要。入力なしで再実行できる独立modelは `python test_native_cache.py` と `python -O test_native_cache.py`。
