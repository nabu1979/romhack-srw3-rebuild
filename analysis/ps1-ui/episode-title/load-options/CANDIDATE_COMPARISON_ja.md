# 第1話の長い読込：標準PS1内での候補比較

## 結論

改善対象は固定の演出waitではなく、複数資産の読込・展開・初期化である。現時点では、**archive索引の再読を小さいcacheで避ける案、必要資産の読込配置を近づける案、寿命を限定した先読み**が比較に値する。いずれも実際の短縮は未測定であり、採用決定ではない。

まず既存loaderを変更せず、索引／payloadの要求ごとに「要求開始・最初のsector・最後のsector・完了handshake・展開前後・GPU転送完了」を観測する。この1回の基準観測で次に比較する候補を選ぶ。時間配分の不明な6.37秒から短縮秒数を推定しない。

SA-1など別機種の追加演算器を完成物の必須条件にはしない。PS1の標準main RAM 2MB、graphics memory 8Mbit、2倍速CD-ROM内で成立する案を扱う。これはSony発表の仕様と整合する。[Sony PS one発表・p.2](https://www.appelsiini.net/keitai-l/ps/PS1_press_release.pdf)

## 既存証拠と今回の追加読取

長い完全黒は既存動画で6.37秒。80/00初期化・EFFECT189が約0.64秒、90/01・P_KOM全体が約0.67秒、7A/81/7Bの資産準備が約2.85秒、MAP0→BANK9が約1.81秒、その他が約0.40秒。これらは2VSync標本に基づく画面保持／VM状態区間で、CD、CPU、GPUの排他的な時間内訳ではない。

- 同期readは80058724系から下位80100C10/80100DACへ進む。80125984の残sector数と80125994のhandshakeを扱う。
- 80150D54/80150D50は別の非同期管理状態であり、0/2でも同期readは発生し得る。
- EFFECT、P_KOM、MAP、BANKは異なる入力。MAP headerがBANK indexを決め、複数consumerが801C0000／801D0000の作業域を使う。順序を単純に入れ替えたり、待ちを外したりする根拠はない。
- 原EXEと既存観測consumerの同一性は既存の8範囲検査に基づく。詳細は既存のblack-wait-control報告とevidenceを参照する。

原discのMode2 Form1 user dataと原EXEのloader式から、次を追加で確認した。これは**静的に計算した読込範囲で、実行時の要求回数ではない**。

| 対象 | file内record先頭／論理bytes | payload先頭LBA／sector内offset | payload要求sector数 | 索引未保持時の追加索引sector数 |
|---|---:|---:|---:|---:|
| EFFECT.BIN index189 | 2442785／7928 | 213948／1569 | 5 | 1 |
| P_KOM.PAC全体 | 0／27939 | 229752／0 | 14 | 該当なし |
| 3_MAP.BIN index0 | 888／1498 | 156448／888 | 2 | 1 |
| 3_BANK.BIN index9 | 282407／28514 | 156192／1831 | 15 | 1 |

payload sector数は `ceil((sector内offset + 論理bytes) / 2048)`。archiveの通常strideは8、索引未保持時のprefix読込は `ceil((index + 2) * 8 / 2048)`。file先頭LBAだけでpayloadの移動距離を計算してはいけない。表に含まれない非同期資産、directory探索、retryや先行音声アクセスもあり、全read列を代表しない。

## 候補の比較

| 候補 | 成立すれば減らせるもの | 現時点の根拠 | RAM／VRAMと寿命・順序リスク | 最初の選別条件 |
|---|---|---|---|---|
| 1. archive索引metadataの保持 | 索引を取得するためのread開始・seek・sector転送 | 80058FE8はfile別索引pointerが-1なら、800589A8/800589B4で索引を読み、80058B34/80058B40でpayloadを読む経路を持つ | 小さいmetadataでも所有領域が必要。1sectorだけを無条件に全索引pointerへ設定すると、後の大きいindexで範囲外参照する。部分cacheはfile/index/range guardと元経路へのfallback必須。全cacheは索引総size、全consumer、寿命、aliasを確認 | 対象呼出時のpointerとheader/payload二段readの実発生。索引readがcritical pathに入ること |
| 2. 必要recordを近接配置、連続readをまとめる | 離れた位置への移動・複数read開始 | 代表payloadは別LBA。MAP→BANKも別file。MAP0は索引sectorとpayload先頭sectorが同じ | 単なる近接配置なら常駐RAM追加を抑えられる余地。まとめ読込は未消費payloadを保持する領域が増える。ISO metadata、archive相対offset、raw-sector EDC/ECC、他の直接LBA参照、音声trackを壊さないこと | 実read順、直前LBA、要求sector数、開始からfirst-sectorまで。実機での配置効果を別検証 |
| 3. ブリーフィング中などの限定prefetch | 黒画面中のcritical-path readを前へ移す | 次に使う資産の一部は特定できる。MAP→BANKはheader依存 | 転送量自体が減るとは限らない。801C0000／801D0000へ早期上書きすると表示中の資産や作業を壊す。別buffer、ready/version flag、未完了fallbackが必要。CDを音声等と競合させない。展開/GPU uploadまで前倒しすると表示中VRAMを壊す可能性 | assetが確定する最早点、最後の旧owner、CD/CPUの空き時間、first-useまでの余裕 |
| 4. 既読payloadまたは展開後assetのcache | 同一資産のread、またはread＋展開 | 今回の主要4読込は相互に別入力で、冗長reloadの実証はない | compressed cacheは展開が残り、decoded cacheはRAMを多く使う。file/indexだけでは世代・変換状態を保証しない。VRAM residentとRAM residentも別。境界でinvalid化が必要 | 同一内容・同一consumer契約の再要求、間の全writer、最後の利用時点、cache hit率を確認 |
| 5. 展開routineや表現の改善 | CPUでの展開・整形時間 | 80054538系の既存LZ decoderがある。原入力を独立decoderで確認可能 | raw化するとdisc転送とRAM peakが増える。強い圧縮は展開CPUが増え得る。MIPS最適化はload/branch delay、重複copy、unaligned input、出力境界を維持。作業bufferの二重化も予算化 | 展開のexclusive時間、入出力bytes、CPUがCD/GPUと重なる範囲。転送量の増減と比較 |
| 6. 展開と次のreadを重ねるpipeline | 直列だったCPU処理とCD処理の重複可能部分 | 現行には同期／非同期両経路があるが、この同期consumerがそのまま並列安全という証拠はない | 最低でも同時live input/outputとDMA先の衝突を解く必要。MAP→BANK依存、global reader state、callback、GPU queue、error/retryを壊しやすい | 1〜5の境界観測後、独立な仕事と明示的buffer所有権が見つかった場合のみ |

順位は短縮効果の予測ではなく、追加の複雑さを抑えて調べる順序である。索引保持は1sector程度の小さい入口を持つ一方、安全性も効果も未確認。

### 索引cacheで特に確認する点

索引pointer tableは8011D0B8。file0/1/17は原EXEでも既存title-return RAMでも-1だった。ただし、呼出中の値を動的に取得した証拠ではないため、「今回3回の索引readが確実にあった」とは主張しない。

EFFECT189、MAP0、BANK9の各対象索引は先頭1sector内にある。3つのprefixを丸ごと別保持する素朴な案なら6KiBのpayload領域になるが、その領域が空いているという意味ではない。metadata管理分・alignment・他indexの要求を別に扱う。対象外indexにもそのまま既存pointerを使わせる実装は避ける。

MAP0の最初のpayload sectorは索引sectorと重なる。既読sectorを再利用する案も考えられるが、残りsectorのreadと論理recordのshift/copy契約を保つ変更が必要。これは今回のread-only調査では実装しない。

### 展開についての限定的な追加発見

既存独立decoderの同一hash版で、原入力をメモリ内で展開し、長さとhashだけを確認した。

| stream | compressed消費bytes | decoded bytes | 意味 |
|---|---:|---:|---|
| P_KOM.PAC | 27939 | 65664 | decoded cacheはcompressed cacheより大きい |
| MAP0の第1 stream | 710 | 1420 | record+0x4Aから |
| MAP0の第2 stream | 710 | 1420 | record+0x314から。第1とdecoded hashが同じ |
| BANK9のstream | 27484 | 60416 | このrecordではrecord+0x406から |

MAP0の2streamが同じ出力であることは、二つのconsumerの目的が同じことを意味しない。第1の出力に整形・copy等を行ってから同じ作業域へ第2を展開するため、単に2回目を削除できない。展開前の出力を保存して再利用できるか、処理済み出力を同一用途に使えるかは別の契約検査になる。また1420B展開の重複が長loadの主要因という時間証拠もない。

decoded cacheの容量は表のdecoded bytesだけで予算化できない。header、整形後表現、GPU向け一時copy、DMA完了までのsource lifetimeも含める。main RAM、VRAM、SPU RAMは交換可能な一つの空きpoolではない。

## 最小の追加測定

最初の1回は既存consumerと同じ条件を保ち、先読み・cache・read短絡を実装しない。開始と終了はscript/consumer境界で限定し、単なる固定VSync番号だけに依存しない。

1. 各readをrequest IDで紐付け、file/index、headerかpayloadか、実LBA、sector数、destination、mode、呼出元、索引pointerを記録する。
2. 同一のemulated-cycle時計で、request開始、最初のsector callback、残sectorが0になる点、handshake解除、blocking call returnを採る。待ちloop反復を全件記録せず、境界とcountを採る。
3. 展開開始／returnにsrc/dst、compressed消費長、decoded長を付ける。GPU uploadは呼出returnとDMA/queue完了を区別する。consumer残余の初期化時間も残す。
4. 非同期pending/stateは同時に記録するが、同期下位stateの代用にしない。CD、CPU、GPUが重なる区間を二重加算せず、critical pathとexclusive区間を分ける。
5. guest cycles、VSync、完成動画PTS、host monotonicは別の時計として保存する。first-sectorまでを純粋な光学seek時間とは呼ばない。command待ち、回転、queue、callback delayも含み得る。

この基準観測は候補を絞るためのもの。速度改善の確証には、候補の変更を一つに限定したbefore/after、観測負荷の確認、起動条件の揃った反復が別途必要。読込配置の実機効果は実機で判定する。

## Redux結果を実機時間へ一般化しない

既存動画はReduxのinterpreter・software GPU・2MB設定・OpenBIOSによる観測で、Sony実機／retail BIOSのbenchmarkではない。保存されたRedux metadataはbuild396、changeset 9272f4405b38affe1cf0a866691f43e628cb4a99。

[metadataと同じchangesetの公式CDROM source](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/cdrom.cc#L817-L834)を取得した。seekはLBA距離×3µsに用途別の固定項を足す近似で、source自身も調整余地を明記している。read間隔は13333µs／6666µsで、速度変更時には別の遅延が加わる。距離を短くする効果はこのmodelでも現れ得るが、実機の移動時間と同じとは扱わない。これらの式から今回の改善秒数は算出しない。Git blob SHAは4dac7e10e910cc7014e6591d1e51a6cf3541ab76。Web検索が返した古いmain sourceは今回版の根拠に使わない。[公式CLI仕様](https://pcsx-redux.consoledev.net/cli_flags/)の8MB設定は標準PS1成果物のmemory budgetには利用しない。

read callbackやguest-cycle間隔で内訳を調べることは有用だが、hostが速い、CHDをraw BINへ変える、emulator fast-forwardを使う、といった変化を標準PS1のロード改善として数えない。

## 安全性と採否の条件

- 一括wait解除、完了flag強制、timeout短縮、80/90/7A命令削除は比較候補にしない。
- cache hitでも、必要なresource登録・palette整形・GPU転送・状態初期化は維持する。readを省くこととconsumer全体を省くことを分ける。
- 追加常駐領域は「ゼロだった」「今回使っていなかった」だけで確保しない。旧owner、new owner、live range、stack／DMA／callbackとの重なりを証明する。
- 最初は第1話の今回経路に限定。他話、continue、reset、戦闘からの復帰、異なるasset順への互換性は別検査。
- 原本、save、既存観測入力は変更していない。新しいgame run、RAM注入、媒体patch、tool install、外部公開も実施していない。

## 数値照合用hash

- 原EXE: c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7
- EFFECT.BIN: d67c30b389dbc973228695671b8bcd1cdbd17c12327a9866458bfa75236affeb
- P_KOM.PAC: e3bc7eb1f1b40780832761491472564e8eb01decb47892a5952bd523e5836f45
- 3_MAP.BIN: e5f4c77348691aed14ea62a8014f70f69f7eac096bc37e76ac90e5cb343b94b0
- 3_BANK.BIN: 99276266b656f0648cc15b8ef8f4f1518e4be139fa45d00400ae573ac43e2be0
- 独立decoder source: 9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e
- MAP0の各decoded stream: 08d322f4598f97586ac99849901cdb9233a63f0fe27a5cd586412da99f4b21ab
- P_KOM decoded: af015afef671a9ebf6bd374c034d0fb62006f91039c74402f612b40abd3c44b4
- BANK9 decoded stream: a40d4c82dcad1f11a19acdebaab62b26d4be16bb6bf8bbb979ee4d09c1467180

公開候補はこの説明・集計と自作の検証資料に限る。原binary、decoded asset、raw trace、画面、per-frame dump、非公開の保管場所は含めない。
