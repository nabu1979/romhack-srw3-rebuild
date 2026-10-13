# 通常startup所有・disc搬入の有限確認

2026-10-13。次のlive能力adapterは**戦闘だけの別診断媒体**を優先する。原版からBOOTを1sectorだけ伸ばし、既存SYSTEM.CNF移動契約を再利用する案。採用済みUI/title/cacheとの統合は後続であり、今回新assembly・媒体生成・native実行は0。

## 結論と範囲

前[配置分割host gate](../split-live-stat-adapter/README.md)の元関数1540/1652 B、外部820/832 Bという構造を維持する。外部の仮住所8015E304はUI/cacheの後ろだったが、単体版では**元heap先頭を明示予約**する。偶然使われない穴を探す作業ではない。

|契約|単体診断の紙上値|
|---|---|
|原版に対する追加owner|[8015D974,8015DCB4)、832 B|
|heap初期化引数|base8015DCB4、size9A350、和801F8004|
|元のA0計算の変更点|800542C8の下位operand、delayのADDI +4は保持|
|既知8192 B固定copyまでの差|2552 B。未知owner不在の証明ではない|
|追加owner内訳|guard/戻り780 B、表40 B、末尾padding12 B|
|仮table位置|8015DC80|
|BOOT追加payload|[8013C000,8013C800)、2048 B|
|起動copy入口の予算|76 B、128 B枠。元loaderのSP/RAを24 B frameで保存復元|
|copy source→destination|[8013C080,8013C3C0)→新owner、208 words|
|ディスク|BOOT601→602 sectors、SYSTEM.CNF61 Bだけ230643→232455|

この新住所での再assembly/host比較はまだ行っていない。以前の797 host条件を住所変更後の合格として転記しない。能力・地形の範囲は2機体/2pilot/2武器、宇宙、L1〜4。予測・当否/RNG・資源writerは元PS1、診断専用で配布版ではない。

## 今回確認できたstartup

原EXE c15799…と完成済みUI/cache EXE 2c8fb0…をhashで固定し、既知startup [80054274,8005431C)だけを再照合した。clear部は完全同一。後段の変更は既存heap operandとcache初期化J/NOPの3wordだけ。新たなwriter探索はしていない。

- 元clear [8013BE70,8015D970)は今回単体案でも保持。追加sectorのcarrierはこのclearの中に入り、copy/FlushCache/元entryへの復帰を先に終える必要がある。
- 新ownerはclear終端より4 B後であり、元heapから832 Bを差し引く。原引数の+4を独自修正せず、引数上端801F8004を保つ。free heapや全stack余裕を数値保証したものではない。
- cache/title codeもmetadata初期化hookも単体版に入れない。元80054308以降は原命令を保持する。戦闘guardはimmutable code/tableで、新しい持続state・guard用stackを追加しない。bootstrapの一時24 B frameは別。
- loaderのflat payload→bootstrap copy→FlushCache→元BSS clear→元stack/heap初期化、という順序を要件にする。元headerや空きbyteだけで所有を推定しない。

検査器初版は既知delayをADDIUと誤指定して停止した。実際はADDI +4であり、原命令を変えず検査器を訂正した。統合案の追加copy予算も既存title copyの44 Bを使って計算し直した。これは自作検査の訂正で、原版不具合ではない。

統合案の記録も[startup-evidence.json](startup-evidence.json)へ保持する。現UI予約の後に832 Bを取る場合、追加copy入口は164 B予算/176 B枠、新EXE sectorに収まる。しかしBOOTは603 sectorsとなりZ_SMAPへ重なるため、今回は選ばない。

## discの閉じた確認と採る契約

[有限metadata確認](disc-metadata.md)で、Z_SMAPはfile ID16、名前slotとISO extent [230644,232089)を照合。SDKの位置fieldはISO directory extentを変換入力とし、size/nameもdirectoryから24 B recordへ入る。ただしゲームfile16への格納点・別の直接LBA経路・変換callee内部は未確認のまま閉じた。

Z_SMAPは1445 sectors、完成済み版の残tailは149 sectorsなので単独のtail移動は不可。+1 sector移動もdirectory232089へ衝突する。広い再配置へ進まず、**Z_SMAPを移動しない単体診断**に切り替える。

再利用する[既存媒体audit](../../../ps1-ui/episode-title/index-cache-native/media-summary.json)は原版EXE/BINの同じhashも対象にしている。元BOOTの直後230643を追加sectorにし、SYSTEM.CNFだけ既知232455へ移す。root22ではBOOT sizeとSYSTEM LBAの両endian fieldだけを更新し、他file/extent/path table/CUE/trackは保持する。SYSTEM本文61 Bのhash、元選択sectorのformat/zero/parity、全変更sectorのEDC/P/Qを出力側で再照合する必要がある。既存の少数直接参照検査・自然boot成功は全scene保証ではない。

## 次の有限gateと停止条件

1. **媒体なしの生成/host検査:** 832 Bを新住所へ再assemblyし、3つの実J、table pointer、branch/load delay、5caller対象外、元fallback、RA/SP/callee-save/全storeと旧325/357を再確認。76 B予算のbootstrapは208-word copy、FlushCache、実incoming SP/RA復元を局所試験する。サイズ・ABI不一致なら生成段階で止める。
2. **別名媒体を作る前の整合:** 原版hashと採用するSYSTEM移動契約を再gate。EXEで変更可能なのは診断関数・heap operand・header entry/size・追加sector。生成を許可された段階でも原本へ書かず、他file/LBA/trackと全媒体byte差・EDC/P/Qを独立照合する。
3. **その後の限定native計画:** 原版の同じ新規開始controller/使捨てcardでcoldboot→既存GM一往復→mapまで。loader搬入、copy前source、copy後ownerを全CPU read/write/executeとDMA重複で監視し、初回使用前の全832 B一致と以後の不変を確認。認めるowner accessはbootstrap208 storeと生成済guard/code/tableの読取・実行のみ。未知アクセス、監視欠落、元入力からの逸脱、未対応補正/対象、二重commitなら停止。observerは観測/停止だけで成功値を注入しない。

新ownerの全phase寿命・IRQ/stack・reset/re-entry・save/load・retail BIOS/実機はこの計画では未証明。固定一戦の診断許容と、製品が任意状態を処理できることを混同しない。未知アクセスの原因が停止済みTIM/parser/caller解析を要するなら、その候補を不成立として止める。同解析を再開して安全性を後付けしない。

## 検証と再現

- [inspect_startup.py](inspect_startup.py)は2つの既存EXEを読取るだけ。既知span/hash、clear、signed offset、heap引数を検査し、紙上案を出力する。
- [test_startup.py](test_startup.py)は7 tests、通常/-O一致。2336 B案の既知copy衝突、alignment、負signed offset、半開区間、単体版の1sector収容と未証明flagを検査。
- [inspect_metadata_witness.py](inspect_metadata_witness.py)の意味解析対象は4span/1352 B。原BIN新規読取0。通常/-Oの集約出力一致。[metadata-witness.json](metadata-witness.json)
- 原EXE/既存統合EXEの読取後hash一致。原binary、個別命令dump、RAM、private URLやpathは成果物に含めない。新software導入0、ゲーム実行0、媒体生成0。

この単位の完了は搬入・所有の条件と次の最小設計の確定であり、native適用成功ではない。
