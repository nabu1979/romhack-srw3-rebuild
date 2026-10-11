# PS1リバースエンジニアリング工具: 検証結果

2026-10-11 UTC。対象は工具の成立確認と、提供されたディスクの形式・製品番号の同定。SFC第3次のゲームデザインを正本とし、ユーザーの方針に沿ってPS1単品版第3次を中心となるベース候補とする。F/F完結編はUI・演出・操作感の比較対象。最終的なエンジン構成と改造の技術的成立は未検証。

## 結論

**Ghidraで静的に整理し、PCSX-Reduxで実行を観測して照合する構成が成立した。** 自作fixtureのCPU・GTE演算、Lua/GDB読取、Ghidra traceへの限定転送と再読込みを確認した。広いゲーム互換性の評価や移植判断ではない。

| 対象 | 実測結果 | 適用する範囲・制限 |
|---|---|---|
| Ghidra PSX loader | 自作PS-X EXEのentry・code bytes・data wordが一致 | SP contextの自動初期化は確認できず。全機能互換の保証ではない |
| Ghidra標準MIPS / PSX P-code | branch delayのfixtureは一致 | LW load delayはPS1期待と不一致、GTEは未実装useropで停止 |
| Redux + OpenBIOS | CPU出力8 words、RTPS/NCLIP 3ケース、MFC2 load delayが一致 | 自作入力のみ。実機一致や全GTE境界値は未検証 |
| Redux Lua/GDB | 完了PC、6 registers、RAM 8 wordsの観測成功 | GDB Pythonの32-bit仮想アドレスにsign-extension上の制約 |
| Ghidra Trace RMI | 停止中のregistersと物理RAM alias、限定adapter経由の仮想RAMを保存し、別Ghidraプロセスで読戻し成功 | 標準の仮想PC/SPページ自動同期は失敗。GUI、resume/step同期、再接続は未検証 |
| chdman | 自作BIN→CHD→BINが全byte一致 | 提供CHDもCRC・内部hash検証に成功。外部既知良品との一致判定ではない |
| dumpsxiso / mkpsxiso | 自作discの内容・LBA・track・音声が一致 | 既定のraw再構築にはEDC/ECCで552-byte差。詳細を保持 |

擬似Cを実装仕様の正解として採用せず、特にload delayとGTEを実行観測で裏付ける。REA 6.3.0はMIPS非対応、調査時の開発mainもMIPS32r2/o32 ELFの限定範囲で、今回のPS-X EXE/MIPS I実行検証には採用しない。

## 提供ディスクの内容確認

約100MiBの4片を番号順に連結して各ZIPを復元した。3本ともZIP CRC、CHD Raw SHA1、CHD Overall SHA1が通り、SYSTEM.CNFのBOOT指定とISO volume IDが一致した。3本の起動ファイルはPS-X EXE形式と宣言payload長が整合している。

| 提供ラベル | 内容から読んだ製品番号 | CHD形式 | track 1 / track 2 | 起動EXE entry |
|---|---|---|---|---|
| 第3次 | SLPS-02530 | v5 | MODE2_RAW 232605 frames / AUDIO 13650 frames | 0x80054274 |
| F | SLPS-01727 | v5 | MODE2_RAW 214414 frames / AUDIO 13650 frames | 0x800530e4 |
| F完結編 | SLPS-01924 | v5 | MODE2_RAW 223500 frames / AUDIO 13650 frames | 0x80055998 |

各track 2のpregapは150 frames、全起動EXEのload addressは0x80010000。CHDのv5はコンテナ形式の版であり、ゲームrevisionではない。hash・サイズ・track/index・同定根拠は [実素材のinventory](real-inputs/disc-inventory.json) に保存した。ゲームの実行、全ファイル解析、実機との互換性、既知良品dumpとの照合は行っていない。

### 第3次の版の扱い

今回の実入力を確実に識別する名前は **SLPS-02530 / 起動EXE SHA256 c15799c0…8ddd7**。これをComplete Box実物の検証と混同しない。

メーカーの[公式作品一覧](https://www.suparobo.jp/srw_lineup)はPS1『第3次』を1999-12-22、『コンプリートボックス』を1999-06-10の別製品として掲載する。製品番号と商品名の対応は、販売店自身の[第3次商品記録](https://www.suruga-ya.jp/product/detail/140002370)がSLPS-02530、[Complete Box商品記録](https://www.suruga-ya.jp/product/detail/140001976)がSLPS-02070としており、今回の番号は単品版の第3次に整合する。メーカー公式だけでserial対応まで検証したとは扱わない。

今回の内容確認と上記catalogの照合から、後続解析ではこの入力を「PS1第3次・SLPS-02530」として区別する。単品版をベースにする意図はユーザーからも確認済み。Complete Boxを必須素材や現在のベースとして扱わず、必要になった場合の追加比較対象とする。Complete Boxとのデータ同一性や細かなrevision、ゲームルールの差はまだ調べていない。

## 再現資料

- [工具版・CPU/GTE・既定再構築差の詳細](STAGE2.md)
- [Ghidra live traceの限定検証](bridge-stage2/README.md)
- [提供CHD 3本の構造・整合性](real-inputs/README.md)
- [再現手順の入口](INDEX.md)
- [配布前処理とログの置換](PUBLICATION.md)

OpenBIOSだけで自作fixtureの検証ができた。提供された市販BIOSは今回の検証には使用していない。配布物にはゲーム・BIOS・SDK・ツール本体・抽出EXE・Ghidra DBを含めず、自作コード、hash、測定結果、既知制限のみを残す。
