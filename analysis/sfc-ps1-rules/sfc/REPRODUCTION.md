# 再現入口

Python 3標準ライブラリと、自分で用意した同一revisionのROMを使用する。ROM/BIOS/実行binaryはこの資料に同梱しない。全コマンドはこのディレクトリをcurrent directoryとして実行する。

```sh
python3 sfc_rules.py /path/to/owned-srw3.sfc --output evidence-reproduced.json
SFC_ROM=/path/to/owned-srw3.sfc python3 -m unittest -v test_sfc_rules
python3 build_bsnes_fixture.py --rom /path/to/owned-srw3.sfc \
  --work-dir /path/to/private-upgrade-fixture \
  --frontend /path/to/existing-game-probe \
  --results upgrade-bsnes-reproduced.json
python3 hit-resolution/build_and_run.py --rom /path/to/owned-srw3.sfc \
  --work-dir /path/to/private-hit-fixture \
  --frontend /path/to/existing-game-probe \
  --results hit-bsnes-reproduced.json
(cd hit-resolution && python3 -m unittest -v test_hit_rules)
```

`build_bsnes_fixture.py` は `--frontend` を省くとfixture生成のみ。`--work-dir` はpatched ROM、SMP stub、WRAM、state、PPM等を含む私有directoryであり、公開してはいけない。`--results` は数値結果とhashのみのJSON。Linuxの`taskset`、`os.sched_getaffinity`を使い1CPUで実行する。

入力ROMはSHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34` と厳密照合する。別revision、copier header付き、改造済みROMを受け入れない。元ROMは読み取りのみ。

## bsnes frontend

本試験で再利用した実行器は、公式bsnes commit `78474e5d39f58872dc21aca18cf9eb583b147fe7` を使う既存の研究用 `game-probe`。SHA-256は各result JSONに保存している。

自作frontend sourceの同一コピーを `frontend/game-harness.cpp` に添付した。SPDXは元ファイルのGPL-3.0-onlyを保持し、[license全文](frontend/COPYING)を添付。bsnes vendor source、実行binary、第三者firmwareは同梱しない。

このsourceは以前の研究用passive CPU/SA-1 hookを参照する。stock bsnesへ単独コピーしてbuildできるという主張はしない。既存研究repositoryにある以下のbuild入口を使用し、承認済みの既存core/objectとリンクする。

- `experiments/gradius3-sa1-rom/tools/build_harness.py`
- `experiments/bsnes-sa1/README.md`（pinned core build）
- `experiments/sa1-kernel/README.md`（passive hooks）
- `experiments/sa1-partition/boundary/README.md`（CPU hooks）

それらのbuild依存がない環境では、Pythonの数式・自作interpreter testと保存済み独立bsnes結果の検査までは実行できる。必要なtoolを自動download/installする処理は含めていない。

本試験では `SFC_OBSERVER_OFF=1` とし、他実験用のobserverを無効にする。generatorが自作の64byte SMP loopを作るため、商用SPC IPLは不要。SFC実ゲームの起動や音声を試す構成ではなく、S-CPU routineの限定testである。
