# UI 4項目の比較結果と次の接続条件

## 結論

### 英語除外・短fade・索引cacheを同一媒体へnative統合

同じ第1話への自然起動で、採用済みの日本語titleと短fadeを索引cacheと統合した。ホスト側の表示・cache書込みは0。従来のcache＋runtime表示を対照として、連続1,603/1,603観測画像（日本語titleの205枚を含む）と7境界の全画面RGB、VM/BGM順、25配置、4境界のゲーム状態7,656 B、12件277,353 Bの展開結果が一致した。英語15要素は1,503回の描画判定で描画0、通常終端まで通過した。

追加RAMは400 B、既存cacheの2,048 Bとheap終端を保持。媒体長・ISO配置は変えず、対照との差はEXE330 Bとjob命令2 B（修正済みEDC/ECCを含むraw5セクタ）。日本語titleの180更新を維持した。統合後も主な暗転読込329更新、観測窓491更新で、従来native cacheと同じ更新数。前段のcache有無A/Bで377→329更新（48更新、約12.7%減）を実測したが、統合でさらに48更新減った意味ではなく、実機秒数の保証でもない。

全RAMは一致せず、今回対照との差296〜635 Bを全て計数した。意図したcode/命令差に加え、heap5〜346 B・その他7〜10 Bの影響は未証明。実音声のPCMもsample完全同値・聴感同値を主張しない。実機・他話・reset/reload・helper内部IRQは未検証。原媒体/本人saveは不変で、配布用ゲームimageの再包装は行わない。

[統合実装・限定照合・動画検証](episode-title/native-title-cache-integration/REPORT_ja.md)、[前段cache単独A/Bと失敗経緯](episode-title/index-cache-native/REPORT_ja.md)、[前段の全RAM差と限界](episode-title/index-cache-native-differences/REPORT_ja.md)。repoには自作code・集約・hashのみを保存し、原binaryや詳細frame/call記録は含めない。

[残るRAM差の分類](episode-title/index-cache-differences/REPORT_ja.md)では、全差分を保持したまま、主成分を消費済みGPU software queue、音声内部状態、clock、palette循環と同定した。未分類は0〜15Bだが、音声・stackの影響とrandom/frame由来値の下流用途も未解決であり、これを未解決全量や安全保証と扱わない。[native接続計画](episode-title/index-cache-native-plan/REPORT_ja.md)はglobal tableを書かないlocal-pointer adapterと2KiB明示予約に絞った。400B一時carrierでは現在案が収まらず、EXEの1sector拡張とSYSTEM.CNFのみの再配置が次の検査候補。計画段階では媒体生成・native実行0、全scene保証なし。

[索引の寿命・既存owner調査](episode-title/index-cache-lifetime/REPORT_ja.md)を受け、[64Bの明示予約と局所cache A/B](episode-title/index-cache-prototype/REPORT_ja.md)を実施した。[独立照合](episode-title/index-cache-review/FINAL_REVIEW_ja.md)でも、黒に対応するload区間は377→329VSync、CD要求14→11回・93→90sectorとなり、後段の音待ち162VSyncは同じだった。payload・12展開出力277,353B・BGM・VM順・25配置・4境界の主要状態7,656Bは一致。起動時の監視条件による停止2回も保持し、成功A/Bと合わせて計4起動。途中の入力位相差と全RAM675〜1,524Bの差は残り、未説明部分を安全とは認定しない。この段階はhost-script依存の限定成立だった。nativeの処理コスト・常設配置は後続結果を参照し、実機での短縮秒数は引き続き未確認。原媒体・本人saveは不変。

[長loadの1回読取計測](episode-title/load-boundary-capture/REPORT_ja.md)と[独立監査](episode-title/load-boundary-review/REPORT_ja.md)で、黒に対応する377VSyncのVM区間は14read・93sector、decoder12回は観測guest cyclesの約3.1%と確認した。黒後の音待ち162VSync・120sectorは別集計。[技術候補比較](episode-title/load-options/CANDIDATE_COMPARISON_ja.md)と[非同期索引の照合](episode-title/load-options/ASYNC_INDEX_READS_ja.md)では、EFFECT189で取得する先頭索引sectorを179/180/181でも再取得すると判明。この読取計測時点では索引保持を次候補とし、保持先・寿命・失効条件とA/Bは未検証だった。この時点の原本/native/saveは不変、新RAM書込み0。後続の明示予約A/Bは別段落に示す。実機秒への外挿はしない。

[暗転計測](episode-title/fade-timing/MEASUREMENT_ja.md)で全画面減光4回・完全黒3区間を確認し、[長黒の読取分類](episode-title/black-wait-control/REPORT_ja.md)では同期読込・展開・描画準備を同定した。削れる固定待ちの根拠は得ていない。[短fade3箇所のRAM候補](episode-title/fade-control/REPORT_ja.md)を追加1起動で試し、palette準備と配置・eventを保って再暗転を除いた。[独立監査](episode-title/fade-control-review/REPORT_ja.md)と[実音動画監査](episode-title/fade-video-review/REPORT_ja.md)を通過し、約55秒の確認動画を非公開Driveへ保存・全byte readbackした。初回ロードの黒約6.4秒は残る。本人は短fade改善を受け入れ、次に読込み待ちの改善検討を指定した。候補は常設未完で、45更新の短縮は後続入力待ちに吸収され、動画全体は短くなっていない。

[実音付き連続確認](episode-title/japanese-title-audio/REPORT_ja.md)を追加1起動で収録し、ブリーフィング会話から日本語title、map上の両軍unit表示まで約55秒を確認した。[読み取り監査](episode-title/japanese-title-audio-review/REPORT_ja.md)では1643実captureのPTSと同一実行PCMを照合、映像54.93秒／音声54.92秒、内部cut・後付け音楽なし。完成動画を非公開Driveへ保存して全byteを読み戻した。英語除去は6byte RAM候補で常設未完、末尾は既存版同値のcamera移動中、実機遅延や全話の合格ではない。

左上英語blockだけを除く[最小RAM比較](episode-title/japanese-only-prototype/REPORT_ja.md)と[独立監査](episode-title/japanese-only-review/REPORT_ja.md)で、日本語の位置・字体・180更新待ちを保った。英語3spriteの寸法6byteだけを変更し、212標本の英語帯外画素、既存semantic event、25配置・開始event・map復帰を照合した。初回は表示後の正規資産解放を監視guardが異常扱いして停止し、所有寿命に合わせた修正後1起動で正常終了した。計2起動であり、英語除去の常設媒体や全話の合格ではない。

先行のタイトル段階は[native第1話統合](episode-title/native-map-overlay/REPORT_ja.md)と[独立監査](episode-title/native-map-overlay-review/REPORT_ja.md)まで進んだ。9 payload bytesの1案を1回自然起動し、180更新・マップ上題字・声要求除外・配置/event保持を確認した。確認物は短い無音動画と比較画像。以下のRAM段階の未native表現は当時の履歴であり、全話や実機の完成宣言ではない。

タイトルの後続は[第1話8byte RAM試作](episode-title/map-overlay-prototype/REPORT_ja.md)と[独立監査](episode-title/map-overlay-review/REPORT_ja.md)。マップ上の全文・専用voice除外・25配置・開始event接続を限定確認した。Fの180更新待ちとnative化は次段階で、配布済み統合媒体への組込みはまだ行っていない。枠の比較画像は本人が見た目を採用した。以下の「最新」「未実装」は各先行段階の履歴として読む。

最新は[導入テロップ＋F風枠の統合試遊候補](integrated/opening-frames/REPORT_ja.md)。変更媒体の1起動と[独立監査](integrated/opening-frames-review/REPORT_ja.md)で代表会話まで限定確認した。以前の未統合表現は各単体試作時点を示す。タイトル・戦闘アニメ省略・戦闘移植の組込みは未完了。

会話枠の後続: [native限定候補](frames/native-prototype/REPORT_ja.md)は変更媒体からの自然起動1回を[独立監査](frames/native-review/REPORT_ja.md)で確認。先行RAM/容量段階の未native表現を更新する根拠で、全画面や導入テロップとの統合成功ではない。

会話枠の最新限定結果: [1場面RAM表示](frames/runtime-prototype/REPORT_ja.md)と[全capture独立監査](frames/runtime-review/REPORT_ja.md)は合格。[既存poolの静的再配置](frames/repack-assessment/REPORT_ja.md)は67bytes余りだが、native自然ロードと恒久所有は別検証。以下の先行段階の未実装表現は履歴として読む。

会話枠の後続根拠: [共有・寿命](frames/lifetime-check/REPORT_ja.md)、[独立監査](frames/lifetime-review/REPORT_ja.md)、[固定配置の容量/renderer契約](frames/asset-capacity/REPORT_ja.md)。初期比較で未確認だった共有と1場面の寿命を限定確認し、単純同index置換とbank11追加の問題を具体化した。

最新: [開始テロップのnative実装](opening-telop/native-fastforward/README.md)と[独立監査](opening-telop/native-fastforward-review/AUDIT.md)で、5条件と変更discからの自然起動1本を限定確認した。以下は先行する4要件比較段階の記録で、未実装/未確認表現は当時の範囲を示す。開始テロップ以外の3要件は実装未完了。

後続の[冒頭テロップ最小runtime試作](opening-telop/prototype-minimal/README.md)では対象音声除外と既存skipを5対で確認した。さらに[R1保持早送り](opening-telop/fastforward-prototype/README.md)を8run・5比較で限定確認した。この本文の観測数と未実装表現は比較段階の記録であり、最新の限定結果は各試作と独立監査を参照する。

本人指定のUI要件について、原ゲームを変更せず代表場面と処理境界を確認した。F準拠の見せ方、既存skipの存在、枠素材の移植単位、□決定の局所的な競合確認まで進んだ。**4機能の実装完了ではない。** 原本・本人saveを保全し、Fも既設PCSX-Redux/OpenBIOSと専用の空cardで観測した。

対象は第3次単品版SLPS-02530とF SLPS-01727。F完結編やComplete Boxの内部実装を同一とみなしていない。SFCの戦闘数値/育成構造を守る方針と、本人が追加指定したUI機能を分ける。

## 1. 冒頭の世界情勢説明

6件のナレーション呼出しと、別のBGM資源経路を同定した。表示側signal7→対象音声停止→表示task解除→第1話導入の局所経路がある。入力mask0820による既存の早期終了があり、既存START後の画面列とも整合する。したがって「現行版にskipが全くない」として新設しない。

残るものはSTART単独/保持/終端付近の対照、音声に音楽が混在していないか、独立した文字送り早送り。表示signalは毎tick消去される単一fieldで、taskを複数回進めるだけの早送りは終了通知を落とし得る。別の保持入力090Fによる直接解除もあり、全入力が同じcleanupを通るとは言えない。

次の限定試作前には、表示側thread11/12/14/15と音声/BGMの分離を確認する。全音声mute、opcode62全停止、ゲーム全体のclock加速は対象要件を満たさない。

## 2. 各話タイトル

代表第1話で順序が異なる。

- 第3次: ブリーフィング → map背景 → 独立タイトル → タイトル音声要求と共用sound/CD idle待ち → map復帰 → 配置 → 開始会話
- F: ブリーフィング → mapロード・既存9機配置 → 同じmap上のタイトル → 開始会話 → 操作loop

第3次の900frame自然再開で音声要求f140、共用idle成立f223、元VM復帰f301を観測。これは声の波形終端の実測ではない。Fは自然系列10,800frameとcheckpoint再現1,404frameで、重畳title、同mapの会話、通常入力による移動範囲まで確認した。Fの11runは1場面を分割/再現したもので11独立caseではない。途中の停止observerの1byte誤差は開示し、操作loop停止は修正版のrun11/f954だけを根拠にした。

表示だけ置換して既存waitをすべて飛ばす方法は採らない。独立タイトル/読み上げの除去と、map配置・開始event・入力の順を保ったoverlay位置を代表1話で組み立てる必要がある。全話に共通する唯一の入力許可flagは未同定。

## 3. 顔・会話フレーム

両版の上下会話templateは同じ配置契約で、40×8タイルの枠を使う。第3次の原枠はRAM320セル、palette176 words、画面外周5,888画素と一致した。

Fの枠mapは320セル中290セルが異なる。Fが参照する23tileの同index画素と15不透明色は第3次と全件不一致。独立した静的描画でもmapだけ差し替えた場合はF枠と一致しない。**枠map＋必要tile/CLUTの選択移植**が具体的な単位となる。

字体・顔・本文は維持する。空きtile/CLUTや、他画面の共用資源を壊さない切替/復元の寿命は未確認。原atlas全体の上書き、展開temporaryを空きRAMとみなす実装、全画面一括適用はまだ行わない。

## 4. □による戦闘アニメ省略

本人が候補をPS1の□に明確化した。保存済み最初の反撃開始行で、無入力/□単押しを各120frame比較した。□はraw/mapped0080→VM分岐5006/5007→待ち→同じ行に戻った。最終画像・監視stateは同一、全RAM差は入力repeat counterの2byteのみ。監視した結果record store、HP確定、reset等へは到達しなかった。計算関数の全入口を監視したという意味ではない。

この保存state/単押しで既存機能競合は観測されなかった。player側攻撃確認や全組合せへは一般化しない。通常決定は演出ありを残し、□を開始行だけの別決定にする案を検討できる。

初期報告のcall同定は後続試作で訂正した。演出rootと、その後に必要なmap再構成callは別である。計算/RNG、消費・報酬・event、実HP確定を各1回通し、描画/音声queueとmapへの復帰を整える境界が必要。通常攻撃/反撃1往復の結果同値から始め、撃墜・吸収・特殊効果は別条件とする。この初期検査時点ではskip本体とcleanup接続は未実装であり、後続の限定consumer試作を下記に記す。

## 検証範囲

- 新規のUI観測は第3次タイトル900frame、□対照2×120frame、F12,204frame。合計13,344frame、14プロセス分の限定観測。CPU fixture case数へ加算しない。
- 原ゲームへのpatch、本人save変更、新software installは0。frame素材の再構成はメモリ内の比較だけで、原画像/音声/ROM/展開素材を公開しない。
- producerと独立監査のhost tests、実入力再生成、破損/欠損を拒否する負対照を区別して記録した。
- 公開候補と同じsource bytesを入力付きの再現用配置へ置き、通常/-Oのhost testsと全検査を再実行した。入力treeへはリンクで参照し、元入力を変更しない。新しいemulator実行は行っていない。
- 各監査の「未確認」はその監査時点の範囲。title/frame監査時点で未確認だったF内部順は、後続の[F自然観測](episode-title/f-reference/REPORT_ja.md)と[F独立監査](episode-title/f-review/REVIEW_ja.md)で代表1話だけ補った。

次は、いずれも上記の処理境界を使った限定試作として扱う。UI要件の承認と、無制限の画面/全戦闘互換性保証を混同しない。


### □戦闘省略: 最終反撃行へ一回入力を接続

[限定runtime試作](battle-skip/square-input-prototype/REPORT_ja.md)で、同じ反撃開始行の○は従来演出・変更書込み0、□単押しは一回だけ省略要求を受け、map帰還時に残留なしを確認した。○2,379更新／□986更新。8回の乱数呼出列、結果、HP/EN、主要状態7,656 B、音声管理36 B、原commit1回が一致した。持越し□保持と□＋上の各120更新は未受理で、計算・commit・変更書込み0だった。

4runのhost試作であり、native常設・player側prompt・特殊戦闘は未確認。全RAM差31,263 Bと既存時間由来の将来seed差は保持し、補正しない。[前段の処理境界とcall訂正](battle-skip/boundary-prototype/REPORT_ja.md)、[原版の時間由来reseed](battle-skip/random-contract/REPORT.md)を根拠とする。通常○の最終2 MiBは前段原版と一致し、□の前段candidateに対する追加差は入力repeat counter2 Bだけだった。全SPUや全戦闘の同値保証ではない。

### □skip native化: coreと小loaderの有限検証

[再配置可能core](battle-skip/native-build/core/README_ja.md)は3,908 B code＋64 B stateで、4 KiB owner候補に収めた。符号/桁上がり境界を含む55 model testsが通常/-Oで合格し、元入力なしでも54 pass＋BOOT確認1 skipを再現できる。[小loader](battle-skip/native-build/loader/public/REPORT_ja.md)は自作ディスク10条件、初回確認と深い観測を含む13自然起動で、完全読込・失敗fallback・entry/IRQ復元・成功時だけの11 words公開を確認した。原gameはこのfixtureに含まない。

[容量・搬入の根拠](battle-skip/native-loading/REPORT_ja.md)に沿った別候補媒体で、既存BOOT/導入/枠/title/cacheを保持する準備段階。実gameのcold boot、常駐4096 Bのwriter/stack安全性、native □戦闘は未実証。起動時の全body CRC32コストはこの小fixtureの評価対象外で、速度改善を主張しない。repoは自作source・hash・集約だけで、原本・個別観測・snapshotを含まない。
