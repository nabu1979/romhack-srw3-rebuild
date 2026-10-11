# PS1 disc tools: bounded Stage 2 validation

検証日: 2026-10-11 UTC。ユーザー提供原本は変更していません。市販ゲーム・BIOS・SDKはWebから取得していません。

## 結果

- mkpsxiso / dumpsxiso 2.30 を公式Linux配布から取得し、GitHub release APIのSHA256と照合後に実行できました。
- chdman 0.276をDebian 13公式 mame-tools 0.276+dfsg.1-1+deb13u1から私有作業ディレクトリに展開。依存libutf8proc3も公式パッケージのSHA256照合後に展開しました。システム全体の設定は変更していません。
- gdb-multiarch 16.3-1と必要な公式依存パッケージを同様に展開。MIPS3000/little-endian設定とPython gdb moduleの読み込みを確認しました。追加でPCSX-ReduxとのGDB remote接続も成功しました（下記）。
- オリジナルのPS-X EXE、4ファイル（空ファイルを含む）、サブディレクトリ、合成CDDA音声から小さな2トラックディスクを生成しました。日付を固定した再生成でもハッシュが一致します。
- BIN → CHD → BINは646,800 bytesすべて一致。chdman verifyでRaw SHA1とOverall SHA1の両方が成功しました。
- dumpsxiso → mkpsxisoは、すべてのファイル内容・LBA・トラック/INDEX位置・CDDA PCM・2048-byte ISOデータが一致しました。
- ただし、抽出XMLのまま再構築した生BINは552 bytes不一致でした。差分はLBA 0–11のEDC/ECC領域だけです。元fixtureはlicense指定なしで生成され、抽出側が作る合成licenseファイルを戻すとこの差分が生じます。このfixtureに限りlicense要素を除くと生BINも完全一致しました。市販ディスクでこの処理を自動適用してはいけません。

## 測定値

- データトラック: MODE2/2352、LBA 0–49、50 sectors
- 音声トラック: INDEX 00 = LBA 50、INDEX 01 = LBA 200、pregap 150 sectors、音声75 sectors
- SYSTEM.CNF: LBA 23、65 bytes
- TEST.EXE: LBA 24、6,144 bytes
- DATA directory: LBA 27
- DATA/PAYLOAD.BIN: LBA 28、8,193 bytes
- DATA/EMPTY.DAT: LBA 33、0 bytes
- 元BIN / CHDから再展開BIN / fixture限定license無し再構築BINのSHA256:
  c94563a428404435e30d1cec9ae687f053e582e7ca7b363e7519c411f42019f9
- 抽出XMLを変更しない再構築BINのSHA256:
  551ffc157e686810513e8bedbce8246c8bb9c027fd2c3947eaa80ec7c2fc71ff
- 2048-byteデータISOのSHA256:
  dac1bf18d4564fda09a26e818aba5fe7142368c05405a1df7467b9ac9355055b

ISOはデータトラックの2048-byte projectionです。音声やraw sector header/EDC/ECCは含みません。ISO一致だけではraw disc全体の一致を証明できないため、BINとCUEも別々に比較しています。

## ユーザー素材

Driveの3 CHDの名前・サイズ・MIME typeをmetadataで確認しました。名称だけで中身の機種・製品番号・版・トラックを確定していません。

- Dai-3-Ji Super Robot Taisen (JP).chd: 347,355,189 bytes
- Super Robot Taisen F (JP).chd: 327,228,438 bytes
- Super Robot Taisen F Kanketsuhen (JP).chd: 340,291,923 bytes

第3次CHDの正規streaming fetchはHTTP 413（268,435,456-byte制限）で中止されました。他の2本もmetadata上この制限を超えるため、同じ取得は繰り返していません。3本のCHD内容、SHA256、chdman info/verify、SYSTEM.CNF、起動EXE、製品番号、版、トラックは未検証です。大容量取得の正規経路または分割入力が必要です。

小さいSFC zipは正規fetchで取得し、読取専用コピーでinventoryのみ確認しました。

- ZIP: 1,119,877 bytes、SHA256 692c0e597c848447c35bc56e1c10331cdf6b51aace9827442e3105a4ccba0cd0
- 中の .sfc: 1,572,864 bytes、SHA256 1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34
- 内部タイトル: ﾀﾞｲ3ｼﾞｽｰﾊﾟｰﾛﾎﾞｯﾄﾀｲｾﾝ
- offset 0x7fc0 header: map mode 0x20、region 0、version byte 0、checksum 0xf0b1 / complement 0x0f4e（XOR=0xffff）
- .sfc拡張子と内部タイトル・headerはSFC版の第3次に整合します。PS1版と混同しません。checksum値は内部対の確認であり、ROM全体の完全性や既知リリースとの同一性を証明するものではありません。

## GDB remote追加検証

PCSX-Redux build396 / 9272f440と付属OpenBIOSを使用。独立したstateディレクトリとloopbackのport 33691で、自作PS-X EXEをCLI -exeから読み込みました。初期PCは0xbfc00000で、OpenBIOSの初期化を通した後に実行しています。PCを書き換えてbootを省略していません。

Luaの実行breakpointが完了PC 0x8001008cで停止し、その後GDB remoteから次を読み取れました。

- PC = 0x8001008c
- s0 = 0x80010e00
- a0 = 0x80010f00
- v0 = 0x00000005
- t0 = 0x504f4331
- ra = 0x80010078
- RAM 0x80010e00の8 words = [0x11, 0x22, 0x22, 7, 8, 5, 0x80010078, 0x504f4331]

PCとRAMの8 wordsはfixture期待値に一致。GDB終了code 0、全体所要2.28秒、子プロセス最大RSS 218,896 KiB。読取後にrunnerがReduxを終了しました。Reduxの最終code 255はその終了処理に伴うもので、観測前の異常終了ではありません。EPERMやsocket許可エラーはありません。

初回のGDB接続でもinfo registersとx/8wxは成功しましたが、その後のPython gdb.selected_inferior().read_memory(0x80010e00,32)がMemoryErrorになりました。原因はこの範囲では確定していません。標準GDBのx/8wx出力をJSON化する読取で最終結果を確定し、初回ログもgdb-first-attemptに残しています。Python bulk APIの対応を確認したとは扱いません。

この検証はGDBの基本接続・停止中register/RAM読取です。Ghidra bridge、自動symbol同期、実ゲームのdebug、実機互換性は未検証です。

再現用: scripts/run_gdb_probe.py、scripts/redux_gdb_pause.lua。初回実行済みmarkerがある場合は誤った再利用を防ぐため停止します。再実行する場合は対象のgdb結果・ログを明示的に別名保存してから起動してください。scripts/gdb-read-fixture.gdbはrunnerが現在のパスから生成します。

## 再実行

前提: Stage 1の自作fixture生成器で ../fixtures/cpu-delay.exe を作成済みであること。

1. このディレクトリのtools以下に、provenance JSONに記載の公式バイナリを同じ構成で配置する。
2. python scripts/validate_fixture.py を実行する。
3. results/fixture-validation.json、results/*-lba.txt、logs/*.log を確認する。

wrapper scripts/chdman と scripts/gdb-multiarch は作業ディレクトリ内のライブラリだけを追加して実行します。GDBのdebug-info自動外部取得は無効化しています。

## 証拠と範囲

- results/fixture-validation.json: バイト差分、全hash、file hash/LBA、トラック構成
- results/tool-provenance.json: 公式取得元、version、SHA256
- results/chd-input-inventory.json: metadataと正確な取得ブロッカー
- results/sfc-inventory.json: SFC inventory
- logs/: 実行ログ
- results/gdb-connect-validation.json / gdb-remote-reads.json: GDB接続と実読取結果
- scripts/: 自作fixture生成器と検証器、起動wrapper

この資料は原本のゲーム・BIOS・SDK、ツールバイナリ、認証情報を含みません。fixture結果は実際の3 CHDの再構築性・互換性を保証しません。

公式出典:

- https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30
- https://packages.debian.org/trixie/amd64/mame-tools/download
- https://packages.debian.org/trixie/amd64/libutf8proc3/download
- https://packages.debian.org/trixie/amd64/gdb-multiarch/download
