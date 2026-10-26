# 第3次 MAP開始索引キャッシュ — 再入可能な限定世代

2026-10-26の明示依頼によるSRW2設計の適応。完成固定CHDを上書きせず、**索引の再利用範囲・寿命管理だけ**を変更する。音楽・画像・戦闘skipの方式やゲームシステムは変更しない。

## 元版との差

元の `index-cache-native/native_cache.py` は1832B、初期state0→active1→ended2で終了後再有効化なし。これは完成媒体のBOOT carrierとも一致する。古いsource・2KiB予約・helperは保持し、8MiB loaderの正常検証成功時だけ新しい4seamへ切り替える。

新componentは、確認済みcoreの未使用tail `[8020EB00,80210000)` に明示予約（code3508B）、独立管理96Bを `[8021E000,8021E060)` に予約。既存core・metadata・5MiB shared payloadとは非重複。旧helperを無理に拡大せず、既存音楽／skip／画像無効化のcode bytesを保持する。

- 認証済みSTARTのたびにvalid/pendingを先に落とし、32bit世代を更新。世代上限後は再利用しない。
- VM root table、深さ0–15、全return-prefix、読込発行operand、file17のdirectory origin/length、元index pointerを照合。
- 原同期header読込前に世代とnative stack frameを記録。完了時には同じframe（元wrapperとのSP差144B）、世代、文脈、成功結果、形式、destination、6wordを再確認する。重複pendingや別frameの完了は失効。
- 3組24Bをimmutable constant poolに保持。毎lookupで全6wordの一致も検査する（reviewで追加）。global index tableへは書かない。
- END、範囲外fetch、文脈不一致、元root resetで失効。既存root adapterへ一度だけchainし、skipの無効化と元命令再現を保持する。
- 対象外／不一致は元pointer・元I/Oへ戻す。古いlocal pointerが残っても世代ごとにpair bytesを書き換えない。

## SRW3で確認した境界

SRW2のアドレスをコピーしていない。完成媒体のBOOT/header/core/wrapperをhash固定で実読した。

- START `80010BE9` (`80/00/01`)、最初のEFFECT189のVM operand **`80010BEA`**。SRW2の`80010BF8`とは異なる。
- 179/180/181発行operand `80010BFB/80010C07/80010C13`。直後のwait/consumeは元処理。
- END `80010C1E`、次のVM subroutineより前。旧観測window終端`80010C77`まで無用に保持しない。
- VM `8013BF78`、depth `8013BF98`、prefix `80150D08`、root slot `80010614`→`80010618`。
- 元scriptの`80010ED7`から`80010BCF`への戻りを確認。この共通開始blockはsource上再入可能。似た別block `10C95/10FB1`等は対象外。
- **後続全MAPでこのblockを通るとの実行証明ではない。** 通らないMAPでは最適化せず元経路を維持する。

## 内部名・媒体

新しいprivate媒体recipe `build_media.py` は完成BINから同extentの限定overlayを作る。`SYSTEM.CNF` とISO名を **`SRW3MOD.EXE;1`** に揃え、外側の指定CHD名は **`SRW3_MOD_v1.1.chd`**。旧完成媒体・4partは保持する。

旧wrapperの完全再生成一致をgateにし、30wordのruntime patchを全preimage確認する。既存22word中の変更はroot jump targetだけ、追加は索引4seamの8word。BOOT自体・全asset・file extent・track/pregap/audioは変えない。2MiB／読込失敗時の既存fallbackは保持する。

## 検証 checkpoint

- 既存native-cache17test PASS。
- 新emitted-MIPS16test：初回、同じ開始の再実行、別VM文脈、root interruption/re-entry、世代上限、frame receipt、未知要求、6word破損、各命令境界の失効/世代変更。通常／`-O` PASS。
- 本人の完成BOOTの元parser命令との18差分（3indices×sync/async×depth0/2/15）一致。独立reviewerも別MIPS modelで18件一致・load hazard0を確認。
- 内部名／ISO編集6synthetic test、既存chunk-loader focused suite PASS。
- [独立review](INDEPENDENT_REVIEW.json)：pair integrity欠落を修正後PASS。
- [source checkpoint](SOURCE_CHECKPOINT.json)：固定入力hash、生成code hash、検証範囲。

4回のeligible scopeを命令modelで比較するとheader経路選択は元版 `[1,4,4,4]`、新方式 `[1,1,1,1]`。**実ディスク読込回数・実時間の測定ではない。** 最初のheaderとpayload/consumerは保持。実ゲーム／CD／SDK／DMA／画面・音声／後続MAPの実行は未検証で、完成版の本人確認を新媒体へ流用しない。

## 再現

```sh
python analysis/ps1-ui/episode-title/index-cache-repeat/test_native.py
python -O analysis/ps1-ui/episode-title/index-cache-repeat/test_native.py
python analysis/ps1-ui/episode-title/index-cache-repeat/test_media.py
python analysis/ps1-ui/episode-title/index-cache-repeat/compare_read_paths.py
python analysis/ps1-ui/episode-title/index-cache-repeat/test_bindings.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/build_component.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/build_media.py --image <accepted BIN> --cue <matching CUE> --files <private accepted extraction> --out <fresh private directory>
```

Private inputsは完成CHD `bd84cff4…` の抽出物。repoにはROM/CHD/BIN、素材、save、raw RAMを保存しない。Source checkpoint時点では新媒体未生成。ゲーム実行・時間計測には対応DuckStationの8MiB設定とcold bootが必要。
