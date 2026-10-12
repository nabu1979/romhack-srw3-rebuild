# □skip core: 保存用source export

2026-10-12 UTC。`analysis/ps1-ui/battle-skip/native-build/core` への保存を想定する。自作source、manifest、集約検証結果、README、hash表のみ。binary、assembly listing、原media、原BOOT、runtime logは同梱しない。原local core/budgetは凍結したまま変更していない。外部書込み、game実行、媒体生成はしていない。

## 同一性と来歴

公開用generatorの変更はassembler import pathだけ。repoの `episode-title/index-cache-native/native_cache.py` を優先し、元private配置の `episode-title/index-cache-native/public/native_cache.py` へfallbackする。両方とも許可済み自作assembler SHA256 `4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96` に固定する。

- `provenance.json` は原coreの来歴をbyte不変で保持する。そこにあるbudget source/manifest hashは原凍結版を指し、現repo公開版のhashではない
- `public-provenance.json` は原core hash一覧、原payload/code/全5hook、現repo budgetのmanifestと全掲載file hash、exportで変更した箇所を別々に記録する
- 現repo budgetのmanifest SHA256は `b843884cdc8d79d6b69303123dbf4ce51f12af79a8b633a680415e8fcc3e31b1`。原凍結版は `5f865a3f929e7668a7bb79ecd7c08a68f5e2ac30b103382e0c5b70972d6f0e28`
- budget generatorもimport pathだけの変更。variants.jsonではsource hashだけが変わり、4変種の生成helper hashは不変
- 公開版coreの `build_core.py`、`core_model.py`、`test_core_behavior.py` は原coreとbyte一致。`verify_relocation.py` は明示private入力gate、現公開budget pin、原coreとの同一性検査、pass/skip集約を追加した
- 再生成した `candidate-manifest.json` の原coreとの差は `source_sha256` のみ。公開source hashを原凍結source hashとして扱わない

## 候補layoutとAPI

所有候補全体は `[801F6004,801F7004)`、4,096 B。**RAM/heap/stack/fixed writerへの安全性は未認定**。

- code `[801F6004,801F6F48)`、3,908 B。搬入後immutable
- zero padding `[801F6F48,801F6FC4)`、124 B。coreのruntime store禁止
- state/metadata `[801F6FC4,801F7004)`、64 B。搬入時zero、init後mutable

同梱しない候補payloadの再生成SHA256は `9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf`。
code SHA256は `10191165f0cc32d8e10f51dfc550f94d5ac82094d98c7221812c317fc3c9e235`。
init直後state SHA256は `001d386181b371517cbb4ac76241e8128b7eeeada5c04eef29690592099e1f03`。

Python標準libraryと既存自作assemblerのみを使う。全生成はhost memory上で行い、mediaを書かない。

- `relocatable_square.generate(release, compact_loads, code_base=..., state_base=...)`: code/stateを明示relocate。旧全診断版はsymbolic比較用に保持
- `build_core.build_core(code_base=..., state_base=..., owner_base=..., owner_size=4096)`: 切分け＋load schedule版を生成し、payload、initialized_payload、generated、manifestを返す
- `build_core.candidate()`: 上記の未認定候補addressで生成する。CLI `python -B build_core.py` はmanifest JSONだけをstdoutへ出す
- `build_core.validate_entry_stack(...)`: actual SPの64/128 B frameがRAM内、8-byte aligned、ownerと非重複かをobserver側で確認する。新しいnative guardではない

alignment、jump region、32-bit wrap、code/state overlap、owner外はrejectする。再配置した場合は新しいhashが必要。

## init / hook / write契約

`init_entry=801F6004`、引数なし、incoming全GPR/HI/LO保持、incoming RAへreturn、自前stack64 B。JAL callerのouter RA保存とvalid SPはcallerの責務。state64 Bをzeroし、+0 magic53514B31、+12 generation1、+60 canary51CAFE51を設定する。initは5hookをpublishしない。

原5hookの期待word、原命令再実行/戻り、既存80069D30 cache hook保持、code/hook書込後のFlushCache、全4,096 Bの搬入hash、init後hash、原BSS/heap初期化後のlifetimeは別の搬入側gate。init完了前に5hookを実行してはいけない。state変化後のwhole-owner hashはconstantではなく、code/padding/stateを区別する。

全store PC/widthのpolicyはmanifestにある。新coreの直接storeは専用state64 B、actual ABI stack64/128 B、原synthetic clear8013C06Cの2 B、一時VM引数pointer8013BF78の4 Bだけ。VM引数pointerは原subdispatcher return前に復元する。stack例外にもcore ownerとのaliasを認めない。元calleeのHP/EN/display/result更新は別owner、nested stack量も別検査。

consumer前のunsupportedは元命令へ戻る。消費後は原演出へfallbackしない。`fault_stop=801F6F3C` は診断用で、後の局所試験はBREAK前にobserverが異常停止する。製品の復旧方針を決めたものではない。元計算/HP/RNG/時計の所有者は変わらない。

## 再現

repoの本directoryで実行する。元game入力がない場合も、54 model testsを再現できる。

```
python -B verify_relocation.py
python -B -O verify_relocation.py
```

出力は55登録のうち54 pass、1 skip。skipは `test_existing_integrated_boot_hook_gates_readonly` のみで、原BOOTを探したり読み込んだりしない。4配置×12 behavior methodsと6 relocation/handoff methodsが実行される。通常/-Oの集約JSONはbyte一致。

明示的に原private recovery rootを指定した場合だけ、追加1件をread-only実行して55 passとなる。

```
python -B verify_relocation.py --private-base /path/to/private/recovery-root
python -B -O verify_relocation.py --private-base /path/to/private/recovery-root
```

入力fileは指定root配下の `episode-title/native-title-cache-integration/private/build-01/boot.exe`。期待SHA256/原5hook word/branch-delay word/既存cache hookを確認する。指定したfileがない、またはhash不一致ならfailし、skipへ変えない。絶対private pathや原bytesは出力しない。

一時local export directoryから実行する場合だけ `--budget-dir /path/to/repo/analysis/ps1-ui/battle-skip/native-plan/budget` を追加できる。読んだmanifestのhashそのものと全掲載file hashをpin照合する。原凍結budgetへの暗黙fallbackは行わない。

`validation-public.json` は54 pass/1 skip、`validation-private.json` は明示入力での55 passという別の実測集約。public exportの再現に後者のprivate入力は不要。`public-export-manifest.json` に通常/-O、mediaなしrepo layout、同一性検査を集約する。ログ/重複JSONは同梱しない。

## 証明範囲

symbolic、候補realbase、state low16 sign bit、64 KiB carryの4配置で、branch/load delay、全5hook再実行/戻り/ABI、入力/owner/動的HP戦闘負例、post-consumption fallback禁止、store policyを検査した。再配置差は内部J/JALとstate LUI/ORIだけ。payload/code/全5hookは原coreと一致する。

自作MIPS-I subset modelと原callee契約stubによる静的工程であり、原game/BIOS命令は実行していない。実R3000A、IRQ/DMA、RAM予約、実callee副作用/nested stack、搬入/allocator安全性は別の局所native gate。wrapper/loaderや媒体配布用patcherはこのexportに含まない。
