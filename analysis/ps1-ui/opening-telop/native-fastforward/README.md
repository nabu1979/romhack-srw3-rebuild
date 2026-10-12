# 第3次 PS1: 開始テロップのnative R1早送り

**限定合格。** 固定版SLPS-02530の世界情勢テロップを、debuggerのPC再入からゲーム内MIPS処理へ移した。元callbackの416 bytesだけに収め、追加heap/RAM領域や常駐速度stateを使わない。6-byteのナレーション要求redirect、START/○による全文skip、本文/BGM制御を保持する。

原本・元snapshot・本人save・元card・旧成果は変更していない。候補EXE/SCEとdiscは新しいprivate copyのみ。実機未試験であり、配布可能な完成パッチや全話保証ではない。今回の常設native候補は開始テロップだけ。SFC戦闘、武器除外、他UIの変更は組み込んでいない。

## 動作

- R1(game held mask 0x0008)保持中、1callbackに最大2回の内部更新
- rendererは毎callbackちょうど1回
- R1解除で1更新へ戻り、速度stateは次callbackへ残らない
- 非zero signalは主VMが読むまで維持し、追加更新をしない
- START/○のpressed|held 0x0820を優先。既存skip成立後は64更新の通常終了
- 本文の全logical visual/object/subVM列とsignal列を維持。BGMは実時間で流れるため本文との再生位置は変わり得る

配置・register/SP/RA・delay slot・stale-thread防止は [DESIGN.md](DESIGN.md)。初期失敗とsource版は [SOURCE_CHANGES.md](SOURCE_CHANGES.md)。独立監査は隣のnative-fastforward-review component。

## 検証結果

旧原codeの3本の保存baselineを読み取り専用で再利用し、native snapshotの5条件を新規実行した。

| native条件 | callback | 内部更新 | 実追加更新 | 終了Vsync |
|---|---:|---:|---:|---:|
| 無入力 | 5,495 | 5,495 | 0 | 5,495 |
| R1保持 | 2,763 | 5,495 | 2,732 | 2,905 |
| R1開始/解除2区間 | 4,896 | 5,495 | 599 | 4,896 |
| R1+START | 754 | 1,412 | 658 | 865 |
| R1+○ | 1,754 | 3,412 | 1,658 | 1,865 |

通常/保持/解除では全5,495件のlogical visual state、正規化object state、135,388件のsubVM invocation、signal位置がbaselineと一致。object比較の除外は既存rendererがshapeから転記するcache +0x0C..+0x15だけ。skip競合では共通prefixが一致し、各64更新の終了待ちと一度のcleanup chainを確認した。

全callbackで実update入口、callee-saved registers、SP/RA、gp、保存stack slot、returnを記録。Luaの予測extra値だけで合格を判定していない。独立監査では本文5blockの代表native画素が、以前独立目視した画素と完全一致した。連続全frameの可読性・全glyph・全GPU出力保証ではない。

## 作業discからの自然起動

snapshotや外部EXEを指定せず、同じ既存Redux/OpenBIOSで作業discから代表1本を起動した。observerはpad入力と読取りのみで、PC/GPR/RAMへの書込みはない。

- 自然ロードEXE payload全1,228,800 bytesが候補copyと一致
- 自然ロードselector1 scenario block全10,880 bytesが候補copyと一致
- 5,497更新 / 2,764 callback / 2,733追加更新で通常終了
- 最初の2更新はsnapshotより前のprefixとして区別。続く5,495件のvisual/object/subVM列・signal位置が保存baselineと一致
- opening開始Vsync5,670、最初のcallback6,077、解除8,985、導入観測終了9,585
- 音声enqueue0、BGM bank51/左右88、cleanup各1回、第1話最初の会話枠画素hash一致

[数値とhash](results/cold-boot-v1.json)。disc生成/EDC/ECC/sector差分検証は隣のnative-disc-patch componentが担当し、変更は3sectorに限定された。今回の結果は音響試聴、XA混在track、実機、別emulator、全話、全入力、他変更との統合を検証したものではない。

## 試行数と変更範囲

新しいゲームprocessは計8回。初期失敗2回、成功snapshot5回、成功自然disc boot1回。host合成入力件数やcallback件数をこのprocess数や従来の戦闘fixture件数へ加算しない。

EXE長とロード範囲は不変。callback [800E97AC,800E994C)の416 bytes内で実変更323 byte。scenarioは6 byteだけ。native SHA256は87a2f2cb4ef4b4ca0f35ec818c6974024af337a03ad4188287e99f64197bf173。再適用、別原本、配置超過、startup clearとの衝突、stale inactive slot、ループ上限破壊を負例で確認した。

## 公開onlyの確認

Python 3標準libraryのみ。emulatorもgame rawも不要。次はsource/hash・保存数値の整合と合成契約testであり、game実行の再現ではない。

```sh
python -B -m unittest discover -s . -p 'test_*.py' -v
python -O -B -m unittest discover -s . -p 'test_*.py' -v
python -B verify_public.py
```

## 私有入力を持つ配置での再計算

既存recovery配置の入力・凍結baseline・private run directoriesを維持する。保存rawの再計算はgameを起動しない。出力は新しい名前だけ許可する。

```sh
python -B validate_saved.py native-natural-v3 --output replay-natural.json
python -B validate_saved.py native-held-v3 --output replay-held.json
python -B validate_saved.py native-toggle-v3 --output replay-toggle.json
python -B validate_saved.py native-start-v3 --output replay-start.json
python -B validate_saved.py native-circle-v3 --output replay-circle.json
python -B analyze_boot.py native-cold-boot-v1 --output replay-cold.json
```

新しいsnapshot実行はcandidate専用のrun_native.pyを使う。run_probe.pyは実行source版を保存した内部engineであり、残存するbaseline指定は使わない。自然bootの再実行はrun_boot.pyを使い、既知のcandidate-copy-v3/disc-copy-v3 hash以外を拒否する。各実行はfresh directoryと使い捨てcardを使用し、原本・snapshot・元card・実行sourceを前後hash検証する。

公開allowlistは自作source/tests/説明/最終数値とhashだけ。ROM/EXE/BIOS、save/snapshot/card、実行config/log、画像/本文/音声/asset、memory dump、失敗rawは含まない。GitHub/Drive等へ送信していない。
