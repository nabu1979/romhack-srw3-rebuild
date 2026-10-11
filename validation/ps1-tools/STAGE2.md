# PS1 tools: 導入・独立実行との照合

この文書は自作fixtureの初回測定を保持する。後続で実CHDの取得・同定とGhidra live traceの限定検証も完了した。現在の総括は [REPORT.md](REPORT.md) を参照。以下の「未取得」「live bridge未検証」はこの測定時点の状態。

2026-10-11 UTC。第1段階の後、ユーザーが指定ツールの導入・実行を承認したため実施した追補。検証は自作fixture中心。広いゲーム互換性試験や移植作業ではない。

## 現時点の結論

**Ghidra＋PSX拡張を静的整理、PCSX-Reduxを実行結果の観測、dumpsxiso/chdmanをdiscの読取・構造確認に分ける構成が使える。** ただし、PSX拡張のP-codeもPS1 load delayを再現せず、GTEは独自operationの未実装で停止する。擬似Cだけを実装仕様の正解にしない。

重要な差は、仕様を読んで予想しただけでなく、今回 **PCSX-Reduxの独立したCPU実装** と同じ自作入力で照合できた。実機検証ではない。

## 導入した版と実物確認

- 既存 Ghidra 12.1.4 / Temurin JDK 21.0.12.1+1
- ghidra_psx_ldr 2026.07.08、Ghidra 12.1.2向けZIP。公式release SHA256 `e4fa27857a63b57b510a70d88e34aa8659d31f417558505ba83472103b5a26ac` と一致
- PCSX-Redux Linux x64 dev build396、commit `9272f4405b38affe1cf0a866691f43e628cb4a99`。公式manifestのsize/MD5/SHA1を照合。ZIPのSHA256 `18c1b39e9bce5d64db8c8a7f32c350e5cda33789a7ebe52176648f82128053ee`
- 同梱OpenBIOSのSHA256 `23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f`。実ファイルと起動ログのOpenBIOS検出を確認。市販BIOSを使っていない
- mkpsxiso/dumpsxiso 2.30、Debian公式chdman 0.276、gdb-multiarch 16.3。配布元・依存package・SHAは `disc-stage2/results/tool-provenance.json`

Ghidra拡張はtask専用のuser extension directoryへ配置。他のGhidra install本体は変更しない。Debian toolsもtask内へ展開し、必要ライブラリをwrapperのLD_LIBRARY_PATHで指定。system-wide installや恒久MCP登録は行っていない。

公式取得先: [PSX loader release](https://github.com/lab313ru/ghidra_psx_ldr/releases/tag/2026.07.08)、[Redux build396 manifest](https://distrib.app/storage/manifests/pcsx-redux/dev-linux-x64/manifest-396.json)、[Redux固定source](https://github.com/grumpycoders/pcsx-redux/commit/9272f4405b38affe1cf0a866691f43e628cb4a99)、[disc tools release](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30)。

## PS-X EXE loader

6,144-byteの自作EXEを自動認識し、language `PSX:LE:32:default`、entry `80010000`、CODE `80010000–80010fff` として読み込んだ。先頭16 byteとdata word 0x22が生成物に一致。GP contextは0で一致。SP headerを含むが、entryのSP contextはnullで自動初期化されていない。PCはentrypointとして登録され、register contextはnullだった。

この小さな範囲では12.1.2向け拡張が12.1.4上で動いた。全機能互換の保証ではない。loaderによるmemory blockの保存と、実機のRAM mirror・cache・overlayの動的切替は別の検査。

## CPU / breakpoint / RAM

OpenBIOSを通常起動し、Reduxの `-exe` で自作EXEへ入る。interpreted CPU、debugger有効、外部serverと自動updateは無効。RAM `0x80010e00` の8 wordを読み取った。

| 出力 | 期待 | Redux | Ghidra標準/PSX P-code |
|---|---:|---:|---|
| LW直後の読出し | 0x11 | 0x11 | 0x22で不一致 |
| さらに次の読出し | 0x22 | 0x22 | 0x22 |
| NOPを挟むLW | 0x22 | 0x22 | 0x22 |
| branch takenのdelay slot | 7 | 7 | 別の単命令fixtureで一致 |
| branch not takenのdelay slot | 8 | 8 | 別の単命令fixtureで一致 |
| JALのdelay slot | 5 | 5 | 別の単命令fixtureで一致 |
| return address | 0x80010078 | 0x80010078 | 別アドレスの単命令fixtureで一致 |
| 完了marker | 0x504f4331 | 0x504f4331 | 対象外 |

結果領域への8回のwrite watchpointで、実際のstore先・PC・4-byte幅を記録。完了PC `0x8001008c` のexecution breakpointで停止し、結果を照合した。単に起動したことや、目視の画面だけで成功にしていない。

仕様上のload delayについては [psx-spx CPU specification](https://psx-spx.consoledev.net/cpuspecifications/#caution-load-delay)。固定PSX拡張の `lw` はsourceでも即時代入で、今回の実行にもそれが現れた。

## GTE / MFC2

追加の小EXEを3回起動。entry breakpointでCOP2 control/data registersを既知値に設定し、guestのGTE/MFC2命令を実行した。これはBIOSや実ゲームのGTE初期化手順の検査ではない。

1. RTPS: identity rotation、vector (10,20,100)、H=100、translation/offset/DQA/DQB=0。IR=(10,20,100)、screen=(10,20)、SZ3=100、MAC=(10,20,100)、FLAG=0が一致
2. NCLIP: triangle (0,0),(2,0),(0,3) のMAC0=+6、FLAG=0が一致
3. NCLIP: 順序を反転したtriangleのMAC0=−6、FLAG=0が一致

各ケースでMFC2直後のreadは旧値0x55、次のreadはMAC0の新値。COP2→CPU転送のload delayも確認できた。数式・register仕様の出典は [psx-spx GTE specification](https://psx-spx.consoledev.net/geometrytransformationenginegte/)。

Ghidra標準MIPSのRTPSは `copFunction`、PSX拡張ではRTPS名と `gte_rtps_b` に変わるが、どちらもEmulatorHelperでは未実装で停止。**認識・表示・擬似C用の名前付けと、GTE数値演算の実行は区別する。** saturation境界、division誤差、FLAG全bit、全command、cycle latencyは未検証。

## Disc / CHD

自作2track disc（Mode2/2352＋合成CDDA）646,800 bytesについて、BIN→CHD→BINは全byte一致。file hash・LBA・track/INDEX・CDDA PCM・2048-byte ISO projectionも確認した。

一方、dumpsxisoの抽出XMLをそのままmkpsxisoで再構築したraw BINは **552 byte不一致**。先頭12 sectorのEDC/ECCのみが変化していた。元fixtureはlicense指定なしで生成され、抽出側のlicense要素を戻したために生じる正規化。fixture限定でその要素を除くとraw BINも一致した。商用discのlicense領域を削除する推奨ではない。詳細は `disc-stage2/README.md`。

実素材3CHDは256MiBのDriveコネクタ上限で未取得。ファイル名だけで機種・製品番号・版を決めていない。分割入力または正式な大容量取得経路を待つ。小さいSFC ZIPはread-only inventoryに成功し、内容のheaderと内部タイトルがSFC第3次に整合した。

## GDB / overlay / REA

ReduxのGDB remoteへlocalhostから実接続し、OpenBIOS経由で起動したfixtureの完了PC、6 registers、RAM 8 wordsが期待値に一致した。GDB終了codeは0、所要約2.28秒。停止中の基本読取りが通るので、Luaの観測結果を別のインターフェースから確認できる。最初のPython `gdb.selected_inferior().read_memory` だけはMemoryErrorとなり、通常の `x/8wx` で成功した。原因未確定のAPI差として保存し、Python bulk APIまで合格扱いにはしない。詳細は `disc-stage2/README.md` とGDB結果JSON。

Stage 1では同じ仮想アドレス `0x80018000` の異なる2つのoverlay address spaceを作り、異なるbyte列を保持できた。ただしこれは解析DBの収容能力の検証で、実ゲームがいつどの領域を読込むかを自動発見したものではない。実対象ではCD読込元LBA、RAM書込先、呼出時PCをRedux側で記録し、世代別のbytes/hashとGhidra overlayを対応付ける構成が必要になる。

REA 6.3.0にはMIPS対応がない。調査時の開発mainも対象はELF32 ET_EXEC / MIPS32r2 / o32で、PS-X EXEやR3000AのMIPS I、GTEのruntime oracleではない。今回の自動判定にREAを入れず、Ghidra headless scriptとRedux Lua/GDBを直接使った。既知のREA Unix socket EPERMを迂回していない。

出典: [Redux GDB server](https://pcsx-redux.consoledev.net/Debugging/gdb-server/)、[Redux Ghidra guide](https://pcsx-redux.consoledev.net/Debugging/ghidra/)、[REA固定commitのMIPS範囲](https://github.com/morluto/rea/blob/3ad5782dfdc8864879a887dc63fef682ffeb5839/docs/ghidra-mips.md)。Ghidra guideの対象版と今回のGhidra 12.1.4には差があるため、Ghidra live trace bridgeの動作保証とはしない。

## 実測で見つけた準備上の失敗

- Ghidra script compile時、2GiBアドレス空間内でmetaspace予約に失敗。MALLOC_ARENA_MAX=2で解消し、crash後のscript cache問題は新しいscript pathから再測定。正常出力JSONがある測定だけを採用
- Redux初回はBIOS bootを飛ばしてPCを直接fixtureへ置いたため、memory write LUT初期化前だった。命令・watchpointは進む一方store結果が0のまま。sourceの初期化条件を確認し、公式CLI `-exe` とOpenBIOS bootを通す構成へ直し、同一EXEの全結果が一致。2回の無効な初期化試行を能力評価に混ぜない
- 全正常runtimeは1 core/nice10/2GiB address spaceに制限。CPU fixture約0.82秒、GTE各約0.82–0.87秒、max RSS約219MiB

## 残る範囲

Ghidra live debugger bridge、実機比較、実素材CHDの版同定、実ゲームoverlay発見は未検証。原本ゲームの変更、実ゲームの通しプレイ、移植、外部repoへの保存は本測定に含めない。

`validate_stage2.py` は成功条件をJSONから再検査し、load-delay/GTE未実装とdisc既定再構築の不一致をfalseのまま保存する。再現script・hash・小さな結果のみを配布し、ゲーム/BIOS/tool binariesを同梱しない。
