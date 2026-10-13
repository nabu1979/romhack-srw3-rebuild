# 比較の入口

2026-10-13の[現行再構成原則](../../requirements/RECONSTRUCTION_PRINCIPLES.md)を優先する。SFC戦闘・育成設計の再現が目的で、不具合の複製ではない。以下の原版回帰結果は採用仕様と区別する。

最初に [現在の戦闘移植範囲・依存項目・未決点](integration/COMBAT_PORT_SCOPE.md)、次に [REPORT.md](REPORT.md) を読む。[以前の方式比較](integration/IMPLEMENTATION_COST_AND_GATES.md)は調査履歴として残す。詳細は [SFC](sfc/REPORT_ja.md)、[PS1](ps1/REPORT.md)、[SFC当否](sfc/hit-resolution/REPORT_ja.md)。SFCのゲーム体験を正本にし、PS1単品版SLPS-02530を第一候補として比較した。

追加の入口は[同一対象と境界](integration/NAME_AND_BOUNDARY_REPORT.md)、[戦闘境界](integration/COMBAT_BOUNDARY_REPORT.md)。

## ファイル

- live ID/levelからSFC準備値を生成する[限定adapter](integration/live-stat-adapter/README.md)は、2機体・2pilot・2武器の宇宙/L1〜4でhost比較が成立し、旧325/357を再現した。19 tests（通常/-O）、224算術条件・61拒否条件・5caller対象外500条件・全関数81条件を確認。ただしcode/data2336Bは元1652Bを684B超え、native起動・媒体生成は0。容量不成立はこの案の結果であり、移植一般の不可能性とは扱わない。

- 続く[分散guard＋係数LUT案](integration/distributed-live-stat-adapter/README.md)は2328Bで、1652B枠を676B超えた。通常/-O各19 tests、whole-host797件（通常796＋raw変更の負対照1）、既知5caller fallback500件を確認。早期判定後にhelperがraw levelを変える負対照では古い判定が残り、callee-saveだけではメモリ不変を保証しない。将来のnative診断にはbuilder後再照合・不一致停止が必要。この案もnative/媒体生成0で、同じ圧縮はここで打ち切る。通常damage用code/dataの明示所有拡張は次の紙上検討事項で、容量・配置の成立は未証明。

- [明示所有・配置分割の紙上案](integration/exe-ownership-plan/README.md)では、全2336 Bを現UI予約へ追加すると既知copyと1400 B重なることを確認した。guardと表だけを分離する紙上予算は元関数1540 B／外部820 B（予約832 B）。既知copyまで104 B残る算術条件で、他ownerの安全証明ではない。再assembly・5caller host比較を次の有限gateとし、媒体LBA依存未確認のためnative/媒体生成は保留。

- [配置分割の再assembly・host gate](integration/split-live-stat-adapter/README.md)は、元関数1540/1652 B、外部guard/table820/832 Bで成立した。通常/-O各20 tests、全関数797件（SFC229/fallback568）、既知5caller対象外500件を確認。builder中のlevel2→5変更は今回はpost-builder guardで拒否し、元336へ戻る。RA/SP・helper順・全storeを保つ有限host結果で、owner寿命・搬入・媒体LBAは未成立。native/媒体生成0のまま保持する。

- [通常startup所有・disc搬入の有限確認](integration/standalone-owner-plan/README.md)から、次は戦闘adapterだけの別診断媒体を優先する。元heap先頭832 Bの明示予約と既存BOOT+1sector／SYSTEM.CNFだけの移設契約を使い、Z_SMAPを動かさない。UI/cache統合版への追加は広い再配置が必要なため後続。新住所の再assembly・搬入・owner寿命は次gateで、今回新媒体/nativeは0。

- [単体live能力adapterのassembly・host gate](integration/standalone-live-stat-adapter/README.md)は元heap先頭8015D974へ移し、元関数1540/1652 B・外部820/832 B、新住所の797条件と325/357が成立した。起動copyは実寸76 B、208 words、FlushCache1回、SP/RA復元をhost照合。通常/-O各38 testsと原版transport再照合が合格。これはhost段階の記録で、当時は監視未実装・新媒体/native 0。後続の実行結果は次項へ。

- [単体媒体の搬入・監視・有限実行](integration/standalone-live-stat-adapter/native-gate/README.md)は、全媒体独立照合とowner/runner正負試験後に1回だけcoldboot。起動copy208語・FlushCache・clear・heap帰還、先頭3境界画像一致まで成立した。frame11876の未対応GPU→RAM DMAで停止し、戦闘actual/SFC/result/commitは全0。入力44件は固定計画の正確なprefix、原入力等79hash不変。予約領域の衝突を検出したわけではなく、一戦接続は未成立。再開せず公式GPU/DMA契約による実extent取得の計画へ進む。この記述は当時の停止段階。後続は次項を参照。

[GPU FIFO読取APIの最小追加と検証](integration/standalone-live-stat-adapter/gpu-readback-getter/README.md)では、公式同commitの3file・6行だけを追加し、元396・無変更control・getterで各26条件/旧6 API/installが一致した。getterは残量を消費せず取得でき、危険な範囲は開始命令前に停止。ゲーム再開0・媒体変更0の段階で、既存CH2監視の1枝への反映と同一coldboot一戦を次条件とする。

- [正EN武器の自然1往復](ps1/positive-en-handoff/README.md): 冷凍ビームEN5の通常攻撃・反撃で175→170を1回、追加writer170→170、helper EN抑止を確認。commit1、6 store対一致、map復帰。先の撃墜runはHP監視未成立として分離。SFC採用・native接続は未完。

- [固定actorと資源writerのhost shadow契約](integration/resource-shadow/README.md): 旧EN0/弾数8→7と、冷凍ビームEN5の観測2 profileを固定して表示・HP/資源確定を分離。対象違い・古い状態・二重確定・未知profileを拒否するhost-only契約。EN5の後続global選択は未観測で、初期選択だけを許可。native出力不可、原版の観測値は採用仕様と別。

- [自然戦闘のactor・slot・弾数/EN確定](ps1/resource-handoff/REPORT.md): GM/ハヤトの反撃1往復で弾数8→7を1回、EN同値store4回を確認。map復帰前のactor再利用を検出し、終了した戦闘の対象固定が必要。SFC資源移植の完了ではない。

- [PS1の3武器の弾数経路とHP契約への判定](integration/ps1-ammo-chain/README.md): 容量field・装備map・資源検査・1減算、helper EN抑止。host26 tests。人工projectionは可能、自然／native資源commitは未解禁。

- [追加1交戦後の通常save/card load]( integration/gm-one-exchange-save-load/README.md): 固定native診断の続きに元fallbackの1交戦（335/330、commit1）だけを通し、通常save→snapshotなしcold起動を起点にしたcard load→map cursor操作を確認。保存前後はGM HP240/EN80/弾数6、元敵443/96、追加敵470/94が一致。追加交戦後の実値であり、575/443のまま保存した試験ではない。単一processを無snapshotで通したという意味でもない。
- [GM診断後の通常保存への到達確認](integration/gm-postbattle-save-load/README.md): 戦闘後snapshot/cardを保全して300 frames進めたところ、次の敵の反撃選択へ到達。新actual/commitは0、固定HP575/443・EN80/91・弾数7とcardsは不変。通常save/cold loadは未到達。当時の停止記録を保存成功には扱わない。その後、追加1交戦を元fallbackで通す限定継続は上記の続編で確認。
- [固定GM一往復のnative接続](integration/gm-native-diagnostic/README.md): 別名媒体の新規起動から固定1往復を実行し、SFC由来係数×実気力で325/357を本体計算。表示HP900→575／800→443、元HP writer各1回・commit1回、EN91/80維持、弾数8→7一回とmap帰還を確認。外部結果注入なし。命中/予測等はPS1に残る配布不可の診断版で、汎用移植は未完了。戦闘後の通常保存は上記の追加1交戦後の続編を参照。
- [固定GM一往復の診断コード・静的/host gate](integration/gm-diagnostic-gate/README.md): 元通常damage関数1652B内に1644B＋padding8Bで収まり、実差分1211B。39 testsと全関数host287件で、対象2方向は336→325／326→357、対象外285件は元値一致。元fallback・stack/helper契約を有限に照合。原版コピーの固定新規入力だけで試す配布不可の診断候補で、能力・地形等は観測側条件。当時未実施だったゲーム/native実行と実observer配線は上記の続編で確認。
- [GM一往復の接続入力](integration/gm-native-inputs/README.md)と[通常damage内の最小設計](integration/gm-native-design/README.md): 実弾数8→7とSFC局所規則を照合し、actual callerの固定2方向だけ能力由来係数＋実気力を計算する案を整理。命中/criticalは算術前に確定済み。予測・当否・資源writerは元PS1を維持する段階で、この時点では完成nativeコード・容量・ABIは未確認だった。後続の診断gateは上記を参照。14 host tests、ゲーム新実行なし。
- [通常一戦候補の入力・資格gate](integration/run46-profile-gate/README.md)と[既存算術域の部品寸法](integration/inplace-battle-gate/README.md): 冷凍ビームは同定したSFC対象区分と不適合で候補から除外。252/157は資格を省いた算術診断。既存core208B＋final116Bはguard等の前で324Bとなり、312B内の完成接続は未成立。GMの既存往復を条件付き次候補とし、PS1上の移植一般の不可能とは判定しない。新ゲーム実行なし。
- [自然SFC入力と冷凍ビーム対象拒否](integration/freeze-natural-selection/README.md): 実list6枠・現在EN200・対象候補0→carry set→拒否bitを観測。stock/受動hookが同一出力。未行動PS1現在EN180と時点を合わせ、最大ENは未確定。戦闘実行/native接続なし。
- [冷凍ビームの対象候補判定](integration/freeze-selection/README.md): callee0098C7の通常枝を限定同定。距離上限1と候補maskを静的確認。当時未観測だった自然SFC EN/list所属は上の続編で確認。原境界の採用・native接続は未確定。
- [第1話のマジンガーvariant・資格・防御EN条件](integration/mazinger-scene-conditions/README.md): 初期配置はSFC機体36/甲児45/冷凍slot4と確認。両方向で既知防御EN20の必須bitは0。当時の資格確認は資源sliceとlocal gateまで。callee0098C7と自然入力は上の続編で確認。当時は未観測だった。新起動/native接続なし。
- [同名マジンガーZ／冷凍ビームの基本EN接続](integration/mazinger-base-en/README.md): SFC武器34・同名機体36/37の実装備から共通EN5を確認。PS1由来before175からEN-only host分岐で1回170。全般variant・自然総消費未確認、UNKNOWN/追加効果/二重適用を拒否、native未接続。
- [SFC防御EN20の発動・所有者・順序境界](integration/sfc-en-surcharge/README.md): 命中後の条件付きdamage無効化と被攻撃側の追加20を同定。完全entryの条件付き5/25と人工21を区別。実script順・自然総消費は未確定、baseENと防御ENを混同しない。
- [SFC正EN武器1件の静的連鎖](integration/sfc-positive-en/README.md): ハンドビームID323・基本EN5、実装備group8を確認。局所不足判定→OR準備→byte減算の条件付きfixture。PS1自然EN5例との幅・飽和差を比較し、自然全資格・追加消費順・採用仕様は未確定。
- [SFCの3武器の弾数・EN消費経路](integration/sfc-resource-chain/README.md): record+7初期弾数、装備groupの使用検査／1減算、別record+8のEN寄与と0飽和。host27 tests、自然接続・全資格は未確認。

- [PS1武器EN寄与の入力連鎖](integration/ps1-en-chain/README.md): 原EXEの限定静的dataflow、3武器base寄与0、descriptor加算と元/解決後rowの別減算。host21 tests、総消費・資格・原CPU実行は未確認。

- [3武器の分類role・使用資格・消費field](integration/amuro-weapon-fields/README.md): 固定15値と既得consumer意味の対応。資格/消費は未完成、具体的な追加解析対象を記録。host22 tests。

- [アムロ／ガンダム／3武器の宇宙適応表](integration/amuro-space-table/README.md): 同じ正本の固定12値、SFC合成100/PS1合成120、武器100。旧人工L8との純計算一致。host24 tests、自然接続の証明なし。

- [HP表示・1回確定のshadow契約](integration/shadow-handoff/README.md): 4人工2対象caseと旧PS1の別HP投影、33 host tests。未知final/flags・重複・表示未完了・stale stateを拒否。自然adapterは未成立。

- [アムロL8の独立純計算fixture](integration/amuro-pure-fixture/README.md): 既得準備値と丸め/最終補正を固定。保存18 core/77最終ケースと照合、後者にcritical10・接続4を含む。新規host23 tests、原入力解析・実行なし。

- [アムロ／ガンダム／先頭3武器の入力資料](integration/amuro-input/README.md): 11保存資料から64項目と10未確認・未決欄を整理。人工L8と自然入力を分離。資料schema17 tests（通常・最適化実行とも成功）、ゲーム実行なし。

- [戦闘能力入力の有限作業表](integration/COMBAT_INPUT_WORKLIST.md): 6領域の既得対応・技術未確認・本人判断を分離。アムロ／ガンダム／既存3武器を最初の資料単位とする。新解析・ゲーム実行なし。

- [武器改造の除外境界と限定実行](integration/weapon-upgrade/REPORT.md): 静的reader/menu/支払い/previewの同定、8人工CPU case、機体入力/支払いとVM復帰の非回帰。新規host102 tests。全除去や自然UIは未完了。

- [武器改造の全除外計画](integration/WEAPON_UPGRADE_EXCLUSION.md): 本人決定、独立adapter反映済み部分と本体menu/支払い/表示/save互換の未実装を分離。

- [最終damageとlive能力変換](integration/combat-boundary/REPORT.md): SFC原命令77件、PS1原slice94件、自作MIPS最終関数183件。自然1戦闘の入力再構成、確定した武器改造除外と残る接続gate。

- [限定戦闘移植](integration/combat-port/REPORT.md): 5共有consumerの監査、42 MIPS算術/tail入力と1人工HP接続。公開JSON再検証と元入力による再現を分離。

- [A/Bの紙上比較と限定試作案](integration/AB_PROTOTYPE_PROPOSAL.md): 状態所有、code/state予算の選択、測定待ちと本人判断を分離。未実行の提案。

- `ps1/battle-handoff/`: 通常1戦闘（攻撃＋反撃）のresult→表示→実HP。31操作/観測slice、30全RAM境界、公開数値の独立validator。[結果と限界](ps1/battle-handoff/REPORT.md)。

- [第1場面の配置・event・ID比較](integration/FIRST_SCENARIO_REPORT.md): SFC初期index 0とPS1 selector 1。4つの変換単位、3人の宣言配置、未確定のVM到達条件。
- `sfc/first-scenario/`, `ps1/first-scenario/`, `integration/first-scenario/`: read-only解析器、38追加unit tests、静的根拠と既存trace照合。新しいゲーム実行なし。

- `ps1/phase-trace/`: 原ディスクの自然起動→第1話の操作→使い捨てcard save/load→操作復帰。実phaseのwriterと、save候補域を横断するGPU DMA。

- `ps1/result-ownership/`: 二重HP適用の不合格条件と、表示sliceのraw HP不変。7つの計算後入力。
- `ps1/state-lifetime/`: main/reset/saveの同一範囲使用と、phase再利用の未証明。

- `ps1/memory-layout/`: 起動clear・heap引数・scenario読込み先。安全な追加RAMは未確定。
- `ps1/result-boundary/`: 結果recordからHP反映・表示状態・結果scriptへ。17 EAの独立監査付き。
- `ps1/save-boundary/`: 固定state copy・行の詰め直し・checksum・card書込み入口の静的代表例。

- `sfc/`: input identification、改造・成長・戦闘core parser/model、限定65816 interpreter、tests、bsnes改造35件の結果。
- `sfc/core-runtime/`: 成長18件・戦闘core18件の独立bsnes照合。[対象と再現](sfc/core-runtime/REPORT_ja.md)。
- `sfc/hit-resolution/`: 共有PRNG・mod100・通常/反撃当否のmodel、bsnes240件の結果。
- `sfc/name-mapping/`: ガンダム/アムロ/武器3種の名前consumer、辞書、font。独立bsnes25件。
- `sfc/spirit-hit/`: 集中・必中・ひらめきのstatus producer/consumerと限定bsnes46件。
- `sfc/level-display/`: 保存/作業levelと数字表示の対応、8件の独立bsnes照合。
- `ps1/level-display/`: 2つの表示consumer、256 model入力と12件の原数字出力routine照合。
- [表示levelと成長基準](integration/LEVEL_BASELINE_REPORT.md): 内部値の±1変換と累積基準の差を区別。
- `sfc/counter-ai/`: 防御/回避選択のstrict不等号と丸め。独立bsnes34件。
- `ps1/counter-policy/`: packed4分類・levelのdebug同定・限定script上の攻守対応。原byte移設108件。
- `ps1/counter-action/`: 原action label、防御/回避選択96件、命中末尾128件。
- `integration/weapon-hit-encoding/`: 同名3武器のunsigned/signed表現差、21原命令gate。
- `ps1/name-mapping/`: stat ID→name token→dictionary→fontの限定復号。
- `ps1/flag68-entry/`: file/block selectorとentry2の局所接続、原E8 handler6case（計12呼出し）。
- `ps1/flag68/` と `integration/ps1-flag68-runtime/`: 実script命令境界と自作script原VM6件。
- `ps1/`: self-relative data parser、能力/改造/成長/戦闘coreの静的調査、限定Ghidra script、Python tests、scenario flag候補。
- `integration/compare_upgrades.py` と `upgrade-comparison.json`: 同じ5段での増分・費用差。ID一致による機体対応はしない。
- `integration/ps1-helper-runtime/`: 6つの能力加算helper、54境界ケース。
- `integration/ps1-terrain-runtime/`: 地形合成helper、100ケース。
- `integration/ps1-hit-scheduler-runtime/`: 当否scheduler、128回の原命令実行と状態/乱数観測replay。[専用の再現手順](integration/ps1-hit-scheduler-runtime/README.md)。
- `verify_results.py`: 保存済みresultの件数・整合性・比較再生成・公開ファイルhashを検査する。エミュレータの再実行ではない。
- [SOURCES.md](SOURCES.md): 公開解析資料の役割と未採用部分。

ゲーム本体、派生fixture、SMP loop binary、BIOS、セーブ、メモリdump、tool binaryは収録しない。fixture generatorにはゲーム命令を埋め込まず、hash gateを通った所有者の入力から必要な派生物をローカル生成する。生成先の `private/`, `private-*/` は公開しない。

## 保存結果の検査

このディレクトリで:

```sh
python verify_results.py
(cd ps1/scripts && python -m unittest -v test_rule_inspector test_battle_arithmetic)
(cd sfc/hit-resolution && python -m unittest -v test_hit_rules)
(cd sfc/core-runtime && python -m unittest -v test_runtime_results)
(cd sfc/counter-ai && python -m unittest -v test_counter_rules)
python ps1/name-mapping/scripts/test_name_decoder.py
(cd ps1/flag68 && python -m unittest -v test_flag_evidence)
(cd ps1/counter-action/scripts && python -m unittest -v test_counter_rules)
(cd ps1/counter-policy/scripts && python -m unittest -v test_policy_rules)
(cd integration/weapon-hit-encoding && python -m unittest -v test_weapon_hit)
(cd ps1/memory-layout && python -m unittest -v test_effective_address)
(cd ps1/save-boundary && python -m unittest -v test_save_boundary)
(cd ps1/result-boundary && python -m unittest -v test_result_address_semantics)
(cd ps1/state-lifetime && python -m unittest -v test_state_lifetime)
python integration/test_readonly_outputs.py
python ps1/result-ownership/test_output_guards.py
(cd ps1/phase-trace && python -m unittest -v test_runner)
```

## 実入力でparser/モデル検査を再現

```sh
python sfc/sfc_rules.py /path/to/owned_exact.sfc --output /tmp/sfc-evidence.json
python sfc/name-mapping/test_name_evidence.py --rom /path/to/owned_exact.sfc
python sfc/spirit-hit/test_spirit_hit.py --rom /path/to/owned_exact.sfc
python sfc/level-display/test_level_display.py --rom /path/to/owned_exact.sfc
python ps1/level-display/scripts/check_renderer.py /path/to/owned_exact_boot.exe --output /tmp/ps1-level-evidence.json
SFC_ROM=/path/to/owned_exact.sfc python -m unittest discover -s sfc -p 'test_sfc_rules.py' -v
python ps1/scripts/inspect_srw3_rules.py /path/to/owned_exact_boot.exe --output /tmp/ps1-evidence.json
python integration/compare_upgrades.py --sfc-evidence /tmp/sfc-evidence.json --ps1-evidence /tmp/ps1-evidence.json --output /tmp/upgrade-comparison.json
```

入力hashが異なる版へaddressを流用しない。対象ISO内 `THIRD/3_SCE.BIN` のflag候補検査は `ps1/scripts/inspect_scenario_flag.py --help` を参照。byte一致はVM命令境界・到達条件の証明ではない。

## 原命令の独立実行

SFCは [REPRODUCTION.md](sfc/REPRODUCTION.md) を参照。

PS1のhelper/terrainは、既に導入・実行が許可されたPCSX-Redux build396 (commit `9272f4405b38affe1cf0a866691f43e628cb4a99`) と付属OpenBIOSを使う。工具の版・sourceは [既存工具検証](../../validation/ps1-tools/INDEX.md)。新しい外部softwareの実行をこの文書が承認するものではない。

```sh
python integration/ps1-helper-runtime/build_probe.py /path/to/owned_exact_boot.exe integration/ps1-helper-runtime/private
python integration/ps1-helper-runtime/run_probe.py --redux-root /path/to/redux/squashfs-root
python integration/ps1-terrain-runtime/build_probe.py /path/to/owned_exact_boot.exe integration/ps1-terrain-runtime/private
python integration/ps1-terrain-runtime/run_probe.py --redux-root /path/to/redux/squashfs-root
```

`run_probe.py` は古い `results/runtime.json` があると停止する。保存済み結果は消さず、**別の作業コピー**を作り、そのコピー内のresultを別名へ移してから実行する。観測logとprivate EXEは公開しない。GDB/HTTP serverなし、更新checkなし、1CPU、memory/time limitあり。フルゲームboot/互換性検査や市販BIOSは必要としない。

`build_probe.py` が作る数値manifest（元/派生hash、helper位置、人工入力）だけを `results/probe-manifest.json` に保存した。生の派生EXEは保存対象ではない。


## 2026-10-13: GPU読戻し対応後の連続起動検証

[限定再試行の記録](integration/standalone-live-stat-adapter/gpu-readback-replay/README.md)では、読取専用FIFO APIを使う監視へ更新し、前回停止したGPU→RAM転送を4回通過した。連続coldbootは第5境界・frame13,800で、右上34×22領域内264 pixelsの画像差により停止。領域外全画素と既知9状態範囲207,096 bytesは一致したが、live能力計算・戦闘確定には未到達。旧区間snapshot継続とのアニメ位相差に整合する推定であり、原因確定ではない。次の検査は当該境界だけの領域内差を記録し、領域外と9状態の一致を要求する計画。任意の画像差を許容せず、所有権・戦闘guardは維持する。


続く[第5境界だけの限定比較](integration/standalone-live-stat-adapter/bounded-visual-route/README.md)はframe13,800を通過したが、第6境界frame14,400で同じ右上領域内280 pixelsの差により停止した。両境界の既知9状態は一致し、戦闘は依然未到達。完全画像一致を算術実証の必須条件としていた検査を見直し、全画像差を記録しつつ、既存42境界の9状態一致と戦闘実行点の意味条件を必須にする一貫した次案へ進む。画像差が正常との認定やnative成功ではない。


[42境界の状態比較版](integration/standalone-live-stat-adapter/state-route-replay/README.md)は第4境界frame12,000で停止。画面一致・8範囲一致に対し、広いmain_pool採取範囲だけ60 bytesが異なった。戦闘は未到達。全領域一致を一戦の意味条件と同一視せず、広いpool/save bufferは観測し、既知のactor・能力・資源・制御と厳格な実行点へ検査目的を戻す。60 bytesの用途や全ゲーム安全は未確認のまま保持する。


[段階別field比較版](integration/standalone-live-stat-adapter/semantic-route-replay/README.md)は過去の画像・pool停止点を通過し、第13境界まで進んだ。frame20,744で自作owner監視の累積MDEC epoch2回上限により停止、戦闘は未到達。ゲーム不良・所有領域衝突の観測ではない。既知の2定数table/各128B uploadを毎回全条件で検査し、根拠のない累積上限だけを回数記録へ変える次の限定修正を行う。decode・未知転送を許可する変更ではない。



[累積MDEC上限の修正検証](integration/standalone-live-stat-adapter/mdec-epoch-replay/README.md)では既知2表の第3回初期化を通過したが、frame21,791でLua監視がstack overflowを返して停止した。第13境界まで・戦闘未到達。転送毎の全条件は維持し、原本等2,929対象hashは不変。停止RAM/registerの受動取得は成功したが、ログ1採番と最終summaryが欠けた不完全な記録として保持する。guest stack破損やゲーム不具合と認定せず、自作監視単体の長期イベント試験で原因を切り分ける。


[監視単体の限定切分けと安全停止](integration/standalone-live-stat-adapter/observer-diagnosis-stop/README.md)：自作イベント列30,000件はLua5.4/同build LuaJITで例外を再現せず、修正は未成立。続く実Redux内wrapper確認の担当が2026-10-13 18:21:01 UTCに内容審査で終了した。起動/結果は確認できず、同解析とこれに依存するlive adapter再試行を停止。既成結果と限界を保持し、別経路で同試験を再開しない。
