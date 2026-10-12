# EFFECT索引cache：接続・寿命・RAM所有権

## 判定

**この資料は新予約を作る前の読取調査である。同期・非同期consumerへの接続は確認できたが、既存の保持ownerは確定しなかった。** ここでの未実装という判定は本調査時点に限る。後続の[64B明示予約案](../index-cache-prototype/DESIGN_ja.md)では、既存の空き領域とみなさず、新しい所有契約を設けて検査する。

2KiBの先頭sector全体を保持する必要はない。今回の追加hit対象をEFFECT179/180/181だけに限定すれば、元索引の3組のoffset pairは合計24B。正規化した `(record offset, logical size)` の3組でも24Bとなる。これとは別にfile・format・世代・valid・範囲・alignment等の管理が必要で、24Bだけを確保できれば完成という意味ではない。

既存allocatorから確保/解放する安全なAPI契約は同定できなかった。自作opening hookにも持続領域はない。今後の限定候補は、既存UI pool末尾67Bの明示owner化、またはstartup heap-headから小さいarenaを契約上除外する新予約である。どちらも現状のまま自由に使える領域とは認定しない。

## consumer接続

- 同期wrapper `80058FE8` は `80059044` でtable `8011D0B8[file]` を読む。
- 非同期wrapper `80058D8C` も `80058DFC` で同じtableを読む。非-1ならその場で索引pairを解釈し、jobの `+0x10` にrecordのfile内offset、`+0x18` にsizeを登録する（`80058F88/90`）。cacheの生pointerはjobへ渡さない。
- 非同期state machineの `8005A31C` はjobのsizeが-1の場合だけ索引read経路へ進む。したがって、既存のfull-index pointerには同期・非同期両方への正規接続がある。
- ただし両wrapperに部分cacheの範囲checkはない。先頭1sectorやbias付き24B pointerを無条件でglobal tableへ置けば、別indexで範囲外を読む。file/index/format/generation/valid/rangeを判定し、対象外・invalid・取得失敗時は元経路へ戻す専用接続が必要。
- stride8の各entryは2wordを読み、`offset = index*8 + first`、`size = second - first + 4`。179..181は連続24B `[1432,1456)`。隣接4offsetだけを共有する形式ではない。

sourceの8範囲は原EXEと今回自然起動時の検査対象native payloadで一致した。179/180/181の名称は、別の[索引／payload一意照合](../load-options/ASYNC_INDEX_READS_ja.md)で確定した対応を使う。今回traceでasync index registerを直接捕捉したという意味ではない。

## 保持の始点・終点

最初の189 headerは `801C0000` へ読まれる。sector到着だけでvalidにせず、成功した同期waitの後、`800589BC` で取得できる地点をfill候補とする。

- fill候補：guest cycle 5,418,850,323、frame9601
- 最後の181 header wait成功：5,536,755,555、frame9810
- parser終了の上界：その次のpayload Setloc呼出開始 5,536,755,987、frame9810
- 保守的な保持区間：117,905,664 guest cycles、209 VSync

元async parserは `8005A6B8` まで索引bytesを読み、`8005A700/720` でjobのoffset/sizeを確定する。最後の索引loadやstore自体は今回trapしていないため、終了instructionの実clockは上記432 cyclesの区間内という限定になる。handshake clearだけではまだconsumerが読んでいない。

既存full-pointer経路をguard付きで利用できる設計なら、最後の181 job生成時に数値をjobへcopyした時点でcacheへの参照は終わり得る。この新経路の正確な終了clock、job順、retry/cancel時の寿命は未測定。181のpayload展開終了までheaderを保持する必要はないが、それを理由に現writer検査を省けない。

これはReduxの既存1runのclockであり、実機時間や短縮見込みではない。

## 既存work領域を保持先にできない根拠

- `801C0000`：189 headerの直後、189 payload自身が同所へ10,240B書き込む。その後P_KOM等にも再利用される。
- `801B4000`：179/180/181の各headerとpayloadのCD destination。最初の179 payloadは26,624Bで、header保存先の兼用不可。
- `801D0000`：189、P_KOM、179、180のdecoder出力が保持期間内に書かれる。179の出力は81,106B。GPU uploadのsourceにもなる。
- `8019C000`：同期間の繰り返しGPU upload source。VRAMや描画用RAMを別poolの空きとみなさない。
- 各同期wrapperやcallbackのlocal stackはreturnで寿命が終わり、後のasync jobまで保持できない。
- startupの名目stack reserveは32KiBだが、保持期間にSP=`801F7F28`を観測。source `800788D8` 自体が0x8028B frameを取り、0x8000B temporaryを使う。stack下端近辺を借りたり、単純に2KiB拡大したりする安全性は未証明。

CD、decoder、GPU APIの観測は全CPU writerや全DMA完了の網羅ではない。観測がない住所やゼロのbytesをfreeと扱っていない。

## allocatorと新予約の比較

startupはBSS `[8013BE70,8015D970)` をclearし、InitHeap（A0:39）へbase=`8015D974`、size引数=`0x9A690`を渡す。登録範囲は実際の固定CD/decoder bufferも含む。一般mallocがそれらの固定ownerを除外管理している証拠はない。canonical A0 allocator stubs 33/34/37/38は原EXE走査では見つからず、非標準・間接allocatorの不存在までは証明しない。

### 既存自作owner

- opening callback `[800E97AC,800E994C)` は416B全てが生成命令。既存32B stackの状態もreturn後は残らない。生成結果と捕捉native codeは一致し、予約済み持続dataは0B。
- native UIのrepack済みmapsは `800506AC` で終わり、外側pool終端 `800506EF` まで67B残る。これは現在のrecipe/buildが原位置のbytesを保持すると検査している範囲で、cache用予約ではない。
- 67Bは24B＋最大43Bの管理を収める算術上の候補。転用には既存tail-preservation契約を明示的なcache所有契約へ変更し、全alias/consumer/writerと再入・resetを確認する必要がある。native helper codeの容量は別に必要。

### BSS開始の算出訂正

公開準備時の旧草稿はBSS開始を `8014BE70` と記したが、`LUI 8014`＋`ADDIU BE70` は負offsetを加えるため正しくは `8013BE70`。原命令を再読し、自作の正負境界・opcode/register負対照6件で検証した。元EXE loaded end `8013C000` はBSS clear区間内にあり、EXE末尾後にcode用の空白があるとは扱えない。変更対象はこの草稿の開始値とowner集計で、heap開始/終端、64B予約、原source span、実測A/Bのアドレスや結果は影響しない。旧詳細集計は非公開領域に保持する。

### heap-headの新しい明示予約

Nを必要alignmentへ切り上げ、InitHeapのbaseをN進め、sizeをN減らせば、上端を保ちながら新arenaをheapから除外する所有設計は可能。未使用そうなRAMを勝手に借りる方式より契約が明確になる。

ただし以下は未完了である。

1. 近傍で確認した固定copyは `8015E6AC` 開始・0x2000Bで、headとの差は0xD38。数十〜数百Bのhead予約とは直接重ならないが、これは最寄りの全writer境界を網羅証明した結果ではない。間接pointer・computed range・別sceneの上書きは別確認。
2. 新arenaは元BSS clearの対象外。cold boot、reset、再ロードでvalidを必ず無効化する明示初期化が必要。base/size片方だけの変更は禁止。
3. 元EXEのloaded endは `8013C000`。headは媒体からロードされない。metadataだけなら初期化hookが必要で、helper codeまで置くならcodeの格納場所とstartup copy、またはEXE/媒体配置変更も必要。予約しただけで命令は現れない。
4. Nぶん既存heap容量を減らす。malloc failureや既存固定ownerとの関係、stack/IRQ/DMAとの非重複を検査する。

**小さいheap-head予約は有力な最小「所有設計」候補だが、最小の完全実装と断定できない。** metadataだけならUI tail明示転用も比較対象になり、helper配置を含めると別の費用が生じる。今回の結論はowner設計とwriter検査が必要というところまでで閉じる。

## 検証と範囲

- `inspect_lifetime.py`：固定入力hash、原/native8span、18命令gate、既存traceから寿命・書込dest・decoder長・stackを集計。synthetic3件、通常／`-O`で同一JSON。
- `inspect_existing_owners.py`：自作opening generatorとframe builder/recipeをhash固定。生成hookと捕捉nativeの一致、pool hash、67B保存、startup/近傍fixed-copyのgateを検査する。generatorはhost memory内だけで動き、game binaryは出力しない。
- 保存した集計は `evidence.json` と `owner-contracts.json`。個別呼出の時刻行は含めず、詳細traceと中間計算は非公開作業領域に保持する。再生成には指定hashの本人提供入力と既存の読取traceが必要で、リポジトリのみから実ゲームの観測結果を再取得できるという意味ではない。原EXE、既存payload、trace、既存builder/recipeは不変。
- 新game run、cache実装、RAM注入、媒体patch、save変更、外部書込は0。公開候補は自作code・集計・説明だけで、asset、RAM、raw trace、非公開保存場所は含めない。
