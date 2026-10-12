# 明示予約64B・最小索引cacheの限定A/B結果

## 結論

**host-script依存の可逆RAM試作は、限定した第1話遷移で成立した。** 初回の同期189で得たheaderから3組・24Bを保持し、後続async179/180/181のheader再読を各1回省略した。元wrapperが数値offset/sizeを解釈して元jobへcopyし、元CD待ち・decoder・VMを自然に実行している。

黒画面focusの実測は **377→329 VSync（48短縮）**。その区間のCD要求は14→11回、93→90 sector。後続sound waitは両方162 VSyncで、黒画面側の効果と分けて集計した。12個のdecode出力、主要semantic状態の同値を確認した。

これはnative helperの完成・実機速度・全game互換性を示さない。host側のguard/copy管理はguest命令を消費しない。native配置とその実行overheadを含む比較は次段階となる。

## 実験条件と実行数

- 既存PCSX-Redux build 396 / commit `9272f4405b38affe1cf0a866691f43e628cb4a99`、OpenBIOS、interpreter/debugger/2MB/softgpu。原媒体・原EXE・saveおよび実行card複製は前後hash不変
- 同じ自然cold boot、入力時系列、既存native-title表示、英語sprite6B非表示、scoped短fade。hold180は維持
- Aは64B予約・初期化・fill・全guardを実施してhitだけ無効。Bはhitだけ有効。設定の差分がその1項目であることを検証
- 最初のmap-loop setup＋1 VSyncまで。snapshot復帰、PC/GPR強制、CD完了flag飛ばしは0
- 合計 **4起動**。初期control2回は監視契約の不足で中止、保存・復元済み。その後freeze-03でcontrol1回＋candidate1回が完走。初期candidateは起動していない

最初の中止は起動時MDECの定数table転送、2回目は同じ表示初期化の再実行による。原codeとpinned Redux sourceをread-onlyで確認し、既知callerからの完結した表示初期化transactionだけに監視を限定補足した。各epochは元EXE同一の128B tableをcommand4→6の順に各1回、busy解消まで検査。2epoch・計4転送が両runで完了した。command3/DMA1や任意の動画decodeへは拡張していない。詳細は[設計と改訂履歴](DESIGN_ja.md)、[初回中止](aborted-control-01.json)、[2回目中止](aborted-control-02.json)。

## 所有権と局所guard

原InitHeapのbase算出命令を一時変更し、既存subtractionでsizeも64B減らす。`[8015D974,8015D9B4)` を原heap契約から除外し、新base `8015D9B4` / size `0x9A650`、元と同じ上端・alignment剰余を確認。元BSS clearとその直後4B gapは変更しない。正常InitHeap復帰時にstartup命令を戻す。heapの縮小は当該プロセス中だけ残る。

arenaは24Bの原pair＋40Bのidentity/epoch/valid/checksum/canary等。同期189の成功wait復帰後、payloadに上書きされる前にcopyし、全3pair検査後にvalid=7とする。対象はexact file/mode17、index179..181、同archive identity・generation・load window・元table=-1に限定。対象外/未validは元経路へfallbackする。

global tableへのpartial pointer公開は、原wrapperの1回のtable-load命令だけ。Bの3件は直後PCで元値に復帰し、元wrapperは8Bずつ計24回のbyte readでpairを読み取った。元async jobにはoffset/size数値だけが残る。IRQ/例外、入れ子、対象外reader、directory変更、heap再初期化時の拒否・復元はguardとhost-only mockで検証した。今回の実測はasync hit3件であり、同期hitや実IRQ割込み下hitの動的網羅ではない。

通常watchだけを全access保証と扱わず、CPU watchとDMA開始前range検査、GPU linked-list全tag/payloadの有限walk、OTC下降span補正、限定MDEC source契約を併用した。両runで監視対象の外来arena writeは0、復元失敗は0。Bのarena read24回は全て対象原consumer。cache helperのhost word writeはA52/B58回で、差6回は3組のtable公開・復元。既存fade/表示書込は別計上で両run同じ。

これは実測経路の限定保証であり、未対応hostアクセスや任意DMA ownerを含む全game証明ではない。特にBIOSの一部host直接readは実行後検知となるため、違反sampleを無効にする検査であって予防barrierではない。

## 効果と同値

| 指標 | A | B |
|---|---:|---:|
| 黒画面focus VSync |377|329|
| 黒画面focus guest cycles |212,690,496|185,603,708|
| 黒画面focus CD要求 / sector |14 / 93|11 / 90|
| 後続sound wait VSync |162|162|
| load window全体 VSync |539|491|
| EFFECT header要求 |4|1|
| load window全体 CD要求 / sector |16 / 213|13 / 210|

黒focusのguest cycle差は27,086,788。後続sound waitのcycle差は4,289だがVSync差は0。全体到達は80更新早まった一方、frame周期のCIRCLE入力で後段の位相が変わるため、80をcache効果として採用しない。両runの共通観測区間で入力eventは同じ。event-call時のpad_heldのみsemantic stateに差があり、最終padは両方neutralだった。

同値を確認したもの:

- 省略した3header以外の全CD要求identity・順序
- decoder引数・長さ、および12出力・計277,353Bの全bytes
- 元VMとtitle-job順序、sound/BGM commandと引数、7semantic境界のBGM状態
- unit placement25件（生成16＋既存9）とcommit、eventの呼出・復帰
- event-call / event-return / loop-setup / final各境界のgameplay RAM7,656B
- 7境界のstartup/table/fade命令復元、最終arena原状復元、元入力hash

全2MB RAMは同一ではない。7境界で675〜1,524Bの差を保存した。arena・確認済gameplay・実観測CD destination・decode outputの差は0。既知main stack extent所属が7〜59B、登録heap残部のowner未特定領域は後半3境界で各30B、その他未分類は665〜1,443B。heap管理metadata配置も未同定である。分類は住所所属を表すだけで、広いmaskで同一扱いしたり、全てを無害と説明したりしていない。

実PCMと実VRAM captureは両条件で保持した。音声はcommand/stateとcapture存在までの検証で、試聴済み・sample同値とはしない。host wall時間は観測・captureコストを含むため速度指標に用いない。

## 検証・資料

- [集約evidence](evidence.json): timing、同値、RAM差分類、監視回数、capture集計、hash。raw trace/per-frame/per-call行やgame bytesを含めない
- [解析コード](analyze_experiment.py): 完了したprivate fixtureを読むだけ。emulatorを起動しない。通常Pythonと`-O`で出力同一
- [静的契約](cache_contract.py)・[unit tests](test_cache_contract.py): 41原命令gate、10 tests。独立reviewerの最終helper mockは51件合格
- [検証manifest](validation.json)・[公開ファイルhash](SHA256SUMS.json)

`source-design.json` と `source-design-02.json` は実行前の静的監査成果で、内部の「実行0」は作成時点を表す。最終実行結果は本報告とevidenceを参照。

## 再現条件とnative化の残作業

公開物は自作code・方法・集計のみ。既存workbenchの `episode-title/.../public` 等の配置と、権利を持つ元入力、先行baselineのprivate fixture、同一Redux/BIOSが別途必要である。`prepare_experiment.py --freeze` はfresh出力専用で、公開repoをcloneしただけですぐ起動できるportable packageではない。完了runの再実行やfixtureの再構築は今回行っていない。

native化にはhelper code自体の明示予約・格納・初期化、原codeからの到達方法、register/stack/interrupt契約、generationとvalid更新、対象外fallback、code/metadata双方の寿命・writer/DMA検査が必要。今回64Bはdata用であり、native code用の空き領域を保証しない。既存opening hookやUI保存領域を流用しない。host guard/copyをMIPSへ置き換えた後、同じ意味境界でoverhead込みA/Bを別途行う必要がある。
