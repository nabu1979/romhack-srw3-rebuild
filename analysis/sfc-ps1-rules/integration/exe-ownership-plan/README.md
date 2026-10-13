# 通常damageの明示所有と配置分割: 実装前の有限確認

2026-10-13。これは既存成果と限定read-only照合に基づく紙上案。この評価時点の新assembly・game実行・媒体生成・LBA変更は0。容量実測は後続の[配置分割assembly・host gate](../split-live-stat-adapter/README.md)で1540/1652 Bと820/832 Bを確認した。以下は紙上段階の判断と未解決の所有・媒体条件として保持する。

## 結論

全関数2336 Bを現在のUI予約の後へ足す案は、既知固定copyと1400 B重なるので棄却する。代わりに**builder後guardとSFC表だけを分離**し、元関数にはbuilder・既存fallback/tail・SFC算術を残す構造を1案として検討する。命令の追加圧縮ではない。

紙上内訳は元関数1540 B、外部820 B、16 B単位の予約832 B。現在のowner直後から取る算術案では既知copyまで104 B残る。ただし未assemblyであり、他writer・DMA・stack・寿命の安全証明ではない。媒体側も未成立なのでnativeは禁止のまま。

## 既存の所有者と棄却した単純拡張

- 元BSS clear: [8013BE70,8015D970)。次の4 B gapは不変。
- 元InitHeap: base8015D974、size9A690、引数の和801F8004。
- 完了済みcache owner: [8015D974,8015E174)、2048 B。
- 完了済みtitle owner: [8015E174,8015E304)、400 B。
- 現統合版heap: base8015E304、size99D00、和801F8004。
- 既知固定copy先: [8015E6AC,801606AC)、8192 B。

全関数2336 Bを追加するとownerは[8015E304,8015EC24)。既知copyとの交差は[8015E6AC,8015EC24)、1400 B。heap base/sizeだけを変更しても固定writerは避けられない。このbufferの移動・短縮は行わない。既存cache/titleのpaddingやguardも所有済みであり、空きとして数えない。

根拠: [元のメモリ調査](../../ps1/memory-layout/REPORT.md)、[既存owner契約](../../../ps1-ui/episode-title/index-cache-lifetime/owner-contracts.json)、[native cache](../../../ps1-ui/episode-title/index-cache-native/REPORT_ja.md)、[title統合](../../../ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)。既存native観測は第1話mapまでの限定結果であり、戦闘・save/load中の拡大ownerを証明しない。

## 今回の有限read-only再照合

原EXE c15799…の既存witness [800D4D9C,800D4E48)、172 Bだけを読んだ。span SHA256は16058ae2afa48446e1bfec8554ffe51868956e6c889becc3725c48c7bc24e38c。

この範囲はsource=801C0000+word[801C0038]+38、destination=8015E6ACとして8192 Bを16 Bずつcopyする。source alignmentで通常load/storeとLWL/LWR/SWL/SWRの列を選ぶ。呼出し先を新たに追っておらず、bufferの用途・consumer・寿命は未同定。元の自作decodeはunaligned命令を扱わず2回停止したため、表示用opcode識別だけを足して同じ172 Bを読み切った。命令実行やゲーム状態変更はない。

ディスクは既存のhash-gated ISO readerをread-onlyで再利用。原BIN e4c3d…、25 records、descriptor/directoryの4 sectorsを検査した。BOOT [230042,230643)の601 sectors、SYSTEM.CNF [230643,230644)の61 B、その次がZ_SMAP.BIN [230644,232089)の2958992 Bである。

原EXE/BINの全hashは読取後も一致。原命令列・raw sector・個別traceはここに保存しない。[集約](ownership-assessment.json)には入力identity・範囲・意味・未確認だけを記録する。

## 圧縮を追加しない配置分割案

前[2336 B案](../live-stat-adapter/README.md)の実測内訳をそのまま使用する。

|配置|既存部品|移譲の紙上予算|計|
|---|---|---|---|
|元1652 B関数枠|compacted builder/fallback/tail1408 B＋SFC core124 B|guardへJ＋delay slot8 B|1540 B|
|新owner|post-builder guard764 B＋表40 B|成功→元core、拒否→元fallbackの各J＋delay slot計16 B|820 B|

820 Bを元heapの相対16 B alignmentを保つ832 Bへ切上げる案。仮のowner [8015E304,8015E644)、heap base8015E644、size999C0、和801F8004。既知copy開始との差104 Bは算術だけの判定。追加のstack/stateを要求しない設計だが、実生成とABI比較を行うまでは確定値ではない。

元entry/5callerは保持し、builder後にだけ外部guardへ移譲する。JでRA/SPを変えず、guardの全rejectは近傍の専用出口を経由して元fallbackへ戻す。成功時は既存準備registerを元SFC coreへ渡す。条件branchを遠方へ直接伸ばさない。内部label、表pointer、MIPS-I delay、全storeとcallee-saveを再検査する。

自作assemblerの既存Asm.jump()はBEQ zero,zero＋NOPであり、opcode Jではない。遠距離の3移譲には実Jのalignment/256 MiB領域検査が必要。既存core124 Bにはtailへの8 B移譲を含むので二重計上しない。table-address算出と単一payload前提も複数spanへ変更する必要がある。gapをpaddingで埋める生成物は作らない。紙上reviewでは追加frame/register-saveの必須費用は見つからなかったが、再assemblyとhost検査を代替しない。

これは早期raw不変に依存する[2328 B分散案](../distributed-live-stat-adapter/README.md)ではない。後者のtemporal負対照と打切り記録は保持する。武器改造除外予定の領域を未証明の空きとして転用しない。

## 媒体とloaderの未成立

完了済みcache媒体はBOOTを601→602 sectorsへ伸ばし、SYSTEM.CNFだけを232455へ移した。統合titleはそのlayoutを維持する。この既存変更の範囲を無条件に拡大しない。

現在の1 sector carrierはbootstrap120 B＋cache copy1920 Bで2040 B。元BSS末尾400 Bのcarrierもtitleの360 B code＋40 B paddingを持つ。新820 Bを格納する容量ではない。さらに1 sector伸ばすとZ_SMAP.BINの先頭に重なる。Z_SMAPの直接LBA依存・file-table初期化・他fileの再配置条件は未調査で、移設しない。

PS-X EXEは2048 B headerと連続payloadを読み込む。ロード指定はheap予約と別契約で、RAM aliasも容量を増やさない。追加payloadの全span、起動clear前の搬入・copy・cache整合・再初期化を成立させる必要がある。[BIOSロードのcommunity一次研究](https://psx-spx.consoledev.net/kernelbios/#bios-file-execute-and-flush-cache)、[Redux公式のsector整列説明](https://pcsx-redux.consoledev.net/Lua/binary/)。Sony公式仕様との同一視はしない。

## 次の有限gateと停止条件

1. 新媒体を作らず配置分割だけ再assemblyし、元関数・guard・table・全出口の実寸を測る。既知5caller、成功/拒否、raw変化負例、RA/SP/callee-save、元store、delayと325/357をhost比較する。
2. 実寸成立後もnativeへ渡さない。拡大ownerの既存writer・startup搬入・再初期化・IRQ/DMA/stackの境界と、媒体LBA依存が独立して成立する最小検証計画を先に示す。
3. 停止中TIM/parser/caller継続の解明が必要になればその候補を止める。今回その原処理・旧skip配置を再解析していない。通常戦闘算術と所有契約を扱い、別名の再試行にはしない。

native/媒体禁止、予測・当否/RNGのPS1残存、2機体/2pilot/2武器の宇宙L1〜4という範囲を維持する。原挙動の観測を移植仕様の採用と同一視しない。
