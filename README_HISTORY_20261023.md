# 旧READMEの保存（2026-10-23 整理時点）

この文書は整理直前のREADME全文を保存した履歴資料です。過去の「現在地」「停止」「未検証」は当時の記録であり、現在の作業状態は [README](README.md) を参照してください。本文とリンク先は変更していません。

---

# romhack-srw3-rebuild

## 2026-10-23 継続作業

本人の再開指示に従い、保存済みv4と元UI入力の同一性を確認して残作業を継続する。□省略の実装・限定戦闘検証と、全戦闘対応の完成は区別する。未対応は安全に元アニメへ戻す契約を維持し、SFC戦闘式移植は再開しない。

純粋host状態機械について、guest入力なしで実行できる専用runnerと、表示/元fallback・自軍/敵軍の前後16組を同一Machineで2戦完走する回帰を追加した。O2/UBSan/ASan各75,174 checks成功。古いreceipt、古いnative return、重複commitを拒否し、productionコードは変更していない。これは実ゲーム第二zeroや全戦闘対応を証明しない。[検証記録](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/MACHINE_CHAIN_REGRESSION_20261023.json)

既存ARM64本人用試用ZIPは引き続き限定試用版。最新本体や元saveを推測で作り直さず、復元・実源契約の照合と未対応戦闘の実装/検証を進める。

## 現在地：ARM64隔離buildとQEMUの限定○/□比較を確認（2026-10-21）

本人の「音はあとででもいいよ」「続けてね」に従い、既存PS1計算を保つ□候補を検証した。制御入力HP10/11で命中0/1＋正反撃446、MAP表示、描画pool/metadata復元と縦柱の描画崩れ修正を確認。同process再load再利用、reloadなし自然次戦fallbackも限定確認済み。自然campaign由来のセーブ全般や全戦闘の証明ではない。HP11の一時的raw actors不一致は保持し、選択機体の表示点滅位相との整合を源コードとsnapshotで確認した。

撤退callback/台詞入力の誤拒否は、元ゲームを変えずGM/Getterの固定2siteを有限認証する[隔離v4候補](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/README.md)で修正。Binding15,974件＋Machine69,830件がO2/UBSan/ASan各modeで成功。run144は初期zeroからreloadなしで元commit11回、両撤退台詞と次□の実受理を通過し、観測した敵phase末尾から次player MAP（turn7）へ帰還。カーソル・機体コマンド・phaseメニュー・取消、pool/metadata復元各4回、runtime/harness exit0を確認した。最後の監査completed10を11と読み替えない。[phase証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/V4_FULL_PHASE.json)

run145/146は専用空カードへの通常MAP「セーブ」完了後、そのカードのみを別processへ複製。PST読込みなしのcoldbootから「コンティニュー」でturn7へ復帰し、通常カーソル・phaseメニュー・取消と資金/EXP/17機HP・EN・pilot/robot状態を確認した。番号付き通常「ロード」枠は空であり、証拠は**中断保存/Continue**に限定。撤退3機の弾数行の不一致は保持し、原saveの行省略→load時zero初期化に整合することを静的に確認した。全保存値一致や動的last-writer証明とはしない。両runtime/harness exit0だが、単一quitのbusy応答は別記している。[保存・再開証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/V4_SAVE_COLD.json)

**未確認・境界:** 全phaseの通常○対照、一般○/□同等性・全RAM/RNG・全campaign、同epoch第二exact-zero、番号付き通常保存、ARM64での全敵phase/campaign・携帯実機は未確認。run141□missとrun142○lethalの不一致は保持し、run143/142の同結果比較は後選択された条件付き経路証拠に限る。音は本人指定で後回し。checkpointを全体完成やproduction採用としない。

[候補全体の検証索引](analysis/linux-native/ps1-hit-zero-candidate-v1/README.md) ／ [採用前の残条件](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ADOPTION_EVIDENCE_MATRIX.json)。既定v6・旧候補・原入力/既存saveは保持。最新ARM64 owner試用ZIPは本人の明示承認で既存Drive保存先 `agent-work` に旧版を保持して保存し、全bytes/SHA/CRCを再検証した。ソースと集約証拠のみを本repoへ保存し、ROM/PST/binary/ZIPは含めない。本人の明示承認後、Debian公式署名/hashを照合した工具を専用フォルダへ展開し、全471 TUをARM64で新規buildした（OS導入/実機接続なし）。ARM O2のBinding15,974＋Machine69,830件が成功。QEMU上のHP10/11 ○/□計4実行で、安定MAPの17actor/raw/pilot/ammo・資源・金/EXP・結果flags/damageの一致と□pool/metadata復元・元commitを確認した。表示scratch差は保持し、全RAM/RNG同等とはしない。診断TCPを起動しないowner版は別binaryとして限定smoke済み。中断保存のcold Continueとowner試用packageの最終結果は[ARM検証記録](analysis/linux-native/checkpoints/arm64-v4-20261021/preparation/README.md)を参照。実機ABI/性能/操作/音と全campaignは未確認。SFC戦闘式移植やmiss追加探索は再開しない。以下の停止/再開節は過去の経緯であり、現在は本人の最新指示と本節を優先する。

## 以前の保存地点：再ビルドと防御経路の限定回帰を確認（2026-10-20 23:26 UTC）

本人 message1792537110.063129 に従って中断ビルドを再開し、23:18 UTC に最終実行ファイルの生成を確認した。同じ新ビルドの通常防御と□省略は6分類の結果が一致し、防御後の次の□受付・次戦の両側MAP表示・元結果確定2回まで同一プロセスで確認した。O2/UBSan/ASanの表示・metadata試験と6412 binding checksも通過。この試行では利用上限エラーは再発していないが、利用枠全体のリセットを証明したものではない。

[再開・新build・限定回帰・未確認範囲](analysis/linux-native/checkpoints/build-resumption-20261020/REPORT.md) ／ [同一binary比較](analysis/linux-native/checkpoints/build-resumption-20261020/guard-same-binary-comparison.json) ／ [非公開バックアップ再取得検証](analysis/linux-native/checkpoints/build-resumption-20261020/verification.json)。本人 message1792538917.295879 の明示承認で今回の報告・比較・README・検証記録を保存。実装ソースの変更・v8の全面採用ではない。

評価済みv6、候補v8、未統合の命中0ダメージ候補は分離したまま。次は承認済みの命中0ダメージ候補の安全な結合と自然な検証条件の確認へ進む。SFC戦闘式移植やmissの追加探索は再開しない。以下の停止節は過去の経緯であり、今回の限定再開には本節を優先する。

## 過去の停止記録：本人指示で中断状態を保全し、再開は待つ（2026-10-20 15:43 UTC）

本人 message1792511017.370249「しばらく時間を置こう。それとは別にrepoに最新の状態を反映してね」に従い、最新の中断地点を保存した。**実装・ビルド・ゲーム検証は自動再開せず、本人の次の指示を待つ。** 下記の14:11 UTCの再開記録は経緯であり、現在の実行許可ではない。

- [最新の中断チェックポイントと再開境界](analysis/linux-native/checkpoints/build-interruption-20261020/CHECKPOINT.md)：runtime buildの最終保存ログは651/760。最終実行ファイル・ビルド成功は未確認で、元プロセスの生存・終了状態も不明。
- 命中0ダメージ候補は分離したまま。runtimeへの統合・動作検証済みとは扱わない。評価済みv6、v8の限定検証と原入力・既存セーブを保持する。
- 本節は保存済みチェックポイントへの入口の整合のみであり、新しい実装・build・ゲーム試験を行ったものではない。

## 過去の再開記録：本人指示でv8検証を再開（2026-10-20 14:11 UTC）

本人 message1792503595.159919「続けられるか試してみて」に従い、保存済みv8から再開した。旧作業ディレクトリは失われていたが、非公開バックアップの全バイトを照合し、同一v8実行ファイル・再開地点を新環境で起動できた。制限エラーはこの再開試行では再発していない。

撃墜後の敵データ不一致は、元の報酬表示から通常の後処理を進めると解消した。残る味方actor行差は認証済みの表示点滅1bitと一致する。2戦目後の保存地点からは次フェーズの左右カーソル操作を確認した。さらに同一プロセスで未対応回避の通常アニメ→次戦の□・MAP表示→元結果確定2回→次フェーズの左右カーソル操作まで確認した。completed単独のログ出力はないため、未表示のカウンタ値は推測しない。[復元・比較・確認限界](analysis/linux-native/checkpoints/v8-resumption-20261020/REPORT.md)。

v8は依然未完成候補。評価済みv6を既定実装として保持し、未確認を昇格させない。順序は未対応戦闘の通常アニメ復帰・次戦の□入力確認、その後に命中0ダメージ表示の再利用。missの追加探索やSFC戦闘式移植は再開しない。以下の停止記録は過去の経緯として保存する。

## 保全時点の状態：v8未完成候補と次の指示待ち（2026-10-20 09:41 UTC）

未対応の戦闘を通常アニメへ戻し、次の戦闘でも□を受け付ける入力・分岐管理のv8候補は、実装途中の状態を保存した。preview limitにより作業が中断した後、本人 message1792489228.373679「昨日と同じような状況だね。しばらく時間をおいてまた指示するね」、message1792489260.325659「repoには最新の状態を反映できるかな」に従って、保全と記録の反映だけを行った。**実装・ビルド・ゲーム検証は自動再開せず、本人の次の指示を待つ。**

- [v8未完成チェックポイント・再開位置・残課題](analysis/linux-native/checkpoints/v8-fallback-20261020/CHECKPOINT.md)
- [v8ソース差分と復元用manifest](analysis/linux-native/checkpoints/v8-fallback-20261020/manifest.json)：基点d56fe79に対する9ファイルのoverlay。既定の評価済みv6ソースは置き換えていない。
- [GitHub全文読戻し・非公開Driveバックアップ検証記録](analysis/linux-native/checkpoints/v8-fallback-20261020/verification.json)：ZIPの再取得SHA256と1292項目のpayload hash照合済み。別環境での起動・プレイ再現は未検証。
- 回避選択の通常アニメから次戦の□・MAP数値表示・結果確定までの記録はあるが、2戦目終了後の操作復帰は未証明。
- 通常攻撃＋反撃の回帰比較は6分類一致。先制撃墜の回帰ではactorsが不一致で比較VM位置も異なるため、原因は未判定。防御run060はexit0でも「emu busy or frozen」の記録があり、回帰成功・操作可能とは扱わない。

v6の限定評価とv8候補の未解決事項を混同しない。全戦闘対応・完成・ARM実機対応を宣言したものではなく、案件の目的を取り下げたものでもない。

## v8着手前の評価地点：MAP表示v6の限定試作を保全（2026-10-20）

通常攻撃＋反撃、先制撃墜、防御の固定ケースで、MAPの数字・HPゲージ表示と通常経路との結果一致を限定確認した。検証済み v6 を既定のソース・実行ファイルへ戻し、未検証の拡張は分離している。[評価結果・未対応・次の検証単位](analysis/linux-native/ps1-map-presentation-v1/EVALUATION.md)を現在地とする。この評価時点では追加の入力・分岐管理の拡張は未着手だった。その後のv8実装途中の状態と停止境界は冒頭を参照。完成・全戦闘対応を意味しない。

本人 message1792481759.634429「missの動作は記憶違いかも。あまり深追いしなくていいからね」により、既存 miss 演出の探索はここで区切る。命中0ダメージにも動作・SEの経路があるという静的確認を保全し、true miss の専用動作・SEは未確認とする。[観測準備と確認範囲](analysis/linux-native/ps1-map-presentation-v1/MAP_OBSERVATION_READINESS.md)。未確認を不存在とせず、長時間の追加探索を自動再開しない。

これは限定評価の到達点と当該探索の区切りであり、案件全体の取消や最終目的の撤回ではない。次の具体的な作業は本人の最新指示と正本の承認範囲に照らして判断する。以下の再開・停止の節はそれぞれ当時の経緯として保持する。

## 限定試作の再開時の境界：MAP表示再利用（2026-10-20 05:06 UTC）

本人 message1792472741.504889「実現可能性があるのであれば、そのまま進めて」により、通常攻撃・反撃の計算結果をMAPの数字・HPゲージで表示する限定試作と検証を再開する。元の通常計算と89/05による結果確定を唯一の所有者として保持し、MAP89/08・89/09やHP二重適用を含む結果script全体へ置換しない。表示前HP、固定actor/raw ID、確定damage・hit判定、反撃の実行可否を保持する。queue空・表示ready信号を完了と誤認しない。

まず非撃墜の攻撃＋反撃1往復を通常対照と比較し、HP・EN・弾数・報酬・撃墜・入力の一回性と復帰、可能な範囲の乱数・表示音声を確認する。入力から結果表示・操作復帰までをload時間と分離して測る。その後miss・反撃なし・先制撃墜・防御・zero/specialを限定確認する。旧v7と原入力・既存saveを保全する。SFC戦闘移植や全端末互換調査の再開ではない。成立未確認の時点を完成としない。

以下の停止指示・比較推奨は過去の判断経緯として保持し、今回の表示試作に限って本節が優先する。[根拠のMAP表示境界](analysis/linux-native/ps1-map-weapon-flow-20261020/REPORT.md)。


## 追加静的調査時の境界：MAP兵器の表示・確定境界を調査し、実装停止を継続（2026-10-20 JST）

本人 message 1792451259.181599 の指示で、現行の戦闘スキップ実装・検証を安全に停止・保全した。追加指示 1792451352.168849 を含む PS1 マップ兵器・通常戦闘・SFC 省略機構の有限な比較は完了し、推奨を報告済み。**本人が次の方針と再開を明示するまで、現行実装・ARM 反映・追加ゲーム試験・新方式の実装を自動再開しない。** 比較の未確認事項だけを理由に調査を無期限に広げない。

本人 message 1792471692.332829 の MAP 兵器実装調査と、1792471782.947649 の技術事例の先行確認に従い、既存の生成 C・同一入力の元 MIPS・保存済み資料で有限な静的調査を追加した。ダメージ数値・HP ゲージの表示部分は計算済み結果を読むが、元の結果スクリプト全体には HP 確定・撃墜処理が含まれる。表示部分を通常攻撃・反撃へ再利用する案 B は検討可能で、以前の比較だけでは排除できない。二重確定を避ける所有権、表示前 HP、演出完了条件が必要であり、統合成立や実際の入力復帰は未実証。実装・build・ゲーム試験の停止は継続する。

- 追加調査：[PS1 MAP 兵器の計算・キュー・表示・HP 確定・復帰境界](analysis/linux-native/ps1-map-weapon-flow-20261020/REPORT.md)
- 現在の承認境界と経緯：[Linux ネイティブ版要件の最新節](requirements/LINUX_NATIVE_PORT.md)
- 比較結果と推奨：[PS1 マップ兵器・SFC 省略機構の比較](analysis/linux-native/skip-method-comparison-20261019/README.md)
- 保全した状態と残課題：[v7 停止チェックポイント](analysis/linux-native/PS1_SKIP_PAUSE_20261019.md)

推奨 A は Dot の評価であり、本人による方式採用・実装再開を意味しない。SFC 戦闘仕様、PS1 手動反撃、□単押しの要件と私的 PortMaster 成果物の目的は保持する。以下の優先順位・限定再開・停止記録は当時の経緯であり、現在の実行可否は本節と上記の最新要件が優先する。ゲームの完成や全戦闘・実機の動作確認を宣言したものではない。

## 以前の優先順位：戦闘スキップを先行（2026-10-19）

本人 message1792404297.302049「なので、今やろうとしている戦闘からの通常復帰も無駄になるかもしれないので、まずは戦闘スキップの実装からやろうか。そこまでを最低限として、次に3の調査。それ次第で残りを決める。どうよ」により、次の順序へ変更する。

1. 既存UI統合版の演出改善を維持し、□単押しで当該戦闘のアニメーションを省略、正しい戦闘結果・状態でマップへ復帰することを最低限の完成点にする。既存短縮実装を引き継ぎ、通常／省略の結果・消費・乱数・cleanupと次戦へ入力を持ち越さないことを確認する。表示を隠すだけの長い待機を完成と呼ばない。
2. その後、③の全人物・機体・武器と全マップ敵の共通マスター／出現時設定の対応・例外調査を行う。今回までの棚卸しは [③データ対応の棚卸し](analysis/linux-native/campaign-data-scope-20261019/README.md) に保存した。
3. 調査結果を踏まえて、残るSFC仕様移植を進めるか、演出改善＋戦闘スキップへ対象を見直すかを本人が判断する。現時点でSFC要件を削除した決定ではない。

SFC戦闘処理への差し替えに伴う run005 lineage／通常復帰修正と大規模戦闘統合は保留する。スキップの整合性に必要な既存PS1戦闘の通常復帰対照は対象に含む。この順序は10月19日時点の方針であり、現在は冒頭の最新停止境界が優先する。


## 評価結果を報告する地点（2026-10-19）

限定再開でv3の52ファイル保存・native buildと通常試験run005を実施した。Start後にlineage検査で停止し、通常1戦／次戦／戦闘後保存は未達。新しいbuild・ゲーム試験を追加せず、[残作業の規模と次の判断単位](analysis/linux-native/sfc-remaining-scope-assessment-20261019/README.md)を報告する。停止時の未保存記録は経緯であり、v3保存はcommit e69ad8af355cecbf49c8d43c8a29cb2a1b415bccで解消済み。

## 限定再開：残作業の規模を判断する段階（2026-10-19）

本人 message1792398583.148779「では、残りの規模を判断できるところまで進めてくれるかな」により、停止後の凍結v3から限定再開する。通常操作のSFC戦闘1戦、次戦とsave／cold loadの整合、残る対応項目の棚卸しを目標とする。全残作業へ自動で拡大せず、判断材料をまとめた地点で報告する。以下の停止記録は当時の経緯として保持する。

## 作業状態：本人の指示で停止（2026-10-19）

本人 message1792397463.570979「きりがいいところで作業を止めてrepoを更新してほしい。止まったら今後の計画を教えてほしい」により、現在の検証結果と再開計画を記録して停止する。v3の52ファイルはローカルに凍結したが、GitHubへの反映は未完了である。次のnative build／ゲーム試験は開始せず、**本人の明示的な再開指示があるまで自動再開しない**。目的や未完成要件の取消・完了を意味しない。検証済み範囲、最後の失敗、再開位置、今後の計画は[停止時点と再開計画](analysis/linux-native/CHECKPOINT_20261019.md)を参照する。

## 目的

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）のゲーム内容・演出を基盤に、**PortMaster対応Linux携帯ゲーム機でネイティブ動作する調整版**を研究・実装する。aarch64を優先し、32bit ARMは成立性を別途検討する。Linux x86-64での検証を中間段階として継続する。PS1実機やPS1エミュレーター上での動作は完成条件ではない。ゲームコードの静的再コンパイルとPC用互換ランタイムを第一候補として検証するが、psxrecomp固定版を私的試作の第一候補として実測中である。ARM64のbuildとQEMU上の起動・固定戦闘は確認したが、携帯実機の動作は未確認。試用版の配布受入れは未完了。

- **携帯機での利用:** まず本人が試せるARM64のPortMaster形式成果物を優先する。全端末・全CFW・古い環境への事前互換検証は完成前提にせず、本人の試用で動作しない場合にその環境を個別調整する。PortMasterメニューから直接起動する。初回のゲームデータ指定・配置程度で使え、利用者によるコンパイラ・開発環境構築を不要とする。基本表示・入力・保存保持を整え、画面/API/メモリ/CFW差は必要時に確認する。既存の旧ABI検証成果は保持するが、互換性拡大でゲーム仕様統合を止めない（本人1792327520.349819、repo反映指示1792327563.332829）。
- **ゲーム内容:** PS1単品版のシナリオ・マップ・初期配置・会話・既存演出を原則維持する。『スーパーロボット大戦F／F完結編』はUI・演出・操作感の比較対象とする。
- **SFC戦闘・育成仕様:** SFC版『第3次』のゲームデザインを正本とし、パイロット・機体・武器の戦闘能力値、成長、地形適応、命中・ダメージ等の計算式、改造段階・費用および戦闘上の依存処理を整合的に移植する。数値の単純置換で済ませない。SFC原実装の不具合を無条件に複製せず、修正は根拠を確認して個別判断する。
- **反撃選択の例外:** 本人1792322477.214209の決定でPS1の戦闘ごとの手動選択を維持する。SFC4方針への変更・方式切替案は採用しない。
- **武器改造の除外:** 味方・敵の武器改造を採用しない。購入メニューだけでなく、改造値の加算、費用、表示、読み出し、セーブデータの扱いなど関連経路を整合させる。機体改造そのものは除外しない。
- **導入テロップ:** ナレーションを除外し、既存の全文スキップを維持したままR1で文字送りを早送りする。
- **会話画面:** F風の会話枠を適用し、既存の顔・台詞と画面遷移を保つ。
- **各話タイトル:** 独立タイトル画面と専用読み上げを除外し、日本語題字をマップ上に表示する。不要な英語表示・短い暗転を抑え、読込の重複を減らす。
- **戦闘演出:** □の単押しで、その戦闘のアニメーションだけを省略する。採用した戦闘計算、乱数、資源消費、結果確定、マップ復帰を省略操作が変えないことを検証する。

入力原本・既存セーブは変更せず保全する。既存セーブのLinux版での直接読込互換は未検証であり、別途判定する。根拠のない独自バランス変更や、後年作品の仕様の一括採用は行わない。

現行要件と検証順序: [Linuxネイティブ移植計画](requirements/LINUX_NATIVE_PORT.md) ／ [戦闘・育成の現行範囲](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md) ／ [仕様採否原則](requirements/RECONSTRUCTION_PRINCIPLES.md)。

**Linux x86-64の中間実測（2026-10-18）:** 最新UI統合版のCHD/BIN hash一致を確認し、psxrecompでゲーム本体をC→native実行ファイルへ変換。headless software GPUでタイトル、第1話操作、通常戦闘一巡・マップ復帰、ゲーム内中断セーブとcold起動からのコンティニューまで確認した。未変換RAM/segment aliasのinterpreter fallbackは残る。通常window・音声・実controller、全話、SFC仕様統合、□skip、aarch64/PortMaster実機は未検証。[実測と限界](analysis/linux-native/X86_RECOMPILE_20261018.md)

以下の既存研究の「native」はPS1実行環境内での限定検証を指す。今回のLinux実測とは区別する。

## 研究結果

### 1. 対象媒体と解析環境

- 提供媒体の内容から、第3次 **SLPS-02530**、F **SLPS-01727**、F完結編 **SLPS-01924** を識別した。3本のCHD内部整合性と起動EXE形式を確認したが、外部の既知良品との同一性は未検証。
- Ghidraによる静的解析、PCSX-Redux／OpenBIOSによる実行観測、Lua／GDBによる状態取得、ディスク読取・再構築の限定検証が成立した。PS1のload delayやGTEなどは静的な逆コンパイル結果だけで判断できず、実行側の照合が必要。

根拠: [PS1工具・媒体の検証結果](validation/ps1-tools/REPORT.md) ／ [再現・検証資料](validation/ps1-tools/INDEX.md)

### 2. UI・演出

- **導入テロップ:** 元の416 Bのcallback内で、ナレーション要求除外、R1保持中の最大2倍の内部更新、解除後の通常速度、START／○による既存全文スキップをnative実装した。変更媒体からの代表自然起動を確認。全5,495論理更新の表示順・正常終端を照合した。[結果](analysis/ps1-ui/opening-telop/native-fastforward/README.md)
- **F風会話枠:** 上下の代表会話枠を変更媒体から表示し、顔・文字と枠外の描画を限定照合した。導入テロップとの統合媒体は自然起動1回で会話終了まで到達。全画面・全話への適用は未確認。[統合結果](analysis/ps1-ui/integrated/opening-frames/REPORT_ja.md)
- **日本語の各話タイトル:** 第1話のマップ上への題字重畳、専用音声要求の除外、左上英語表示の非描画、短fade、索引cacheを一つの変更媒体へnative統合した。代表自然起動で1,603画像と主要状態7,656 B、配置25件、12件の展開結果277,353 Bを対照と照合した。全RAM・音声波形の完全一致を意味しない。[統合結果](analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)
- **読込の重複削減:** 先頭索引の再読込を抑えるA/B比較では、対象の暗転読込区間が **377→329 VSync（48 VSync、約12.7%減）**、CD要求が **14→11回**となった。後段の音待ち時間は変わらず、総再生時間や実機での同等の短縮を証明したものではない。[結果](analysis/ps1-ui/episode-title/index-cache-review/FINAL_REVIEW_ja.md)
- **確認動画:** 第1話の音声付き連続映像を検証し、コマ間隔の不均等を補正した全VSync収録も確認した。映像での確認は実機動作やsample単位の音声同値性の証明ではない。[映像検証](analysis/ps1-ui/episode-title/recording-correction/README.md)

これらは**対象ごとに成立した限定成果**であり、すべてのUI変更を単一の完成ゲームとして統合・検証したことを意味しない。

### 3. □による戦闘アニメーション省略

- 原PS1戦闘計算を使う代表反撃1往復で、**□単押しを一回だけ受理して演出を省略するhost依存の試作**が成立した。○通常 **2,379 VSync** に対し□省略 **986 VSync**。当該戦闘の8回の乱数呼出列、ダメージ・HP・EN、主要状態7,656 B、結果確定1回、マップへの復帰を限定照合した。
- 全RAMには31,263 Bの差があり、演出時間に由来する将来の乱数seed差も残る。全戦闘・全入力条件の同値性は未確認。
- **native常設実装は未成立。** 再配置媒体の起動診断は最初のマップ前の未確定読取りで安全停止し、nativeの通常／□戦闘比較には到達していない。

根拠: [□入力の限定runtime試作](analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md) ／ [native実行の到達範囲](analysis/ps1-ui/battle-skip/native-build/shifted-runtime/REPORT_ja.md)

### 4. SFC版とPS1版の戦闘仕様比較（移植要件の技術的根拠）

- 両版では、改造段階・費用・上昇量、成長データ、地形補正、命中・ダメージ計算、命中率から当否を確定する処理が異なる。**能力値の単純置換だけではSFC版の戦闘仕様を再現できない。** [比較結果](analysis/sfc-ps1-rules/REPORT.md)
- 固定GM／ハヤトの反撃1往復に限定した別診断媒体では、SFC由来の係数と実気力を用いた結果 **325／357** をPS1上のnative計算で得て、HP確定・弾数減算・マップ復帰まで確認した。ただし汎用移植ではなく、命中などの他の処理は元PS1のまま。[固定戦闘の結果](analysis/sfc-ps1-rules/integration/gm-native-diagnostic/README.md)
- 同診断の後に元PS1処理で追加1交戦した条件では、ゲーム内セーブ、別cold bootからのカードロード、マップ操作と保存値の一致を確認した。固定診断戦闘直後の状態をそのままセーブした試験ではない。[セーブ／ロード結果](analysis/sfc-ps1-rules/integration/gm-one-exchange-save-load/README.md)
- live能力値を汎用変換する案はhostテストと一部の搬入・起動境界を確認したが、native戦闘の計算・確定まで到達していない。監視のLua例外はゲーム本体の不具合とは確認されず、関連する実行試験は停止した。[到達範囲](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/observer-diagnosis-stop/README.md)

### 5. 既存検証の範囲と未実証事項

- 確認したPS1側native動作は指定の変更媒体・固定Redux／OpenBIOS・代表場面に限定される。**PS1実機、他のエミュレータ、全話・全画面・全戦闘の動作保証はない。**
- 原ゲームのROM・ディスクイメージ、BIOS、セーブ、非公開snapshotや抽出素材はリポジトリに含めない。保持するのは自作解析コード、検証データ、集約結果、照合用hash、研究報告である。



### 2026-10-18: 本人専用の私的利用

本人は「私が遊ぶだけ」「公開するつもりも無い」と明示した。現在の目標は本人が使うPortMaster形式の私的試作で、公開リリース・PortMaster公式収録・新規の第三者利用許諾は対象にしない。新規の起動・初回設定コードには第三者へのライセンスを付与しない。既存の第三者ソフトのライセンス・権利表示は保全する。正本リポジトリはprivateであることを確認済みで、公開設定は変更していない。

### 2026-10-21 v3 継続検証の現在地

撤退台詞の限定 callback/input 待ち契約を修正した隔離 v3（SHA256 `db34ab1f59a703b9f9a36b70871b64306bbceff038d333817f43f01a725dc298`）で、同入力の通常○/候補□の台詞後状態が選定した全 actor/raw/ammo/資源/結果で一致し、同 epoch の次□で commit 2 まで確認しました（run137/138、両 exit0）。一方、最初の zero から reload なしの run139 は GM 撤退を越えて commit 9 まで進んだものの、別の Getter 撃墜後処理で `return_depth` を安全側に拒否しました。敵 phase 全体・次 player MAP 完了は未達です。広域 guard 緩和は行わず exact call を次に診断します。詳しい source/テスト/比較/残境界は hp-pair-checkpoint/b9-continuation 配下（当該 README からの相対階層に従う）を参照。音は本人指定で後回し、最新 binary はローカルのみ、既存 Drive ZIP は旧版です。

### v4 第二撤退siteの限定修正

上記 v3 の Getter 撤退後 `return_depth` は、原 B9 呼出しの第二の固定siteに認証範囲が不足していたためでした。v4 は GM/Getter の2siteを初回認証で固定する有限leaseを追加し、相互差替えを拒否します。全 O2/UBSan/ASanで Binding15,974＋Machine69,830試験通過。run143 は元計算 lethal42/134→Getter台詞→元commit→次反応まで通過、exit0。ただし run141 の□はミス、run142 の○は撃墜という不一致を保持しています。同結果となった143/142の比較は後選択された条件付き結果であり、一般○□同等性やRNG無影響を意味しません。`hp-pair-checkpoint/b9-continuation-v4` に source・全試行・制約を保存。初期zeroから敵phase完了は下記run144で検証済みです。最新 binary はローカル、旧 Drive ZIP は変更していません。

### 観測した敵phaseを完走（run144）

v4で初期zeroからreloadなしに元commit11回、GM/Getterの撤退台詞と次□の受付を通過し、次player MAPへ帰還しました。画面ターン7、カーソル左右・機体コマンド・phaseメニュー・キャンセル後VM80010D03/depth0を確認。pool/metadata復元各4回、runtime/harness exit0、token_failure none。独立読取検証済み。最後の監査completed10を11と読み替えず、全phaseの通常○対照・全RNG・全campaign成功は未主張です。Getterは原計算でHP0となったため、このbranchから同じpairの2回目zeroは未検証。詳細は `V4_FULL_PHASE.json` とv4 README。ゲーム内中断保存/cold-Continueは下記で検証し、実機ARM64等は未検証、音は本人指定により後回しです。

### ゲーム内中断保存からcoldboot再開（run145/146）

専用空カードへ通常MAP「セーブ」を実行し、保存完了と正常終了後、そのカードだけを新processへ複製しました。PST読込みなしでタイトル「コンティニュー」からturn7のMAPへ復帰し、通常カーソル・phaseメニュー・取消を確認。資金/EXP/17機HP・EN・pilot/robot状態は一致。撤退済3機の弾数行は不一致を保持し、原saveの撤退行省略とload時zero初期化に整合すると源コードで確認しました。通常「ロード」の番号付き枠は空であり、今回の証拠は中断保存/Continueに限定します。両runtime/harness exit0、単一quit応答のbusyは別記。詳細はv4のV4_SAVE_COLD.json。最新binaryはlocal、旧Drive ZIP不変、ARM64/全campaign/第二zero/可聴音は未検証です。
