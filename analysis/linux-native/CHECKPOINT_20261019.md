# 停止時点と再開計画（2026-10-19）

## 評価結果を報告する地点（2026-10-19）

限定再開でv3の52ファイル保存・native buildと通常試験run005を実施した。Start後にlineage検査で停止し、通常1戦／次戦／戦闘後保存は未達。新しいbuild・ゲーム試験を追加せず、[残作業の規模と次の判断単位](sfc-remaining-scope-assessment-20261019/README.md)を報告する。停止時の未保存記録は経緯であり、v3保存はcommit e69ad8af355cecbf49c8d43c8a29cb2a1b415bccで解消済み。

## 限定再開：残作業の規模を判断する段階（2026-10-19）

本人 message1792398583.148779「では、残りの規模を判断できるところまで進めてくれるかな」により、停止後の凍結v3から限定再開する。通常操作のSFC戦闘1戦、次戦とsave／cold loadの整合、残る対応項目の棚卸しを目標とする。全残作業へ自動で拡大せず、判断材料をまとめた地点で報告する。以下の停止記録は当時の経緯として保持する。

## 本人の停止指示

本人 message1792397463.570979 は「きりがいいところで作業を止めてrepoを更新してほしい。止まったら今後の計画を教えてほしい」と指定した。現在の限定回帰・事前検査を閉じ、停止記録を保存して停止する。v3の52ファイルはローカルに凍結したが、GitHubへは未反映である。新しいnative build／ゲーム試験は開始しない。**本人の明示的な再開指示があるまで、自動確認を理由としても開発を再開しない。** 目標や未完成要件は保留として維持する。

## 成立済みと未完成

- UI統合版からLinux x86-64への再コンパイル、タイトル・第1話操作・代表戦闘・通常中断save／cold CONTINUEの基盤は確認済み。ARM64はQEMUで起動・限定戦闘を確認したが、物理携帯機の速度・表示・音声・padは未確認。未変換コードのinterpreter fallbackは残る。
- SFCの能力準備・成長・基本威力・当否／critical・乱数・結果所有権・保存ライフサイクルは独立部品と限定接続で検証してきた。通常プレイ全体への統合、全キャラ／武器／話数、射程・消費・UI・AI・武器改造除外の全面対応は未完成。
- 通常カード操作では、コピーした試験SYSカードのcold CONTINUEとSave、カード操作中にSFC ringを巻き戻さないことを限定確認済み。本人の任意セーブ全般の互換や、SFC統合後の連続戦闘と保存・再開は未検証。
- □は固定戦闘の部分短縮。最新の同一binary単回比較は3.6748→3.4607秒、追加の原consumer呼出20回／片側で、目標40回／両側は未達。主要結果・メニュー一致は確認したが全画面一致ではなく、全戦闘・実音声・携帯実機での省略完成とはしない。
- 既に作成したARM64のUI起動・操作試用版は、全面SFC調整や完成した□省略を搭載した完成版ではない。

## 最後の通常プレイ試験

[run004](sfc-production-ordinary-saber-native-run004/README.md)では、通常CONTINUE→ターン終了→GMの移動・待機→敵からの反撃prompt→手動ビームサーベル選択→反撃開始まで到達した。selected=1／start_pending=1の後にreceiptがdiscardされ、戦闘admissionでexit 86となった。SFC結果のpublication／completionは0。原入力と元カードは不変であり、通常1戦の完走成功とは扱わない。

先行run002はタイトル前に入力した試験運用の中断、run003は空行を処理できないdriverによる終了。いずれもrun004の実接続拒否と区別する。[driver訂正](sfc-ordinary-saber-driver-validation-v3/README.md)

## v3で閉じた修正範囲

scene indexと別mode値を混同した旧契約はv2で訂正した。さらに[元命令の有限分岐証拠](sfc-ordinary-saber-start-source-v3/README.md)により、Start後のあるbyte値を0だけへ限定していた過剰条件を発見した。元命令で同じreturnに合流する0,1,3,4,5,6,7だけへ対応し、別helperへ向かう2と範囲外は未対応のままにする。実際のraw returnとoperandを検査する。これがrun004の実原因だったとは、現ログだけでは断定しない。

v3は既存の失効検査結果を8種の固定理由へ分類し、起動後の最初のdiscard一回だけ表示する。新しいguest値・address・引数の採取や成功時ログを追加しない。snapshot不変条件を根拠なく緩めない。namespaceと出力path prefixを分離し、旧版を保全する。

## 凍結した検証結果と未実行範囲

- receipt v3（ローカル凍結、repo未反映）: 62,751 checksをO0・O2/NDEBUG・ASan/UBSanで通過。
- owner v3（ローカル凍結、repo未反映）: 12,025 checksを同3構成で通過。
- native接続ソース v3（ローカル凍結、repo未反映）: C ABI 345 checksを同3構成、builder 4 testsを通常／最適化Pythonで通過。verify-onlyも成功。
- driver v4は5 testsを通常／最適化Pythonで通過。v3 runtime schema/modeへ変更し、空行処理と受入れ条件を保持。
- 52ファイルのsource／検証／manifestを凍結した。17 TU compile・455 object reuse・472 linkは**次回buildの予定数**であり、このv3のnative実行ファイルはまだビルドしていない。v3を使う通常戦闘も未実行。
- 2026-10-19 08:15 UTC時点で担当のgame／build／test processは終了。新規buildや次のゲーム試験を開始せず、停止している。

## 保存保留と再開位置

v3一式のGitHub保存中、owner v3のderive_owner.pyについて停止時点保存の範囲を超えるとの審査拒否が発生したため、当該書込みを停止した。代替経路で同内容を送らず、52ファイル全体をmain未反映のままローカルで保全する。cleanup_guard.cpp／hppは旧版との名前空間のみの差分を確認後にblob保存が成功したが、tree／refに反映しておらずrepo完成保存とは数えない。

凍結manifest SHA-256:
- receipt: 0df9ce5e1d2f0ff3554eb0c067daa49827402d97fd737e0e5bae5482e561e0d4
- owner: 9f5d2eb2672a291a4690192a5e4b858919d9f2ed5391b34d0eb0e1c41a76b861
- runtime: 8f3aa9ebc8a60790c5e29724b02ea371a21c0c2285c096885e98d86b4f10c983

再開時はこの未保存状態を先に照合する。保存済みの元命令分岐証拠はcommit abd833b961afe9f408e6586cd52c71ddea40f07f、最後の実行失敗はd1980eec15357fccbd19cdc58e1f5f71f93c7b2cにある。

## 再開後の順序

1. 最新main、凍結manifest、原入力hash、既存process、空容量を確認する。archived binaryを必要とする場合は所定の復元とSHA一致を先に確認する。v3の事前検査結果を確認してからx86-64 nativeをビルドする。
2. 新しい試験rootとコピーしたカードで通常CONTINUEから同じ手動反撃を再現する。fixtureのrestoreでは代用しない。v4 driverと既存の通常操作列を使い、最初の目標を**通常操作からSFC所有結果の1戦を確定し、正常にマップへ戻ること**とする。失敗時は固定分類と元命令契約で切り分け、guard緩和や未対応経路への自動fallbackで成功扱いしない。
3. 成立した通常1戦を基礎に、同一Sessionで次戦へ進む所有権・結果公開の一回性・通常save／cold load・SFC乱数継続を検証する。現在の一戦限定を単に解除せず、新しい選択／receiptと消費済み状態の契約を明確にする。
4. 通常攻撃・反撃、回避／防御、撃破、消費、成長、特殊処理、UI／AI／保存を段階的に広げる。SFC準拠と武器改造全除外を全体へ接続し、PS1手動反撃という本人指定の例外を保つ。PS1固有要素にSFCの対応がない場合は値を創作しない。
5. □の残る待ちと両側consumerを、結果・乱数・commit・音声後片付けを保持して短縮する。成立したSFC接続と省略をARM64／PortMaster形式の本人試用版へ統合する。全端末事前検証で遅らせず、本人の試用で出た機種／CFW差を個別調整する。

原本、既存save、以前の検証結果を保全する。旧Reduxの停止試験は再開・代替しない。私的利用の範囲を維持し、ROM／BIOS／生成ゲームC／実行binary／save本体／画像はrepoに含めない。新たな第三者利用許諾を付与せず、既存noticeはその適用範囲を保持する。
