# PS1命中scheduler: 原命令の限定動的照合

SLPS-02530の命中率から当否を決めるroutineを、既存PCSX-Redux interpreterとOpenBIOSで限定実行した。**128/128 callsで戻値・状態遷移が独立モデルと一致**。原ゲームentryや実際の戦闘画面は実行していない。

## 方法

- 提供EXEのpayloadを無変更で私有fixtureに保持。原initializer `0x8007C730`、scheduler `0x8007C798`、BIOS rand/srand thunkをそのまま呼ぶ
- 自作harnessは `0x80160000`。gpは `0x8013BCF0`、scheduler matrixは `0x8015D730`。matrixとharnessは重ならない
- 原initializerで4 army ×9 bucketの396bytesを初期化し、周辺32bytesに人工guardを置く
- 原srand thunkからseed1を指定。random供給はOpenBIOS `A0:2F` そのもの。random stub、原routine置換、命令patchは使用しない
- Exec observerで各call前後のmatrix/guardとBIOS randから戻る562個の実値を取得
- `verify_observations.py` の独立状態machineに、各callで観測したrandom戻値を順に入力。期待戻値・matrix全bytes・random消費数・call間連続性・選択外army/bucket非干渉・guard不変を比較
- 実行時間0.82秒、最大RSS218,888KiB。1CPU、process address-space 2GiB、60秒timeout。出所/実行許可済みの既存工具のみ再使用

## ケース

| army | rate | calls |
|---:|---:|---:|
| 0 | 50 | 32 |
| 1 | 50 | 16 |
| 0 | 40 | 8 |
| 2 | 5 | 8 |
| 2 | 6 | 24 |
| 2 | 95 | 24 |
| 2 | 96 | 8 |
| 2 | 0 | 4 |
| 2 | 100 | 4 |

最初の3群をinterleaveし、同率・別armyと同army・隣bucketが干渉しないことを検査。6/95は履歴range境界、5/96はrange外、0/100は端点shortcut。

**rate6..95内の61 callsはBIOS randを一度も呼ばず当否を返した。** そのcallでも履歴位置の更新があり、毎回独立の単純な命中率比較ではないことを原命令の実行で確認した。SFC仕様の再構成では、表示命中率の式とこの当否schedulerを別々の比較項目にする必要がある。

一方、この固定seed・限定sequenceから実際の命中率分布、公平性、retail BIOSとの一致、全戦闘の互換性を主張しない。army3も初期化し、全callで非干渉を確認したがarmy3を能動的に呼ぶケースは含まない。

## ファイル

- `build_probe.py`: 許可された手元EXEをhash確認して私有fixtureを生成
- `observe_probe.lua`: 原実行のread-only observer
- `run_probe.py`: 既導入Reduxを制限付きで起動
- `verify_observations.py`: 観測random tapeを使う独立状態machineとの比較
- `results/runtime.json`: 各callの判定/副作用の比較、128/128 PASS
- `results/observed.json`: 人工状態の前後snapshotと実random戻値。ゲームの抽出tableではない
- `results/source-integrity.json`: 原本/fixture内の原命令不変とtool hashes
- `results/run.json`: 実行metrics

`private/` は配布禁止。生成fixture EXEに原ゲームpayloadを含む。BIOS、tool本体、セーブ、抽出ゲームデータを公開しない。公開対象は自作sourceと上記results/文書だけ。

## 再現

既存toolsの導入・実行が許可され、対象EXEを合法的に用意できる環境で:

```sh
python build_probe.py /path/to/boot.exe private
python run_probe.py --redux-root /path/to/pcsx-redux/squashfs-root
python verify_observations.py results/observed.json --output results/runtime.json
```

既存observed結果のある場所ではrunnerは停止する。再実行時は旧結果を別名に保存し、古い成功と取り違えないこと。

初回はobserver callbackのkeep-alive戻値の扱いにより2回目以降のentry観測が外れて停止した。observerのみを修正し、原命令・BIOS・入力caseを変えず再実行した結果が今回のPASS。初回停止をschedulerの動作不良と解釈しない。
