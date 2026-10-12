# reduced runtime guard v2

v1とは別の候補。v1およびfull版の成果・source・媒体は変更しない。新しい実ゲーム起動は行わず、自作モデルと固定Redux/OpenBIOSの自作媒体のみで検証する。

## v1からの修正

v1では全body CRCを外した一方、preimage不一致を元targetへのfallbackとしていた。またaux失敗はpreimage gateより前からfallbackできた。そのため、破損したhook元命令の実行を除外できなかった。

v2のreducedは次を行う:

1. target本文のexact readとclose成功後、helperファイルへのI/Oより先に全11 target wordを照合する。短いcritical section内で実施し、不一致ならdiagnostic stop。
2. 通過したときだけevent deliveryを再度有効にしてhelperをopen/readする。
3. helper成功後、publication前の既存11word gateを残す。この再照合の不一致もdiagnostic stopとし、targetへのhandoffにしない。
4. 正常targetに対するaux欠落・短いread・CRC不一致は、元word確認済みのtargetへのfallbackを維持する。

いずれのtarget word不一致も、helper init・hook publication・元target entryより前に止まる。最初のgate不一致ではaux openにも到達しない。publication直前の再照合を残したため、間のBIOS/DMA writerが存在しないとの推定に頼ってこのgateを省略していない。

追加のfirst gateは21命令/84B。v1からの実行コード差はこのgate追加とpublication前不一致branchの停止先変更、および必要なアドレス再配置のみ。full modeは条件分岐外なので旧defaultのbytes/labels/stagesは同じ。

## 維持する契約・限界

- `generate(contract, target_name='SLPS_025.30;1', guard_mode='reduced')`。defaultはfull
- offlineの全入力SHA、file/header/body長・範囲、root filename、helper所有領域の検証を維持
- runtimeのexact read戻り値、header fields/CRC、helper全4096B CRC、11word all-or-none publication、IRQ/ABI保存、init、FlushCacheを維持
- 非hook領域のbody破損をruntimeで網羅的には検出しない。そのfixtureが通過する限界を明示して試験する
- 完全なbody/media integrityはoffline/drive transportと通常のPS1ロード前提に依存。CRCは悪意ある改竄のauthenticity検証ではない
- exact read-countは余剰file data不存在のruntime証明ではない。完全file長はofflineで検証する
- 原ゲームbootstrap、戦闘、user save、heap/stack/owner lifetimeは、このv2試験の対象ではない

## 検証方法

full/reducedモデルをnormalと`python -O`で実行。v1との命令列差分、旧fullとの完全bytes同一性、load/control delay、ABI、filename/root budgetを検証する。

固定Redux/OpenBIOSではfresh profile/cards、snapshotなし、hostからRAM/GPR/PCを書かずに自作媒体をcold bootする。正常target+aux失敗3種、通常success、非hook body破損、および「最後のpreimage破損＋aux正常/欠落/短い/破損」の4負例を含む9ケース。targetが許可されるケースも、自作target先頭LUIが未実行のExec callback内でlibc `_exit`により停止する。不一致例はdiagnostic loop先頭で止める。run毎にlaunch-once markerを保持する。

最終結果・source SHA・wrapper SHAは `evidence.json`、全public file SHAは `SHA256SUMS.json`。v1からのsource差は `from-v1.diff`。

## 最終結果

- full24／reduced-v2 28 model scenarios、normalと`python -O`ともPASS
- 固定Reduxの自作9ケース全PASS。指定の4複合負例すべてtarget未entry、publication0、aux open0
- 実媒体contract用wrapperは未実行previewのみ。code/dataは1244Bで2048B budget内。EXE6144B、load4096B、frame80B
- default full SHAは旧媒体wrapperと同一。v1の全public file SHAを再照合して変更なし
