# PS1 第3次・新規開始直後の世界情勢テロップ: 初期読取調査

## 結論

**対象場面、6個の音声呼出し、既存の入力による早期終了、後続の第1話導入への復帰箇所を局所的に接続できた。** 実装・原本変更・新しいゲーム実行は行っていない。

- 本人の要望は、このテロップだけのナレーション除外、全体スキップ、別操作の早送り。本文・音楽・それ以外の声／戦闘音声は保存する。
- 音声は `VOICE2.STR` のXA経路、BGMは `F_BGM.BIN` の別コマンド／別資源経路に接続した。ただし音声クリップを試聴しておらず、その中に音楽が混ぜられていないという証明はまだない。
- **既存の早期終了候補がある。** 対象の副スクリプトには入力mask `0x0820` から終了signal 7へ進む経路があり、既存の自然実行でも対象表示中のSTART後にテロップを抜けている。「現在はスキップが一切ない」とは扱わない。
- 独立した早送りの成立は未確認。既存の終了経路と、文字の進行速度を変更する経路は別に検討する。
- 必要な原disc・EXE・scenario・既存画像／snapshotはローカルに揃っている。追加取得が必要なファイルはない。未取得なのは狭い範囲の実行時観測と音声内容の確認である。

## 対象の固定

SLPS-02530、原EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。原disc・scenarioのhashも `evidence.json` に固定した。

既存 `phase-trace` の公開記録と私有replayの画素hashを照合し、以下を目視した。画像そのものは出力しない。

1. run01終端: New Game後の世界情勢説明と宇宙背景。
2. run02終端: 続く世界情勢説明と地図背景。run02にはコントローラ入力がない。
3. run03: frame30でSTARTを押しframe45で離す。frame300は黒画面、frame600はブライトの第1話導入会話。

run03にはframe300以降CIRCLE入力もある。自然実行のこの一系列だけから、全時点／全設定でのSTART単独動作やCIRCLE単独動作を保証しない。また公開run名 `03-intro-skip` 自体を機能の証拠とはせず、画面と静的経路を併用した。

## 主scenario側の限定経路

`3_SCE.BIN` selector 1、entry 2はfile `0x3251`。読み込まれた初期bufferを基準にした既存run02のVM PC範囲 `0x801922C8..0x801922F1` は、file `0x3268..0x3291` に一致する。

- `0x3254` の `60/00`: BGM開始系。bank operand 51、volume operand 88、sequence operand 0。bank lookup indexは47。
- `0x3262` の `A2/00`: mode 10で専用表示を初期化。
- `A2/01`: task 15へ `0x800E97AC` を登録する。
- `0x3268`: 1 tick待ち。`0x326B` の `A2/03` はvisual-stateの `+0xA28` を読み、非zeroの場合だけsignalをcase selectorに渡す。zeroなら待機ループへ戻る。
- signal 1〜6は `0x3284, 0x328C, 0x3294, 0x329C, 0x32A4, 0x32AC` から `62/00` を呼ぶ。groupは378 (`0x017A`)、clipは各1〜6。各呼出しの後は `0x3268` の待機へ戻る。
- signal 7のcase targetは `0x32B4`。ここで `62/04` の音声停止を要求し、続く `0x32B6` の `A2/04` が表示task15を解除する。
- `0x32B8` 以降は次のBGM等を準備し、第1話の導入会話へ進む。マップ／戦闘入口へ直接飛ぶ箇所ではない。

**この区間の主待機は音声再生完了ではなく表示側signalに依存する。** これは局所的な静的根拠であり、音声だけを抑止した改造の動作合格を意味しない。global音声キューや `62` 命令全体の無効化は対象外。

## 専用表示・入力・終了signal

mode 10の初期化はfile ID16 `Z_SMAP.BIN` を参照し、背景側のentry37に続いてentry38を使用する。entry38は `[0x16CE03,0x172F13)`、24,848 bytes。検査sourceは圧縮形式を原decoderに合わせ、展開先頭 `0x2000` bytesで止める。展開データは保存しない。

展開assetの `+0x800` が16並列サブスクリプトのtable。副VMは `0x800EA350`、task15のtick処理は `0x800E97AC`。

入力を監視するthread index15は副script基準 `0x110C`。

1. 1 tick待つ。
2. opcode `06` がmask `0x0820` を検査する。handler `0x800EA724` は `0x801557E2` を読む。state+`0xA7` のbit `0x40` によって第2pad側とのORもある。
3. 不成立ならこのpollへ戻る。成立なら副script `0x1117` へ分岐する。
4. 表示制御命令と64 tick待機を経て、`0x1123` のopcode `0F` がsignal 7を発行する。
5. 発行後は値0の無期限待機。次の主scenario処理が表示taskを解除する。

signal writerは `0x800EAEE4`、fieldはpointer slot `0x8013C064` の指すvisual-state+`0xA28`。このfieldは毎tickの `0x800E9804` でzeroに戻されるため、一時的な通知として扱う必要がある。fast-forwardで複数tickをまとめる際にsignalを取り落とす設計は不可。

`0x801557E2` は入力処理で新押下とリピートを蓄積する側。`0x801557E4` は別の保持側であり、同一とみなさない。入力処理はpad packetのbyte2を8bit左へ寄せbyte3を足すため、一般資料のボタンbit表を無変換で代入しない。**新しいボタン割当は未決。** 今回はSTARTの既存実行とraw maskを記録し、全ボタン対照試験は行っていない。F側のROM／入力証拠も使用していない。

**ここで接続したsignal7 cleanupは副thread15のmask `0x0820` 経路に限る。** tick処理の `0x800E9808..0x800E9814` には、保持側 `0x801557E4` が `(mask & 0x090F) == 0x090F` を満たすと、`0x800E981C..0x800E9824` からtask15を直接解除する別分岐もある。この入力組合せでの実際の後続挙動は未観測。全入力組合せがsignal7を発行して同じcleanupへ進むとは保証しない。

## 音声とBGMの根拠・残る限界

音声開始経路:

`62/00 → 0x800DCF28 → queue command 0D → 0x80056B94 → 0x80058BC8 → CD job type2 → VOICE2.STR`

原EXEのgroup table `0x8010C304` と5-byte record table `0x8010C610` はgroup378に6recordsを与える。最初のsectorを原discから直接読み、Mode2・重複subheader一致・file1・submode `0x64`・coding `0x04` を各clipで確認した。channelは1、7、11、13、18、24。開始LBAと符号化されたsector長は `evidence.json` にある。これはXA音声データの接続であり、音声内容の試聴ではない。

BGM開始系は `60/00 → 0x800DBD94` から別queue commandsを構成し、file ID6 `F_BGM.BIN` の資源読込みへ進む。`VOICE2.STR` と異なる資源・再生制御である。

ただし、別BGM系が存在してもVOICE2クリップ内の音楽／効果音混在を否定できない。本人の「声がある」という観察、codeがXA経路を指す事実、クリップが声だけという命題を区別する。

採用してはいけない変更: 全XA/CD無効化、SPUの全mute、共用 `0x80055410` の無効化、opcode62全体のNOP、全場面の音声設定変更。候補は今回の6呼出しに限定した選択的制御だが、まだpatchを作っていない。

## 早送りを別扱いにする理由

専用表示は16並列threadsと独自のwait／図形移動を持つ。例えばthread11は表示の進行に合わせsignal1〜5を時間差で出す。一方thread15は入力から終了signal7を出す。早期終了の再利用だけでは、表示を読みながら速く送る要求を満たさない。

次の限定調査では、対象のthread11（時刻／音声signal）、文字表示を進めるthread12、その終了に関連するthread14、およびthread15だけを対象にする。全UIや全opcodeのdecoderへ拡張しない。fast-forward候補はこの表示task内部の進行だけを速め、BGM・他のゲーム処理・次の会話への入力を速めないことを条件にする。

## 次の確認範囲と終了条件

この初期調査はここで閉じる。実装前の最小追加確認は、既存のNew Game→テロップ自然snapshotから原ゲームを観測する限定runである。まだ開始していない。

- 観測対象: 主VMの `0x3268..0x32B8` 相当、副VM thread11/12/14/15、signal `+0xA28`、pad入力、6音声enqueue、BGM enqueue、task15解除。
- 操作対照: 無入力による通常終端、STARTの一回押し、対象maskのもう一方のボタン単独。開始直後・途中・終端付近と、押しっぱなしの持越しを区別する。ボタン名称は既存pad対応を確認してから指定する。
- 音源確認: 6clipの私有試聴／対象CD-audio出力確認で、音楽の混在有無を判定する。音源本体は出力・公開しない。
- 終了条件: 通常完了と早期終了が同じcleanupを各1回通り、同じ第1話導入へ戻ること、音声抑止とBGM保持の分離条件、早送りの具体的な局所時間制御が分かった時点。別scenario・F全操作・戦闘解析は追加しない。
- 改造後に必要な受入れ: ナレーションのみ無音、音楽保持、全文の通常送り保持、スキップで後続会話を飛ばさない、早送り解除で通常速度へ戻る、終了時の音声停止／task解除が1回、次画面への入力持越しなし。他場面の音声と戦闘音声も対照確認する。

## 再検査

`python -B inspect_opening.py RECOVERY_ROOT`。出力はこの独立directoryの `evidence.json` に限定。3原入力は開始前と終了後にfull SHAを確認する。

`python -B -m unittest discover -s . -p test_inspector.py` および `python -B -O -m unittest discover -s . -p test_inspector.py`。各7 tests。合成literal／重複back-reference／不正参照／早期終端／不足入力／負の出力長を検査し、assert最適化に安全性を依存しない。独立監査で見つかった負lengthの空出力受理は明示拒否へ修正した。固定 `0x2000` prefixを使う今回の分析結果には影響しない。

成果物は自作source、数値・hash・局所解析のみ。ROM／EXE／BIOS／save／画像／本文／音声／展開assetは含まない。`repo-candidate` には書き込んでいない。
