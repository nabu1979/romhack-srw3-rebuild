# 起動時ガードの実測と軽量化候補

## 現行 full の実測

固定済み PCSX-Redux interpreter / OpenBIOS、fresh profile / cards、snapshot なしの cold boot を1回だけ実施。実媒体候補 SHA-256 `5202bac6c1bad92f714d5320f1f17f48f13f1e57b5f15a59f48786da5fb462a1` を読み取り、元ゲームの entry `0x8013C000` の最初の命令が実行される前に同期終了した。元 bootstrap、戦闘、save の処理は実行していない。

- whole-body CRC: 178,472,986 guest cycles。33,868,800 Hz 換算 5.269540秒。host wall 5.590516秒
- header CRC: 296,984 cycles、換算 0.008769秒
- 4096B helper CRC: 593,944 cycles、換算 0.017537秒
- wrapper entry から元 entry 直前まで: 549,213,334 cycles、換算16.215908秒、host wall16.712257秒
- process wall: 30.570705秒。BIOS起動等も含むため wrapper コストとは別
- read戻り値: header 2048、body 1,230,848、helper 4096。すべて requested と一致し、戻り時CD DMAはidle
- patch store 11回、FlushCache 2回、契約上保存する実際のincoming register群とCP0 SR全体が一致
- helper全4096Bはロード直後 `9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf`、初期化後とhandoff直前は `90a48f0b39e8a2d9159ad1e043337bbee7a11264139e698febd2e5b049a14520`
- code3908B、padding124B、state64Bも分離してSHA検証。媒体とcueは不変

詳細は `full-boot-measurement.json`。guest cyclesは当該emulator/OpenBIOSの観測値で、実機計測ではない。host wallはdebugger/observerやhost負荷も含む。CRC区間に全命令callbackは置いていない。

## reduced候補の範囲

`generate(contract, target_name='SLPS_025.30;1', guard_mode='reduced')`。defaultの `guard_mode='full'` は元generatorと同一bytes。新sourceは元の凍結済みsourceとは別ファイル。

reducedは元body全体CRCの呼出しと結果照合だけを除去する。CRC関数はheader/helper用に残す。生成された実行命令列は、その区間の削除と必要なアドレス再配置以外同じ。`publication_store` はreducedの観測用labelで、追加実行命令はない。

維持する項目:
- オフラインの入力実行ファイルSHA-256 gate、正確なfile/header/body geometry、範囲・所有権検証
- runtimeのheader/body/helper read戻り値の厳密一致
- header各fieldと2048B CRC、helper全4096B CRC
- publication前の全11 word preimage gate。途中までhookを書かない
- BIOS I/O中のevent delivery、critical-section復元、契約上のABI保存
- code実行前とhook設置後のFlushCache、helper初期化、fallback/diagnostic-stop
- uppercase ISO root8.3 filename API、2048B first-half code/data budget、80B wrapper frame

除去した検出保証:
- hook対象word以外のbody破損をruntimeで網羅的には検出しない。reducedでその破損が通過する自作fixtureを明示的に試験する
- build時の完全SHA、媒体sectorのオフラインintegrity検査、drive/transportと通常のPS1ロード前提に依存する
- full/reducedともCRCに悪意ある改竄へのauthenticity保証はない
- runtimeのexact read-countはファイル終端の余剰データ不存在を証明しない。完全file長はofflineで検証する

この段階ではreducedを実ゲーム媒体で起動していない。省けるCRC時間は上のfull実測であり、reduced実媒体の実測短縮時間と混同しない。heap、stack high-water、BSS/CPU/DMA writer、永久ownerの寿命、戦闘の正しさは後続の別gate。

## 終了方法と失敗履歴

LuaJIT libc `clock_gettime(CLOCK_MONOTONIC)`でwallを取得。終了は全出力fileをclose、stdout/stderrをflush後、libc `_exit`をExec callback内から同期実行。hostによるRAM/GPR/PC書込はない。

先行host-only試験ではLua `os.exit`がRedux destructorでabortした（return -6）。guest cyclesは0、syntax/clock確認は完了したが、成功として数えず記録を保持。別のhost-only試験で`_exit`正常終了を確認。自作targetの先頭命令 `LUI t0,0x8001` に対してcallback内t0がまだ0であることを確認し、Exec callbackが命令前であることを検証してから実媒体を起動した。

各runにfresh directoryとlaunch-once markerがあり、失敗を同じrunとして黙って再実行しない。自作fixtureのみを生成し、既存媒体や元ソースは変更しない。

## 最終検証結果

- full: 24 model scenarios、normal/`python -O`ともpass。旧defaultとbytes/labels/stages一致
- reduced: 25 model scenarios、normal/`python -O`ともpass。全11 runtime自作fixtureもpass
- 実媒体contractで生成比較: code/data 1200B → 1160B。body CRC区間10命令/40Bを除去。固定EXE長6144B、load領域4096B、frame80Bは同じ
- load/control delay、root filename、全ABI/fallback gateを検証。最終sourceから出る自作wrapper bytesはruntime試験済みbytesと一致
- 完全なfile差分ではアドレス再配置もあるため差分byte数は40Bではない。normalized assemblyはbody CRC区間削除以外一致
- 詳細は `evidence.json` と `loader-source.diff`。privateには実媒体用wrapperの未実行previewを保持するが、媒体作成や実ゲーム実行はしていない
