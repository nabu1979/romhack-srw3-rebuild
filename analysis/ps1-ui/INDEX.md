# PS1 UI・演出の限定比較

本人指定の4項目を、第3次単品版 SLPS-02530 とF SLPS-01727の原素材・代表観測から調べる。SFC戦闘数値の移植とは別のUI要件である。

要件の正本は [UI要件記録](../../requirements/UI_NOTES.md)。ここにある解析コード・数値・hashは調査の成果で、完成版ゲームへ適用済みのpatchではない。

## 現在の入口

### 英語除外・短fade・索引cacheを同一媒体へnative統合

同じ第1話への自然起動で、採用済みの日本語titleと短fadeを索引cacheと統合した。ホスト側の表示・cache書込みは0。従来のcache＋runtime表示を対照として、連続1,603/1,603観測画像（日本語titleの205枚を含む）と7境界の全画面RGB、VM/BGM順、25配置、4境界のゲーム状態7,656 B、12件277,353 Bの展開結果が一致した。英語15要素は1,503回の描画判定で描画0、通常終端まで通過した。

追加RAMは400 B、既存cacheの2,048 Bとheap終端を保持。媒体長・ISO配置は変えず、対照との差はEXE330 Bとjob命令2 B（修正済みEDC/ECCを含むraw5セクタ）。日本語titleの180更新を維持した。統合後も主な暗転読込329更新、観測窓491更新で、従来native cacheと同じ更新数。前段のcache有無A/Bで377→329更新（48更新、約12.7%減）を実測したが、統合でさらに48更新減った意味ではなく、実機秒数の保証でもない。

全RAMは一致せず、今回対照との差296〜635 Bを全て計数した。意図したcode/命令差に加え、heap5〜346 B・その他7〜10 Bの影響は未証明。実音声のPCMもsample完全同値・聴感同値を主張しない。実機・他話・reset/reload・helper内部IRQは未検証。原媒体/本人saveは不変で、配布用ゲームimageの再包装は行わない。

**2026-10-13 録画訂正:** 旧動画の10ms粒度PCM時刻による不均等なコマ間隔を確認。[新規の全VSync収録・実音声の訂正版](episode-title/recording-correction/README.md)は原版／改造版の取得あり・なし4起動で負荷を比較し、3365／3205枚を欠落なく等間隔に表示した。音声速度は変更せず、約33msの短期同期残差と約1.5%のwall遅延は明示する。演出確認用で、実機性能の合格ではない。

[統合実装・限定照合・動画検証](episode-title/native-title-cache-integration/REPORT_ja.md)、[前段cache単独A/Bと失敗経緯](episode-title/index-cache-native/REPORT_ja.md)、[前段の全RAM差と限界](episode-title/index-cache-native-differences/REPORT_ja.md)。repoには自作code・集約・hashのみを保存し、原binaryや詳細frame/call記録は含めない。

[残るRAM差の分類](episode-title/index-cache-differences/REPORT_ja.md)では、全差分を保持したまま、主成分を消費済みGPU software queue、音声内部状態、clock、palette循環と同定した。未分類は0〜15Bだが、音声・stackの影響とrandom/frame由来値の下流用途も未解決であり、これを未解決全量や安全保証と扱わない。[native接続計画](episode-title/index-cache-native-plan/REPORT_ja.md)はglobal tableを書かないlocal-pointer adapterと2KiB明示予約に絞った。400B一時carrierでは現在案が収まらず、EXEの1sector拡張とSYSTEM.CNFのみの再配置が次の検査候補。計画段階では媒体生成・native実行0、全scene保証なし。

[索引の寿命・既存owner調査](episode-title/index-cache-lifetime/REPORT_ja.md)を受け、[64Bの明示予約と局所cache A/B](episode-title/index-cache-prototype/REPORT_ja.md)を実施した。[独立照合](episode-title/index-cache-review/FINAL_REVIEW_ja.md)でも、黒に対応するload区間は377→329VSync、CD要求14→11回・93→90sectorとなり、後段の音待ち162VSyncは同じだった。payload・12展開出力277,353B・BGM・VM順・25配置・4境界の主要状態7,656Bは一致。起動時の監視条件による停止2回も保持し、成功A/Bと合わせて計4起動。途中の入力位相差と全RAM675〜1,524Bの差は残り、未説明部分を安全とは認定しない。この段階はhost-script依存の限定成立だった。nativeの処理コスト・常設配置は後続結果を参照し、実機での短縮秒数は引き続き未確認。原媒体・本人saveは不変。

[長loadの1回読取計測](episode-title/load-boundary-capture/REPORT_ja.md)と[独立監査](episode-title/load-boundary-review/REPORT_ja.md)で、黒に対応する377VSyncのVM区間は14read・93sector、decoder12回は観測guest cyclesの約3.1%と確認した。黒後の音待ち162VSync・120sectorは別集計。[技術候補比較](episode-title/load-options/CANDIDATE_COMPARISON_ja.md)と[非同期索引の照合](episode-title/load-options/ASYNC_INDEX_READS_ja.md)では、EFFECT189で取得する先頭索引sectorを179/180/181でも再取得すると判明。この読取計測時点では索引保持を次候補とし、保持先・寿命・失効条件とA/Bは未検証だった。この時点の原本/native/saveは不変、新RAM書込み0。後続の明示予約A/Bは別段落に示す。実機秒への外挿はしない。

[暗転計測](episode-title/fade-timing/MEASUREMENT_ja.md)で全画面減光4回・完全黒3区間を確認し、[長黒の読取分類](episode-title/black-wait-control/REPORT_ja.md)では同期読込・展開・描画準備を同定した。削れる固定待ちの根拠は得ていない。[短fade3箇所のRAM候補](episode-title/fade-control/REPORT_ja.md)を追加1起動で試し、palette準備と配置・eventを保って再暗転を除いた。[独立監査](episode-title/fade-control-review/REPORT_ja.md)と[実音動画監査](episode-title/fade-video-review/REPORT_ja.md)を通過し、約55秒の確認動画を非公開Driveへ保存・全byte readbackした。初回ロードの黒約6.4秒は残る。本人は短fade改善を受け入れ、次に読込み待ちの改善検討を指定した。候補は常設未完で、45更新の短縮は後続入力待ちに吸収され、動画全体は短くなっていない。

[実音付き連続確認](episode-title/japanese-title-audio/REPORT_ja.md)を追加1起動で収録し、ブリーフィング会話から日本語title、map上の両軍unit表示まで約55秒を確認した。[読み取り監査](episode-title/japanese-title-audio-review/REPORT_ja.md)では1643実captureのPTSと同一実行PCMを照合、映像54.93秒／音声54.92秒、内部cut・後付け音楽なし。完成動画を非公開Driveへ保存して全byteを読み戻した。英語除去は6byte RAM候補で常設未完、末尾は既存版同値のcamera移動中、実機遅延や全話の合格ではない。

- タイトルの最新比較: [左上英語だけを除くRAM候補](episode-title/japanese-only-prototype/REPORT_ja.md)。日本語と復帰を第1話で維持し、[独立監査](episode-title/japanese-only-review/REPORT_ja.md)済み。この単体比較時点では採用判断待ちだった。後続の英語除去＋短fade改善の確認動画は本人受入れ済み。同一媒体へのnative統合は冒頭の最新結果を参照する。SFC中央titleの画像は[未取得](episode-title/sfc-reference/REPORT_ja.md)として残す。
- 冒頭テロップ: nativeのナレーション除外・R1保持早送り・既存START/○skipを限定確認済み。[会話枠との統合候補](integrated/opening-frames/REPORT_ja.md)は変更媒体からの自然起動1回でSTARTを再確認。全話/音響試聴/CHD直接起動は未確認。
- 各話タイトル: [180更新のnative限定統合](episode-title/native-map-overlay/REPORT_ja.md)と[独立監査](episode-title/native-map-overlay-review/REPORT_ja.md)で、map上題字・title専用voice除外・25配置/開始event接続を第1話1起動で確認。全話・実機・非標本frameは未検証。
- 顔/会話フレーム: 元UI pool内の再配置でF風の上下枠をnative化し、代表1場面を導入テロップ版と統合した。[独立監査](integrated/opening-frames-review/REPORT_ja.md)で顔/文字/全対象外周を照合。全画面と未知consumerの所有は未証明。
- 戦闘アニメ省略: 代表反撃開始行の□単押しを無入力と各120frame比較。ここでは既存機能競合を観測しなかった。後続の通常1往復consumer試作は下記を参照。□入力は後続試作で最終反撃行だけ接続した。native常設・特殊境界は未実装。

## 読み方と再現上の制約

固定版の原入力と私有snapshot/captureは含めない。各報告のhash・CLI・再現配置条件を満たす入力を別途用意する。公開結果の整合性検査、host負対照、原ゲーム命令の観測、ゲーム改変後の受入れ検証を区別する。

「通常/-O各N tests」は同じhost test methodを二方式で走らせたもの。自然観測のrun/frame数は武器fixture等のCPU case数に加算しない。

今回の代表例が成立しても、全話・全入力・全画面・特殊戦闘や改変後save/loadの互換性を保証しない。原本・本人saveは保全し、実装前に対象state・描画・音声・入力の所有者と終了順を決める。

## 個別の根拠

- [冒頭テロップ](opening-telop/initial-inspection/REPORT.md) / [独立監査](opening-telop/initial-review/AUDIT.md)
- [第3次の各話タイトル](episode-title/initial-inspection/REPORT.md) / [F第1話](episode-title/f-reference/REPORT_ja.md)
- [F準拠の会話フレーム](frames/initial-inspection/REPORT_ja.md) / [title・frame独立監査](review-title-frames/REPORT_ja.md)
- [□決定の初期検査（call同定の訂正は後続試作を参照）](battle-skip/initial-inspection/REPORT_ja.md)

## 保存内容の検査と再現配置

`python -B verify_saved.py` で本文・hash・代表結果を検査できる。`python -B -m unittest -v test_saved` と `python -O -B -m unittest -v test_saved` は各9 test。元入力付きの8 suiteは各108 test、合計は通常/−O各117 method。F独立監査67負対照は別集計。10種類の実入力reportを各modeで再生成し、保存本文と20件すべて一致した。[集計](VALIDATION.json)を参照する。

個別報告のCLIが例示する移設先名と、この保存先名は異なる場合がある。F producerの実際の保存先は `episode-title/f-reference`、独立監査は `episode-title/f-review`。明示pathを取るCLIにはこれらの保存先と、hashが一致する私有入力/captureを渡す。

冒頭テロップと□検査の一部は既存作業treeへの相対参照を持つ。このまま任意directoryから起動できる保証ではない。再検証では公開sourceを次の配置へ複製し、既存入力を読取参照した。原入力やRAM/captureは本repoには含めない。

- `opening-telop/initial-inspection` / `opening-telop/initial-review`: 同名の保存directory
- `episode-title/initial-inspection/public`: 保存 `episode-title/initial-inspection`
- `ui-frames/initial-inspection/public`: 保存 `frames/initial-inspection`
- `ui-review/title-frames`: 保存 `review-title-frames`
- `episode-title/f-reference/public`: 保存 `episode-title/f-reference`
- `episode-title/f-review` / `battle-skip/initial-inspection` / `battle-skip/initial-review`: 同名の保存directory
- 入力側は `private/inputs`、`private/tools`、`private/f-ui-reference`、既存 `battle-handoff/private`、各報告で指定する `private-title-resume`/F・□ capture treeを必要とする。実行時のhash照合と各CLIの説明に従う。

[F独立監査](episode-title/f-review/REVIEW_ja.md)、[□独立監査](battle-skip/initial-review/REPORT_ja.md)、[比較結論](REPORT.md)も参照。入力がない場合は保存本文検査までで、実入力再現やゲーム動作を実行したことにはならない。

## 冒頭テロップの最小試作（比較後の進捗）

[6byte runtime候補と5対の結果](opening-telop/prototype-minimal/README.md) / [独立監査](opening-telop/prototype-review/AUDIT.md)。対象音声caseだけを除外し、START/○の既存全文skipを再利用する。自然終端・早期START・中盤○・○保持・終端近くSTARTで、表示state/BGM制御/終了順/最初の導入会話への復帰が一致した。

この追加段階は11run（入口1＋5対10）、host42 tests各mode、独立8負対照各mode。比較段階の117 testsとは別集計で、SFC/PS1 CPU fixture数へ加算しない。source版は各run hashに結び付け、公開sourceだけを再現配置へ移して再検査する。元入力付きの再検査には上のworking tree配置へ `opening-telop/prototype-minimal` と `prototype-review` を加え、対応する私有traceを別途用意する。

一致したのは全0xA2C-byte表示stateで、全画素/全文の連続目視ではない。BGM制御の保全は音響的同一性の証明ではない。6番caseの自然発火、全入力時刻/保持、常設パッチは未確認。早送りはこの段階では未確認で、次の独立試作へ続く。

## R1保持中の早送り（独立runtime試作）

[仕様・8run/5比較・再現入口](opening-telop/fastforward-prototype/README.md) / [独立監査](opening-telop/fastforward-review/AUDIT.md)。R1保持中は専用表示の内部更新を最大2回、離すと1回。START/○による全文skipとsignalを優先し、rendererは1callbackに1回のまま。

保持候補は5,495論理更新を維持してcallbackを5,495→2,763、終端Vsyncを5,495→2,905へ短縮した。通常/保持/解除で論理visual-stateと副VM呼出し列が一致し、5本文ブロックは保存画面の独立目視と画面内矩形でも確認した。全画素一致や正確な実時間2倍は主張しない。object比較から除いた10byteは、原rendererが再生成するshape cacheだけと独立確認した。

今回のhost50 tests各mode、review host5 tests各mode、private rawへの独立16負対照各modeは別集計。公開allowlistだけで動くtests/保存検査と、私有trace付きの数値再計算を区別する。原SFC/PS1 CPU fixture数は変わらない。

常設化にはMIPS hook、コード/状態の配置と容量、常設実行物による同じ受入れ・他場面への統合回帰が必要。BGM制御を保持するが音楽の実時間位置は早送り前と変わり、音響試聴は未実施。今回のゲーム実行は既定8runのみで、保存再検査のための追加実行はない。

## 開始テロップnative実装と媒体copy

[実装・5条件＋自然起動](opening-telop/native-fastforward/README.md)、[独立監査](opening-telop/native-fastforward-review/AUDIT.md)、[3sectorの媒体生成](opening-telop/native-disc-patch/README.md)、[差分再生](opening-telop/native-disc-patch/distribution-patch/README.md)。前節の常設化未完了はそのruntime段階の記録で、この更新が後続結果となる。

元callbackの416 bytes内で実変更323 byte、ナレーションscriptは6 byteだけ。追加heap/static RAMなし。元の32-byte stack frame内の未使用slotへs2を保存復元する。stale threadの誤認を防ぎ、元の動的pointer/count再読込みを保持した。自然起動では外部EXE/snapshot/PC・RAM書込みなしで、discの全EXE payloadと対象scenario blockを自然ロードした。5,497更新の初期2件を区別し、残る5,495件のvisual/object/subVM列を既存baselineへ照合、第1話導入を600frame観測した。

公開onlyのhost検査はproducer14、review14、media20、delta13件を通常/-Oで実行。reviewはtest_mips_modelとtest_publicを指定し、原命令を読む132合成比較はprivate入力付き別集計。保存rawからの再計算・12semantic負例も別であり、従来SFC501/PS1973 CPU fixturesに加算しない。新ゲームprocessは失敗2＋snapshot成功5＋自然起動成功1の計8。保存再検査に新ゲーム実行はない。

開始テロップだけのnative試作で、他UI/戦闘変更は未組込。実機・他emulator・全話・音響試聴は未確認。repoには原本/変更image/新byte差分JSON/BIOS/save/raw traceを含めない。配布候補はprivate成果として別管理し、媒体・差分README内の未配布表現は各component凍結時点を示す。

## 会話枠の共有・寿命・固定配置の境界

[原版の共有・寿命検査](frames/lifetime-check/REPORT_ja.md)、[独立監査](frames/lifetime-review/REPORT_ja.md)、[atlas/map容量検査](frames/asset-capacity/REPORT_ja.md)。元template4/5から上下会話close後120framesまでの1本を根拠に、直接同index置換を除外した。71entries/70recordsの全他70entriesがF枠の23tile集合を参照する。可視1388 VSync中CLUT転送1364回であり、毎VSyncという意味ではない。fontのpixel領域は別でもCLUT bank3は共通所有。末尾64tilesは後続転送があり永久freeではない。

元zero slots259..281へ23tileを追加して旧nonzero tilesを保つ固定案でも、atlas streamは4353/4354 bytesで元3936-byte上限を417/418 bytes超える。map87-byte節約は非連続なので自動で吸収できない。bank11は通常mapではなくextra mapへ分岐し、観測40layer captureの描画gateは全て0。16bank tableだけでは追加可能と判断しない。これらは特定配置の不成立であり、所有poolの再配置や限定hookの普遍的不可能性ではない。

公開only host検査はproducer9・review13・capacity9件を通常/-Oで実行、skip0。元入力と保存rawからの別directory再計算も両modeで公開JSONへ一致。新ゲームrunは再検査に追加していない。元観測1本とhostテストを既存SFC501/PS1973のCPU fixture件数へ加算しない。動的/direct consumer全網羅、palette/slot永久専有、全画面、実機は未確認。各componentは当段階を固定した記録で、後続の表示試作・常設配置検証とは分ける。

## F風会話枠の1場面表示と固定pool案

[RAM表示試作](frames/runtime-prototype/REPORT_ja.md) / [独立監査](frames/runtime-review/REPORT_ja.md) / [元UI poolの再配置](frames/repack-assessment/REPORT_ja.md)。先行する「未実装」「容量超過」は同index置換・固定record配置段階の記録で、この1場面RAM表示とpool単位の静的案が後続となる。disc常設や全画面の成立とは分ける。

成功1対は自然coldbootで開始し、f10202で両枠close、f10322で終了。入力等10,091選択events、全34,760 primitives中24,520完全同一・10,240枠UV/CLUTのみの差を照合。独立監査は元Fを別decoderで展開し、上下同時89captures×各5,882 opaque pixelsを全照合、加えて片枠期間も照合した。117periodic＋initial/finalの119組で顔、捕捉raster buffer、枠外、bank7外paletteに差なし。rasterはzero62組/nonzero57組であり、同一だけを全文字保持の証明にはしない。文字領域は両方向のbank3非zero色で分類し、182,005画素差0を別に確認した。全11,807eventsも明示したmode/注入byte数以外一致した。初回のobserver guard停止2runを含めemulator開始4回で、保存再解析に新runはない。

公開producerは顔1画素の差をhard failせず、外周は1captureだけ良好でも通る弱点がある。保存実データの合格とvalidator一般の弱さを区別する。現受入gateは全対象captureを強制し、良好1＋破損88、顔1pixel、bank7外palette1byte等を拒否する独立audit。producer sourceを成功runの履歴として保持し、単独PASSを十分条件にしない。

固定poolはmap再圧縮315＋同一16/17 record dedup85＋resource0置換87＝487 bytes削減、atlas/font増加420を吸収して67bytes余る。旧font90,112bytesと非対象70logical mapsのdecodedを保持し、外側の元所有spanを超えない。font slotは80038144へ移り、LUI carryも更新する。low即値だけなら80028144を誤参照する負対照を含む。元resource0 fallback追加は111bytes不足し、prefix省略案は不採用。

RAM試作のmap dispatchはtemplate4/5限定だが、pool案は共通resource0自体を置換する。bank7/zero slotsの恒久専有、未知dynamic consumer、dedup後pointer identity依存、全話・実機・他変更との統合は未確認。次は候補1本の自然loader実行を観測し、別案の無期限探索へは広げない。

## 会話枠native候補の1起動

[実装・媒体・自然起動](frames/native-prototype/REPORT_ja.md) / [独立監査](frames/native-review/REPORT_ja.md)。枠のみ、元UI pool内67byte余りの固定1案。元font・非対象UI map decodedを保持し、EXE69,682byteの差は主に再圧縮と住所移動を含む。全246,255 sectors中49だけ変わり、header/subheader・他file・音track不変、元/候補98sectorのEDC/P/Qを独立照合した。

自然coldboot1回で全EXE・atlas・map・fontをロードし、同じf10202でclose→f10322終了。119定期/端点標本の全8,834,560画素と34,760primitiveがRAM試作と同一。元版との顔・文字色画素・枠外差0、F外周1,070,524画素一致。font bufferは62zero/57nonzeroで、同一だけを全文字の証明にせず、元font・5,348文字sprite・182,005文字色画素を併用した。

意図したfont/record住所の移動は名前付きfieldだけ正規化。11,806共通eventの非同期PC差685（入力8、state_change673、progress3、map_change1）は開示し、それ以外fieldは一致。命令lockstepとはしない。初回atlasも変わり、menu3枚は候補側観測のみ、既知AddPrimのmenu捕捉0を安全性証明にしない。

公開only host検査はproducer18・review12、実データ負対照はproducer9・review32を通常/-Oで確認。保存再解析・EXE再構築と公開evidence一致、追加game runなし。従来SFC501/PS1973 CPU fixtureへ加算しない。resource0/bank7のglobal置換、dedup pointer identity、未知consumer、全話・実機・導入テロップとの統合は別条件として残す。次は承認済み導入nativeとの代表統合1本で、全画面探索へは広げない。

## 導入テロップとF風枠の統合試遊候補

[統合code・1回の自然起動](integrated/opening-frames/REPORT_ja.md) / [最小独立監査](integrated/opening-frames-review/REPORT_ja.md)。導入323B＋枠69,682BのEXE実変更・所有範囲は衝突0。導入callback、font90,112B、非対象70UI mapsを保持。52sectorだけの変更媒体を自然ロードし、注入なしでR1保持/解除・START優先・ナレーション0と代表会話を確認した。

cleanup8495→次VM8496を実測し、同じ絶対frame以降111標本全画素、34,380primitive、182枠のF外周1,070,524画素、顔291,200画素、文字色182,005画素を照合。導入中8標本は時間変化の対象として別扱い。非activeのf8535 raster8156B差、前半CLUT転送−28、後半非同期PC645差を開示し、全state同一とはしない。15testsはprivate入力依存で、公開only synthetic15という集計にはしない。

別名のprivate試遊包装はCHD verify・全BIN roundtrip・track/index・ZIP CRC/分割再結合・原本からの差分再生を確認。CHD自体の直接起動、全話/全画面/実機は未確認。先行の「導入との統合未確認」は各単体段階の履歴であり、この1起動が限定的な後続根拠となる。4要件すべての完成や戦闘移植の組込みを意味しない。

## 第1話タイトルをマップ上へ接続する限定試作

[制御](episode-title/overlay-boundary/REPORT_ja.md) / [resource・VRAM・F待ち値](episode-title/render-assets/REPORT_ja.md) / [8byte RAM pair](episode-title/map-overlay-prototype/REPORT_ja.md) / [独立監査](episode-title/map-overlay-review/REPORT_ja.md)。元title jobと双方向signalを保ち、背景呼出しだけを同長branchで飛ばし、mapbitを維持し、専用voice enqueueだけをNOPにした。原版/候補の各1 runで配置16＋9・開始event・最初のmap setupまで進み、44,004bytesの対象ゲーム領域・14他sound要求の列が一致した。全RAMには13,705bytesの差が残るため全state同一とはしない。

全文が明瞭な既存標本はtitle入口から+240/+270frames。signal14→cleanup2framesは全文可視時間ではなく内部同期区間。Fはroot delay180、第3次は102であり、後続native案は同じ既存待ちを180へ寄せる。MAP_EFF.BINのraw全fileと保存RAMの一致から同長1byte変更の保存先を接続済みだが、このpairでは未変更。配布済み媒体の変更や全話合格とは区別する。

枠比較画像2枚は非公開Driveへ保存・全内容readbackを確認し、本人が提示枠の見た目を採用した。今後も見た目は画像、動きは短動画を優先し、毎回のゲームイメージ再包装は行わない。

今回sourceの再現配置は、保存`episode-title/overlay-boundary`・`map-overlay-prototype`・`map-overlay-review`を各同名workbench directoryの`public/`へ戻す。`render-assets`はworkbenchの同名directoryへ置く。private入力/captureは各CLIとhashの契約どおり別途配置する。control9 testsはsynthetic、RAM producer16 testsはpure5＋private recorded11、独立audit27 testsはすべてprivate入力依存。privateなしで16/27全試験を実行できるとの主張ではない。

## 第1話タイトルのnative統合と視覚確認物

[1回の自然cold boot](episode-title/native-map-overlay/REPORT_ja.md) / [独立監査](episode-title/native-map-overlay-review/REPORT_ja.md)。既存opening＋F風枠版から9 payload bytes／3sectorの差に限定し、自然EXE・job load全体、180VSync、生成16＋既存9配置、開始event復帰、12284F停止を確認した。対象unit/state7,656bytesは一致。広いpool内の6byte差は既存opening redirectであり、全RAM一致ではない。

native1起動と原版RAM対照では開始方法と会話入力scheduleが異なるため、全traceのlockstep一致は主張しない。opening callback区間等14,928eventは同一、cleanup後8831〜9094Fの観測tailには入力/VM/CD差がある。rawfont90,112bytes、callback416bytes、71UI mapsは静的保持、今回のframe atlas6loadとUI map27decodeも一致した。

題字は212標本で記録し、船の動く矩形を除いた67連続標本が明瞭な全文画像と一致。2VSync標本であり非標本frame／他parityは未検査。確認用無音MP4と比較PNGだけをprivate Driveへ保存し、全内容readbackを確認した。ゲームimageの再包装はしていない。

再現配置は保存`episode-title/native-map-overlay`と`native-map-overlay-review`をworkbenchの同名directory内`public/`へ戻し、固定hashのprivate入力と既存helperを配置する。producer14 testsはpure5＋private9、review17 testsはpure3＋private14。正常/-Oの実入力reportはbyte一致し、追加CPU fixtureや追加game runはない。


### □戦闘省略: 最終反撃行へ一回入力を接続

[限定runtime試作](battle-skip/square-input-prototype/REPORT_ja.md)で、同じ反撃開始行の○は従来演出・変更書込み0、□単押しは一回だけ省略要求を受け、map帰還時に残留なしを確認した。○2,379更新／□986更新。8回の乱数呼出列、結果、HP/EN、主要状態7,656 B、音声管理36 B、原commit1回が一致した。持越し□保持と□＋上の各120更新は未受理で、計算・commit・変更書込み0だった。

4runのhost試作であり、native常設・player側prompt・特殊戦闘は未確認。全RAM差31,263 Bと既存時間由来の将来seed差は保持し、補正しない。[前段の処理境界とcall訂正](battle-skip/boundary-prototype/REPORT_ja.md)、[原版の時間由来reseed](battle-skip/random-contract/REPORT.md)を根拠とする。通常○の最終2 MiBは前段原版と一致し、□の前段candidateに対する追加差は入力repeat counter2 Bだけだった。全SPUや全戦闘の同値保証ではない。

### □skip native化: 再配置後の読取り診断で保留

[新配置媒体](battle-skip/native-build/shifted-layout/public/README_ja.md)は原BOOT・素材を保ち、旧版との差3sectorで生成・監査した。[実行診断](battle-skip/native-build/shifted-runtime/REPORT_ja.md)では、最初のmap前に背景画像列の次header候補とhelper先頭が一致し、原処理が4 B読もうとする地点で停止した。書込み衝突とは区別し、読取りの安全性・新配置の採用は未認定。101入力pinは不変。

残る戻り分岐・caller継続の解析が環境側の内容審査で中断したため、同解析と後続実行は保留。native通常／□戦闘比較は未成立で、未知Readを許可して先へ進めていない。完了済みsource・集約のみ保存した。約6.974 guest秒の起動増があるwrapperは製品搬入に不採用のまま。
