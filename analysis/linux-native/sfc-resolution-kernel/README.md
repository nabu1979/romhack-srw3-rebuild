# SFC ordinary explicit-state hit / critical kernel

2026-10-18。自作の純 C++17 kernel。SFC の通常・中立条件で、明示された RNG state と補正済み命中値から当否・自然 critical・共通倍化の選択を返す。ゲームへの接続、campaign RNG の初期化、保存方式を決める実装ではない。

## 成果と範囲

- `sfc_resolution_kernel.hpp/.cpp`: 標準 library の値型のみ。game RAM / BIOS / PS1 RNG / callback / global mutable state / I/O を参照しない。
- `step_rng`: 64 個の u16 と偶数 byte pointer に対する一回の更新。
- `resolve_ordinary`: hit draw と必要な critical draw、意味と出典付きの結果。
- `run_tests.sh`: O0、O2、ASan+UBSan。ROM、emulator、旧 Redux、runtime の実行はない。
- 最終 damage、最小値、HP cap、lethal、PS1 record flags は出力しない。既存 `sfc_reference::evaluate_resolved_ordinary` を使う caller は、この結果の `hit` / `doubled` を明示的に渡せる。算術 finalizer の重複実装や暗黙の接続はない。

## 入力契約

`Profile::sfc_ordinary_explicit_state_v1`、`NeutralEvidence::declared_neutral_fixture`、`StatusEncoding::sfc_raw_status_and_flag_words` を明示する。初期値の unknown、未定義 enum 値は拒否する。neutral 宣言は caller の限定 fixture 宣言であり、実ゲームの特殊能力不存在を自動証明しない。

| 入力 | domain / 意味 |
| --- | --- |
| RNG words | `std::array<uint16_t,64>`。個数と u16 幅は型で保証 |
| byte_pointer | 偶数 0..126。word index ではない。uint32 のまま検査し、奇数・128以上を mask で受理しない |
| adjusted_hit | u8 0..255。回避や既知補正を済ませた working hit。表示用100% clipや core hit の代入は行わない |
| attacker_reaction / attacker_limit | それぞれ u8。攻撃側自身の値 |
| defender_reaction / defender_limit | それぞれ u8。防御側自身の値。攻撃側限界を共有しない |
| attacker_status_word | u16、0 または 0x4000（熱血）だけ |
| defender_status_word | u16、0だけ |
| attacker_raw_flags | u16、0 または 0x0100だけ。flag の UI 名は推測しない |
| defender_raw_flags | u16、0だけ |
| unsupported_effects | 0だけ。未対応効果の明示的な拒否入力 |

status は SFC の word encoding。PS1 spirit bit17、魂、てかげん、未知 bit を受理する API ではない。raw word に未知 bit が混じっていれば拒否する。caller が未知 bit を除去して neutral と申告してよい、という契約ではない。

幅を検査する scalar は uint32 を保持してから検査する。外部の signed / uint64 / JSON や可変長 array からこの API へ変換する場合は、caller が縮小前に符号・幅・64個という長さを確認する。u16 型へ既に切り詰めた値の元値を復元して検査する機能はない。

## 処理順と draw 所有

1. 全入力を検査する。miss / heat で参照しない reaction / limit も、幅違反なら拒否する。
2. state を local copy し、一度 draw する。
3. `raw16 % 100 < adjusted_hit` で当否を決める。0はmiss、100..255はhitだが、いずれも hit draw を消費する。
4. miss は critical を計算・抽選しない。
5. hit + heat は一回の共通倍化を選び、自然 critical は抽選しない。
6. heat なしでは `delta=max(0,min(attacker_reaction,attacker_limit)-min(defender_reaction,defender_limit))`。攻撃側 flag0100 があれば floor(delta/2)。
7. threshold=delta+1。256なら u8 INC wrap に相当する確定自然 critical で追加 draw なし。それ以外は次の raw16 下位byteが threshold 未満か比較する。critical に mod100 は使わない。
8. 成功結果と次 state を caller の object へ代入する。

| 経路 | draw_count | natural_critical | doubled |
| --- | ---: | --- | --- |
| miss | 1 | false | false |
| hit + heat | 1 | false | true |
| hit + threshold256 | 1 | true | true |
| 通常 hit / heatなし / threshold1..255 | 2 | 下位byte strict比較 | natural_critical と同じ |

RNG の一歩は `words[((p-0x6e)&0x7e)/2] XOR words[((p-0x30)&0x7e)/2]` を `words[p/2]` に書戻し、pを `(p+2)&0x7e` にする。実装は同値の正の unsigned 加算を使い、負の signed bit演算に依存しない。

## 出力と失敗

`resolution_origin=sfc_explicit_rng_state`、`critical_origin`、当否、自然 critical、heat input / heat適用、doubled、総draw数、pointer前後、hit raw / remainder を返す。criticalのdelta / threshold / raw / lowbyteは optional で、未計算・未抽選を数値0として報告しない。

- `heat=true` は明示 input の状態。miss時は `heat_applied=false`。解除・消費の決定ではない。
- 熱血による倍化を自然criticalと報告しない。既存 saved model の `critical=true` は共通倍化枝を含むため、saved比較では SFC doubled flag と自然criticalを分ける。
- threshold256は optional に256を残す。保存値を0へwrapして「確率0」と扱わない。
- 失敗は Error enum。state全体とoutput全体を一切変更しない。テストは object representation の byte単位不変も確認する。
- 成功時の二object代入は通常の値更新であり、thread間の原子操作、result packetの一回公開、save transactionを保証するものではない。state共有時の同期・所有は caller の別契約。

## 検証

```sh
sh run_tests.sh
```

各 configuration で次を検査する。O2 でも CHECK は無効化されない。

- synthetic resolution 534,280件。全65536 raw hit × 境界hit6値、全256 delta × 全256 lowbyte × flag0100有無、別々の反応/限界8値cross product、1024回の連続 state進行など。
- 拒否581呼出し。unknown profile/evidence/encoding、各幅、不明status/flags、全unsupported bit、奇数/範囲外pointer、miss/heatでも省略しない全検査category。
- ring 16,449歩。全64開始pointerから257歩ずつ進行、zero-state1歩。独立word-index oracleで全64wordを照合。
- 保存済み hit/RNG 240件の投影と critical10件。新しいゲーム観測ではない。
- 合計11,933,869 checks。native g++14.2 O0 / O2 / ASan+UBSanで通過。LeakSanitizerのみ executorのptrace制約で無効、ASan/UBSanはhalt-on-errorで有効。

aarch64 GCC 14.2.0-19cross1 で同じ最終 test source を O2 buildし、QEMU user 10.0.13で同じ11,933,869 checksを通過。これはARM命令/ABI上の部品試験であり、携帯実機の速度・入力・描画確認ではない。`aarch64-validation.json` と `aarch64-tests.log` を参照。

### 保存済み根拠の利用範囲

`saved_vectors.json` は公開 numeric results の subsetで、元URLとGit blob SHAを含む。`generate_saved_vectors.py` はネットワーク不要で test header を作る。

- hit 240件の内訳は直接RNG/mod100 6件、通常117件、反撃117件。後者234件の元fixtureは hit branch入口で止まっている。このkernelで後続criticalを実行した場合も、保存結果と比較できるのはhit prefixのみ。追加drawのstateは別の人工oracleで検査する。
- critical10件は77件の既存通常攻撃fixture中の選択専用ケースを抽出し、hit/doubled/pointer/thresholdを比較する。heat2件、threshold wrap1件、lowbyte256、flag0100、別limitを含む。
- 保存済みdamage値やHP・防御最終処理の一致を本kernelの新coverageとは数えない。反撃critical全体の実測証明でもない。

## 根拠

- [SFC hit/RNG report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/hit-resolution/REPORT_ja.md)
- [SFC ordinary final / critical report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md)
- [critical_outcome と別々の限界引数](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/final_damage.py)
- [既存fixtureの別slot反応/限界の設定](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/run_final.py)
- ローカル [final-integration-plan §5](../final-integration-plan.md#5-全sfc当否--critical--rngへ進むための残契約)

正確な読取時点のblobは `sources.json`。seed/init、campaign保存/読込/rewind、PS1抽選をどう抑止するか、演出stream、live status mapping、交換tokenと一回公開の原子性は未実装のまま。zero-stateや人工tap値をcampaign初期状態として推奨していない。
