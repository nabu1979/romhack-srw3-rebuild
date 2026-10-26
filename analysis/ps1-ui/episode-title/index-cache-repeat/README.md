# 第3次 MAP開始索引キャッシュ — 再入可能な限定世代

2026-10-26の明示依頼によるSRW2設計の適応。完成固定CHDを上書きせず、**索引の再利用範囲・寿命管理だけ**を変更する。音楽・画像・戦闘skipの方式やゲームシステムは変更しない。

## 本人の動作確認報告（2026-10-26）

v1.1配布後、本人から次の報告を受けました。

> 動作確認したよ。よくできてる

本人が確認した範囲での動作確認報告として記録します。具体的なMAP・操作・試験項目は示されていないため、初回／同じ開始の再実行／後続MAP／中断後の再開をすべて個別確認済みとは扱いません。全MAP網羅、実CD読込回数・待ち時間の測定結果も推定しません。[発言・対象媒体・範囲の記録](USER_VERIFICATION.json)。コード・媒体・配布先は変更せず、旧完成版も保持します。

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

4回のeligible scopeを命令modelで比較するとheader経路選択は元版 `[1,4,4,4]`、新方式 `[1,1,1,1]`。**実ディスク読込回数・実時間の測定ではない。** 最初のheaderとpayload/consumerは保持。この命令modelでは実ゲーム／CD／SDK／DMA／画面・音声／後続MAPを実行していません。上記のv1.1本人報告とは分けて扱い、旧完成版の確認を新媒体へ流用しません。

## 再現

```sh
python analysis/ps1-ui/episode-title/index-cache-repeat/test_native.py
python -O analysis/ps1-ui/episode-title/index-cache-repeat/test_native.py
python analysis/ps1-ui/episode-title/index-cache-repeat/test_media.py
python analysis/ps1-ui/episode-title/index-cache-repeat/compare_read_paths.py
python analysis/ps1-ui/episode-title/index-cache-repeat/test_bindings.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/test_integrated_init.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/test_integrated_loader.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/build_component.py --files <private accepted extraction>
python analysis/ps1-ui/episode-title/index-cache-repeat/build_media.py --image <accepted BIN> --cue <matching CUE> --files <private accepted extraction> --out <fresh private directory>
```

Private inputsは完成CHD `bd84cff4…` の抽出物。repoにはROM/CHD/BIN、素材、save、raw RAMを保存しない。Source checkpoint後に新媒体を生成し、CHD verify・再抽出BIN/CUEの全byte一致まで確認済み。ゲーム実行・時間計測には対応DuckStationの8MiB設定とcold bootが必要。

## 媒体検証完了（媒体検証時点では実ゲーム未検証）

`SRW3_MOD_v1.1.chd` を新規private生成しました。347,582,013 bytes、SHA256 `380300d65bb1a9bcff7daa3ef6ec20adb5ed89e10782ca8ef852bd822979b031`。本人の保存承認後、従来の非公開Driveへ4分割ZIPで保存し、全byte再取得まで検証しました。媒体検証時点では実ゲーム未検証でしたが、その後に上記の本人確認報告を受けました。旧完成CHDと配布4partはそのままです。

- [媒体差分](MEDIA_RESULT.json)：変更は7sectorだけ。逆復元すると旧完成BINのhashに完全一致。
- [独立媒体review](INDEPENDENT_MEDIA_REVIEW.json)：抽出wrapper/coreとsourceの一致、30hook、root chain、元BOOT・23file・全extent/track維持、SRW3MOD参照を確認。
- [CHD検証](CHD_RESULT.json)：既存chdman0.276でcreate/verify/extract全exit0。raw/overall SHA1確認、再抽出BIN/CUEは生成前入力と全byte一致。
- [実initializer chainの命令model](INTEGRATED_INIT_RESULT.json)：旧initializerをstubせず実行。追加state以外のmetadata・全code/pairs不変、元root adapter一度だけ実行、ABI一致。
- [実wrapper/coreの命令model](INTEGRATED_LOADER_RESULT.json)：通常は30hookをpublish。2MiB環境と最後のpreimage不一致では0hook、元BOOTへfallback。原BIOSとCRC関数はstub。通常／`-O`で同一結果。

本人のv1.1動作確認報告は上記に記録しています。こちらでの実ゲーム実行・実CD読込回数・待ち時間の測定は行っていません。後続MAP遷移・中断復帰・画面・音声などの個別試験結果は未報告であり、確認済み範囲を推定しません。旧版のemulator stateは混用せず、本版はcold bootする運用です。

## 非公開Driveへの保存・読戻し確認（2026-10-26）

[従来の非公開保存先](https://drive.google.com/drive/folders/1mjj6F28widdM55wI1l_3lDpgJW2uImFR)に、`SRW3_MOD_v1.1_20261026.zip.001`〜`.004`を新規保存しました。本人のみの権限を確認し、既存46件（旧完成版4partを含む）を保持したまま、新規4件だけを追加しています。

- [001](https://drive.google.com/file/d/1Sv0kfPFhKikSp0q7EK6xNd-NYYKhzqOp/view?usp=drivesdk)／[002](https://drive.google.com/file/d/1ElZGB2goVphxw37xg_Oxz2nfn8TqnAUM/view?usp=drivesdk)／[003](https://drive.google.com/file/d/1Qor3uEwwA3PyGQn2mYG7euKMw9krR1Py/view?usp=drivesdk)／[004](https://drive.google.com/file/d/1zLLObcyTrYwBg3qE-J8n3dD6PkD0vSfg/view?usp=drivesdk)
- 全4partを再取得してbyte比較・SHA256一致。結合ZIPの全byte/SHA256一致、ZIP CRC、内包CHD hash、README/checksumsを確認済み。
- ZIPは347,584,508 bytes、SHA256 `10579756d6e6d52666d5c1dbae8da21d6b2de392dc206896fa9bc125a8e5e344`。CHD本体は上記の同一3508B component版から変更していません。
- [配布ID・part hash・検証記録](DISTRIBUTION.json)。`CHD_RESULT.json`／`VALIDATION.json`の未upload記録は媒体検証時点の履歴で、現在の保存状態はこの配布記録が正本です。

保存・配布の整合検証と、その後に届いた上記の本人動作確認報告は別の証拠です。過去の媒体／配布検証JSONのruntime未検証は各記録時点の履歴として保持し、現在の本人報告は`USER_VERIFICATION.json`に記録します。実CD読込回数・待ち時間は引き続き未実測です。
