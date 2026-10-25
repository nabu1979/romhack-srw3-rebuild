# SRW3 — 8 MiB CHD単体版

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）のゲームシステムと既存UI改善を維持し、戦闘スキップを追加する非公開プロジェクトです。現在は**8 MiB RAM設定の対応DuckStationで動くCHD単体版**を作成しています。Android／PortMaster成果は保持し、今回のnative CHDは本人から想定どおり動作し、移動後skip・画像乱れ解消も正しく機能したとの報告を得ました。

## 目的と完成条件

現在の優先目標は、**□単押しで当該戦闘のアニメーションを省略し、正しい結果でMAPへ戻って次の操作・戦闘・保存を続けられること**です。表示を隠した長い待機だけを完成とはしません。元ゲームの計算、資源消費、報酬、結果確定を省略処理が変更・二重適用しないことを確認します。

- 今後の開発・配布対象は、8 MiB RAM設定の対応DuckStation向けCHD単体版とする。APK／PortMasterの開発・再配布は行わない。既存ソース・研究・成果物は履歴として保持し、削除しない。
- PS1のシナリオ・会話と戦闘ごとの手動反撃選択を維持する。
- **SFC戦闘・育成移植は全面中止。PS1のゲームシステム（武器改造・ニュータイプ等を含む）を維持する。** ゲーム内容の変更は既存演出の保持、戦闘skip、カイ・シデンLv1「根性」→「偵察」に限定する。加えて、承認済みの8 MiB画像・音楽source常駐による繰返し読込み削減を行う。カイの指定変更は実装・媒体整合確認済みで、起動CRC更新版へ同梱・配布済み（実UI未確認）。
- 新規開始直後の世界情勢説明テロップは、対象ナレーションの再生要求を除外し、R1保持中の文字送りを、従来の早送り（通常の2倍）の約3倍へ変更する。通常速度・本文・BGMは変更しない。既存のSTART／○による全文スキップと本文・BGMを保持する。各ステージのタイトルをMAP上に表示する。

要件正本：[現行改修要件](requirements/CURRENT_SCOPE.md)。旧Linux計画・SFC研究・採否原則は履歴として保持し、現在の工程にはしません。

## 現在地（2026-10-25）

**診断版の本人確認（2026-10-25）：** 音楽だけ元処理へ戻したCHDで「2ターン試した範囲ではすべて正常」との報告を得ました。この版を不変の比較基準として保持します。全ゲームの検証ではなく、追加音楽経路を問題範囲として絞る証拠であり、直接高RAM消費のどの境界が原因かは未確定です。次は承認済みの限定置換として、音楽の既知2読込入口で成功済みraw chunkだけを追加RAMへ保持し、再利用時も元の低RAM destinationへ戻します。元の全copy・SDK/SPU・音楽queue/再生処理は変更せず、直接高RAM参照/zero-copyは採用しません。新実装・実動・速度の成功はまだ未確認です。新Drive保存・削除は行いません。

**resident v2の回帰修正中：** 配布後、初回メーカーロゴから無音、1話の会話が進まない一方で背景は動くとの本人報告を受けました。成功確認済みskip版とKai＋CRC版は保持します。常駐版の正常CD読込完了と、後で再利用されるジョブslotの寿命を混同する欠陥をsourceで特定し、実完了時の成功記録を保持する局所修正を実装し、正常完了後のslot再利用でも曲headerを保持し、元音楽stageから再生open呼出・queue排出へ進む命令モデルを確認しました。v3 CHDの媒体整合確認と非公開Driveへの4分割保存・全byte再取得/再結合照合を完了しました。端末での発症順序・会話停止の原因まで確定したとはしません。原版と同じ起動待ち時間の調査は再開せず、新しく発生した音声回帰を対象にします。本人指定により全画面対応の方針を維持し、この局所欠陥を修正します。戦闘限定gateや新機能は追加しません。

**本人確認済みの版を固定：** CHD SHA `498e0a2e112c09813dcdbdab2f1d4d55516ece84f68886d5cca5d0154eafec8e` は「全て想定通り」、移動後の戦闘skipと画像乱れの除去が正しく動作したとの報告あり。全campaign／全分類／音声の個別検証へ一般化しません。旧CHD・4分割・sourceを保持し、カイ・シデンLv1「根性」→「偵察」の1byte変更を別版へ反映し、CHD整合確認まで完了しました。本人指定により単独uploadは行わず、起動CRCの同値高速化と合わせた更新CHDを生成し、同じ非公開Driveへ4分割保存・全byte再取得照合まで完了しました。新CHD SHA `2da43d1b8e6e724a281536e262d132774921f5fb81fb6d98c58093ce7207a71e`。実起動時間・カイ表示は未確認です。元CD/音声ready待ちは削除せず、APKは再buildしません。EXは今回並行着手しません。

**CHD単体版の実装・媒体生成／本人実動確認：** 元VMの計算→無演出分岐→撤退等の後処理→数字/HP表示→元結果確定を接続した32 KiBのMIPSコードを作成。起動wrapperが8 MiBの独立性を復元付きで検査し、通常RAMに読み込んでCRC確認後、CPUで拡張RAMへコピーしてフックを公開します。元heap・MAP_EFFは変更しません。標準2 MiBでは追加skipを有効にせず、通常ゲームへ戻ります。プロローグR1は最大2→6内部更新へ変更しました。最終CHDは347,573,626 bytes。`SRW3_CHD8M_skip_prologue6x_v2.zip.001`〜`.004`の4分割ZIPとして既存非公開Driveへ保存済み。4本の全byte再取得・結合ZIPのCRC・展開CHD hash一致まで確認しました。39sectorの限定差分・元BINへの逆復元一致・CHD verify・再抽出全byte一致を確認しました。モデル・静的確認と媒体整合確認は実ゲーム実行の代用ではありません。[CHD版の手順・対応範囲](analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)。

## 別系統の研究・固定成果

[Android／PortMaster研究索引](RESEARCH_RUNTIMES.md)に、既存のソース・再現手順・確認結果・未確認事項を分離して保持しています。これらは現在のCHD単体版の工程や追加配布対象ではありません。既存ディレクトリ・リンクは移動／削除しません。

## 現在の作業範囲・停止条件

PortMaster v25と既配布Android版を保持します。現在はCHD単体skip版の生成・保存を優先し、実動確認は本人が行います。Android v8を含むAPK／PortMasterの追加開発・再配布は行いません。カイの指定精神変更は[最小patchと媒体検証](analysis/ps1-ui/kai-spirit/README.md)を保存済み。起動CRC更新版へ同梱して配布済みで、単独uploadは行っていません。起動短縮はwrapper CRCの同値最適化に限定して実装・配布済みで、元ゲームのready待ちやPS1システムは変えません。EXはSRW3で本人による良好な実動結果が確認されてからであり、build完了だけでは開始しません。SFC移植とそのための全データ対応調査は中止です。PortMaster再調整・最終再検討は今後の工程に含めません。[現行要件](requirements/CURRENT_SCOPE.md)と[skip計画](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/COMPLETION_PLAN.md)を参照してください。

全campaign/全CFG/全端末の事前証明を新たな完成条件には追加せず、未対応時の元長アニメfallbackも全skip対応とは数えません。

本人がオリジナル版と比較し、起動から初回メーカーロゴまでの待ち時間も同じだったと確認したため、この待ち時間は完全に調査対象外とします。追加調査・計測版作成は行いません。配布済みKai＋CRC更新版は変更せず保持します。

汎用5 MiB cacheは孤立controllerとモデルを保存した段階で、統合・媒体buildを停止しました。先にユニット選択・曲切替・関連素材の原処理を確認し、既存reuseを維持したうえで、複数asset/曲の常駐管理を含む[8 MiB向け設計比較](analysis/ps1-ui/expanded-ram-cache/BATTLE_IO_REVIEW.md)を保存しました。正規化済み複数画像・複数曲sourceをMAP跨ぎで保持する方式を実装し、64 KiB coreへ統合しました。既知unit windowのP_ROBOT・P_FACE画像と通常音楽recordが対象です。5 MiB共有poolはtyped key・可変extent・使用中pin・LRUを持ち、画像のVRAM配置/packetと音楽のmutable bank header/SPU転送は元処理へ残します。合成A→B→Aで画像出力一致・再展開省略、音楽読込2回・sequence直接参照・失敗時未公開を確認しました。実ゲーム・DMA/SPU・体感速度は未確認です。[機体画像](analysis/ps1-ui/expanded-ram-cache/image-resident-native/README.md) ／ [顔画像](analysis/ps1-ui/expanded-ram-cache/face-resident-native/README.md) ／ [共有pool](analysis/ps1-ui/expanded-ram-cache/music-resident-native/shared_pool/README.md) ／ [音楽](analysis/ps1-ui/expanded-ram-cache/music-resident-native/README.md) ／ [64 KiB loader](analysis/ps1-ui/resident-chunk-loader/media/README.md)。新版CHD（347,580,350 bytes、SHA256 `67c46714b057f0307f12a3d23083d9c73573a6ed51d895d89e4826112abba9ea`）の限定差分・逆復元・verify・再抽出全byte一致を確認しました。顔の選択start/fallback0を区別した保持と、BGMの曲替/stop/resetの既知3close通知まで実装しました。対象の合成境界確認後、最終v2を非公開Driveへ4分割保存し、各part全byte再取得・ZIP CRC・展開CHD hash一致を確認しました。中間v1は配布していません。本人から音声・会話進行の回帰報告を受けたため、現在はその修正を優先しています。汎用rawcacheの先行統合には戻らず、配布済みCHDは変更しません。

## 読む順序・復元の入口

1. [現行要件](requirements/CURRENT_SCOPE.md)
2. [CHD skip実装・復元手順](analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)
3. [画像resident](analysis/ps1-ui/expanded-ram-cache/image-resident-native/README.md) → [共有pool](analysis/ps1-ui/expanded-ram-cache/music-resident-native/shared_pool/README.md) → [音楽resident](analysis/ps1-ui/expanded-ram-cache/music-resident-native/README.md)
4. [loader・媒体再現](analysis/ps1-ui/resident-chunk-loader/media/README.md)
5. [Android／PortMaster研究・旧復元索引](RESEARCH_RUNTIMES.md) ／ [さらに古い研究履歴](README_HISTORY_20261023.md)

復元には本人所有媒体が必要です。元入力・save・既存配布物を保持し、新版は隔離して作成します。

## 保存・運用上の境界

- repoは非公開。自作ソース・解析・集約検証結果・照合hashを保存する。ROM/CHD/BIN、BIOS、PST、カード、raw RAM、抽出素材、ゲーム由来生成C、private binary/ZIPは含めない。
- 新ソフト導入・権限変更・実機接続等は既存承認範囲を確認して扱う。Android SDK/NDKの規約同意・専用環境への取得は本人承認済み。固定PortMasterのコード・実行条件は変更しない。
- 過去の停止／再開指示は履歴資料として保持する。現作業は本人の2026-10-23の再開・整理・小まめな保存指示に従う。過去の「未確認」と後日の検証結果を混同しない。


修正版resident v3のCHDは347,580,558 bytes、SHA256 `f2f9a1cf85850c9c78caa5697ecc080c666ae5b447bc40d386e87a2f3dbf6d02`。sourceは`328e9e9a1b9fb6d3f8106e0b06df373a36aedd1e`。同じ非公開Driveへ4分割保存し、全byte再取得・結合ZIP CRC・展開CHD hash一致を確認しました。本人承認により、不具合resident v2のDrive分割ZIP 001〜004だけを完全削除し、削除後の不存在と新v3の存在/非公開を確認しました。以前の成功版・Kai＋CRC版・ローカルv2研究履歴は保持します。v3の実音声・会話進行の改善はまだ未確認です。ここで追加変更を停止し、本人の実動結果を待ちます。


**v3本人確認結果：** 最初のメーカーロゴ・タイトル・プロローグも無音との報告を受けました。正常読込後のjob再利用欠陥は修正したものの、今回の音声回帰を解消していません。全画面方針を維持しつつ、元の低RAM配置・copy・SDK/SPU契約との違いを調査します。実SDK bank parserの限定比較では全copyとheader-only copyの出力差は見つからず、原因未特定です。未証明の追加patchや機能拡張は行わず、音楽の直接高RAM消費を続ける実現性と、元consumer配置を保つ限定的な保持方式を比較します。追加最適化・削除は行わず、承認済みの単独診断版だけを保存します。

次は[音楽だけ元処理へ戻す診断版](analysis/ps1-ui/expanded-ram-cache/music-bypass-diagnostic/README.md)を隔離生成・媒体整合確認しました。v3の画像/shared/skip等を保持し、音楽の10patchだけを外して元読込/copy/SDK/SPUへ戻します。音が復帰するかで追加音楽経路とそれ以外を切り分けるための版で、最終最適化版ではありません。置換cacheは同時実装しません。


診断版CHD（347,580,486 bytes、SHA256 `f3eede3635a368cea15978498c06982fbd551a86a5e64be13d231b50dc2ff518`）を同じ非公開Driveへ4分割保存しました。全part再取得・再結合ZIP CRC・展開CHD hash一致を確認済みです。比較用v3四本の存在も再確認し、今回は既存版を削除していません。診断版は本人の2ターン確認で正常との報告を得ました。限定確認の範囲を維持して保持し、上記の元consumer配置を保つ置換へ進みます。


**音楽chunk保持の限定置換を実装：** [原低RAM配置を保つ音楽cache](analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/README.md)は、元2読込入口と成功通知の4wordだけを追加する31patch版です。元SDK/SPU・全copy・poll・close・callbackは診断版の原処理を維持します。成功済みchunkの同じsector丸上げ範囲を元dstへ戻し、CDqueue/SDK readがbusyなら通常readへ戻すため先行要求を追い越しません。missは各要求の絶対CD位置を元workerが再設定します。実caller/allocator/成功通知を含む合成命令モデルと独立狭reviewは通過しました。CHD媒体確認とlocal4分割・再結合確認を完了しました。新CHD SHA256 `203bb51dc3d37ec848a6fea5699d3cfaf661089dd01c6f4c8794136a2c75a8fe`、347,581,059 bytes。診断版からのISO変更はSKIP.BIN/WRAP.EXEだけで、BOOT・assets・extentは不変更です。CHD verify・全再抽出一致・逆復元・ZIP CRCを確認しました。同じ非公開Driveへ4分割保存し、全byte再取得・結合ZIP CRC・展開CHD hash一致を確認しました。正常だった診断版4本の存在・非公開も再確認し、削除は行っていません。実音声・会話・速度の改善は未確認です。ここで実装を停止し、本人の実動結果を待ちます。


**最新の本人報告／再表示回帰を調査中：** 戦闘画面でユニットのステータス画面を開くと、2度目以降に非常に遅くなり正しく表示されないとの報告を受けました。初回とresident hitの正規化・palette・VRAM転送・mutable context、共有poolとの境界を限定調査します。加えて敵フェーズ切替で停止したとの報告があり、戦闘シーンとその前後は試せていないとの明示あり。現在版の戦闘/前後を過去版のskip成功から合格扱いしません。音楽が正常との確認は得ておらず推定しません。診断版の2ターン正常報告は今回の全再表示経路の保証ではありません。既知版は保存し、原因に対応する最小是正のみ行います。新配布・削除・別最適化は行いません。


実素材各1件の原命令モデルでは今回の再表示異常を再現できませんでした。GPU/DrawSync/BIOS memcpy・実非同期処理は未実行です。推測修正ではなく、画像componentの9patchだけを原処理へ戻す単独比較recipeを作成しました。現在の音楽chunk4patchと依存allocator5observer、core全bytes、init、skip等は維持します。31→22patchの差分・全preimage・入力不変を確認。比較CHD（347,581,003 bytes、SHA256 `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`）の媒体整合確認を完了し、同じ非公開Driveへ4分割保存しました。全byte再取得・仮想再結合ZIP CRC・展開CHD hash一致を確認。元CHD・配布ZIP・sourceは保持し、承認済みの旧4版の一時再抽出BINだけを整理しました。Drive上の旧版は削除していません。比較版を症状解消済みとはせず、ここで追加実装を停止し本人の実動結果を待ちます。


**現在の本人確認基準：** 画像residentだけ原処理へ戻し音楽chunk保持を残したCHD SHA256 `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170` について、「確認した範囲では正常に動作した」との報告を得ました。この媒体/core/manifestを不変の現行基準として保持します。確認した個別場面・音声・速度・全campaignの成功は報告から推定しません。追加画像経路または他機能との相互作用を問題範囲として絞る証拠であり、精密な原因の確定ではありません。次は元lowRAM配置・decode・normalizer・drawを保持した画像raw読込cacheの実現性を提案として確認するだけで、新build/配布・normalized高RAM直接消費の再導入は行いません。

原低RAMの画像read/decode/normalize/drawを保つ[限定raw画像cache案](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/RAW_IMAGE_CACHE_PROPOSAL.md)を整理しました。既知robot/faceの2読込入口、成功後のoffset補正済みbytesだけを保持する提案です。再読込み削減の源上の機会はありますが、実速度は未測定で、実装前に元転送span/各buffer上限を確定する必要があります。現行正常版は変更せず、実装・build・配布は行っていません。
