# 冷凍ビームの自然SFC入力と対象拒否

2026-10-13。無改造SFC正本を通常起動し、第1話の初期甲児をAで選ぶ一入力を観測した。初期mapで最初の拒否に到達して終了し、移動・戦闘・成功を強制する操作は行っていない。

## 実際に閉じた境界

- 実source byte index12、位置(4,21)、pilot45。初期robot36の対応は既存roster/配置と実mount順による。未確認RAM fieldをrobot IDと呼ばない。
- 選択前cacheは全0。選択後は実counter DP+$2E=6、武器ID30〜35の6枠が生成された。冷凍ビーム34は装備slot4、今回のruntime order4/cache **byte index8**。slot番号とbyte offsetは別物。
- 自然現在ENは200、基本costは5。原資源gateを通過して0098C7へ入ることを実測した。
- 0098C7入口の実状態はM16/X16/D0、DP0、DBR1、native mode。64候補の実読取は入口snapshotと一致し、存在なし39、関係mask拒否9、距離拒否16。適合0、未知区分を評価する候補0、vector書込0。
- 00992Fおよびcaller009884でcarry set、00988Dで当該mount2022→A022の拒否bit書込みを確認した。つまりEN不足ではなく、この初期状態に使用できる対象が存在しない拒否である。
- 追加controllerを入れず描画を待つと、command menuは「移動・精神・能力」で「攻撃」がない。冷凍ビームの名前付き武器menuや対象受理は観測していない。
- 同じ選択前snapshot・同じA入力2frameで、stock／受動hook無監視／受動hook監視のWRAM・画像・serialized state・CPU/frame記録が一致した。元の自然選択seg11とも主要3出力hashが一致。
- 既知消費境界02D1B2/02D53C/02DE86到達0、対象EN変化0。保証範囲はこの2frameであり、全戦闘writer/全消費の証明ではない。

[前段の静的判定](../freeze-selection/README.md)の同じ自作predicateでも全64候補を独立再判定し、上記内訳と拒否が一致した。元ROM、既存core source/object、本人saveは変更していない。

## EN比較の時点を合わせる

[既存PS1記録との補足](initial-en-comparison.json)では、両版の第1話未行動現在ENはSFC200／PS1 180。PS1 unit4→raw2→robot30/pilot row2の保存poolと次の復元RAM全体が一致し、map-arrival/menu時点にも180を確認した。

以前のPS1 175/180表示は第2turn移動後であり、175を初期値とは呼ばない。SFCとPS1の初期world全体が同一という主張でもない。**初期runtime最大ENは両版とも今回未確定**。PS1の既得base最大180と後時点UI最大180、SFC隣接byte200は、それぞれ現在値とは分けて保持する。この比較からバランス変更量を独自決定しない。

## 復元した環境

bsnes115の承認済み固定commit `78474e5d39f58872dc21aca18cf9eb583b147fe7` と既存33objects／327API fileを再利用した。研究用core subsetには通常IPLが欠けており、従来のSFC routine試験は自作SMP停止loopだった。これを自然起動と混同しない。

同じ公式commitの [resource.cpp](https://github.com/bsnes-emu/bsnes/blob/78474e5d39f58872dc21aca18cf9eb583b147fe7/bsnes/target-bsnes/resource/resource.cpp#L2876-L2879) にある64B IPLをprivateへ復元し、公式treeの [ipl.rom](https://github.com/bsnes-emu/bsnes/blob/78474e5d39f58872dc21aca18cf9eb583b147fe7/bsnes/target-bsnes/resource/system/ipl.rom) blob `c467694560419accfde1ec0d6cd9dcb454341309` と一致を確認。SHA256は`c95f88b299030d5afa55b1031e2b5ef2dff650c4b4e6bb6f8b1359436521278f`。[通常frontendの提供処理](https://github.com/bsnes-emu/bsnes/blob/78474e5d39f58872dc21aca18cf9eb583b147fe7/bsnes/target-bsnes/program/platform.cpp#L18-L20)を使う資材で、別版firmwareや外部市販BIOSを取得していない。IPL本体をこのrepoへ同梱しない。

復元旧game-harnessが要求するCPU hookは現objectsに無かったため、最初はstock core＋小frontendで自然起動した。瞬間照合だけ、cpu.cppのprivate copyへ通常instruction前後のread-only callbackを追加しobject22のみ別link。CPUthread入口、interrupt、scheduler、ゲームregister/RAMは変更していない。stock対照との一致がこの観測の採用条件である。

## 移植設計に使えること／未証明

この1例から、固定装備slot→実list/cache→自然EN→対象候補→拒否bitの接続を実状態で検査できる。ENが足りることと行動成立を分離し、拒否された選択からHP/EN確定を起こさない契約の根拠となる。PS1側の所有者/commit記録と比べる実入力も得られた。

まだ、自然な対象受理、SFC総EN消費、追加防御ENのscript順、当否/RNG、全地形区分、汎用caller、native戦闘接続を成立としない。既存EN adapterのUNKNOWNを一括解除しない。原処理の境界回帰は採用仕様とは別。今回でこの一入力観測を閉じ、全mapや別target探索へ広げない。

## 再現と確認

[REPRODUCTION.md](REPRODUCTION.md)、[controller-plan.json](controller-plan.json)、[evidence.json](evidence.json)、[validation.json](validation.json)を参照。15host testsを通常/-Oで通過。自然13segmentsの12snapshot連鎖と91出力hashも独立確認し、serializer前観測とserializer後の次入力stateを区別した。生trace/ROM/IPL/RAM/state/画像/実行binaryはprivate保管で、repoは自作code・数値集約・hashだけ。

C++ frontendは元自作frontendと同じGPL-3.0-only、[既存license全文](../../sfc/frontend/COPYING)を参照。再配布物ではそのlicenseを伴う。自作Python/observer部分のlicenseは各sourceのSPDXに従う。
