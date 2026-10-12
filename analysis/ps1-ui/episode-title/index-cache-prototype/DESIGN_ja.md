# 64B heap-head予約と局所索引cacheの限定実験設計

## 位置づけ

これは実機用常設patchではなく、原命令のconsumerを使うhost-script依存の可逆RAM実験である。原媒体・save・PC/GPR・CD完了flagは変更しない。既存の英語sprite6B非表示と短fadeを両条件へ同じように適用する。native helperのcode配置・初期化・保存は別の未完了課題。

## 予約の原命令根拠

元InitHeapはbase `8015D974`、size引数 `0x9A690`。startup `800542C8` の元base算出即値を `D970→D9B0` とする。後続の原命令 `a1 = RAM上端 - stack予約 - a0` により、sizeも同時に64B減る。最後のdelay slotの `a0 += 4` は変更しない。

- 新予約: `[8015D974,8015D9B4)` = 64B
- 新InitHeap base: `8015D9B4`
- 新size引数: `0x9A650`
- 引数上の上端: 元と同じ `801F8004`。元の+4を『修正』する別変更はしない
- baseは元と同じ4B alignmentと、8/16/32/64Bに対する剰余を保つ。64B自体が64B境界から始まるとは主張しない
- 元BSS clearは変更しない。旧BSS終端直後の4B gapも触らない
- 自然EXE同一性検査後、InitHeap前に予約範囲だけを明示ゼロ初期化。validは最後まで0
- InitHeap入口で実際のa0/a1を検査し、正常復帰後にstartup命令を元へ戻す。予約は当該起動のheap契約に残り、プロセス終了で消える
- reset/EXE再入/heap再初期化はvalidを先に0とし限定runを中止。再初期化対応を実機常設機能として証明しない

64Bは以下の40B管理＋24B原pairを置くため。ゼロ領域・既存UI tail・stackの流用ではない。

| arena内offset | bytes | 用途 |
|---:|---:|---|
|0|4|magic/version|
|4|4|epoch|
|8|4|archive LBA|
|12|4|archive bytes|
|16|4|exact file/mode=17|
|20|4|first=179/count=3|
|24|4|valid mask。publishは全3entry検査後|
|28|4|一時table pointerの元値|
|32|4|payload整合検査値|
|36|24|3組の独立2word|
|60|4|境界canary|

## fillとguard

同期189の成功wait復帰直後 `800589BC` で、v0=0、s3=-1、s5=17、s2=189、stride=8、s7=`801C0000`、header到着とdirectory identityを検査する。原命令はその後header内pairを読み、payload要求は `80058B34` なので、ここで `[s7+1432,s7+1456)` の24Bを保持できる。読込完了flagや待ちを変更しない。

pairを原式で解析し、offset/sizeがarchive長内にあり整数overflowがないことを検査。3entry全てを保持・再読照合してからvalid=7。header read失敗、source identity変化、reset、当該load-window終了で無効化する。

hit条件は全て必要: 初期化済み予約、当該first-episode load-window、epoch一致、valid=7、exact mode/file=17、index179..181、元table=-1、directoryのLBA/長一致、保持bytes一致、非再入。0x2000のstride4や0x8000のbig-endian、別file/index、invalid状態、既存full-index pointerは元経路へ返す。

bias pointerは `arena+36-179*8`。見かけのbaseは予約範囲より前になるが、guard後の原wrapperが読む8Bは必ず当該pair内になる。partial pointerを常時global tableに置かない。

## wrapper接続と復帰

同期entry `80058FE8`、async entry `80058D8C` で呼出しidentityを記録。table loadの `80059044` / `80058DFC` 直前にだけguard判定して `8011D0FC` を一時置換する。直後PCで必ず元値へ戻し、wrapper returnでも復帰済みを確認する。

CPUが直後PCより先にIRQへ入る可能性を無視しない。exception entryでも復帰し、公開中の対象外table read・write・入れ子を検知すれば復帰して中止する。原経路に戻せるguard missと、実験の前提崩れによる中止を区別する。abort cleanupでもtable/startup命令を復元する。

asyncは原wrapperがoffset/sizeをjobへ数値copyする。jobには生cache pointerを渡さず、sizeが-1でないため原state machineがheader readを省ける。同期/async両方の接続設計は持つが、実測hitがasync3件だけなら同期hitの動的検証済みとはしない。

## 監視の限定と追加条件

CPU Read/Write/Exec、予約範囲canaryと全bytes再読、元table read/write、directory identity、InitHeap引数を監視する。host MemoryAsFile書込はguest watch通知外なので、host側書込台帳と書込直後再読で別に数える。

既存ReduxではGPU linked-list DMAのRAM read通知がなく、OTC通知rangeの1wordずれがある。通常watchだけを『全access保証』とは扱わない。今回使用DMAのCHCR開始前にMADR/BCR/CHCRを検査し、GPU linked-listの全tag/payloadが予約に触れないことを有限walkで確認する。未知mode、loop、RAM mirror境界越え、上限超過は中止。OTCの下降rangeは開始registerから計算して予約との非交差を検査する。これは今回の起動経路の境界検査であり、任意の全game DMA互換性の証明ではない。

## 最小A/Bと合否

sourceをfreezeしてからcontrol/candidate各1回。controlが監視または既存表示契約に失敗したらcandidateを起動せず原因を返す。想定外を都合よく除外して再runしない。

- A: 同じ64B予約・初期化・fill・監視、cache hitだけ無効
- B: Aに上記局所hitを有効化
- 原媒体、BIOS/Redux、card複製、入力時系列、既存表示patch、audio設定、観測点、停止条件を同一にする
- 自然cold bootから最初のmap-loop setup＋1VSyncまで。snapshot復帰、PC/GPR強制、完了flag飛ばしなし
- header回数/sector、payload範囲、decode output、job数値、BGM command/状態、event順、unit placement/stateをsemantic境界で比較
- frame時刻の一致は合格条件にしない。load-window guest cycle/VSync差と、その後の入力境界の違いを分離する
- 全RAMはsemantic checkpointでprivate保存して差分を分類。cache arena、heap管理、時間/描画/stack等を広いマスクで隠して一致扱いにせず、重要範囲を別に照合する
- 実音と必要な画面captureは両run同条件でprivateに保持。今回は自動uploadなし
- 成功は想定3headerが省略され、payload・展開・semantic結果が一致し、予約への予期せぬaccessとpointer残留が0であること。実機速度、全scene安全性、native常設完成とは区別

## 監視改訂02: 起動時MDEC定数tableのみ

初回controlは、予約/InitHeap正常復帰の後にDMA0が発生し、MDEC全面除外guardで停止した。cache fill・candidate・A/Bには到達していない。startup word・pointer・64B arenaの復元と原媒体/save不変を確認。失敗版は保存している。

read-only診断で、停止は原reset経路のquantization table uploadと判明した。改訂02は監視を削除せず、次の2件だけを追加する。

- 原command store `80109D48`、DMA開始store `80109D58`、CHCR=`01000201`、BCR=`00010020`
- 第1件: command=`40000001`、source=`8012AB14`、128B、原reset caller return=`80109C5C`
- 第2件: command=`60000000`、source=`8012AB98`、128B、原reset caller return=`80109C6C`
- 元EXEの全128Bと現在RAMを照合。順序/回数を2件へ限定
- DMA store前のbusy clear、store実行後の原PC到達、busy解消を別々に確認。pre-store通知だけで転送完了にしない
- 第三のupload、command3、DMA1、別caller/source/size/command、開始前busy、fill時未完了は中止

pinned ReduxのMDEC command4/6は128Bを内部tableへ同期copyし、RLE pointerやpending DMA1を設定しない。残るscheduled callbackはDMA busy clearとIRQ通知のみ。この限定sourceを根拠に遅延RAM ownerが残らないことを判断する。一般MDEC動画decodeへの対応ではない。

原典: [mdec.cc 659–745](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/mdec.cc#L659-L745)。Git blob SHA `3a9ee78459d72d082cc3f4f3531c5462cd74019a`、原byte列SHA-256 `a0d4a7540131aefb6cfd9b281c49def6564ca541e2ae564ec742104133bd5d01`。APIのtextを保存した際の末尾改行差を検出し、base64原byte列でGit blob identityを再検証した。

## 監視改訂03: 表示初期化transaction

2回目controlでは2table転送完了を確認した後、原表示初期化が再実行され、単発reset回数guardで停止した。VM 0D/sub2→`8006BDB0`→`8006947C`→`80109930`→`80109BF0` の原dispatchと停止RAMのsaved return chainが一致。別のmovie初期化callerとは異なる。[静的診断](reset-diagnosis.json)は通常Python／-Oで同一。

改訂03はDMA種類・decoder対応を追加しない。元表示initializer callerだけを許可し、各transactionを以下に限定する。

1. 未fill、valid=0、load-window開始前
2. 初回、または前epochがquant→scaleの2件を完了
3. armed/pendingなし、DMA0/1ともbusy clear
4. 元表示initializerのsaved callerを確認して原resetへ入る
5. 同じ2tableを順序どおり1回ずつ転送し、両方のbusy解消を確認

2停止runと実行sourceは変更せず保存。次に未知ownerまたは未対応経路が出れば監視を広げず、試作未成立として閉じる。対象遷移直前へ所有始点を遅らせる別案や、動的MDEC decodeの監視は実装しない。
