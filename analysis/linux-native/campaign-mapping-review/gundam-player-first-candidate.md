# Gundam / Amuro: independent player-first rifle candidate

2026-10-18。既存の正常Linux保存2件、認証済みSFC原本/UI BOOT、既存静的資料と過去の通常操作記録を読んだ分析。新ゲーム実行・追加観測・旧observer再現・原入力変更は行っていない。新規成果は本稿と付属metadataのみ。

## 結論

次の独立profile候補は **Gundam1 / Amuro181 / rifle2-slot1 → 既知Dra-C224 / soldier322、プレイヤー先手、距離4、武器反撃なし**。対応SFC sourceはGundam39 / pilot3 / rifle56-slot1、相手unit135 / pilot161・169の既存同一record集合を維持する。

これは従来GM型のguard追加ではない。先後順、敵の非武器応答、有限ammo、先手撃墜とcleanupを新しく結ぶ必要がある。**既存資料だけでは、次の通常プレイでこの組が必ず選択可能になるとは証明できない。** ただし相手identity・同じscene・条件付き地形係数は、既存保存とsourceを用いて具体化できた。

以前の `gundam-next-profile-held.md` の「既存scene9 Dra-C」という呼称は、この追加確認で区別する。9は環境modeであり、scenario selectorではない。既存資料は保全し、以下を新しいscene binding根拠とする。

## 1. 二つの保存時点を混ぜない

|項目|既存slot05|承認済みslot07|
|---|---|---|
|出所|run007の通常保存|run014の既存固定戦闘用正常保存|
|SHA-256|69d8fea45f40acbb6458c30b0a81218b86747556cdd22ebb002fdde04d5c86de|e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421|
|構造|v9、19sections、RAM2MiB|同じwire形式|
|scenario selector / map selector|1 / 1|1 / 1|
|Gundam map/row/IDs|10 / 0 / 1・181|同じ|
|Gundam位置、L、HP、EN、気力|(6,20)、8、1500、100、100|同じ保存値|
|Gundam machine stages / rifle stage|全0 / 0|全0 / 0|
|Gundam rifle / vulcan現在ammo|map0=10 / map1=5|同じ保存値|
|既知Dra-C map/row/IDs|62 / 22 / 224・322|同じ|
|Dra-C位置、L、HP、EN、気力|(4,6)、4、800、100、100|(3,19)、4、800、91、100|
|Manhattan距離|16|4|
|両者のtile / movement / environment|24 / 1 / 9|24 / 1 / 9|
|保存VM operand / depth|800117E1 / 1|80011D56 / 6|

slot05は既存記録の `cold_recovered_menu.png` の直後、次の操作要求より前に保存要求があり、runtime logにもSAVED成功がある。既存画像は味方側の「移動・精神・能力」menu。その後の `endphase.png` はturn1の自軍phase終了確認と未終了9体を表示する。画像は原GPU bufferの過去画像であり、SDL presentや保存byteと全く同時刻の証明ではない。slot05の選択中actorがGundamだとは主張しない。

slot07は敵先手のGM戦闘を準備した時点であり、Gundam先手のcallsiteではない。双方のHP/EN/気力、位置、ammo、status、selected action、VM/caller等は、将来のadmissionで改めて読む。保存値を実callsite値として渡さない。

slot05にはmap64 / row20にも224・322が存在するが、L6、(23,10)、距離27。これは同じL4個体62への代替ではない。またmap63の224・320はpilotが異なる。見た目・同型だけで相手を交換しない。

### 正しいfield連鎖

- scenario: `[8013BD3C]+12`。UI BOOT800BA2C0がそのbyteを読む。800BA2C4→800B2198から、low8 selectorをfile ID14のscenario archive loaderへ渡す。既得命令gateはUI版でも一致。
- map: 同じrootの+10。C4/00と80086244による別番号空間。
- environment: `[80150391]&15`。9をscene keyへ入れない。
- actor: map root `[8013BD28]+16*slot` の+2→robot root `[8013BD34]+30*row`、robot+16→pilot root `[8013BD38]+12*row`。IDとrowとmap slotは別型。
- tile: **`[80150CF0]+64*y+x`**。`[8013BD30]` はこのterrain rootではない。
- current ammo: `[8013BD3C]+266+18*map_slot+mapped_index`。weapon slotとmapped indexを混同しない。

## 2. 今閉じられたsource境界

既存 `scene1-actor-mapping` / `scene1-source-adapter` のexact scene1/1/181/2/slot1→SFC0/39/3/56/slot1を使える。151/10の全域alias解決は不要。実map10/row0の存在は今回の保存で確認したが、future selected rifleの証明は別。

SFC sourceからの今回再読取:

- Amuro3のspace rank7、Gundam39のspace rank7、合成係数100。
- saber52、rifle56、vulcan362のspace rankはいずれも7、係数100。
- Gundamのsize係数100、unit capability byte0。Dra-Cはpilot6＋unit7で合成95、size100、capability0。
- 既存のscenario0/tileset2のspace候補24/36/37/38は、hit/damage係数が全て100/100。**exact SFC tile classは依然null**。PS1 tile24とSFC class24の同一視ではない。
- rifle56: range上限4、ammo10・group0、base EN0、閾値0、属性0120。PS1 rifle2-slot1: range1..4、ammo10・group1→map0、base EN0、qualification0。無条件mount。
- SFC/PS1 Gundam未改造移動baseはともに6。移動cost、通過/停止条件、特殊状態、parts、turn/action制約の全同値証明ではない。

`scene1-source-adapter` 自体にterrain/size/range/resource/live ownershipを追加したわけではない。これらの別source decodeと実状態bindingが次実装で必要。既存固定GM source moduleは拡張しない。

## 3. なぜplayer-first・無武器反撃なのか

既知Dra-Cの無条件mount listは、PS1側が826-slot0、825-slot1の2件で両方range1..1。SFC unit135側の51-slot0、61-slot1も上限1で終端する。これは**この機体の射程上限を検査した根拠**であり、826↔61の新しい戦闘source対応を認定したものではない。

距離4が将来も保持された場合、両版ともこの装備集合から通常の武器反撃を選べない。saber825を範囲外で無理に選んだfixtureを作らない。

ただし、**武器反撃なしは「敵が何もしない」と同義ではない**。原UIが出す非武器action、SFC敵policyの無候補fallback、防御/回避補正、result flags、抑止counterのdraw順が未閉鎖。既存SFC資料は00/40/80/C0 policyと防御/回避核・武器候補fallbackを区別する。味方のglobal default40を敵へ無根拠に当てはめない。原PS1 action FB/FC/FD等の値を新profileへ受け入れる前に、当該分岐とsemanticをsourceで確定する。PS1手動反撃という本人の例外は保持する。

## 4. 通常操作による到達候補

slot05から直ちにGundamを前進させて射撃する案は成立根拠がない。距離16から、仮に6歩を全部最短方向へ移動できても距離10でrifle4の外。さらにSFC通常攻撃候補00979Aには、移動前後座標0E88/0E8Aが異なる場合の属性/射程gateがある。rifle0120は `(attributes&00C8)==0088` の例外に当たらず、射程1の例外にも当たらない。**移動した同じ行動でrifleを許可しない**。

最小の通常操作検証候補:

1. slot05を通常に復帰し、Gundamを(6,20)に残す。
2. 既存run007の記録にあるphase進行・通常選択を参考に、既知Dra-C62が接近する原ゲームの進行を使う。slot05→07ではGundam不動のまま距離16→4になったことは確認済み。
3. 接近中のGM等の戦闘では、通常の防御/回避等で対象Dra-Cを残せるかを親の通常プレイで確認する。どの選択なら必ず生存するか、AI/RNGが同じ道を再現するかは本資料で保証しない。
4. 自軍phase復帰後、Gundamの無移動attack→rifle→当該Dra-Cを原UIで選ぶ。通常保存はこの操作の直前/安定menu時点で作る候補。profile側はそこでの変動値を改めて検証する。

Gundamを移動させる別案なら、SFC準拠の移動cost/可動範囲・停止地形・次turnまでの待機を別途閉じる。slot05と07の座標から、任意の移動経路を直線補間して安全/合法としない。敵をhostから移す、HP・acted/turn flagsを戻す、対戦個体を同型別rowへ交換する案は含めない。

## 5. 原UI action eligibilityの閉じた部分と残り

UI BOOT8008C710は表示/選択modeによって資格判定の有無が異なる。0..17のslotを列挙し、slot0も正規候補として扱う。したがって既存ownerの `selected>=1` は一般武器domainではなく固定profileの制約。

rifleのstatic qualification0は8008C7EC..C7F4で個別skill検索を迂回できる条件。C928..C99Cはmorale/資格/environment条件でeffective flagsを操作する。C9A0..CA64はmapがFF以外なら現在ammo、さらにENを検査する。CA64以後にlistを作り、modeによってCC18の追加判定へ進む。別の7C4E8..C510にはinclusive range lower/upper比較がある。

今回閉じたのは「静的武器資格0、弾が保存時点で10、base EN0、上限4、同じ環境」の部分だけ。次は次の根拠が必要:

- 実Gundamを原UIで選べるturn/通常action context、移動していないこと、未終了/非リンク/非搭載/非特殊状態。
- 元UI mode・selected slot1・target62・距離mapと実座標の対応。保存画像にattack項目がないことはrifle無資格の証明でも全資格成立の証明でもない。
- SFC00979A→0098C7→0099EFによる通常攻撃の候補/対象条件。counter専用02D8A6の条件だけでは代用できない。
- 未解釈のSFC target除外bit4000を「行動済み」と命名しない。既得consumerではリンク先座標をたどる用途もある。

既存builderをshadow目的で呼び直さない。800B81A4はglobalsと条件付きresourceを書き、純readerではない。

## 6. 有限ammoとENの単独owner

rifleはsaberと異なりfinite ammoを追加する。保存時点10は未来の残弾ではない。

- SFC group0は管理対象、PS1 group1はmap0。正常admissionで実current countが1..10であることを確定し、selected rifleと同じactor/slotへsealする。
- SFC currentFFはlazy initial-value marker、PS1 helperのFFは通常count扱い。PS1保存FFをSFC最大10へ自動補正しない。
- 原80079FC4はmap0のcountを1減らす。0なら255へwrapするため、未検証0を通さない。原commit80095A94/95A98はbit80でhelper ENだけを抑止し、ammo減算は残る。
- missでも成立済み射撃の一回消費と、menu cancel/未admitの無消費を区別する。先手撃墜でも同じ射撃を二回消費しない。
- 両source unit capability0とrifle属性0120はbeam特殊判定の限定条件になるが、live精神/parts/status不在の証明ではない。原PS1側prepared特殊能力、descriptor EN/effect欄、後段の95C0C/95C4Cによる別EN減算を保持/検査する。
- hostで追加ammo/EN writerを設けず、原writerの正しい一回実行とendpointを所有する設計が最小。有限ammoとhost RNG/交換stateの保存・restore失効も別契約。

## 7. 先手撃墜とresult契約

SFC source、L8/L4、機体stage0、気力100/100、上記space/size、neutral preparationという**条件付きオフライン算術**では、Gundam rifle→Dra-Cのcoreはdamage725 / hit124。実当否や表示確率、実最終damageではない。防御なしのcritical doubleは1450、保存HP800なら致死になり得る。防御・回避やHP/気力が変わればこの数値を再利用しない。

参考として同条件のsaber52は575/154、vulcan362は475/169、Dra-C saber51→Gundamは254/31。ただし後者は距離4では非合法。これは最初の実profileへ4方向/4武器を追加する提案ではない。

独立player-first profileで必要な実装:

1. 原入口caller/両descriptor/result packet/VM tailをプレイヤー先手の方向で確定。敵先手fixed tupleの並べ替えだけにしない。
2. 無武器応答のSFC action/flags/hit補正・draw schedule。先手撃墜でcounter packetを消す時点とdrawを省略できる時点は同じとは限らない。
3. 敵撃墜時の原map removal、event/reward/経験値・level-up、対象のterminal referenceを追跡。既存counter-kill cleanupがあることだけでplayer-first killを合格にしない。
4. 全source/live/資格/response/resource/cleanup契約が揃う前に半分だけSFCへpublicationしない。未対応ならexchange全体を公開前に拒否する。

以上が閉じるまでruntime接続済みとは呼ばない。次に必要な実ゲーム準備は、原UIでGundamのstationary rifleとexact相手62が選べる安定player-turn保存を確認すること。その保存ができてもadmissionは現在値を再検証する。

## 出典と再確認方法

- `gundam-player-first-evidence.json`: 入力pin、2保存の選択facts、静的source範囲hash、既存操作記録の出所。
- `../scene1-actor-mapping/` / `../scene1-source-adapter/`: exact scene/tuple/mount、認証済みsource算術。
- `../linux-caller-contract/shadow-input-contract.md`: actor/effective record/地形のconsumer。
- `../weapon-range-comparison/evidence.json`: 3武器の現UI/SFC source比較。
- `../sfc-special-defense/README.md` / `../counter-policy-decision/README.md`: policy/特殊資格/先手撃墜draw順。旧方針未決の文章で本人の手動反撃維持決定を巻き戻さない。
- 既存GitHub資料 `ps1/first-scenario/inspect_selector1.py` はread-onlyで読み、実行/importしていない。selector+12の命令gateを私有UI BOOTへ独立照合した。

PSTは自作inlineの標準library readerで全section framing、重複tag、flags0/1、zlib終端・最大展開サイズ、RAM長を確認。入力を再読出しして全体SHA一致を確認した。新資料にRAM、save、ROM/BOOT bytes、原script、生成C、画像、全tableは含めない。新license grant、GitHub書込み、原source/他worker成果変更は0。
