# □skip native候補媒体の限定build監査

2026-10-12 UTC。別候補を一つ生成し、媒体の静的監査まで完了。game／emulatorは起動していない。元媒体・既存統合BOOT・core・loader sourceは不変。外部write、新規tool導入、saveへのアクセスなし。

## 結果

- candidate BIN: 579,191,760 B、SHA256 `5202bac6c1bad92f714d5320f1f17f48f13f1e57b5f15a59f48786da5fb462a1`
- WRAP.EXE: 6,144 B、SHA256 `7170034c98b618e92fb81bbc6f631b4d636305047db56424278b79f880dc13bc`
- SKIP.BIN: 4,096 B、SHA256 `9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf`
- 既存BOOTは候補disc上でもSHA256 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`。intro／frame／title／cacheを含む既存統合bytesを変更していない
- CUEは元とbyte一致、SHA256 `461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0`

候補mediaと詳細manifestはprivate成果物。公開対象は自作source、本文、sanitized evidenceのみで、game／BIOS bytes、画像、元命令dump、raw traceは含めない。

## 正確な媒体差分

変更は7 raw sectorsだけ。その他246,248 sectorsは全byte一致。

- root LBA22: 既存24 recordsのbytesと相互順序を保持。SYSTEM.CNF長の両endian fieldだけ更新し、辞書順に標準44 B recordを二つ追加。使用1,396→1,484 B、残564 B、計26 records
- SYSTEM.CNF LBA232455: BOOT filenameだけをSLPS_025.30→WRAP.EXEへ変更。61→58 B。TCB／EVENT／STACKは同一
- WRAP.EXE: LBA232456..232458、3 sectors
- SKIP.BIN: LBA232459..232460、2 sectors

PVD、path tables、既存全file LBA、directory extent、volume、track境界、CUEは保持。既知parity例外LBA232604も全byte一致。元SLPS_025.30のrename／replace／extent延長は行わない。

追加5 sectorsは書込直前にsubheader／payloadの全zero、元EDC/P/Q、sync/address/modeを再確認した。全ISO file/directory extentとsystem/descriptors/path-table/root ownerを列挙し、追加extentとの重複を排除した。これは直接LBA reader全体や実行時lifetimeの安全証明ではない。

## loaderとruntime patch

frozen loaderの明示filename APIでSLPS_025.30;1を指定。fixtureや既存sourceは編集していない。実BOOTのCRC定数／address定数によりcode+dataは1,200 Bとなり、前半2,048 B予算内。wrapper textは4,096 B、後半2,048 Bをheader scratchとする。自前frame80 B、core initの64 BとBIOS nested stackは別に数える。

runtimeでは完全な原BOOT header/bodyとauxを検証した後だけ、heap reserve operand一語と5 hook二語ずつ、計11語を公開する。媒体上の原BOOTは無変更。full CRC32は転送整合検査であり、build時SHA256 identity gateの代替ではない。

実BOOT bodyは1,230,848 B。生成CRC routineのbody部分だけで88,621,063 instructions、header+body+auxの合計89,063,445 instructionsが必要。tiny fixtureの時間上限を実BOOTへそのまま適用しない。実時間は測定していない。

## 検証

- synthetic媒体test24件が通常／Python -Oの両方で合格。root容量、元record保全、SYSTEM限定変更、全新sector衝突、extent丸上げ、directory owner、symlink拒否、fresh output、実行flag等の負例を含む
- 生成前のread-only dry-runが通常／-Oで一致
- 既存の固定自作patcherでEDC/P/Qを生成し、別実装のbitwise CRC／多項式長除算P/Qと変更7 sectorsを完全比較。candidate読戻し時にも再確認
- 固定した二つの独立ISO parserが元25 entries／候補27 entriesで一致
- 既存全extentのraw SHA256と2,048 B payload projectionを前後比較。SYSTEM以外すべて一致。XA／audio等の不透明extentではraw-sector不変を強い根拠とし、projectionを復号file内容とは扱わない
- BOOT／WRAP／SKIPはfile全体を抽出読戻しして期待bytes／SHAと一致。全disc SHAを二度読戻し、別の-O静的監査でも同じ候補を再確認
- 既存outputの再利用、--executeなしでoutput指定は生成前に拒否。元disc／BOOT／CUE／core／manifest／loaderと使用した監査sourceは固定hashで再確認

再現は作業rootから `python -B battle-skip/native-build/media/public/test_media.py` と `python -B battle-skip/native-build/media/public/build_media.py`。後者はdry-runのみ。生成には `--execute --output <media/private直下の新規directory>` の明示が必要。既存候補を上書きしない。

## 次のruntime受入条件

媒体build合格はgame実行合格ではない。次は原/候補を分離したcold boot一本の限定観測が必要。

1. 実BOOT header/body、helper転送、init直後state、全11 patch、前後FlushCache、incoming register／SP／critical-state、read完了とDMA idleを確認する
2. helper owner全4,096 BのCPU/DMA read/write/execを観測し、codeと124 B paddingの不変、64 B stateの正当ownerを確認する。wrapper引渡し後は一切参照/実行しないことを確認する
3. startup/InitHeap引数、実free-block上端、main/IRQ/BIOS/original-calleeの最小SPを計測する。既存の756 B間隔を安全保証値にしない
4. 既存opening/title/map、対象の最終確認、□skip戦闘、cleanup/map復帰を通す。元○/unsupportedの要求0、aux失敗時のhook未公開、後段consumer開始後の二重fallback禁止を確認する
5. 未承認write/exec、異常return、二回目InitHeap、fault label到達で停止して判断する。全scene、実機／全BIOS、任意snapshot互換へ合格範囲を拡張しない

この工程では上記runtime条件の合格や未知RAM writer不存在を主張しない。
