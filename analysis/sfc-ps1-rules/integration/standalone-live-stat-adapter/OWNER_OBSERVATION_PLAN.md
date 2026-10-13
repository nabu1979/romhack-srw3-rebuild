# 単体832 B監視の有限契約案

read-only reviewのみ。監視実装・test/native実行・媒体生成0。現時点ではnative gate未達。

## 結論

所有epochを、copy開始前のbootstrap entryから同じGM一往復後のmap復帰までに限定すれば、既存Redux396のCPU全span BPと限定DMA事前検査を組み合わせる設計は可能。ただし未実装・未試験であり、その一戦が未対応modeを使わず成立するかは不明。境界watchpointだけ、最終readbackだけで全所有証明とはしない。

## 必須gate

- resume前にRead/Write/Execと全DMA CHCR hookを設置・保持・有効確認。coldboot観測期間と所有epochを分け、reset/save-load/注入/設定変更を認めない。
- bootstrap entryでcarrier全2048 Bとsource832 Bを照合。208回のread/storeを正確なPC・幅・各word順序・一回だけの被覆で確認し、全832 B copy後一致、guest FlushCache、incoming SP/RA復元を確認。
- 所有epoch中の全832 B Read/Write/Execを監視。copy後Writeは禁止。Read/Execは生成manifestだけ許可し、table/padding Execと未知利用は停止。copy後・初回使用前・commit前・map復帰で全832 Bを再照合。
- DMA callbackだけに頼らずCHCRのCPU prehookで実spanを検査。GPU linked-listは全header/payload、OTCは補正した実範囲を判定。zero/overflow/wrap/未知mode/deferred transferは停止。
- GPU→RAMはBCRだけで範囲を囲えないため未対応停止候補。MDEC decode/DMA1・PIO DMA5も有限案では許可しない。必要なら既存のMDEC定数table uploadだけを別許可表として扱う。未対応modeが当該一戦で出たら候補不成立で閉じる。

## 先に明示する限界

- 固定Redux396のCPU BPはarchitectural access予定の観測。I-cache line-fillやemulatorのhost代行を含む物理bus全readではない。
- 2 MB設定ではKUSEG/KSEG0/KSEG1と+2/+4/+6 MBのRAM mirrorが同一owner区間に正規化される。callbackのraw addressは別途保持する。DMAはraw domainとnonwrapを開始前に検査する。
- GPU linked-listにはnative DMA通知なし。OTCの通知範囲は実範囲より4 B低い。既存cache observerの補助はこの2点を埋めるが、ready以前は省略するのでそのまま再利用できない。
- 通常Interpreter/DebugのCHCR prehookのpauseは次SW前に止める経路を持つ。DMA handler内callbackのpauseはbulk transferを中断しないため、検出後の失格停止と事前遮断を区別する。
- bootstrap以前のaccessを記録・分類できない場合は、その限界を残す。carrier読返し一致からcoldboot全期間の無access・全所有を推定しない。
- 未知owner accessは停止。原因が停止済みTIM/parser等へ及ぶ場合は追わない。BIOS全初期化・任意scene・reset/re-entry・全IRQ/stack・実機保証は扱わない。

根拠: 固定[Redux debug API](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc#L115-L226)、[Interpreter停止経路](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/psxinterpreter.cc#L1631-L1710)、[GPU DMA](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/gpu.cc#L399-L652)、[既存cache observer](../../../ps1-ui/episode-title/index-cache-native/observe_native_cache.lua)。詳細source照合は検証用の非公開補足に保持する。ここに記すのは監視契約案であり、実装・native試験の成功証拠ではない。
