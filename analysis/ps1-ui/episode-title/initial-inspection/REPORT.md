# 第1話タイトル表示の既存順序と F 準拠変更の境界

## 結果

SLPS-02530 の第1話では、**ブリーフィング後、マップ背景が一度見えてから独立した話タイトルへ入り、タイトル用音声要求と待ちを経てマップへ戻り、配置・開始会話を進める**。既存の自然実行 capture と、同じ自然生成 snapshot からの無入力 900-frame 観測で確認した。

したがって、「タイトルの後で初めてマップを読み込む」という前提は採らない。実装対象は、既に用意されているマップ表示と、独立タイトル・音声・待ちの結合部分になる。ただし、これだけでマップを背面に保持してタイトルを重ねられることや、安全なパッチ位置を確定したわけではない。

本体、原 disc、元 snapshot、本人の save は変更していない。F はこの調査中に別の復元作業で PS1 SLPS-01727 の原入力が再確認されたが、F のタイトル処理・マップロード・入力解放の内部順は未解析のまま。ユーザーが示した画面上の目標と、内部実装の証拠を区別する。

## 1. 入力と観測方法

- 第3次 boot.exe: 1,230,848 B、SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
- 第3次 raw disc: SHA-256 `e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7`。
- 今回の開始 snapshot: 既存自然 replay run04 終端、SHA-256 `cdbd88321e89468fc80eb8a7a16b487a1bb750e725840cc0ab3b9e8ac040db17`。
- 既設 PCSX-Redux + 同じ OpenBIOS を再利用。controller 入力なし、EXE 注入、RAM/register 書換えなし。出力・home・card コピーは新規私有 directory。
- この 900-frame 観測はタイトル境界用の1 run。以前の武器/命中率 CPU 実験等の case 数とは別である。
- snapshot の protobuf field 3 / child 1 の memory backing を読み、各 snapshot の9種類の保存 RAM slice と original entry code 64 B を照合した。原 RAM bytes は公開しない。

新 run は return code 0、timeout なし。原 CUE/BIN/BIOS/snapshot/card の前後 hash 不変。初期 pixel hash は元 run04 final と一致。新 run の frame 300/600/900 の pixel hash は旧 run05 の同 frame とすべて一致した。

## 2. ブリーフィングから操作可能なマップまで

frame は各 slice 内の相対値であり、秒数や実機速度には換算しない。

| 根拠 | 確認できた状態 |
|---|---|
| 旧 run03 f600、run04 f300 | マップ開始前のブリーフィング会話 |
| 旧 run04 f600 | 黒い遷移画面 |
| 旧 run04 f900 | マップ背景が既に表示されている |
| 旧 run04 f1200 / final | 独立した第1話タイトル表示中。遷移中の文字の重なりもある |
| 新 resume f120 | 独立タイトル文字が表示済み |
| 新 resume f140 | タイトル用 VOICE2.STR 再生要求を共用 sound queue へ enqueue |
| 新 resume f223 | 62/01 の共用 sound/CD idle 条件が成立 |
| 新 resume f274 | 別の表示同期待ちを抜ける |
| 新 resume f301 | 一時タイトル script から元 VM `80010C8C` へ復帰 |
| 新 resume f450 / f600 | マップ背景表示 |
| 新 resume f605–607 | CA/02 に対応する生成 writer を16回観測 |
| 新 resume f887–888 | CA/01 に対応する既存 roster 配置 writer を9回観測 |
| 旧 run05 f1200 | 配置後のマップ開始会話 |
| 旧 run07 f600 → f900 | 会話ありから、会話枠のないマップへ |
| 旧 run07 f1200 / run08 f300 | 移動範囲ハイライト / ターン1の system menu が見える |

最後の2行は**既存の controller 入力付き自然 replay の画面による下流到達証拠**。今回の900-frame観測では入力操作を行っておらず、入力解放への到達も実測していない。正確な「操作許可 flag を立てる命令」と、その最初の frame は未同定。

既存の第1場面解析では entry4 の C4/00 が map field `state+0x10=1` を設定し、80/01 が `80086244` の loader を通して `3_MAP.BIN` index0 を読む。その後 E9 が継続 pointer を保存する。今回はこの構造を再解釈せず、既存 capture と照合した。新 resume 内にこの loader の hit はなかった。これは開始点より前にマップ準備済みという証拠と整合するが、全ロード経路が存在しないという意味ではない。

## 3. 独立タイトル、音声要求、復帰の最小接続

元 EXE には以下の相対 transfer がある。

1. `80010C87` の opcode06 が `80010B6C` を呼び、return は `80010C8C`。
2. `80010B6E` の opcode03 が `80010B76` へ移る。
3. `80010B79` の opcode04 が一時領域 `801C0000` の script へ移る。

旧 run04 final の VM argument pointer は `801C1825`、current opcode は69、return stack の底は `80010C8C`。従って、表示中に既に一時 script へ入っていることと、戻り先を直接確認できる。`801C0000` は元々既存処理が使う領域であり、追加 UI 用の空き RAM とは扱わない。

この一時 script の局所列は以下。script 本文や graphic payload は出力しない。

- `801C1824`: 69/14。indexed signal bit の成立待ち
- `801C1826`: 81/1F。タイトル用音声要求
- `801C1828`: 62/01。共用 sound/CD idle 待ち
- `801C182A`: 6A/15。indexed signal bit を立てる
- `801C182C`: 69/00。別の signal bit の成立待ち
- `801C182E`: 70/47 の表示遷移処理
- `801C1831`: opcode08 の return

81/1F → `800A5BDC` は `state+0x12` の scenario selector を `80122874` の byte table に入れる。selector1 は値1であり、`0D017001` を `80055410` に enqueue する。共用 queue の0D処理は VOICE2.STR への CD job に接続し、group `0x170` / clip1 となる。

**80055410 は voice 専用関数ではない。62/01 も声専用の完了 flag ではない。** 次の3条件が揃うまで VM を止める。

- `u8(801565F9) == 0`: 共用 sound queue count
- `u32(80150D54) == 0`: CD pending
- `u32(80150D50) == 2`: CD state

frame223はこの条件成立の観測であり、録音で検証した発話の終端ではない。音声内容、実波形、音量や BGM との聴感上の重なりは確認していない。observer の historical field 名 `audio_flag` は上記 queue count を意味し、boolean の声終了 flag を意味しない。

## 4. F の確認可能範囲

今回後半に、提供入力を復元して次が利用可能になった。

- PS1 F、ISO volume `SLPS_01727` / boot `SLPS_017.27`
- boot.exe: 1,269,760 B、SHA-256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
- SCEDATA.BIN: 705,784 B、SHA-256 `eedef2c4db11c52c638f22f4e8292117175ec701b8feffb7a2f28acc24ae23aa`
- 元 CHD/BIN/EXE の同一性は以前の manifest と照合済み。リリース/revision catalogとの一致まで認定するものではない。

[過去のF同定資料](https://github.com/nabu1979/romhack-srw3-rebuild/blob/d831a4143bc46a79e1f0616ccc7d49b4e5cae904/validation/ps1-tools/real-inputs/disc-inventory.json)

最初の metadata-only scan で「ローカル未発見」とした結果は、その時点の在庫だけを表す。現在は不足原本ではなく、**版に紐づいた F 第1話の自然実行証拠と内部処理の接続が不足**している。F はゲーム実行しておらず、第1話相当の script selector、map/title 描画の並行性、イベント開始・入力解放条件も未確定。F完結編は別作品として今回の比較に使わない。

今回の成果から確実に言える変更目標は「第3次の独立画面と読み上げを、マップ上のタイトル表示へ置き換えたい」という本人要件まで。F内部コードのコピー、全体UI移植、Fと同じメモリ/待ち構造だという推定へは進めない。

## 5. 実装前に保つべき条件

- map準備、話タイトル描画、sound request、共用sound/CD idle、表示完了同期、event継続、input解放を別の境界として扱う。
- タイトルvoiceだけ除く場合でも、共用sound queueやCD engine、すべての62命令を止めない。
- 表示waitを単に削ると後続signalを待ち続ける可能性がある。69/14、6A/15、69/00の生産者/消費者全体は未解析。
- 一時title scriptをreturnしない/二度returnする変更、E9継続の欠落、配置・開始会話の順序変更を避ける。
- ステージ1以外、分岐後、save/load、画面スキップ時の互換性は未試験。今回の成功はF準拠パッチの合格判定ではない。

## 6. 再現と検証

`inspect_episode_title.py` は EXE、既存 replay、新 resume、任意の F 入力 directory を読み、出力を新規pathに限定する。9 RAM slices × 5 snapshots の一致、タイトルcheckpoint、局所opcode、sound resource、相対call先、無入力resume、安全性記録、旧replayとの3 pixel hash一致を検証する。さらに f223 の sound/CD idle 3条件、f301 の元VM復帰先とopcode、最後の complete が f900 であること、記録済みobserver SHAと公開sourceの一致を明示gateで検証する。正常/`-O`の出力はbyte一致した。

`test_episode_title.py` の10 tests は通常/`-O`で合格。protobufの欠損/過大長/重複memory field、signed relative target、`-O`でも残る明示gateに加え、上記runtime境界の欠損・改変・順序破壊21 subcasesを拒否した。既存の実eventsを改変した追加negative controlも9ケースすべて拒否した。原観測を再実行したものではない。

`run_phase.py` は既存runnerの不変コピー、`observe_phase.lua` は今回実行した限定observerとbyte一致。開始snapshot指定、frames=900、actions=[]で再現する。原入力不変検査、新規output/card/home、timeout上限等は既存runnerの契約を保つ。入力解放まで進めるための追加runや追加controller操作はこの成果には含まない。

公開候補は自作source、数値、offset、hash、最小decodedfactsと本報告のみ。snapshot/card/波形/画像/原本/広範囲逆アセンブルは含めない。
