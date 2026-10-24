# UI比較で挙がった要件

> **2026-10-24 要件更新：** [現行要件正本](CURRENT_SCOPE.md)が本書に優先する。SFC戦闘・育成移植と武器改造除外の計画は全面中止し、PS1ゲームシステムを維持する。対象は既存演出、戦闘skipの不具合修正、修正確認後のカイ・シデンLv1「根性」→「偵察」に限定する。以下は過去の判断・研究/実装証拠であり、旧「現行」「必須」「次工程」は現在の実装指示ではない。本文は履歴として保持する。


> **現行範囲（2026-10-18）:** Linuxネイティブ版へ従来のUI改善を引き継ぐ。SFC戦闘・育成仕様と敵味方の武器改造除外は再び実装要件となった。本文にある2026-10-13の「戦闘関連はskipのみ」は一時的な縮小の履歴であり、現在の実装対象を限定しない。[Linux要件](LINUX_NATIVE_PORT.md)を優先する。既存のPS1側実装成功をLinux版の実装完了とみなさない。

PS1単品版『第3次』とFの比較から、本人が指定した変更を蓄積する。本人の観察、確定した要件、解析・実装の完了は分ける。Fの全UIやゲームルールを一括採用する記録ではない。

## 2026-10-13時点の追加範囲（履歴）

本人指定「今実装済みのものに加えて、戦闘関連はスキップのみの変更とする」（message 1791932227.511209）。以下の既得UI成果を保持し、戦闘関連の追加対象はUI-004の演出skipだけとする。SFC能力値・計算式等の移植と未実装の武器改造除外は当面対象外。過去の限定診断結果は履歴として残す。

UI-004は代表反撃1往復の外部スクリプト試作まで成立し、native常設は未完成。本文末尾に記した安全停止は継続し、今回の範囲縮小を停止解除と扱わない。新たなUI項目や戦闘仕様の変更を広げず、各成果の未確認範囲も保持する。

本人の期待は完成保証ではなく、何をどこまでできるかの確認（message 1791932306.656629）。この更新では新実装・ゲーム実行は行っていない。 以下の各段階に残る「次は」「継続」等は記録当時の予定であり、現行scopeや安全停止を上書きしない。

## 確認物の渡し方

2026-10-12 本人指定。見た目の変更は前後比較画像を数点、動きの確認は必要に応じた短い動画を優先する。ゲームイメージは毎回再包装せず、操作確認や統合の節目に渡す。確認物は既存の非公開Drive成果領域へ保存する。画像による見た目確認と、native起動・状態遷移の動作検証は分ける。

会話枠は、同じ場面の異なる顔・台詞を選んだ前後比較画像2枚を保存し、全内容の読み戻しを確認した。原版と実際の統合版captureを無修整で並べたもので、新しいゲーム実行は行っていない。

2026-10-12 本人が比較画像を確認し「イメージ通り」と評価したため、提示した会話枠の見た目を採用する。これは全画面の配置・所有・操作互換性の合格を意味しない。

## UI-001 新規開始直後の世界情勢説明テロップ

2026-10-11 本人指定。対象は**新規ゲーム開始直後、第1話の前提となる世界情勢を説明するテロップだけ**。

### 確定した要件

- このテロップに付いているナレーション音声を除外する。
- 全文を飛ばして通常の次場面へ進むスキップ機能を付ける。
- 表示を追いながら文字送りを速める早送り機能を付ける。
- 本文と音楽を保全する。

スキップと早送りは別機能。全音声、戦闘voice、会話voice、他場面のナレーションを一括削除する指示ではない。

### 状態と未確定の技術事項

要件は確定。[最小runtime試作](../analysis/ps1-ui/opening-telop/prototype-minimal/README.md)で6個の音声caseだけを既存待機へ戻す6byte候補を検証した。自然終端と4種の既存skip/保持、計5対で表示state・BGM制御・正常終了・最初の第1話導入会話への復帰が一致した。自然発火は音声1〜5で、6番は静的/host確認のみ。この段階では常設パッチと早送りは未実装だった。後続の早送り試作は次段落を参照。対象script、6音声呼出し、別BGM資源、終了signal→音声停止→表示task解除は同定済み。既存の入力mask 0x0820早期終了があるため、スキップをゼロから新設する前提は置かず、必要な入力・終了条件を確認して要件を満たす。音声stream内のBGM混在は未試聴で、sound処理全体を停止しない。保持mask 0x090Fには別の直接解除があり、全入力を同じcleanup経路とみなさない。

全文skipは第3次の既存STARTまたは○の単独押下で成立することを実測した。この機能を再利用し重複実装しない。○保持も1条件だけ確認したが、全保持時間/全入力を保証しない。[早送りruntime試作](../analysis/ps1-ui/opening-telop/fastforward-prototype/README.md)ではR1保持を最小操作案として8run・5比較を限定確認した。保持中だけ専用表示の内部更新を最大2回にし、解除後は1回へ戻る。START/○と非zero signalを優先して追加更新を止める。R1は本場面の観測範囲で既存skipと競合しなかった。後続の[native実装](../analysis/ps1-ui/opening-telop/native-fastforward/README.md)は元callback内416 bytes・追加RAMなしで5条件と自然disc起動1本を限定確認した。thread15のPC一致だけではinactive recordを誤認するため、実際に16threadを処理した同更新と既知wait PCの両条件へ限定し、元のthread数/表示pointer再読込みも保持した。最終signalとSTART/○を優先し、1callback最大2更新・描画1回・register/stack復元を実測。保持/解除/skipと第1話導入を確認したが、全入力/全話/他変更との統合回帰・実機・音響試聴は残る。Fに同じ機能があると推測して採用しない。

### 合否条件

1. 通常表示: 指定ナレーションが鳴らず、本文/BGM/通常第1話への遷移が保たれる。
2. 全文スキップ: 表示中のどの許可タイミングでも、表示/音声待ち/queueを残さず同じ次場面へ一度だけ進む。
3. 早送り: 全文スキップと混同せず、表示順と本文を保つ。保持式/切替式等の方式に応じた解除後の速度、終端付近の挙動を確認する。
4. 入力境界: 押しっぱなし、連打、skipと早送りの重なり、終端直前/遷移中で二重遷移や入力持越しを起こさない。
5. 音声/状態: ナレーションの停止・未開始・完了それぞれで正常終了し、BGMや後続音声、VM stack、表示stateを壊さない。
6. 回帰: 新規開始の説明以外の音声・戦闘音声を不意に除外しない。

原本と本人saveは変更せず、局所検証と実ゲームでの自然遷移確認を区別する。追加指摘は別項目として追記し、この対象を黙って拡張しない。


## UI-002 各話タイトルをマップ上で表示

2026-10-11 本人指定。本人の比較観察では、第3次はブリーフィング後に独立したタイトル画面を挟み、タイトルの読み上げがある。一方Fはマップを表示して、その上にタイトルを表示したままシミュレーション画面へ移行する。この第3次の演出への違和感は本人の評価であり、ここでは後者の表示順を要件にする。

### 確定した要件

- 第3次の独立した各話タイトル画面と、そのタイトル読み上げを除外する。
- ブリーフィング終了後にマップを表示し、そのマップ上で各話タイトルを表示する。
- タイトル表示後は同じマップからシミュレーション操作へ移る。F準拠の遷移とする。
- ブリーフィング本文・分岐、マップ・配置を維持する。他場面の音声を一括除外しない。

### 状態と未確定の技術事項

要件は確定。[第1話RAM試作](../analysis/ps1-ui/episode-title/map-overlay-prototype/REPORT_ja.md)で8byte案を原版と各1回比較し、[独立監査](../analysis/ps1-ui/episode-title/map-overlay-review/REPORT_ja.md)で配置25件・開始event・最初のmap-loop setupへの接続を照合した。後述のnative版では第1話1起動を確認した。両版の第1話を限定観測した。第3次はmap背景→独立title/音声要求→map復帰→配置、Fはmapロード/既存配置→同map上title→開始会話→操作loopの順。Fの動作を本人の観察だけで推測した段階から進んだが、全話共通の単一入力許可flagまで同定したわけではない。表示時間、操作割当、画面効果の細部は既存動作の根拠を確認する。

### 合否条件

1. 通常遷移: ブリーフィング完了後、独立タイトル画面や読み上げを挟まず、マップ上に正しい話数・タイトルを一度表示する。
2. 状態接続: マップ・配置・branch・開始eventを保ち、eventの飛越しや二重実行を起こさない。
3. 入力境界: load/タイトル表示/入力解放の順を保証し、押しっぱなしや連打を後続操作に不意に持ち越さない。
4. 表示・音声: タイトル終了時の描画stateと対象音声queueを整え、BGMや会話・戦闘音声への影響を確認する。
5. 対象範囲: 第1話の代表確認から始め、各話に共通する処理と個別分岐の未確認範囲を明示する。1例で全話の成立を宣言しない。

### 第1話の限定接続結果と表示時間

[制御境界](../analysis/ps1-ui/episode-title/overlay-boundary/REPORT_ja.md)と[描画資産・F待ち値](../analysis/ps1-ui/episode-title/render-assets/REPORT_ja.md)から、独立背景呼出しの局所skip、mapbit保持、title専用enqueueの停止だけを選んだ。元のglyph job・signal/cleanup・配置後の開始eventを保ち、Fの配置前倒しは移植していない。

RAM試作は16生成＋9既存配置、開始eventの入口/復帰、最初の84/00 setupと翌VSync停止までを確認した。44,004bytesの対象scenario/state/unit領域が一致し、他のsound要求14件の列も同一。全RAM一致・波形/聴感・実入力許可flag・全話の保証ではない。

voice待ちを除くとsignal14→cleanup開始は84→2framesとなったが、signal14以前に全文が見える標本があるため可読時間を2framesとはしない。Fのroot待ち180更新と第3次102更新を原consumer/保存stateで確認した。後続案では既存待ちを180へ寄せ、追加待ちを重複させない。glyph登場と重なるため、可読時間までFと同一とは主張しない。

### 180更新のnative限定統合

[自然起動1回](../analysis/ps1-ui/episode-title/native-map-overlay/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/episode-title/native-map-overlay-review/REPORT_ja.md)で、既存導入／枠版へEXE8byte＋raw title file1byteだけを加えた。全246,255sector中の差は3sector、元font・71UI maps・導入callback・SCEを保持。RAM/PC/GPR注入、外部EXE、snapshot復帰なしで、180VSync待ちと25配置commit、開始event復帰、first map setup翌VSync停止を確認した。

unit/raw/state7,656bytesは4地点で一致。広い44,004bytesの差6byteは既存導入ナレーションredirectに一致し、全RAM一致とはしない。title以後の他sound要求12件の順とBGM引数を確認。host入力解除とgame側pressed/held=0を別々に記録した。84/00をhardware入力許可flagとは呼ばない。

実画面212枚を2VSync間隔で記録し、短い無音確認動画と原版比較PNGを保存・readbackした。67連続標本、132VSync幅で全文と背景を確認したが、非標本frame／他parityや可読時間のF完全一致は未証明。この時点では本人のタイトル見た目評価を待っていた。後述の再検討で英語除去案へ進む。全話への一般化やゲームimageの再納品は行っていない。

### 2026-10-12 見た目の再検討

本人は最初のmap重畳案を従来よりよいと評価した一方、左上の英語titleを余計と感じると指摘した。したがって、この初案の段階では見た目は未採用だった。後続の英語除去＋短fade改善の確認動画は本人受入れ済みで、当初の評価と常設統合の完了は区別する。

SFCの「ブリーフィング→暗転→タイトル→回転しながらmap登場」のうち、回転してmapが現れる演出は採用しない。Fの切替とtitle、またはmapへ切り替えた後にSFC風の中央日本語titleを出す案は比較候補として残すが、全面的な演出移植は決定していない。

その後の本人提案を優先し、まず現在案の左上英語block（Scenario行と英語話名）だけを除く最小候補を比較する。日本語の話数・話名、位置、字体、既存の待ちと復帰順を余計に変更しない。確認物は実描画の画像・短動画とし、RAM比較・媒体への常設・本人の採用判断を区別する。

### 左上英語除去の限定比較

左上英語blockだけを除く[最小RAM比較](../analysis/ps1-ui/episode-title/japanese-only-prototype/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/episode-title/japanese-only-review/REPORT_ja.md)で、日本語の位置・字体・180更新待ちを保った。英語3spriteの寸法6byteだけを変更し、212標本の英語帯外画素、既存semantic event、25配置・開始event・map復帰を照合した。初回は表示後の正規資産解放を監視guardが異常扱いして停止し、所有寿命に合わせた修正後1起動で正常終了した。計2起動であり、英語除去の常設媒体や全話の合格ではない。

本人はさらに、ブリーフィングからmapへ移る直前からユニットが表示されるまで、ゲーム実音を含む連続動画で確認するよう指定した。途中cut・音楽差替えをせず、実PCMと映像時刻を検査する。制御ログや先行無音動画だけで音付き確認を済ませたとは扱わない。

[実音付き連続確認](../analysis/ps1-ui/episode-title/japanese-title-audio/REPORT_ja.md)を追加1起動で収録し、ブリーフィング会話から日本語title、map上の両軍unit表示まで約55秒を確認した。[読み取り監査](../analysis/ps1-ui/episode-title/japanese-title-audio-review/REPORT_ja.md)では1643実captureのPTSと同一実行PCMを照合、映像54.93秒／音声54.92秒、内部cut・後付け音楽なし。完成動画を非公開Driveへ保存して全byteを読み戻した。英語除去は6byte RAM候補で常設未完、末尾は既存版同値のcamera移動中、実機遅延や全話の合格ではない。

### 実音動画への暗転フィードバック

2026-10-12 本人は、ブリーフィング後の長い暗転と、title前後で繰り返し暗くなる点を指摘した。この指摘時点ではtitle案は未採用で、短い反復fadeと資産準備中の黒画面を分けて改善する方針とした。全てのwaitを無効化する仕様ではない。

既存動画の実PCMに対応するPTSを計測し、画面全体の減光4回、採取画面で完全黒3区間を確認した。最長の黒は6.37秒。タイトル前後には約0.28秒、0.28秒、0.27秒の短い減光がある。2VSyncごとの採取であり、未採取の1frameまで完全黒回数を保証しない。

長黒中の80/00・90/01・map 80/01は、異なる資産の同期読込・展開・描画初期化を含む。観測済み共有CD値がidleでも、下位readerのsector残数と完了handshakeは別に管理される。削れる固定演出待ちや重複readは未確認。短fadeだけを対象に、必要なpalette準備、title job、map・配置・開始event・通常復帰を保つ局所候補を検証する。

[暗転計測](../analysis/ps1-ui/episode-title/fade-timing/MEASUREMENT_ja.md)で全画面減光4回・完全黒3区間を確認し、[長黒の読取分類](../analysis/ps1-ui/episode-title/black-wait-control/REPORT_ja.md)では同期読込・展開・描画準備を同定した。削れる固定待ちの根拠は得ていない。[短fade3箇所のRAM候補](../analysis/ps1-ui/episode-title/fade-control/REPORT_ja.md)を追加1起動で試し、palette準備と配置・eventを保って再暗転を除いた。[独立監査](../analysis/ps1-ui/episode-title/fade-control-review/REPORT_ja.md)と[実音動画監査](../analysis/ps1-ui/episode-title/fade-video-review/REPORT_ja.md)を通過し、約55秒の確認動画を非公開Driveへ保存・全byte readbackした。初回ロードの黒約6.4秒は残る。本人は短fade改善を受け入れ、次に読込み待ちの改善検討を指定した。候補は常設未完で、45更新の短縮は後続入力待ちに吸収され、動画全体は短くなっていない。

2026-10-12 本人は反復fadeを除いた確認動画を了承し、残る読込み待ちについて他の技術も含めて改善検討を指定した。短fade改善の見た目受入れとして記録する。完成物PS1必須は継続し、CD読込・展開・転送・同期待ちを分解してPS1上で成立する案を比較する。常設統合や最大短縮量の確定を意味しない。

[長loadの1回読取計測](../analysis/ps1-ui/episode-title/load-boundary-capture/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/episode-title/load-boundary-review/REPORT_ja.md)で、黒に対応する377VSyncのVM区間は14read・93sector、decoder12回は観測guest cyclesの約3.1%と確認した。黒後の音待ち162VSync・120sectorは別集計。[技術候補比較](../analysis/ps1-ui/episode-title/load-options/CANDIDATE_COMPARISON_ja.md)と[非同期索引の照合](../analysis/ps1-ui/episode-title/load-options/ASYNC_INDEX_READS_ja.md)では、EFFECT189で取得する先頭索引sectorを179/180/181でも再取得すると判明。この読取計測時点では索引保持を次候補とし、保持先・寿命・失効条件とA/Bは未検証だった。この時点の原本/native/saveは不変、新RAM書込み0。後続の明示予約A/Bは別段落に示す。実機秒への外挿はしない。

[索引の寿命・既存owner調査](../analysis/ps1-ui/episode-title/index-cache-lifetime/REPORT_ja.md)を受け、[64Bの明示予約と局所cache A/B](../analysis/ps1-ui/episode-title/index-cache-prototype/REPORT_ja.md)を実施した。[独立照合](../analysis/ps1-ui/episode-title/index-cache-review/FINAL_REVIEW_ja.md)でも、黒に対応するload区間は377→329VSync、CD要求14→11回・93→90sectorとなり、後段の音待ち162VSyncは同じだった。payload・12展開出力277,353B・BGM・VM順・25配置・4境界の主要状態7,656Bは一致。起動時の監視条件による停止2回も保持し、成功A/Bと合わせて計4起動。途中の入力位相差と全RAM675〜1,524Bの差は残り、未説明部分を安全とは認定しない。この段階はhost-script依存の限定成立だった。nativeの処理コスト・常設配置は後続結果を参照し、実機での短縮秒数は引き続き未確認。原媒体・本人saveは不変。

[残るRAM差の分類](../analysis/ps1-ui/episode-title/index-cache-differences/REPORT_ja.md)では、全差分を保持したまま、主成分を消費済みGPU software queue、音声内部状態、clock、palette循環と同定した。未分類は0〜15Bだが、音声・stackの影響とrandom/frame由来値の下流用途も未解決であり、これを未解決全量や安全保証と扱わない。[native接続計画](../analysis/ps1-ui/episode-title/index-cache-native-plan/REPORT_ja.md)はglobal tableを書かないlocal-pointer adapterと2KiB明示予約に絞った。400B一時carrierでは現在案が収まらず、EXEの1sector拡張とSYSTEM.CNFのみの再配置が次の検査候補。計画段階では媒体生成・native実行0、全scene保証なし。

### 英語除外・短fade・索引cacheを同一媒体へnative統合

同じ第1話への自然起動で、採用済みの日本語titleと短fadeを索引cacheと統合した。ホスト側の表示・cache書込みは0。従来のcache＋runtime表示を対照として、連続1,603/1,603観測画像（日本語titleの205枚を含む）と7境界の全画面RGB、VM/BGM順、25配置、4境界のゲーム状態7,656 B、12件277,353 Bの展開結果が一致した。英語15要素は1,503回の描画判定で描画0、通常終端まで通過した。

追加RAMは400 B、既存cacheの2,048 Bとheap終端を保持。媒体長・ISO配置は変えず、対照との差はEXE330 Bとjob命令2 B（修正済みEDC/ECCを含むraw5セクタ）。日本語titleの180更新を維持した。統合後も主な暗転読込329更新、観測窓491更新で、従来native cacheと同じ更新数。前段のcache有無A/Bで377→329更新（48更新、約12.7%減）を実測したが、統合でさらに48更新減った意味ではなく、実機秒数の保証でもない。

全RAMは一致せず、今回対照との差296〜635 Bを全て計数した。意図したcode/命令差に加え、heap5〜346 B・その他7〜10 Bの影響は未証明。実音声のPCMもsample完全同値・聴感同値を主張しない。実機・他話・reset/reload・helper内部IRQは未検証。原媒体/本人saveは不変で、配布用ゲームimageの再包装は行わない。

[統合実装・限定照合・動画検証](../analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)、[前段cache単独A/Bと失敗経緯](../analysis/ps1-ui/episode-title/index-cache-native/REPORT_ja.md)、[前段の全RAM差と限界](../analysis/ps1-ui/episode-title/index-cache-native-differences/REPORT_ja.md)。repoには自作code・集約・hashのみを保存し、原binaryや詳細frame/call記録は含めない。

## UI-003 顔・会話枠をF準拠に置換

2026-10-11 本人指定。まずブリーフィングの顔・会話を囲むフレームをFのものへ置き換え、可能な範囲で他画面のフレームも置換する。顔グラフィック本体や台詞の変更ではない。

### 要件と接続条件

- ブリーフィングの顔・会話枠を最初の代表対象とする。
- 他画面は共通枠・個別枠を候補一覧化し、置換可能性を確認して対象を広げる。全画面の一括置換完了とは扱わない。
- 本文・顔画像・選択肢・表示順・入力機能を保ち、表示領域、palette、文字/顔位置、ロード寿命を照合する。
- 共用atlasやpaletteを変更する場合、字体・アイコン・他画面の描画まで不意に変更しない。

初期比較では第3次/Fの上下会話template一致、40×8枠map、F参照23tileと15不透明色の差を確認した。続く[共有・寿命検査](../analysis/ps1-ui/frames/lifetime-check/REPORT_ja.md)は原版の上下会話からclose後120framesまでを観測し、全23tileの他entry共有、通常CLUT転送、fontの共有bank3、後続によるatlas末尾64tile相当の使用を確認した。[容量・契約検査](../analysis/ps1-ui/frames/asset-capacity/REPORT_ja.md)では元atlas recordの固定配置は417〜418 bytes超過し、bank11直接指定はextra mapへ分岐するためdata-only追加の成立とは扱えない。元nonzero tileを保つ別slot・通常map内bank候補と所有領域の再配置を限定検証する。安全な恒久専有、全画面、取得/復元の完全性は未証明。表示試作と常設disc実装は区別し、代表上下windowの画素・文字/顔位置・遷移・既存操作を別途照合する。

### 代表上下枠の表示試作

[RAM試作](../analysis/ps1-ui/frames/runtime-prototype/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/frames/runtime-review/REPORT_ja.md)で、原版自然起動の1場面を同入力で比較した。元zero tile23個とbank7に限る候補、template4/5のmap注入で、顔/文字/枠外は不変、上下F外周各5,882 opaque pixelsは全対象captureで一致、close後120framesまで完走した。入力・台詞VM・音制御eventも一致。音響波形同一の主張ではない。素材はclose時に手動復元しておらず、他phaseの所有・全画面・常設実装は未証明。

producer解析器は顔差の集計のみ、外周良好1枚のみでもpassする弱点があるため、今回の受入は別decoderと全capture強制検査を持つ独立auditを根拠にする。原版Fからの期待値再計算と破壊負対照を含む。

[固定pool再配置](../analysis/ps1-ui/frames/repack-assessment/REPORT_ja.md)は旧record形式を保ち67bytes余る。font90,112bytesとresource1..70はdecoded不変。resource0とbank7のテーマ置換、70table words、font参照のLUI/LW符号carry更新を必要とする。元resource0を別途保持する余裕はなく、RAM試作のtemplate限定dispatchと同一契約ではない。当時はこの1案の自然ロード/表示を次の限定確認とした。後続結果は次節に保存済み。

### 固定pool案のnative限定確認

[枠native](../analysis/ps1-ui/frames/native-prototype/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/frames/native-review/REPORT_ja.md)で、枠だけを反映した媒体の自然起動1回が成立。RAM/PC/GPR注入・外部EXE・snapshotなし。元font90,112bytesと他70logical UI mapsを保持し、119標本画面はRAM候補と全画素一致、F外周1,070,524画素・顔291,200画素・文字色分類182,005画素に差なし。VSync非同期PCの685差を開示し、住所移動以外の入力frame/VM/BGM/state等は一致した。初回bootからresource0/bank7を置換するので元map fallbackはない。menu3枚は候補側観測だけで、全画面/恒久所有/他native変更との統合はこの単位では未確認。当時は既存導入テロップ版との統合確認を次の対象とした。後続結果は次節に保存済み。

### 導入テロップとの統合確認

[固定1案の統合](../analysis/ps1-ui/integrated/opening-frames/REPORT_ja.md)と[独立監査](../analysis/ps1-ui/integrated/opening-frames-review/REPORT_ja.md)を追加。変更集合/所有範囲の衝突0、52sector限定の媒体から自然起動1回。R1保持/解除、R1＋STARTの優先、ナレーション0、cleanup8495→次VM8496を確認し、以後111標本画面・182active枠・顔・文字は先行枠候補と同値。早送りによる導入8標本、非active raster1件、起動以来CLUT転送−28、非同期PC645差を別記し、全RAM/全命令同一とはしない。○skipは先行導入版で確認済みの同一callbackを保持し、今回統合では未再試験。限定試遊用包装は旧版別名で、CHD直接起動ではなくBIN試験とroundtrip一致による確認。

## UI-004 戦闘開始決定時の□によるアニメ省略

2026-10-11 本人指定の独自UI機能。戦闘シーンをスキップする機能を加える。メニュー新設を避け、戦闘開始を別ボタンで決定した場合に省略する案。最初の「y」表記は本人の追加回答でPS1の**□（square）**に明確化された。

### 確定要件と条件付き操作案

- 戦闘アニメーションの省略機能を追加する。
- 戦闘開始決定時の□を候補とし、その時点の既存機能との競合を確認する。未使用とはまだ断定しない。
- 通常の決定操作では演出ありを保持する案を基本とする。新しいmenuを前提にしない。
- 当該戦闘の計算結果・必要な乱数呼出・HP/EN/弾数・報酬・event更新を省略したり二重適用したりしない。元の時間由来再seedは維持し、演出短縮後の将来seedを固定する独自処理は追加しない。画面演出省略を、独自の戦闘バランス変更と混同しない。

### 合否条件

1. 決定入力: □と通常決定・取消・既存ショートカットの優先順、押下/保持/同時押しを確認する。
2. 結果同値: 同じ開始stateで演出あり/省略の結果recordとゲームstate、必要な乱数進行が一致する。
3. 攻撃/反撃: 1往復を代表例とし、計算・消費・確定を各1回通す。表示用残量と本HPを同じものとして扱わない。
4. cleanup: 音声・表示queue・task・入力stateを整えてmapへ戻り、後続eventを飛ばさない。
5. 特殊境界: 撃墜、反撃不能、吸収・特殊効果等は別の未確認条件として残す。通常1往復の合格で全戦闘対応を宣言しない。

初期入力検査時点では省略処理未実装だった。保存済み最初の反撃開始行で、無入力と□単押しを各120frame比較した。□は同じ行に戻り、監視した結果store/HP確定地点へ到達せず、終端画像と戦闘stateは一致した。RAM差は入力repeat counterの2byteだけ。このstateの単押しで既存機能競合は観測されなかったが、player側攻撃確認や全入力組合せは未検証。当時のcall同定は下記の後続試作で訂正した。演出rootの後のmap再構成callを保つ必要がある。


### □戦闘省略: 最終反撃行へ一回入力を接続

[限定runtime試作](../analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md)で、同じ反撃開始行の○は従来演出・変更書込み0、□単押しは一回だけ省略要求を受け、map帰還時に残留なしを確認した。○2,379更新／□986更新。8回の乱数呼出列、結果、HP/EN、主要状態7,656 B、音声管理36 B、原commit1回が一致した。持越し□保持と□＋上の各120更新は未受理で、計算・commit・変更書込み0だった。

4runのhost試作であり、native常設・player側prompt・特殊戦闘は未確認。全RAM差31,263 Bと既存時間由来の将来seed差は保持し、補正しない。[前段の処理境界とcall訂正](../analysis/ps1-ui/battle-skip/boundary-prototype/REPORT_ja.md)、[原版の時間由来reseed](../analysis/ps1-ui/battle-skip/random-contract/REPORT.md)を根拠とする。通常○の最終2 MiBは前段原版と一致し、□の前段candidateに対する追加差は入力repeat counter2 Bだけだった。全SPUや全戦闘の同値保証ではない。

### □skip native化: 再配置後の読取り診断で保留

[新配置媒体](../analysis/ps1-ui/battle-skip/native-build/shifted-layout/public/README_ja.md)は原BOOT・素材を保ち、旧版との差3sectorで生成・監査した。[実行診断](../analysis/ps1-ui/battle-skip/native-build/shifted-runtime/REPORT_ja.md)では、最初のmap前に背景画像列の次header候補とhelper先頭が一致し、原処理が4 B読もうとする地点で停止した。書込み衝突とは区別し、読取りの安全性・新配置の採用は未認定。101入力pinは不変。

残る戻り分岐・caller継続の解析が環境側の内容審査で中断したため、同解析と後続実行は保留。native通常／□戦闘比較は未成立で、未知Readを許可して先へ進めていない。完了済みsource・集約のみ保存した。約6.974 guest秒の起動増があるwrapperは製品搬入に不採用のまま。
