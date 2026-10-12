# 第1話 load 境界観測の独立監査

## 判定

**計測限界付き PASS。** 既存の1 runを独立した自作checkerで再検査した。再実行、RAM・register変更、媒体patch、tool install、外部書込みはしていない。

長い黒に対応させたVM観測窓は **9583–9960F、377VSync、212,690,496 Redux guest cycles**。14 read、93 sector、190,464 bytesを要求・受領している。これは黒画素の開始・終了を独立に測った値でも、実機の秒数でもない。従来動画の完全黒約6.37秒全体には、今回の入口より前の約0.06秒も含まれる。

## 再計算で一致した内容

- 全trace 8,159 event、3,536 callのsequence、単調clock、LIFO nesting、記録stack、return PC/SPを検査。終端は10122F、open call 0、同期残sector・handshake 0、非同期pending 0 / state 2。
- 全16 read・213 sectorについて、各requestとcallback/commit/handshakeの対応、read lifetimeの非重複、sector数、destinationの2,048-byte刻み、LBA cursorの連続性、終端を1sectorずつ確認。BCD MSFからのLBA再計算も一致。
- focus内は2,094 call。producerのevent差分方式とは別に、親call intervalから直下の子intervalを引く方式で排他的集計を再計算し、全カテゴリが一致した。カテゴリ合計はfocusの212,690,496 cyclesに厳密一致。
- EFFECT189の1+5 sector、MAP0の1+2 sector、BANK9の1+15 sectorを確認。MAP0の索引とpayload先頭LBAは同じ。P_KOM全体は14 sector。
- 原EXE由来の15 source spanと53 instruction gate、実際のcall site、観測source hashを照合。protected inputの実ファイルと保存された実行前・後hashが一致し、原saveと専用copyも不変だった。
- 公開集計は主読込357VSync＋表示準備20VSync＝focus377VSync。後続162VSync・120sectorは別区間であり、黒focusに加算しない。公開JSONにraw event、per-frame列、private絶対pathは含まれていない。

## 二重加算しない読み方

focusの排他的な「観測call stack別」内訳は次のとおり。

| 観測上の分類 | guest cycles |
|---|---:|
| VM/scheduler・未観測残余 | 101,725,893 |
| loader/initializer残余 | 26,982,821 |
| CD command/read/completion呼出 | 75,548,784 |
| sector driver呼出 | 78,678 |
| decoder呼出 | 6,602,727 |
| GPU upload/queue等の呼出 | 1,705,679 |
| GPU sync呼出 | 45,914 |
| 合計 | 212,690,496 |

これは物理的なCPU/CD/GPU稼働時間の分割ではない。未観測interruptは割り込まれたcallに含まれ、同期外のCD活動などはVM/scheduler側に残り得る。API別inclusive時間やSetloc→handshake区間をこの表へ追加してはいけない。

確認済み同期索引3回のSetloc→handshake合計は32,820,993 guest cycles、区間ごとのVSync差の合計は58。これは索引保持を次に検討する根拠にはなるが、削減可能時間の予測ではない。キャッシュ用の空きRAM、寿命、invalid化、変更後の実測は未確認。

## 限界と修正済みの点

- GPUのAPI/queue/sync呼出returnを、全DMA・GPU転送の完了点とは判定しない。未測の処理を「待ちなし」「純CPU」とは扱わない。
- 6.787519991秒はfocusのhost wall timeで、observer負荷を含む。約0.571050秒は全bootの計測済callback内部時間の累計であり、focusの負荷ではない。終端callback自身の残り・setup/shutdown等を含まないため、総overheadの厳密値でもない。
- EFFECT先頭LBAの別の3再読は今回の観測だけでは意味を確定しない。別途の静的分類結果は本監査の対象外。
- 旧private集計には、parent=0の古いSetlocを後続requestに対応させる問題と全pretitle窓の混入があった。監査対象の修正版は「直前readより後・同LBA」で対応し、377VSyncのfocusへ限定されている。旧集計は公開用に使わない。
- 観測sourceのread-only性は、実行時に保存された同一hashのsourceレビューと入出力の照合に基づく。将来の任意の変更や別経路の安全性まで保証するものではない。

## 検査成果

`audit_load_capture.py` はproducer moduleをimportせず、既存記録を読むだけで再検査する。`test_audit_load_capture.py` は正常例と、clock逆行・不正return/SP・重複call ID・stack不一致・read ID誤り・sector cursor/宛先誤り・handshake未完了等の負例を含む12件。

通常Python・最適化Pythonの両方で12件PASS。独立evidenceの再生成結果もbyte一致。監査対象のhashと集計は `evidence.json` に収録した。原binary、asset、raw trace、画面、音声、per-frame dumpは公開成果に含めない。
