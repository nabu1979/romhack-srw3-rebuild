# Scene 1 source adapter: confirmed source boundary and runtime remainder

2026-10-18。`scene1-actor-mapping` の次段階。作業は新しい本directory内の自作部品・文書・独立testsのみ。既存GM/Dra-C固定source、既存growth/mech/prepared/core、旧lookup、私有入力、guest/runtimeを変更しない。

## 閉じられる境界

**入力されたexact tuple → SFC参照ID → 私有原本の選択source → 明示条件下の成長/装甲/限界/武器base** は、既得consumerと今回のbounded read-only確認で接続できる。

1. `Scene1LookupRequest` にはPS1/SFC source tags、PS1 scene selector、robot/pilot/weapon ID、mount slotが必要。旧PS1人物keyを変更せず、別のSFC source metadataを得る。
2. 実ROM/BOOTの全体SHA-256、size、必要header条件を確認し、宣言したPS1 revisionと一致させる。enumだけを実入力認証とみなさない。
3. lookupが許可したSFC pilot3、unit39、weapon52/56/362だけをdecodeする。pointer・参照先・実mount slot・一意性・terminatorを検査する。
4. SFC step0 baseと選択済みgrowth列を、既存 `build_grown_pilot` に渡す。PS1 base/growth値は入力へ混ぜない。
5. SFC未改造装甲raw・限界と、呼出側が明示するSFC stageを既存 `build_upgraded_unit` へ渡す。parts/特殊補正が未確定ならneutralへ補完しない。
6. 武器はSFC recordのpower-tensとunsigned accuracyを返し、既存 `WeaponBaseValues` へ直接渡せる。weapon upgrade入力・PS1旧stage加算を設けない。

decodeした静的sourceと、成長/改造を適用した算術結果を分ける。raw source自体の取得はlive状態の中立を意味しない。neutral算術には呼出側から明示した状態契約が必要。

## 現物で再確認した限定metadata

原SFC SHA-256:

`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`

- pilot3 pointer file0x20006 → record0x20182。growth descriptor0x3289。
- unit39 pointer file0x21010 → record0x215DC。
- weapon52/56/362 → record0x23485/0x234B5/0x242E9。
- unit39の全mount listは5件で終端。対象3件はそれぞれslot0/1/2に一度ずつ存在し、conditional flagなし。
- unit39 record+7は0。ただしこの値だけからlive精神・parts・pilot特殊状態をneutralと断定しない。

|成長field|group / shift / pattern|pointer file|参照先file|次の異なるgrowth pointerまで|
|---|---|---|---|---:|
|攻撃|2 / 6 / 2|0x22ADB|0x22DF5|50 bytes|
|操縦|0 / 12 / 3|0x22ABD|0x22B9D|50 bytes|
|命中|1 / 9 / 1|0x22AC9|0x22C97|50 bytes|
|反応|3 / 3 / 1|0x22AE9|0x22C33|50 bytes|
|SP|4 / 0 / 1|0x22AF9|0x22EBD|50 bytes|

40個のgrowth pointer値と次weapon pointer tableの境界0x22F21から、選択5列に各50bytesの独立した範囲があることを確認した。L99で必要なceil(99/2)=50bytesが収まる。growth bytes自体・全pointer tableは成果へ保存しない。

これは各列の参照範囲と既得のnibble意味を合わせた確認。L1..99は既存算術部品のvalidated domainであり、通常ゲームの最高levelやどの登場時levelを自動採用するかの証明ではない。L個の上位nibble先行加算、255cap、直感無成長は既存builderが担当する。

上記確認は原本をread-onlyで読み、終了後の全体hashも不変。原ゲーム/CPU/Redux実行、runtime観測、元入力への書戻しは0。

## prepared/coreへ渡せる値と渡せない値

返せるもの:

- grown SFC `PilotValues` と別fieldのSP
- upgrade適用後のSFC `UnitValues`（装甲はraw単位）
- SFC `WeaponBaseValues`（powerはtens、accuracyはunsigned）
- source選択・参照offset等の監査metadata

この時点でまだ作れないもの:

- 正しいlive attacker/defender組合せ、双方のcurrent level・morale・状態
- 実map/移動状態に対応するterrain係数とtarget size
- 自然な武器選択合法性、最小/最大距離、移動後可否、対象mask、特殊資格
- hit/critical/final flags、現在HP/EN/弾数/SP、資源消費/commit/保存

したがってsource成功から実戦の14入力や最終damageを自動生成しない。実数値の接続確認には、相手・地形・気力等をすべて明示したsynthetic入力を使うか、各実入力の根拠を別に確定する。未確認値を100/0へ置換しない。

## 不要なブロッカーと本当の未完了を分ける

- **不要:** SFC5能力をPS1旧7selectorへ完全変換することを、SFC純計算への接続の前提にしない。既存SFC prepared builderへ直接渡せるため、旧PS1能力を経由しなくてよい。PS1 status表示・cache・AIを残す際のrole対応は別途必要。
- **不要:** PS1 pilot151/10の全利用場面を先に解くこと。今回のexact181 tupleには不要であり、他keyは拒否する。
- **不要:** C7自然到達の全CFGを先に解くこと。実actor tupleを適切なcallerが検証して渡す条件付きsource lookupとは別。ただし新規game初期化writerの変更や自然spawn成立の完了主張には必要。
- **必要:** 実行中actorへのbinding、現在状態・stageのSFC意味、選択actionの合法性、terrain、残すPS1 descriptor副作用、最終result/資源owner。今回のsource-only部品はこれらを引き受けない。

## 初期level・機体改造の扱い

SFC第1話のAmuro初期rosterはpilot3/L8/unit39で確認済み。SFC登場levelを採用する方針も決定済み。ここで毎回L8へ固定する、PS1保存済levelを初期化する、経験値/level-up/saveを変更する処理は作らない。初期化、進行中level、成長stepを別に扱う。

装甲/限界stage0..7は既存SFC算術を利用できる。stageがPS1保存fieldにあるから同じ意味と宣言して渡してはならない。HP/EN改造、価格、購入menu、PS1運動性項目、引継ぎ、parts、保存はこの2field adapterでは閉じない。

## 武器valueと使用規則

既存の5武器比較には今回3武器のbase power、unsigned accuracyと各mountの根拠がある。ここへ実値の表を複製せず、実装は原本recordから値を読み、期待値定数から計算結果を作らない。power-tensを10倍するのは既存prepared builderで一度だけ行う。

base射程/EN/弾数等の個別比較が揃っていても、全使用資格・最小距離・追加消費は別。今回の最小source adapterは武器power/accuracyの計算境界に限定し、range/cost/属性を捏造・neutral化しない。PS1の戦闘ごとの手動反撃選択は維持するが、その選択をSFC資格判定の代わりにしない。

## 出典

- `../scene1-actor-mapping/README.md` と `source_provenance.json`: exact tuple、source pair、場面・人物・実mountの根拠と制約。
- `../campaign-mapping-review/README.md`: variantとC7 CFGの具体的境界、現在UIへのread-only一致確認。
- `../sfc-growth-input/README.md` / `verify_private_rom.cpp`: SFCpilot3のdescriptor/5growth列、L1/L2/L8既得期待値。
- `../sfc-mech-input/README.md`: raw装甲/限界、stage、parts/特殊状態の明示契約。
- `../sfc-prepared-input/README.md`: source値の単位と14入力の役割。
- `../weapon-range-comparison/evidence.json`: 現UI/SFCの3選択mounted weapons。

既存GM/Dra-C source decoderは設計の参考として読むだけで、そのselectionsやderive_actorを再利用・拡張しない。既存の純算術と標準SHA utilityの再利用は文書で明示し、その元fileを変更しない。
