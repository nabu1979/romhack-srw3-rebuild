# 同名・実装備から基本ENだけをhostへ接続

2026-10-13。PS1自然観測のマジンガーZ／冷凍ビームと同じ名称をSFC固定表で照合し、両SFC候補に共通する基本ENだけを別のhost分岐へ入力する。ゲーム起動・native書戻し・本体変更は行っていない。原挙動の観測と製品仕様の採否は[現行原則](../../../../requirements/RECONSTRUCTION_PRINCIPLES.md)に従って分ける。

## 名前と実装備が一致した範囲

- 保存済みPS1: unit4 / raw row2 / robot30「マジンガーZ」、slot0 / weapon120「冷凍ビーム」。基本EN5、自然1往復の現在EN175→170。
- SFC weapon34「冷凍ビーム」: record+8の基本EN5、+7弾数0、+9閾値0。
- SFC robot36「マジンガーZ」: 実装備slot4→weapon34。別recordの同名robot37はslot3→weapon34。双方ammo group8、条件tailなし。

PS1 robot30をSFC 36か37のどちらかへ一意対応させる根拠はない。機体variantとslotの一意値はnullのままにする。今回使えるのは、**確認した両候補に共通するweapon34と基本EN5**。前の独立例ハンドビーム323を「同じ5だから」と代用していない。詳細な固定表・名前根拠と限定探索の未解決1 entryは[固定表照合](README-mapping.md)を参照。

## 基本ENの接続が意味すること

入力の現在EN175と固定actorのbindingはPS1自然観測由来であり、SFC自然実戦の現在ENではない。SFCの移植済み能力値から175を生成したわけでもない。

PS1保存観測の再現分岐と、SFC基本EN-onlyの候補分岐は同じbeforeから別々に作る。候補分岐は追加効果等を含めないと明示した人工fixtureに限り、175−5=170を1回だけ確定する。先にPS1が消費した170へさらに5を引く接続ではない。候補の出力はEN-onlyで、HP・damage・表示・敵側資源のSFC移植を表さない。

「追加費用なし」は現SFC場面の観測結果ではない。未知の条件、追加防御効果、全使用資格が未確認の実入力はそのまま通さず拒否する。SFCの[被攻撃側防御EN20](../sfc-en-surcharge/README.md)は、撃った側の武器基本ENへ自動加算する費用ではない。実scriptの呼出し順・自然総消費が未確定のため、この候補に20や21/25を持ち込まない。

## 製品へ未接続の残差

1. 機体variantの一意対応と、それに依存する全能力・装備対応は未確定。基本ENの共通投影だけでは解決しない。
2. SFCでこの武器が自然に選択・成立する全資格、自然現在EN、追加防御効果を含む総消費と呼出し順は未観測。
3. runtimeのactor/slot・現在EN・行動成立・効果の有無を、原PS1のどの状態から確実に渡すかは未実装。今回は保存済み1観測と明示fixtureを読む。
4. nativeの消費writerをどこで一つへ集約するか、save/load後も同じ所有権を保てるかは未実証。hostの台帳はnative RAM/save形式の設計ではない。
5. HP・命中・damage・反撃・敵側EN・SP/気力・報酬/eventはこの基本EN分岐の移植対象外。EN値1件の一致を戦闘全体の同値としない。

不足ENの原byte飽和、追加費用の順序依存などを不具合と断定したり、そのまま製品へ採用したりしていない。今回は十分な現在ENを持つ固定入力だけを接続する。停止中TIM/parser/helper配置/native-skipへは依存しない。

## host APIと拒否境界

`adapter.py`は変更していない既存`resource-shadow`のBinding／EntityとEN5保存資料を照合し、別型の`CandidateState`へbeforeだけを投影する。`saved_fixture()` → `BaseENHandoff(..., conditions=declared_host_conditions())` → `commit(before, commit_ordinal=1)`が有限経路。条件のdefaultはUNKNOWNで拒否する。宣言helperの各値は「人工host条件」と明示され、自然観測の証拠を生成しない。

単一writer名、固定actor/target、revision、exchange/result/observation台帳を検査する。PS1の消費後state、別variantへの一意化、slotの数値流用、未知武器/費用、別対象、古いstate、二重commit、消費済み最新台帳を継いだ再適用を拒否する。成功時もHP・弾数・actor1を変更せず、actor0のENとhost revision/台帳だけを返す。`native_output()`は常に拒否する。

保証は最新stateを継ぐ直列host APIの範囲。古いstateの独立コピーを使う別世界の再試験、thread競合、crash recovery、Python内部属性の改変まで防ぐ仕組みではない。台帳は実機保存形式やnative二重消費防止の実装を意味しない。

## 再検証

固定表抽出とhost接続を同じdirectoryに保存する。公開成果だけで実行する場合は原本再抽出1 testだけskipする。

```sh
cd analysis/sfc-ps1-rules/integration/mazinger-base-en
python -B -m unittest -v test_mapping test_adapter
python -O -B -m unittest -v test_mapping test_adapter
python -B adapter.py
```

原本を持つ環境の再抽出手順は[固定表README](README-mapping.md)を参照。mapping20＋adapter34の計54 tests。版間ID/slot取り違え、同EN別武器、source hash／semantic投影の改変、未確認条件、対象・state・所有者・重複の正負確認を含む。保存済み旧EN0/EN5 resource-shadow 86 testsも無変更で再確認する。新しい原CPU／ゲーム実行は0。個別検証と最終stageの結果は`mapping-validation.json`、`adapter-validation.json`、`validation.json`を参照。
