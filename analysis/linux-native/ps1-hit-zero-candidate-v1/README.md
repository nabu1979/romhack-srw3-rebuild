# 命中0ダメージ候補 v1：限定入力で表示検証済み・隔離候補

## 現在地：撤退後の継続契約を限定修正中（2026-10-21）

音は本人指示で後回し。[隔離B9/台詞継続候補](hp-pair-checkpoint/b9-continuation/README.md)は、自然な敵phase継続で判明した撤退callbackと特定台詞入力の誤拒否を修正する自作host差分。元計算・原入力・描画profileを広げず、未知callは拒否する。全host検査と独立レビューを通過し、元commit1→次reactionまで到達。次□の実受理/敵phase完了は試験中。binary `db34ab1f59a703b9f9a36b70871b64306bbceff038d333817f43f01a725dc298` はlocalのみでproduction昇格なし。

以下の7ec44…描画修正版の4比較と混同せず、新しい継続候補の実検証範囲は別途積み上げる。HP11 raw actors:falseと全campaign/RNG未検証は保持。資料保存だけを作業の完了/停止理由にしない。


## 描画修正版の検証地点（2026-10-21 05:36 UTC）

HP10/HP11の独立した制御入力を同一修正版で通常○/候補□各比較し、全4実行exit0。元計算の主0/反撃446と主1/反撃446を維持し、命中エフェクト・正ダメージ数字・HPゲージ・MAP復帰を確認。**以前の縦の描画柱は、inactive描画タスクのクリップ値117残存が原因と特定し、元初期化を再現する限定pool lease修正で当該画像から解消した。**

- 現候補SHA256 `7ec44e1d7ed855e33d632b020eca3433f5f065a70dd61d988ba42c2514af50d1`。元binary・従来候補・control.pyは不変。production昇格なし。
- 全2560bytesの保存/復元、foreign mutation拒否、正規FF退役形、source pinを独立レビュー・O2/ASan/UBSanで検証。未知の状態を成功扱いしない。
- HP10は全比較項目一致。HP11は点滅byte8019A22B差による`actors:false`をそのまま保持し、それ以外の記録した結果・資源は一致。全campaign/RNG同等性の証明ではない。
- zero側の元SE要求1回と、既存SDL backendからの実ホストPCM非無音出力を確認。BGM/確認音混合のためSE15単独の可聴・物理再生は未確認。[限定音声観測](hp-pair-checkpoint/HOST_AUDIO_CAPTURE_20261021.md)。全シナリオ・全描画の完成を意味しない。
- 詳細：[限定修正結果](hp-pair-checkpoint/TASK_POOL_FIX_RESULT_20261021.md)、[現在のsource/記録の索引](hp-pair-checkpoint/README.md)。既存Drive ZIPは過去checkpointのまま。依頼された修正後画像3枚だけを既存比較フォルダへ追加し、バイト一致を検証した。


2026-10-21 00:29 UTC の本人承認により、作成済みの候補ソース・検証記録・未検証事項を保存した。既定の評価済み v6 と復元 v8 は変更しない。候補を完成版・採用済みとして扱わない。

## 初期保存時の状態（履歴）
- 一撃目の命中0ダメージ＋正ダメージ反撃のみを限定的に受け入れる classifier、palette/digit と hit descriptor の認証・一括 rollback、空き slot 0 に限る既存 SE 15 の一回要求を候補に結合した。
- miss、反撃なし、反撃側0、両側0、未認証の特殊分類は追加対応せず通常アニメへ戻す。
- 6,412 binding checks、O2/UBSan/ASan の helper 試験、旧 positive 分類 716,800 条件の同値性を確認した。
- run070 は防御→次の□受付→次戦の両側MAP表示→元結果確定2回を確認。run071/072 は同じ候補 binary の通常／省略で6分類とVM位置が一致した。
- 既知23状態の有限調査では自然進行の該当バリア fixture は未発見（[当時の調査](NATURAL_FIXTURE_FOLLOWUP_20261021.md)）。その後、元入力を保持した別コピーの装備1バイトだけを変更し、元の戦闘計算による命中0を確認した。通常○と候補□の結果・資源は一致し、□は安全に通常アニメへfallbackした。これは候補0専用MAP表示・SEの成功証拠ではない。生actor行の点滅bit差分は未消去で記録した。詳細は [制御入力試験](CONTROLLED_ZERO_FALLBACK_20261021.md) と [限定比較](controlled-zero-evidence.json) を参照。

## 保存物と再現境界
このディレクトリは自作コードとhash・集約検証のみ。原ゲーム、抽出画像、BIOS、RAM snapshot、実行ファイルは含めない。ヘッダー等は既存 runtime と結合する overlay であり、単独 build パッケージではない。既存の第三者権利表示を保持し、新たな第三者ライセンスを付与しない。

復元用 ZIP は Drive の既存 agent-work に別名で保存した。ファイル名は SRW3_private_zero_candidate_20261020_2343UTC.zip。archive-verification.json に再取得検証を記録した。既存 v8 バックアップは残している。今回追加した制御入力試験報告はZIP作成後のGitHub側追記であり、既存ZIPは更新していない。ZIP は承認前に生成した immutable checkpoint のため、内部の当時の承認待ち記述は履歴であり、本節が保存状態を更新する。

実際の再現では同じ private recovery root の private/zero-hit-candidate にこの overlay を置く。build_candidate.py と run_contract_tests.sh はその配置および既存の pinned dependencies、build metadata、非公開 fixture を前提とする。GitHub のこのディレクトリだけで実行できるとは主張しない。INTEGRATION_STATUS.md は23:37 UTC時点の観測記録で、当時の未公開記述を含む。現在の保存状態は本 README が優先する。

## 前段階の検証（2026-10-21 04:57 UTC）
HP維持の元計算により、独立したHP10/HP11入力で実際の0/446と1/446を再現。同じ最終binaryの通常○/候補□を各比較し、全4run exit0。限定pairはunit234 slot1 weapon867→unit138 slot0 weapon530、actions1/0・flags3/3をsource identity・epoch/receiptで認証する。

**HP10の□でzero-hit rootと命中spark、正の反撃number/gauge root、metadata復元、元commit1回、MAP・通常入力復帰を確認。** 元sound allocatorの実経路を候補専用9block hooksで認証し、active slot0を停止せずslot1でSE15要求経路を1回通過した。可聴音・lower open成功は未確認。HP11の□は両側number root、zero専用SE要求0回。

両比較でHP/EN/pilot/robot/ammo/金銭/EXP/immutable結果は一致。**raw actorsはfalseを保持**し、差はactor1 byte8019A22Bの09→0Bのみ。自然進行の証明・全状態一致とはしない。composed captureには反撃表示付近のtexture-column崩れが残るため、綺麗な表示完成とも扱わない。

[最終限定試験](hp-pair-checkpoint/FINAL_CONTROLLED_PAIR_20261021.md)、[比較HP10](hp-pair-checkpoint/final-hp10-comparison.json)、[比較HP11](hp-pair-checkpoint/final-hp11-comparison.json) に詳細。O2/UBSan/ASan・旧716800 parity・708 sound拒否群・generator逆変換・独立レビュー後に隔離buildした。既存v6/v8・旧zero候補・原shard・control.pyは不変。

自作overlayと限定hash/比較をhp-pair-checkpointに分離保存。ゲーム由来C、PST/RAM/assets、実行ファイルは含めない。既存private recovery環境・build metadataが必要で、単独build配布物ではない。Drive ZIPは更新していない。過去のfallback報告は当時の結果として保持する。

## 再利用・自然継続の確認（2026-10-21）
同じ候補でHP10/HP11各□→○→□の計6戦を同processで再読込比較し、正常MAP/通常操作へ復帰した。HP11最初の□finalの点滅byte差は保持し、通常操作後の同段階では一致。別試験では0表示後にreloadせずphaseを進め、次のmiss戦闘を通常アニメへfallbackして次反応メニューに到達。同一の次戦入力の○/□も記録した全項目が一致した。これは全戦闘対応や敵phase全体の完走ではない。[回帰報告](hp-pair-checkpoint/REPEATED_AND_NATURAL_FOLLOWTHROUGH_20261021.md)。音は本人指示で後回し、binary/admission変更なし。

## 次に必要な検証
限定zero計算・表示・反撃描画崩れの修正は上記の2入力で検証済み。上記の限定再利用と次戦fallback比較を追加確認した。次は候補採用評価に必要な未検証条件を具体化し、追加する場合も元計算・source identity・所有権を個別に検証する。2026-10-21の本人指示により音確認は後回し。本人の後半セーブ準備は今回の限定検証には不要。miss・反撃zero・両側zero・他機体/武器等は未対応であり、根拠・個別設計・検証なしに一般化しない。

### 前段のbeam調査からの境界
有限静的照合では既存武器tableの1331構造entriesにbeamとbit0を同時に持つ武器がなく、確認した構築経路でbeamバリア0と候補primary flags3は不整合だった（上記制御入力試験の追記参照）。この時点では別の実計算0経路またはbeam effect別設計が必要と判断した。その後、上記のHP維持経路で限定pairの0表示検証を完了した。beam effect対応自体は未実装。今回のactions `[1,251]`・flags `[2,0]`は適用外であり、admissionを広げて成功扱いしない。適合場面が得られたら通常経路との結果・資源・表示終了・入力復帰・音声を比較する。原本と区別した入力だけの制御fixtureは自然進行の証拠とせず、結果・フラグ・RNGの直接改変で成功を作らない。有限な静的条件調査は NATURAL_ZERO_CONDITIONS.md を参照。SFC仕様移植やmissの追加探索、全機体・全話の無制限な探索へ拡張しない。

### 2026-10-21 v3 継続検証の現在地

撤退台詞の限定 callback/input 待ち契約を修正した隔離 v3（SHA256 `db34ab1f59a703b9f9a36b70871b64306bbceff038d333817f43f01a725dc298`）で、同入力の通常○/候補□の台詞後状態が選定した全 actor/raw/ammo/資源/結果で一致し、同 epoch の次□で commit 2 まで確認しました（run137/138、両 exit0）。一方、最初の zero から reload なしの run139 は GM 撤退を越えて commit 9 まで進んだものの、別の Getter 撃墜後処理で `return_depth` を安全側に拒否しました。敵 phase 全体・次 player MAP 完了は未達です。広域 guard 緩和は行わず exact call を次に診断します。詳しい source/テスト/比較/残境界は hp-pair-checkpoint/b9-continuation 配下（当該 README からの相対階層に従う）を参照。音は本人指定で後回し、最新 binary はローカルのみ、既存 Drive ZIP は旧版です。

### v4 第二撤退siteの限定修正

上記 v3 の Getter 撤退後 `return_depth` は、原 B9 呼出しの第二の固定siteに認証範囲が不足していたためでした。v4 は GM/Getter の2siteを初回認証で固定する有限leaseを追加し、相互差替えを拒否します。全 O2/UBSan/ASanで Binding15,974＋Machine69,830試験通過。run143 は元計算 lethal42/134→Getter台詞→元commit→次反応まで通過、exit0。ただし run141 の□はミス、run142 の○は撃墜という不一致を保持しています。同結果となった143/142の比較は後選択された条件付き結果であり、一般○□同等性やRNG無影響を意味しません。`hp-pair-checkpoint/b9-continuation-v4` に source・全試行・制約を保存。初期zeroから敵phase完了は下記run144で検証済みです。最新 binary はローカル、旧 Drive ZIP は変更していません。

### 観測した敵phaseを完走（run144）

v4で初期zeroからreloadなしに元commit11回、GM/Getterの撤退台詞と次□の受付を通過し、次player MAPへ帰還しました。画面ターン7、カーソル左右・機体コマンド・phaseメニュー・キャンセル後VM80010D03/depth0を確認。pool/metadata復元各4回、runtime/harness exit0、token_failure none。独立読取検証済み。最後の監査completed10を11と読み替えず、全phaseの通常○対照・全RNG・全campaign成功は未主張です。Getterは原計算でHP0となったため、このbranchから同じpairの2回目zeroは未検証。詳細は `V4_FULL_PHASE.json` とv4 README。ゲーム内中断保存/cold-Continueは下記で検証し、実機ARM64等は未検証、音は本人指定により後回しです。

### ゲーム内中断保存からcoldboot再開（run145/146）

専用空カードへ通常MAP「セーブ」を実行し、保存完了と正常終了後、そのカードだけを新processへ複製しました。PST読込みなしでタイトル「コンティニュー」からturn7のMAPへ復帰し、通常カーソル・phaseメニュー・取消を確認。資金/EXP/17機HP・EN・pilot/robot状態は一致。撤退済3機の弾数行は不一致を保持し、原saveの撤退行省略とload時zero初期化に整合すると源コードで確認しました。通常「ロード」の番号付き枠は空であり、今回の証拠は中断保存/Continueに限定します。両runtime/harness exit0、単一quit応答のbusyは別記。詳細はv4のV4_SAVE_COLD.json。最新binaryはlocal、旧Drive ZIP不変、ARM64/全campaign/第二zero/可聴音は未検証です。
