# 起動比較と観測修正

## 結果

固定Redux interpreter / OpenBIOS、同じcold-boot設定、fresh profile/cardsで元entry `0x8013C000` の最初の命令前まで測定した。成功測定は各構成1回であり、実機計測や統計benchmarkではない。

|構成|entry guest cycles|guest秒|entry wall秒|process wall秒|
|---|---:|---:|---:|---:|
|baseline|582,216,288|17.190343|17.772184|17.985298|
|full wrapper|996,876,413|29.433473|30.428234|30.570705|
|reduced-v2 wrapper|818,404,843|24.163975|24.871707|24.992617|

v2はbaselineより236,188,555 cycles、6.973632 guest秒遅い。wallも約7.10秒遅い。fullからは178,471,570 cycles、5.269498 guest秒短縮したが、CRC除去だけで元並みになったとは言えない。現wrapperは検証用とし、高速起動の製品方式には採用しない。

## 何に時間が残るか

fullとv2はwrapper entryまで447,663,079 cycles、13.217565秒で一致。v2のwrapper entry→元entryは10.946410秒で、うちBIOS file I/Oが10.919512秒を占める。I/O cycle数はfullとv2で完全一致した。

- target open: 0.950501秒
- target header read 2048B: 1.439853秒
- target body read 1,230,848B: 6.130365秒
- helper open: 0.944980秒
- helper read 4096B: 1.453760秒
- close 2回合計: 約0.000053秒

これはseek・BIOS待機・transferを含む呼出し全体の時間。物理seekだけを分離して測定した値ではない。header/helper CRCは合計約0.026305秒で、残りの小guard/init/cache処理は僅か。大きいのはwrapper経由で追加されたfile I/O経路である。

baselineはBIOSから元BOOTを直接loadする。小wrapperのentryまでと比べて3.972778秒余分にかかるが、その後のwrapper内処理10.946410秒がない。差引き6.973632秒が現方式の起動増分になる。この区間比較を純粋なseek費用とは呼ばない。

両新測定は将来のBOOT address範囲に603回/1,234,944BのCD DMA重複を観測した。元bodyは601sectorで、観測範囲には起動初期のBIOS scratch転送も入るため、そのfirst/lastをbody純転送時間には使わない。wrapper read戻り値はすべて厳密一致、DMA idleを確認。baseline entryでもDMA idleを確認した。

## identityと停止

baselineは全loaded bodyを既知BOOTと比較。v2は全loaded bodyを「同じBOOT＋予定11word publication」と比較した。いずれも2MiB entry RAMをprivateにcaptureし、原disc/cue/AppRun/BIOS不変を確認した。v2は11 patch stores、FlushCache 2回、契約上のincoming ABI/SR復元、helper全体・state/padding identity、前後preimage gateを通過した。snapshot、host RAM/GPR/PC書込、user saveの利用はない。

## 失敗を除外した理由と修正根拠

baseline-01ではbaseline専用early return後にlocal breakpoint handleがGCされ、元entry停止を逃してbootstrapを実行した。Ctrl-Cでexec sessionをexit130終了。失敗のsource/log/時点は保存し、このrunを性能値に使わない。session消滅、終了後log不変、原媒体とruntime binary不変を確認した。

自作対照では、early return後のGC×2により未保持entry callbackが消失し、独立global-rootの次命令guardが自作sentinel書込後を捕捉した。修正版の同じfixtureではglobal handle保持により先頭SW前で停止、sentinel未変更・全body一致を確認。wrapper/v2経路でも強制GC後に先頭LUI前停止、11 stores/2 flushes/全body一致を確認した。

修正版は全handleを明示global tableで保持する。起動前にGC×2後、各handleの実isEnabledを確認する。setup例外はguest run前に同期_exitし、callback内でも出力をclose/flushしてlibc _exitする。元full/v1/v2および初期comparisonは履歴として変更していない。

## 未実証

今回の成功測定は元bootstrapを一命令も実行する前に終えている。title/map/戦闘、永久ownerのheap/stack/CPU/DMA lifetime、実機動作は未実証。fullは以前のstage observer、baseline/v2は同じ修正版observerであり、fullとのhost-wall比較にはobserver差がある。guest cycle差を主値とする。

数値は `comparison.json`、状態は `CURRENT.md`、停止修正は `handle-lifetime-evidence.json` と自作fixture source、file identityは `SHA256SUMS.json`。
