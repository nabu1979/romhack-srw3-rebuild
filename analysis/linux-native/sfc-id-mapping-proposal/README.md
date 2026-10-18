# SFC/PS1 ID対応: 静的文献lookupの限定提案

2026-10-18。新規自作C++17。既存資料の読取りだけから作成し、旧解析プログラム・ゲーム・RAMを実行／操作していない。

## 結論

名前consumerと実搭載listまで既存文献で対応した**2組の能力record association**は、推測なしで静的lookupにできる。
この部品の出力はIDとalias集合だけ。能力値、terrain、growth、final result、live actorやcampaign人物を決定しない。
`sfc-prepared-input`やゲームruntimeには接続していない。

| PS1 unit / pilot / weapon stat ID | SFC unit / pilot ability candidate / weapon stat ID | 根拠の範囲 |
| --- | --- | --- |
| 211 / 170 / 784 | 115 / {20} / 178 | GM／ハヤト コバヤシ／ビームスプレーガン |
| 224 / 322 / 825 | 135 / {161,169} / 51 | ドラッツェ／DC兵士／搭載ビームサーベル |

敵pilot161/169は両方がSFC file `0x20E58`の同一能力recordを指す。返値は必ず2候補を保つ。
これはcampaign上の人物ID・加入variantを選んだ結果ではない。単一候補20も、ゲームのrosterや保存先を作る権限を意味しない。

SFCサーベル同名候補は51/52/53/54/55/107。unit135の実搭載list `[51,61]`との交差で51となった。
GMの搭載listは `[362,51,178]`。武器名だけをキーにして版間の全武器を統合しない。

主根拠:
- [live-adapter/REPORT_ja.md §4](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/REPORT_ja.md#4-sfc同名recordの限定解決)
- 同 `evidence.json` の `ps1_live_actors`、`sfc_partial_actors`
- `integration/live-stat-adapter/source_stats.py::ACTOR_SPECS/resolve_alias_record/row_for`

これらの旧programは静的な出典であり、新部品からimport／起動／リンクしない。

## APIと拒否契約

namespace: `srw3::sfc_id_mapping_proposal`

`lookup_documented_actor(EvidenceSourcePair, Ps1ActorKey, DocumentedActorMapping&)`

- unit/pilot/weapon、PS1/SFCの6種類のID型を分離。暗黙の整数変換・版間変換は不可。
- ID constructorはuint32型だけを受理し、uint64、signed integer、float、boolからの暗黙縮小をcompile-timeで拒否する。
- uint32で受け、65535超を拒否。先にuint16へ切り詰めて既知IDへ化けさせない。
- 独立IDのcross-productを作らず、上記の完全一致tupleだけを採用。
- 戻り値は `none / unsupported_source_revision / id_out_of_range / undocumented_association`。
- 全失敗はoutput不変。入力を変更せず、heap allocation・I/O・mutable global・RNGを使わない。
- 武器stage、parts、機体改造、level、map/roster slot、RAM pointer引数を持たない。
- callerが異なる意味の数を明示的にID型へ入れた場合、型だけで誤りを検出できるとはしない。

### 対象revision

採用する文献の原版identity:

- PS1 EXE: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- SFC ROM: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`

現UI入力PS1 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319` は明示的に拒否する。
未知enum値も拒否する。**revision tagを指定しても実ファイルのhash検証は行われない**。
これは文献namespaceの選択であり、実行中のゲームを識別／認証するAPIではない。

既存 `../binding-audit/stock-ui-functions.json` は23個のAOT宣言範囲が原版と一致したという別の静的結果。
これから能力record本文、全搭載list、live状態の同一性を推論しない。
将来UI対応を追加する際は、対象データとconsumer依存の個別根拠が必要。

## 既知だが今回の実装へ追加しないもの

### ガンダムとアムロ

限定した機体＋搭載武器の対応は別資料にある:

| PS1 robot / weapon | SFC unit / weapon | 名称 |
| --- | --- | --- |
| 1 / 1 | 39 / 52 | ビームサーベル |
| 1 / 2 | 39 / 56 | ビームライフル |
| 1 / 3 | 39 / 362 | バルカン |

この機体の先頭3mountの順序は両版で0/1/2。一般のslot同値規則ではない。敵サーベルはPS1 slot1、SFC slot0。
上の3組はpilotを含まない別の `MountedWeaponCorrespondence` 型なら表現可能だが、今回の2actor APIに無理に加えない。

SFC pilot3に対しPS1同名151/181/10がある。151/181はチェックされた7 base値とgrowth modeが同じでも別recordであり、10のbaseは全0。
181の第1scene配置宣言は、live slotや全campaign variantの同定を証明しない。3者をaliasにまとめず、今回すべて拒否する。

出典: `sfc/name-mapping/REPORT_ja.md`、`ps1/name-mapping/REPORT.md`、`integration/amuro-input/input-contract.json`、`integration/amuro-space-table/evidence.json`。

### マジンガーZ／冷凍ビーム

PS1 robot30/weapon120に対し、SFC候補はunit36/weapon34/slot4とunit37/weapon34/slot3。
どちらも基本EN5だが、機体variantが未決。同名・同ENからunitまたはslotを選ばず、今回は拒否する。
`integration/mazinger-base-en/mapping-evidence.json` はこの未決をnullで保持している。

## Terrainの型境界

以下は次の設計に必要な**資料上の境界**。このID lookupはterrainを返さない。

分ける型:

- PS1 decoded terrain slot / SFC decoded terrain slot
- PS1 joint rank / PS1 weapon rank / SFC 3-bit rank
- joint percent / weapon percent
- PS1 tile ID / SFC raw tile-class ID
- 表示ラベル対応 / 戦闘での環境選択 / 候補係数合意

表示の並びは、空:PS1 2→SFC0、陸:0→2、海:1→3、宇:3→1。
これはstatus UIのselector対応。全mapに適用できる環境選択関数とはしない。SFC第5slotは未決。

現時点の行動上の限定根拠は、PS1 low-mode9・movement1・tile24、SFC scenario0/tileset2。
SFC「宇宙」候補class24/36/37/38が全部hit/damage100/100なので、係数だけ合意できる。
exact SFC classはnull。PS1 tile24をSFC class24へ変換しない。
SFC popupの `&0x3F` とcombatのfull byte参照の差は、当該tilesetのproducer domain確認によってのみ閉じられている。

SFC jointは `30 + 5*(pilot_rank + unit_rank)`、weapon rank0..7は0/40/50/60/70/80/90/100。
PS1は別式・別rank尺度。tile pairもPS1 damage→hit、SFC hit→damageで順序が違う。
武器のPS1攻撃能力selectorと攻撃環境の参照先分類も別fieldであり、単一「武器種別」にまとめない。

根拠: `combat-boundary/live-adapter/terrain-semantics/README.md` と `terrain_contract.py::validated_space_contract/sfc_space_factors`。
必要な次の証拠は、対象mapのproducer domain、適用する攻守環境、対象recordのrank、特殊overrideを含む選択経路。

## Growthの型境界

- SFCの5成長field `+0D/+0E/+0F/+10/+11` と静的直感 `+0A` を分ける。
- `u16(pilot+0B)`の3-bit patternをgroup0..4、shift12/9/6/3/0で選択。
- SFC growth pointer tableはfile `0x22AB7`、index=`group*8+pattern`。
- 増分は上位nibbleから順に読み、level L個の項を加えて255cap。
- PS1はlevel L−1個の項。表示levelを版間で±1変換する根拠ではない。
- 両版のlevel、growth-step count、SFC pattern、PS1 modeは別型候補。
- SFC5項とPS1の7selectorの一般的な一対一役割変換は未確定。名前だけで対応させない。

文献 `source_stats.py::apply_packed_growth/_stat` は2actorのL1..4に限定。
既存Amuro L8 fixtureは別の保存済み一例。これを全pilot/全levelへのデータlookupに広げない。
campaign初期level、機体改造、parts、特殊bonus、保存互換を採用する判断も含まない。
次に必要なのは、採用対象pilotのdescriptorと実growth列、levelの意味、適用順とvariantの根拠。

## 原版→UI版の読取り比較を検討するための資料

`comparison_spans.json` に以下をまとめた。提案作成者は原本／現UIを新規に読まず、既存文献のmetadataだけを転記・計算した。

- 6個のstat record住所、pointer entry住所と導出相対値
- 選択mountの4byte位置、既知u16、byte2の既知mask
- 能力pointer表と名前pointer表の保存済み全体SHA-256と長さ
- 名前本文の保存済みSHA-256、FF終端込み／最大32byte契約
- builder、name consumer、terrain consumer等の保存済みcode span SHA-256
- SFC対象record・alias・搭載listの位置

座標は**抽出済みPS-X EXE file offset**。raw disc BINのsector offsetではない。
換算は `CPU - 0x80010000 + 0x800`。元EXE load address/payload lengthは先に検査する必要がある。

GM/DCのrecord全体hash・全record長・PS1全搭載list hash/長さは、確認した資料では未記録。
JSONのnullは未確認であり、0bytesやwildcardを意味しない。
17byteのweapon prefixは今回参照したfield範囲であり、全record長17の証明ではない。
選択mountのbyte2下位6bitとbyte3にもゼロを補わない。
名前のglyph数からencoded lengthを一律に推定しない。saberのみ既存同hashのencoded資料から8byteが確認できる。

比較を行う場合、pointer表や名前が一致しても本文一致とはしない。私有の原版と現UIを識別した後、対象record・全mount list・終端・growth/skill tail・間接rootと依存先をそれぞれ比較する必要がある。
読取り一致が得られても、旧停止実験の再開・ゲームhook・live能力や最終処理への接続を許可／証明するものではない。

### 統合作業側の追加比較（2026-10-18）

新規の `../compare_ui_mapping_spans.py` による私有入力のread-only比較結果を、
`../ui-mapping-span-comparison.json` で確認した。50/50選択範囲が原版／現UI間でbyte一致し、保存hash・期待pointer・mount fieldも全件一致。
対象はpointer表、code/terrain span、2tupleのpointer・文献prefix・選択mount・FF終端name。
完全な可変長record、全mount list、skill tail、live associationは未確認のまま。
この結果を追加しても本lookupのUI revision拒否は維持する。

## 検証

`sh run_tests.sh`

- g++ C++17、警告をerror化。
- -O0、-O2/-DNDEBUG、ASan+UBSanで各**1,209,903 checks PASS**。
- 2既知tuple、既知IDの全cross-product、未知revision/current UI、wide IDの切捨て拒否。
- 各tupleの各座標についてuint16全値を代入する393,216ケース。2^48全tuple空間の総当たりではない。
- 10,000 synthetic tuples、全失敗output不変、入力不変、alias両方保持、ID型混同と非uint32構築のcompile-time checks。
- -O2 objectの未解決symbolは0。
- LeakSanitizerはexecutor ptrace制約により無効。ASan/UBSanは有効。親による追加検証で、この新部品もAArch64 -O2でリンクし、Debian QEMU10.0.13 user-modeで1,209,903 checks PASS。実機検証ではない。

ログと集計は `tests.log`、`validation.json`。出典blobを `source_provenance.json` に記録。
既存core/input/skipのARM成功は別結果であり、このlookupのARM成功を代用しない。

親によるO0/O2/ASan+UBSan再実行も全PASS。ログは `../sfc-id-mapping-parent-tests.log`、ARMログは `../aarch64-sfc-id-mapping-test.log`。ゲーム接続は未実施。
