# PS1 Ghidra–GDB–PCSX-Redux: limited live trace validation

検証日: 2026-10-11 UTC。自作の `cpu-delay.exe` とPCSX-Redux付属OpenBIOSだけを使用。市販ゲーム・BIOS・SDKは使用していません。

## 結論

**限定headless bridgeは検証済み。ただし標準bridgeのPS1仮想RAM自動読取りには制約があります。**

標準Ghidra `ghidragdb` → Trace RMI → 実DBTraceで、次を確認しました。

- trace作成・保存: PASS
- PC/s0/a0/v0/t0/raの6 register転送とDBからの読戻し: PASS
- 物理RAM alias `0x00010e00` の32 bytes: PASS
- 仮想RAM `0x80010e00` の標準読取り: FAIL
- 停止時のPC/SPページ自動取得: FAIL（エラー文を結果JSONに保持）

別途、自作の限定読取adapterを明示的に呼び出して次を確認しました。

- GDBへは `0xffffffff80010e00` とsign-extendしたアドレスで読み、Ghidra traceの `0x80010e00` へ32 bytesを格納: PASS
- Ghidraを終了し、別のGhidraプロセスで保存traceを再open。6 register、物理/仮想aliasの両32 bytesを読戻し、全byteの状態がKNOWNかつ期待値一致: PASS

このadapterは標準moduleの変更やmonkey patchを行いません。MIPS3000・PS1 2 MiB KSEG0 RAM内の明示的な読取りに限定しています。標準の自動同期を修正したとは扱いません。

## 確認値

| 項目 | 値 |
|---|---|
| PC | `0x8001008c` |
| s0 | `0x80010e00` |
| a0 | `0x80010f00` |
| v0 | `0x00000005` |
| t0 | `0x504f4331` |
| ra | `0x80010078` |
| RAM 8 words | `[0x11, 0x22, 0x22, 7, 8, 5, 0x80010078, 0x504f4331]` |

言語は `MIPS:LE:32:default`、compiler specはdefault、snapshotは0です。PSX拡張固有のGTE register mappingはこのbridge試験では未検証です。

## 構成と判定の境界

PCSX-ReduxはCLI `-exe` によってOpenBIOSの初期化後に自作fixtureを起動しました。PCの手動直置きでbootを省略していません。自作Luaの完了breakpointで停止してからGDB remoteで読み取ります。

Ghidra側は、配布済みの `TraceRmiPlugin` / `TraceRmiHandler` / `DBTrace` を実行しています。画面のない環境に対応するため、自作Java scriptが最小限のPluginTool hostとGUI activationの受け口だけを用意します。通信処理、trace生成、register/RAM格納、保存、再読込みはGhidra本体の実装で実施しました。GUI activation受け口はデータを生成せず、実際のDebugger画面表示も行いません。

したがって、Debugger GUI操作、Ghidra側からの実行/step制御、自動symbol/static mapping同期、実ゲームdebug、実機互換性は未検証です。標準bridge全体を無条件PASSとは判定しません。

GDB Python APIでは同一RAMについて次を実測しました。

- `read_memory(0x80010e00, 32)`: MemoryError
- `read_memory(0xffffffff80010e00, 32)`: 成功
- `read_memory(0x00010e00, 32)`: 成功

Ghidra同梱 `commands.py` の `eval_address` はpointer幅でmaskし、`put_bytes` はその値をGDB Pythonのread_memoryへ渡します。MIPSのアドレス表現とこの経路の組合せが本検証の差を説明します。これは観測と同梱sourceに基づく限定的な診断であり、他のGDB/target構成まで同じ障害だとは断定しません。[GDB MIPSの公式説明](https://sourceware.org/gdb/current/onlinedocs/gdb.html/MIPS.html)も上位32 bitの扱いに関する設定を記載していますが、その設定変更による解決は本試験では実施していません。

## 依存と安全範囲

Ghidra 12.1.4、JDK 21.0.12.1+1、Debian公式GDB 16.3-1、PCSX-Redux build396を既存導入済みの状態で再利用しました。GDB内Pythonは3.13.5です。

GDBにはprotobufがなかったため、Ghidra配布に同梱されたprotobuf 6.31.0 wheelだけを専用ディレクトリへ展開しました。ghidragdb/ghidratraceは配布内sourceをPYTHONPATHで読みます。pip install、新規download、psutil導入は不要でした。component hashは `results/tool-components.json` にあります。

通信はloopbackのみ。新しいcredentialや永続access設定は作成していません。GDBからtargetのRAM/registerを書き換えていません。socket permission errorやEPERMは発生せず、その迂回も行っていません。

各子プロセスは1 CPU・address-space上限2 GiB、Ghidra heap 384 MiB。完了後にrunnerがReduxを終了します。その終了code 255は、正常な読取り完了後のrunner終了処理によるものです。GDBとGhidraの最終codeは0ですが、PASS判定はcodeだけでなく保存traceの再読込み結果に基づきます。

## 再現

この公開copyはツール、同梱Python module、Ghidra DB binary、ゲーム素材、個人情報を含みません。

既存承認済み工具がある環境で、次を準備してください。

- 環境変数 `GHIDRA_HOME` と `JAVA_HOME`
- 相対位置 `../redux/squashfs-root/AppRun` とその付属OpenBIOS
- 相対位置 `../disc-stage2/scripts/gdb-multiarch` とその既存依存
- 自作fixture `../fixtures/cpu-delay.exe`
- Lua probe source `../disc-stage2/scripts/redux_gdb_pause.lua`

1. `python scripts/prepare_bundled_dependencies.py`
2. 既存の結果を別名保存し、新しいresultsディレクトリで `python scripts/run_bridge.py`
3. `python scripts/reopen_trace.py`
4. `results/saved-trace-validation.json` の `pass` と各状態を確認

runnerは既存の接続・完了・読戻しmarkerがあると停止し、過去の結果を新しい成功と取り違えないようにします。再open scriptも古い検証結果を再利用しません。終了code 0でもscript errorがあり得るため、結果JSONとログを確認してください。

## ファイル

- `results/summary.json`: 標準bridgeと限定adapterを分けた判定
- `results/gdb-done.json`: 最終の標準/API/adapter各試験
- `results/trace-readback.json`: 接続中のGhidra DB読戻し
- `results/saved-trace-validation.json`: 別Ghidraプロセスでの保存trace検証
- `results/stock-only-*.json`: adapter導入前の独立した標準bridge結果
- `scripts/`: 自作検証source

公式Trace RMI実装の参照: [TraceRmiHandler](https://github.com/NationalSecurityAgency/ghidra/blob/master/Ghidra/Debug/Debugger-rmi-trace/src/main/java/ghidra/app/plugin/core/debug/service/tracermi/TraceRmiHandler.java)、[ListenTraceRmiScript](https://github.com/NationalSecurityAgency/ghidra/blob/master/Ghidra/Debug/Debugger-rmi-trace/ghidra_scripts/ListenTraceRmiScript.java)。本試験の正確な版は既存12.1.4配布内sourceを確認しています。リンク先masterは後日変更される可能性があります。
