# Native □配置候補の有限診断結果

固定Redux/OpenBIOS、監査済み使い捨てv2媒体をcoldbootした。初回map前のframe9095、5,133,654,851 cyclesで、原decoderのsb v0,0(a1)（PC8005476C）が永久owner先頭801F6004へ00を書こうとしたため、実行前capture後に同期停止した。rc4、98入力pin不変。停止時にcore code＋padding4032 Bは一致し、stateはgeneration1→2だけ変化していた。

既存bounded decoderをcaptureへ読み取り適用すると、Z_SMAP.BIN index2（圧縮41337 B）が176512 Bへ展開され、出力は[801CB000,801F6180)。実行済みprefix176132 BがRAMと全量一致し、owner[801F6004,801F7004)に380 B重なる。assetはbase/candidate manifestで同一hash、archive record全量がcaptureと一意一致した。現配置は不採用とする。原ゲームのwriterは通していない。

先行reach-03の36,719 native return中75差分はk0のみで、75件すべてが直近の実IRQ return PCに一致した。固定OpenBIOSのsaved EPC→k0→jr k0/RFEと整合する限定説明であり、一般的なABI差分免除ではない。既存cache検証のIRQ根拠を引用し、新たなIRQ実験はしていない。

同予約内の[801F6180,801F7180)はこのdecoder出力と半開区間で隣接する算術候補にすぎない。既観測SPまで376 B、map memsetまで392 Bの余裕は、全時点stack/場面寿命の証明ではない。

first-map/既知prompt到達、同一新snapshotからのnative ○/□比較は未実施。実機・retail BIOS・全game・whole-RAM同等性の保証はしない。診断observer源はfrozen-host-05からの複製で、新parameter化revisionを含まない。config、原input、媒体、snapshot、RAM、画像、derived asset bytesはこのexportに含めない。動的な再現には権利者の原媒体と非公開の固定入力が必要で、repoだけでは再現できない。
