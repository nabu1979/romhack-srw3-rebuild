# Scene 1 actor mapping: 条件付きSFC combat-source lookup

2026-10-18。新規自作C++17の純粋関数。**呼出側が正確なPS1 tupleを渡した場合に、文献上対応するSFC source metadataだけを返す。** PS1 actor・人物ID・roster・event・visualのIDを書き換えない。ゲームへは接続していない。

## 採用する全対応

キーにはPS1/SFC双方のsource revision、PS1 scene selector、robot/pilot/weaponのstat ID、明示的な実mount slotを含める。次の3行だけを、下記の2つのPS1 revisionで受け入れる。

| PS1 scene selector / robot / pilot / weapon / slot | SFC scenario index / unit / pilot / weapon / slot | 根拠label |
| --- | --- | --- |
| 1 / 1 / 181 / 1 / 0 | 0 / 39 / 3 / 52 / 0 | ガンダム／アムロ／ビームサーベル |
| 1 / 1 / 181 / 2 / 1 | 0 / 39 / 3 / 56 / 1 | ガンダム／アムロ／ビームライフル |
| 1 / 1 / 181 / 3 / 2 | 0 / 39 / 3 / 362 / 2 | ガンダム／アムロ／バルカン |

PS1 selector **1** とSFC scenario index **0** は異なる役割・型。SFC scenario1へ変換しない。3行×2 source pairsで完全な受理tupleは6つ。

受理source revision:

- PS1原版: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- PS1現UI: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- SFC原版: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`

**revision enumは呼出側が宣言する文献namespaceにすぎない。ファイルを開かず、実hashを認証しない。** 実入力のrevision・各fieldの由来は呼出側の別検証が必要。未知enumと未対応source pairにはfallbackしない。

## 根拠と条件

第1話のPS1配置key181、両版の実name consumer、第1話SFC pilot3/unit39の登録・配置、ガンダムの実搭載weapon/slot対応を合わせた限定associationである。詳細な調査と限界は [campaign mapping review](../campaign-mapping-review/README.md) §2–4、§6を参照。

- [PS1 first scenario](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/first-scenario/REPORT.md): selector1のCA/01配置にkey181。C7候補までの全CFGは未閉鎖。
- [SFC first scenario](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/first-scenario/REPORT_ja.md): scenario0のpilot3/unit39の登録と配置・話者への接続。
- [PS1 name mapping](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/name-mapping/REPORT.md)、[SFC name mapping](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/name-mapping/REPORT_ja.md): table IDを用いるname consumer、同名variantの区別、Gundam実搭載。
- [Current-UI mounted-weapon evidence](../weapon-range-comparison/evidence.json)の先頭3行: 現UIのrobot1/weapon1,2,3と両版slot0,1,2の個別確認。
- [Campaign review source record](../campaign-mapping-review/source_provenance.json): 原版→現UIのpilot181既知prefix・次pointerまでの格納区間・full/short名、登録/key検索/C7 consumer/pair-builder code spanの一致。格納区間一致を全recordのsemantic decodeとはしない。

現UI scenario archive同一性や自然spawnは確認済みとしない。このlookupは「実際にこのtupleが渡された場合」の条件付き対応であり、開始からこのactorに自然到達する証明ではない。全spawn CFGの未解決を、型付きの条件付きlookupそのものと混同しない。

`source_provenance.json` にexact Git blob SHA、参照したlocal資料のSHA-256、対象revisionと3対応を記録した。上記identity文献と私有入力の再照合はcampaign review側の検証を参照し、この新部品の作成では私有ゲーム原本を読んでいない。既存解析programのimport・実行もない。

## APIと拒否契約

namespace: `srw3::scene1_actor_mapping`

```cpp
Scene1LookupRequest request{
    {Ps1SourceRevision::ui_integrated_2c8fb04e,
     SfcSourceRevision::original_1edfef0c},
    {Ps1SceneSelector{1U}, Ps1RobotStatId{1U}, Ps1PilotStatId{181U},
     Ps1WeaponStatId{2U}, Ps1MountSlot{1U}}};
SfcCombatSource output{};
const auto result = lookup_scene1_actor(request, output);
// result == LookupError::none
// output is SFC scenario0/unit39/pilot3/weapon56/slot1 metadata.
// request still contains every original PS1 field.
```

- PS1/SFC、scene/scenario、robot/unit、pilot、weapon、mount slotの**10種類の型**を分離。revisionもPS1/SFCで別enum。
- すべてのnumeric wrapperはuint32を保存する。uint64、signed、float、boolなどからの構築・版間/役割間の構築・暗黙整数変換をcompile-timeで拒否する。
- lookupは各numeric fieldの65535超を切捨て前に拒否する。0..65535はこのAPIの保守的入力域であり、ゲーム本来のfield幅・有効ID数・最大scene/mount数の主張ではない。域内でも完全なtuple一致以外は拒否する。
- 外部parserがwide値を明示castでuint32へ切り詰めれば、型では元値を復元できない。呼出側はcast前に検証する必要がある。
- 独立IDから対応を組み合わせない。例: weapon1/slot1、weapon2/slot0、別sceneの181、別robotの181は失敗する。
- エラー判定順は `unsupported_source_revision` → `numeric_field_out_of_range` → `undocumented_tuple`。成功は `none`。
- 全失敗でoutputを変更しない。入力source tagsとPS1 fieldsは成功・失敗とも変更しない。成功時だけ完全なSFC source metadataを返す。
- `DocumentedCorrespondence` は条件付きsource associationを示す出典識別。global campaign aliasやlive actor admissionの証明を表さない。
- heap allocation、I/O、RNG、mutable globals、ROM読取り、game linkageを使わない。

## 意図的に含めないもの

- PS1 pilot151/10、他scene、他robot、他mount、GM/DC等の旧lookup対応。151/10の用途・変換経路が未確定なため一括alias化しない。能力差やbase0を理由に「別人」「未使用」とも断定しない。
- Mazinger。SFC初期rosterのunit36は既得だが、scene番号だけでは後続phaseの36/37選択を解けない。85/30/120/slot0も拒否する。
- combat stats、登場level、成長、機体改造、weapon range/cost/terrain、使用合法性、target条件、parts/status、RNG、最終result、資源commit、save。source選択の成功はこれらの証明ではない。
- runtime adapter、observer、logger、game/CPU実行、PS1 actor keyへの書戻し、外部公開。PS1戦闘ごとの手動反撃選択も変更しない。

旧 [sfc-id-mapping-proposal](../sfc-id-mapping-proposal/README.md) は歴史的に別の限定部品。その実装・原版限定・現UI拒否契約は変更していない。

## 検証

```sh
sh run_tests.sh
```

g++ C++17と警告error化で、-O0、-O2/-DNDEBUG、ASan+UBSanの3設定を実行する。実行結果とその時点のファイルhashは `validation.json`、ログは `tests.log`。

- 3対応×2 source pairsの全正例と、既成功outputを次の失敗へ渡す再利用例。
- 各受理tupleの5 numeric座標へ0..65535を全代入: **1,966,080ケース**。
- revision座標の0..65535全代入: **589,824ケース**。さらに未知uint32境界・高bit付き既知tagを拒否。
- scene/robot/pilot/weapon/slotの候補集合を全組合せ: **56,160ケース**。151/10、PS1 pilot85/robot30/weapon120/slot0とSFC pilot45/unit36,37を含むMazinger候補、同名武器、SFC ID、旧GM/DC、武器slot誤対応を含む。
- numeric wide境界、各高bit付き既知値、10,000 synthetic requests、無効sourceと無効numeric値が重なる際の判定順。
- すべてのlookupで入力不変と結果を確認し、失敗時は全output fields不変を確認する。
- 10型の全pairwise型混同拒否をstatic_assertし、さらに10件の誤型translation unitが実際にcompile失敗することを確認する。
- lookup単独の-O2 objectを `nm -u` で検査し、未解決symbolが0であることを要求する。

これは各座標と列挙した候補cross-productの網羅であり、全uint32多次元空間の全探索ではない。LeakSanitizerはexecutorのptrace制約により `detect_leaks=0`。ASan/UBSanは有効。AArch64・実機・ゲーム接続はこの部品では未実施。
