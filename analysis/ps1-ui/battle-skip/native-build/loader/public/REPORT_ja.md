# PS1 □skip用temporary wrapper: 自作小fixture検証

2026-10-12 UTC。既存game・retail BIOS・saveは実行も変更もしていない。承認済み固定Redux/OpenBIOSと、自作小EXE・aux・128-sector discだけを使った。

## 結論

**loader搬入・検査・成功時だけの公開・失敗時の旧target経路・entry context引渡しは、自作小fixtureで合格。実ゲームskip、resident領域の全writer/stack安全性、実媒体bootは未検証。**

- MIPS-I生成命令のmodel: 最終8 test groups、24 execution scenarios。通常 / `-O` とも合格、結果JSON一致
- 自然cold boot: 基本10条件すべて合格。最初のsuccess確認と、success / corrupt auxの深いobserverを含め全13 launches合格。自動retry、snapshot、host RAM/GPR書込なし
- default wrapper: code/data **1,184 B**、PS-X EXE text4,096 B、header込み6,144 B。前半2,048 Bの残864 B。外側frame80 B、outgoing argument area16 Bを含む
- 原BOOT名用の限定API追加後もdefault fixture EXE/disc bytesは不変。`SLPS_025.30;1`の場合code/data1,188 B。これは自作targetを別名にしたmodelで検査し、実game用媒体は本directoryで作っていない

## 所有と順序

temporary text `[801E8000,801E9000)`。後半 `[801E8800,801E9000)` はtarget EXE header scratch。aux transfer ownerは `[801F6004,801F7004)` 全4,096 B、stateは最後の64 B `[801F6FC4,801F7004)`。

1. 実entryのSP/RA/GP/a0/a1/s0..s8を保存。BIOS syscall1でentry critical-stateを記録し、syscall2でBIOS CD eventが進む状態へ移る
2. 自前B0:32 open / 34 read / 36 close stubsでtarget headerをexact2,048 B読み、10 header fieldsと全header CRC32を照合する。読込先はheaderから自由に採用せず、build時に拘束したaddress/lengthを使う
3. target bodyをexact expected bytes読み、close結果と全body CRC32を確認。不足・負値・内容不一致・不正range・target不在では診断停止し、未完成targetへjumpしない
4. auxをexact4,096 B読み、closeと全4,096 B CRC32を確認。open/read/内容検証の返却失敗なら、完全に検証済みtargetへfallback。heap/5hookの11 wordsを一つもstoreしない。closeが負値ならcleanupを保証できないため保守的に診断停止
5. BIOS syscall1で公開区間をcriticalにし、11 preimagesを全件照合。最後のpreimageだけ違うmodelも公開0でfallbackした
6. **DMAされたauxを最初に実行する前のFlushCache** →専用init呼出→11 words公開→最後のFlushCache。initにはhook公開を混ぜない
7. entryのcritical-state、SP/RA/GP/a0/a1/s0..s8を復元し、JALを使わずtarget entryへjump。自作targetが自分の完了codeを実際に実行するまで確認した

heap1 wordと5 hooks×2 wordsはfixtureでは自作sentinel。元gameのpatch wordを埋め込んでいない。`make_contract()` はcallerが明示したSHA-256と一致したprivate target bytesからpreimageを取り出す。今後の実game manifest/preimageはprivate成果物とする。

## 自然bootの10条件

| 条件 | 読込の実返却値 | 結果 |
|---|---|---|
| success | header2048 / body4096 / aux4096 | init、11 stores、target完了 |
| aux不在 | header2048 / body4096 | 0 stores、target完了 |
| aux短い | header2048 / body4096 / aux2048 | 0 stores、target完了 |
| aux破損 | header2048 / body4096 / aux4096 | CRC拒否、0 stores、target完了 |
| target不在 | readなし | entryせず診断停止 |
| header signature破損 | header2048 | bodyを読まず診断停止 |
| header loadrange不正 | header2048 | bodyを読まず診断停止 |
| header短い | header1024 | bodyを読まず診断停止 |
| target body短い | header2048 / body2048 | entryせず診断停止 |
| target body破損 | header2048 / body4096 | CRC拒否、entryせず診断停止 |

target失敗6条件では全CPU storeを動的countしていない。実観測はdiagnostic_stop、init=false、FlushCache0、target未entryであり、公開経路未到達はこれらのmarkerと生成control flowから確認した。deep2条件のCPU store count11/0とは証拠を分ける。

成功openごとにcloseを一回ずつ実行。固定BIOSでclose正常返却はfdの2だった。target fdがaux openで再利用されたことも観測した。全read返却時、DMA3 CHCRのstart bitは0。媒体は全run後hash不変。

## Context・stack・公開の観測

actual wrapper entryはSP801FFF00、a0=1/a1=0、GP0。fallbackを含め、13 preserved GPRとSP、**CP0 SR全値**がtarget entryで一致した。SRはentry40000000 → I/O中40000401 → handoff40000000。これは固定OpenBIOSからのcanonical entryに対する観測。IRQ-enabled entryはmodelで別に検査した。非canonicalなIE/mask bit組合せを一般化して保存する実装ではない。

深いsuccess observer:

- RAM / BIOS ROM execution breakpointで7,227,409 instruction observations
- main-region SP最下端801FFD60、entryより416 B下。tiny fixture window内では候補801F8000より下へ出なかった
- aux DMA2回、initによるstate CPU stores19回、aux instructions95回
- patch CPU stores11回、handoff後のtemporary wrapper instructions0回

深いcorrupt-aux observer:

- 7,226,715 instruction observations、同じmain-region minSP
- aux DMAはphysical1F6004と1F6804へ各2048 B。全transfer owner内
- aux CPU stores0、aux execution0、patch CPU stores0、target完了

BIOS exception stackは別に観測した。SP8424..8464と、vectorがSPをLUIしてからloadする間の一時0があり、これをmain stack下端に混同していない。これは固定vector sourceとも整合する。

helperは自作tiny initであり、実coreの64 B frameはまだこのruntime結果に含まない。将来coreを使う場合、wrapper80 B+core自身64 B=144 Bという自作code分の合成と、BIOS・IRQ・game側nested depthは別に評価する。helper領域が全sceneで安全という証拠ではない。

## CRCとstage境界

runtime CRC32は輸送破損検出。敵対的なcollisionを排除する暗号学的認証ではない。build時target SHA-256 gateとは別の検査である。

bitwise CRC32関数はpositive length nに対して **72n+7 instructions**、caller setup/checkは別。fixture body4096 Bは294,919、実候補body0x12C800は88,621,063。関数単体modelで1/3/2048/4096 BのCRC値をzlibと、命令数をこの式と照合した。実gameでのboot時間はまだ測定していない。CRCを省略・簡略化していない。

生成manifestの `stages` と `labels` に次を残した。label追加自体は命令・EXE bytesを変えない。

- header_crc_begin/end、body_crc_begin/end、aux_crc_begin/end
- header_validate、target_body_read、target_valid、aux_validated
- preimage_verified、pre_init_flush、state_init、state_init_done
- publish、publication_done、handoff、restore、handoff_jump
- fallback、target_close_stop、target_stop、diagnostic_stop
- open/read/close/flush、crc32、code_end

後続observerは生成された実candidate manifestのaddressを使い、各stageのguest cycle差を独立に集計すること。fixture数値をハードコードしない。

## API・再現

`loader.make_contract(target, expected_sha, aux, patches, init_entry)`:

- targetはheader+bodyのbytes、expected_shaは別途承認・固定されたtarget SHA-256
- auxは全4096 B、initial state64 Bはzero
- patchesは11個の(address,new_word)。old wordはtargetから導出する
- init_entryは専用owner内の4-byte aligned address。実core候補は801F6004
- targetのload rangeは80010000以上、末尾8013C800以下、bodyはsector倍数。entry/BSS/stack-size/実入力file lengthをbuild時に拘束する

`loader.generate(contract, target_name='TARGET.EXE;1')`:

- uppercase ASCII root ISO8.3名、version `;1` のみ。path、colon、slash、backslash、NUL、非ASCII、lowercase、過長名、別version、wrapper/aux/SYSTEM名を拒否
- `SLPS_025.30;1`を指定可能。defaultのEXE bytesは従来版と同じ
- EXE bytes、rows、labels、stages、contract、code_data_bytes、frame、target_nameを返す。自動media patchやwriteはしない

loader directoryで `python -B -m unittest discover -s public -p test_loader.py` と `python -B -O -m unittest discover -s public -p test_loader.py` がmodel。これらはprivate結果fileを書かず、source-onlyのclean repoでも8groupsを再現する。`test_loader.py`の直接実行は本作業用private出力先を前提とする。

fresh private directoryに対し `python public/fixture.py --case success --out <fresh-directory>`、その後 `python public/run_fixture.py --out <same-directory> --timeout 60` が小fixture一回。出力先を使い回さず、launch-once markerで再実行を拒否する。ほかの条件はfixture.pyのCASESに列挙。固定Redux/OpenBIOSと既存自作sector encoderのhashを実行前に検査する。

公開候補は本report・自作source・集約JSON・source hashのみ。小disc/EXE、個別observed registers/IO、run logs、upstream source copyはprivate。公開sourceを別repoへ移す場合、fixture.pyの自作sector encoder参照ROOTを適切な既存配置へ対応させる必要がある。

## 残る制限・試行履歴

- runtimeが確認するのは固定headerの宣言lengthと要求transferのexact返却数。余分な末尾file bytesがないことはbuild時/ISO作成時に確認し、runtimeでは別のseek-to-end検査を追加していない
- BIOS内の例外でAPIが戻らない場合の独自復旧なし。今回は返却される失敗・short・内容不一致がfallback対象
- 原mediaの新extent、original file LBA/sector parity/保存領域不変、実gameへの統合、core実行、原cache/title/carrier保持は後続単位の確認対象
- user heap縮小/5hooksの実game preimagesは今回のruntime fixtureには含まない
- run01は最初のsuccess試験。以後、aux close負値の処理をfallbackから診断停止へ保守化し、modelで検査した。run02..11が基本matrix、run12/13が深いobserver。すべて成功、失敗隠し・silent retryなし
- stage labelsはmatrix後に追加したがEXE byte一致を検証。filename APIはその後追加し、pre-API sourceをprivate保存。default byte一致と別名modelを通常/-Oで確認した。過去runのsource hashを後のsourceへ置き換えていない
- upstream sourceの最初の`exceptions.c` URL取得はcache miss。固定Git treeから実ファイルhandlers/syscall.cを特定して読取。実行物の取得/入替はしていない

一次source: [B0/A0 table](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/handlers.c)、[critical syscalls](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/handlers/syscall.c)、[exception stack transition](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/kernel/vectors.s)、[CD file read count](https://github.com/pcsx-redux/nugget/blob/7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30/openbios/cdrom/filesystem.c)。
