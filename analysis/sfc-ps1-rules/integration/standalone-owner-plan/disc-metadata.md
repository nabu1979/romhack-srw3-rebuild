# Z_SMAP の有限 metadata 確認

2026-10-13。既存 main `0eb35719a7315829c69d9b4dd1e3cb546eeb10e1` の自作資料と、本調査で確認した原EXEの限定1352 Bを対象とする。新ゲーム実行・媒体生成・原本変更・外部writeは0。

## 結論

Z_SMAP.BIN は既存資料上の file ID16であり、原EXEの名前slot `8011D178` は `800101E4` の `\\Z_SMAP.BIN` を指す。SDKの既知名前lookupは一致した既存24 B metadata recordを返す。このrecordへ入る位置・size・nameはISO directory recordを入力とすることまで確認できた。しかし、ゲーム側で file ID16 のLBAが初期化される点はこの有限範囲からは確定しない。名前が存在することを、固定LBA参照がないことや移動可能性の証明にはしない。

媒体容量は独立した障害である。Z_SMAPは2,958,992 B、1445 sectors、元extent `[230644,232089)`。完成済cache/title版BOOTは `[230042,230644)` の602 sectorsで、さらに1 sector伸ばすとZ_SMAP先頭へ重なる。

- 既存ISO未割当tailは `[232455,232605)` の150 sectorsだったが、完成済版はSYSTEM.CNFが232455を使用する。残る最大149 sectorsに1445-sectorのZ_SMAP全体は入らない。
- Z_SMAPを1 sector右へずらすだけでも終端が232090となり、既存directory sector232089と衝突する。
- したがって「Z_SMAPだけをtailへ移す」「Z_SMAPだけを+1する」はどちらも成立しない。全discの再配置探索はしていない。別fileやdirectoryを連鎖移動する案を本調査へ追加しない。

## 入力identityと既存根拠

原BIN pinは既存ownership-assessment、media-summary、restoration-summaryと照合した `e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7`。今回原BINは読まない。原EXE pinは `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`、1,230,848 Bで、全hashをidentity検査にのみ使った。

主な既存資料:

- `analysis/sfc-ps1-rules/integration/exe-ownership-plan/ownership-assessment.json`: Z_SMAP extent、ISO directory sector、BOOT衝突、未証明のLBA依存。
- `analysis/ps1-ui/episode-title/index-cache-native-plan/{REPORT_ja.md,evidence.json,track-evidence.json}`: data-track境界と最大150-sector候補。ISO未割当をowner不在と同一視しない。
- `analysis/ps1-ui/episode-title/index-cache-native/media-summary.json` と `media-audit.py`: 完成済SYSTEM.CNF移動契約、既知SDK span、BOTH-endian ISO fields、raw sector整合。
- `analysis/ps1-ui/opening-telop/initial-inspection/inspect_opening.py`: file ID16と上記名前slot/string。
- `analysis/ps1-ui/episode-title/index-cache-lifetime/{REPORT_ja.md,evidence.json,owner-contracts.json}`: index tableと所有契約の区別。既存報告を読んだだけで、そこで扱うarchive parserを再読・再解析していない。

## 今回の原EXE witness

`inspect_metadata_witness.py` は原EXEをread-onlyで開き、identity確認後、次の4範囲だけを意味解析対象として取り出す。

|範囲|bytes|SHA256|
|---|---:|---|
|`[8011D178,8011D17C)`|4|`03e5683b4c0c8d30dc2354cec410700efc9258bb42f61af293283345dcbf969e`|
|`[800101E4,800101F0)`|12|`f2dcfc1562f68dc76061abbdb94e0609d4eb2e038173de0b7929a9bc99b68856`|
|`[800FFBDC,800FFE78)`|668|`58ddf5a21231e1a90f693ffe000a504fb9fcaa723c7938d35bf67f7b6d61c798`|
|`[80100200,8010049C)`|668|`59f9a9fe874a85b87107dcfb38299d5b14dc5caa64931775763ec4f3386346f0`|

SDK spanのhashは既存media-summary内の第1・第2SDK witnessと一致する。第1spanの先頭は関数途中であり、entry引数のregister設定は範囲外。その不足を隠してSDK名・signatureを確定しない。

確認できたmetadata契約:

1. 入力パス先頭のbackslashを要求し、path componentを処理する。
2. `80100200` を呼んだ後、名前領域 `8013D150` を起点に24 B stride、最大64件で候補を照合する。
3. record baseは `8013D148`、名前は `record+8`。一致時 `[800FFDD8,800FFE08)` で6word・24 Bを出力register s6の指す先へcopyし、内部record pointerを返す。非一致／失敗は0。
4. このcopy点は既存metadataの受け渡し地点であり、ゲームfile16のLBAの初期確定点とは断定できない。

続いて、明示された第2span内で以下の生成点を確認した。

1. `80100200` は渡されたdirectory IDとcache ID slot `80125960` を比較し、一致する場合は既存recordを再利用する。
2. 不一致時には既知read calleeへ1 sector、directory buffer `8013ED48` を指定する。このread callee自体は今回読まない。
3. `801002F4/F8` が各ISO directory recordのlittle-endian extent（record+2..+5）をloadし、`80100308` でa0へ渡す。`8010030C` の既知callee `800FE2BC` 呼出しではa1が24 B SDK record先頭となる。この位置変換callee内部を読んでいないため、出力のMSF/BCD表現や+150の算式は今回の新しい確定事項にしない。
4. `8010031C/20` がISO record+10..+13のlittle-endian file sizeをloadし、`80100328/2C` でSDK record+4へstoreする。
5. 通常file名はISO record+32の長さ、+33のbytesをSDK record+8へcopyしてNUL終端にする。先頭2件のdirectory特殊名は別扱い。
6. 最大64件、24 B stride、入力bufferの1 sector上界で止め、`80100424` でdirectory IDをcacheへ記録する。64件未満なら次の名前先頭へNULを入れる。

したがって「ISO extentがSDK位置fieldの変換入力へ接続される点」と「size/nameがSDK recordへ保存される点」はここまでで閉じる。ゲーム側file16への引渡し先・別の直接LBA経路は依然未確認。loader内部はISO両endian片をここで比較していないため、将来の媒体作成側には両方一致の検査が必要となる。

通常Pythonと `-O` の集約出力はbyte-identical。入力のstat signatureも不変。検査は命令実行・エミュレーションをしない。raw命令列・EXE bytes・RAM・ディスクpayloadは保存しない。

## 移動検討に不足する契約

- ISO extentからSDK record先頭の位置表現への変換callee内部。ISO由来extent入力とsize/name copy点は今回確認済み。
- ゲームのfile ID16から、そのSDK lookupを経てLBA（またはMSF）を保持するゲームtableへ至る初期化と再初期化。
- 既存名前lookup以外のZ_SMAP直接LBA参照や、古いmetadata保持を除外できる限定根拠。名前tableの存在と少数SDK spanだけでは全経路を否定しない。
- 別の成立した媒体配置。新候補の容量、当該sectorのowner、重複、Mode2/Form1、EDC/P/Q、両endian directory field、track/CUEの保持契約を独立に検査する必要がある。

未知caller、全EXEのfile/LBA総当たり、TIM内容・終端reader・caller継続の解析には入らない。通常戦闘adapter単体の既存BOOT+1sector契約再利用案を優先したため、このmetadata生成点で有限確認を終了する。これ以上のSDK／callee／caller／file16格納点は探索しない。UI/cache統合に必要な広いdisc再配置の調査へ継続しない。

この結果は移動・新媒体・native実験の許可でも成功予測でもない。
