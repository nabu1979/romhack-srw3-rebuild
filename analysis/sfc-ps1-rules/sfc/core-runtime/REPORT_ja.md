# 成長・戦闘coreの独立bsnes照合（小追記）

## 結果

既存の承認済みbsnes frontendで、成長18ケース、戦闘core18ケースを実ROM命令のまま実行し、36/36一致した。[改造・成長・core資料](../REPORT_ja.md)の自作interpreterによる照合に追加した、独立実行の証拠である。自作interpreterのケース数と独立bsnesのケース数を混同しない。

- 成長は `$00A669–00A6BD` のhelperを直接実行。
- 戦闘coreは前段の準備済み中間値を入力する `$009D1E–009E1A` を実行。
- 元ROMの成長table、原routine、乗算・除算helperはhash不変。
- ゲームUI・全戦闘処理・最終ダメージの全modifierを試験したものではない。

## 入力の範囲

### 成長18件

- step0、1、2、7、8で上位/下位nibbleの消費順を検査。
- base250とstep3〜6で254/255周辺と飽和を検査。
- step99/100でseries末尾を検査。
- 5群の代表patternを使用し、基礎値56/16/60/70からstep1で59/18/62/72となる例を含む。
- base255・step0と、SPの高step飽和を含む。

全40pointer、全level、全pilotを網羅した独立試験ではない。先行する自作interpreterの1120入力検査に加えた代表ケースである。

### 戦闘core18件

- 通常人工例: damage884 / hit63。
- damageが負になる場合、攻防の完全相殺、最大product側（damage10200）。
- ダメージ1未満の切捨て、地形補正後の切捨て、武器componentの切捨て。
- 命中の負値0化、サイズ補正で1未満へ落ちる場合、二段階の整数丸め。
- 命中252、255ちょうど、255超の飽和、最大の命中中間値。
- terrain・morale混在例: damage759 / hit45。

入力はすべて人工的な中間値fixtureであり、実ゲームで全組合せが到達可能という意味ではない。特に `weapon_power=1` や11は、通常のROM準備routineが作るraw×10の倍数ではない。除算の境界を分離して検証する目的で使用した。武器地形0の例も、武器使用可否を通過できると示したものではない。入力が既存modelの幅制限を超えていないことはmodel側で検査する。

## 実行方法と独立性

公式bsnesの既存研究frontend `game-probe` を再利用。新規install/buildなし。1CPU、20frames、FastMath等hack off、他案件用observer off。自作64byte SMP loopを使い、商用BIOSは使用しない。

私有copyにreset trampoline、追加bankの自作bootstrap、成長helperのRTSをJSL側へ戻すJSR/RTL adapterだけを置いた。coreやhelper自体はpatchしていない。WRAMの完了markerとcase countを確認し、各入力について結果を照合した。ゲームのsaveは読み書きしない。

`bsnes_results.json` にはexpected/actual、原ROM・fixture・frontendのSHA-256、変更範囲、未変更span hashを記録した。

## 再現

このディレクトリの親に `sfc_rules.py` がある配置で実行する。

```sh
python3 core-runtime/build_and_run.py \
  --rom /path/to/owned-srw3.sfc \
  --frontend /path/to/existing-game-probe \
  --work-dir /path/to/private-core-fixture \
  --results core-runtime/bsnes_results.json
(cd core-runtime && python3 -m unittest -v test_runtime_results)
```

frontendのソース・既存build依存については[再現入口](../REPRODUCTION.md)を参照。vendor coreやbinaryはこの追記へ同梱していない。

公開対象は本report、自作generator/test、数値結果JSON、test logのみ。`private-bsnes/` のROM/state/WRAM/PPM等はすべて非公開。
