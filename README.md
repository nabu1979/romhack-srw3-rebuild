# romhack-srw3-rebuild

PS1単品版『第3次スーパーロボット大戦』を対象に、実装・確認済みのUI等の成果を保持し、戦闘関連の追加変更はアニメーションのスキップだけに絞る。完成物はPS1上で動くことを必須とする。

## 現在の対象（2026-10-13 範囲縮小）

本人指定: 「今実装済みのものに加えて、戦闘関連はスキップのみの変更とする。」（2026-10-13、Slack message 1791932227.511209）

- **保持する成果:** 導入テロップのナレーション除外・早送り・既存全文skip、会話枠、マップ上の日本語タイトル・読み上げ/英語除外・短fade、索引cache。各成果の限定検証範囲と未確認は[UI索引](analysis/ps1-ui/INDEX.md)を参照し、全話・全画面の完成とは扱わない。
- **戦闘関連の追加対象は□による演出skipのみ。** SFC能力値・計算式・成長等の移植は当面対象外とし、固定一戦診断、save/load、adapter等の成果は履歴として保持する。未実装の武器改造除外も現在の追加作業には含めない。過去の診断用戦闘変更を既存UI版へ採用済みとは扱わない。
- **skipの現在地:** 原PS1計算の代表反撃1往復で、外部スクリプト依存の□試作は成立した。[試作結果](analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md)はnative常設の完成ではない。native候補は最初のmap前に停止し、[続く解析の安全停止](analysis/ps1-ui/battle-skip/native-build/shifted-runtime/REPORT_ja.md)が残る。実装完了・再開可能とは主張しない。
- PS1のマップ・配置、入力原本、本人saveを保持する。skipで当該戦闘の計算・結果・状態確定を変えないことが要件であり、新しいバランス調整は行わない。
- 安全停止したTIM/parser/helper配置/native skip調査、実Redux wrapper試験、その依存実行を再試行・言換え・別経路で再開しない。最新scopeへの変更はこれらの停止解除ではない。

本人は「何をどこまでできるかを測ってる」「今作ってくれた部分だけでも満足」と述べた（同日 message 1791932306.656629）。完成の保証を置かず、できたこと・未確認・止まっていることを根拠で示す。今回は方針文書だけの更新で、新実装・新実行はない。

入口: [UI要件](requirements/UI_NOTES.md) / [現在の範囲と旧戦闘移植の扱い](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md) / [戦闘解析の保存索引](analysis/sfc-ps1-rules/INDEX.md) / [最新の監視試験停止](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/observer-diagnosis-stop/README.md)。原ROM/BIOS、private snapshot・詳細データ、実行環境一式はrepoに含めない。

## 以前の方針（履歴。現在の追加作業ではない）

このREADMEの以下すべての既往成果・旧作業予定（後続の同階層見出しを含む）は保存履歴として読む。旧記述の「現在」「次」「継続」や武器改造全除外は当時の文脈であり、上の最新scopeに優先せず、新たな実行指示にはならない。SFC設計再現と不具合複製を分ける[旧採否原則](requirements/RECONSTRUCTION_PRINCIPLES.md)も履歴として保持する。

### 目的

**2026-10-13更新: 再現するのはSFC版の戦闘・育成の設計であり、原実装の不具合の複製を目的としない。** 原挙動の回帰確認と、移植版への採用判断を分ける。明確な不具合・疑い・意図不明を根拠で区別し、曖昧でbalanceに影響する変更は無断補正しない。[現行の再構成原則と境界ケースの採否](requirements/RECONSTRUCTION_PRINCIPLES.md)を過去の「原挙動を保持」という記述より優先する。

目標は、後年のシステムや独自のバランス調整を追加した「現代化版」を作ることではない。

**現在の範囲は、PS1版のマップ・配置を変えず、戦闘に関わる能力値・計算式等をSFC版に基づいて移植すること（2026-10-11方針更新）。**

以前のSFCシナリオ・配置も含む全面的な再構成案から、対象を絞った。マップ・配置の移植作業は行わず、過去の比較結果は根拠として残す。PS1のマップ・配置が残るため、SFC版全体と同じ難易度・攻略体験になるとは保証しない。[最新の対象範囲・計算依存・未決点](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md)を参照する。

### 参照する作品

#### 第3次スーパーロボット大戦（SFC）

戦闘能力値・計算規則の設計基準。原実装の不具合まで複製する要件ではない。

- 戦闘に関わるゲームルール
- 戦闘システム
- ユニット・パイロットの性能
- 成長
- 資金・経験値
- 戦闘バランスに関わる能力・係数・処理順
- 当時の戦闘仕様に関わる制約

資金・経験値、成長・改造・精神等は計算依存として整理し、初期levelや改造段階など配置データ側の値との境界を明示する。全項目の移植仕様が確定したという意味ではない。

EX以降で追加されたシステムや、後年の作品を前提とした再調整を理由なく持ち込まない。

#### スーパーロボット大戦F / F完結編（PS1）

プレゼンテーション、UI/UX、操作感、画面構成などを検討する際の基準候補。

F/F完結編のシステム周辺の見せ方・操作感を比較基準とし、PS1単品版第3次との違いと、何がその差を生んでいるかを解析する。

Fをそのままゲームシステムの正本にするわけではない。

#### 第3次スーパーロボット大戦（PS1単品版）

再構成の中心となるベース候補。提供素材の内容から製品番号 **SLPS-02530** を確認している。

単品版をベースにする方針で、既存の第3次のシナリオ・マップ・公式実装とアセットを調べる。

主に以下を利用候補とする。

- 機体グラフィック
- キャラクターグラフィック
- 戦闘アニメーション
- ボイス
- エフェクト
- その他PS1向け公式アセット
- PS1上で実装済みの『第3次』シナリオ・マップ等

PS1版のマップ・配置は維持する。一方、戦闘能力値・計算式はSFC版を基準に対応させる。既存シナリオの変換・移植作業は今回の対象外。PS1版の戦闘ルールを無条件に採用する前提ではない。

Complete Boxは必要に応じた追加比較対象とし、現時点のベースや必須入力にはしない。単品版とのデータ同一性や差分は未検証。

### 基本方針

- 二次創作的な追加要素を目的としない。
- 戦闘能力値・計算式はSFC版『第3次』に基づき、PS1単品版のマップ・配置は変えない。
- 「便利だから」「後年の作品では一般的だから」という理由だけで新システムを追加しない。
- 独自の現代向けバランス調整は目的にしない。PS1のマップ・配置を維持した組合せの難易度は別途評価する。
- 単なるバランス改善より、SFC版の戦闘・育成構造を保つことを採否基準にする。PS1の追加要素を残すためにSFC側の報酬等を調整するのではなく、その追加要素の持込みを見直す。
- 武器改造は敵味方とも除外する。計算上の威力加算だけでなく、改造menu・費用支払い・関連表示も対象。機体改造とは区別し、武器改造維持のための報酬調整はしない（2026-10-11決定）。
- 戦闘の規則と数値はSFC版『第3次』の設計に基づく。原挙動の観測値と採用仕様は分け、不具合の忠実再現を目的にしない。配置が持つ初期条件や、戦闘外の仕様は未決点を分離する。
- F/F完結編のUI・演出は比較候補として残す。追加指定された冒頭テロップ・各話タイトル・枠・戦闘アニメ省略は下記要件に従い、F全体のUIを一括採用しない。
- 完成物がPS1上で動くことを必須とする。
- 実装方式は解析結果から決める。

既存配置・saveが持つ武器改造段階は、入力原本を破壊せず安全な互換処理を設計する。段階の効力と購入経路をなくすことが要件で、raw fieldの即時削除を要件にはしない。今回の独立adapter検証はbase武器威力を使い、ゲーム本体のmenu/支払い除去は未実装。

### 未決事項

**PS1単品版第3次を中心となるベース候補として調査を進める。**

PS1単品版のマップ・配置を維持した戦闘移植へ対象を絞った。既存処理の個別変更とSFC互換ロジックの接続は、粒度を比較する候補であり、詳細方式は未決。独立fixtureでSFC damage coreと既存HP表示/確定の限定接続を確認した。さらにSFC最終補正の原命令照合と自作MIPS候補、保存済み自然戦闘の能力入力追跡を進めた。後続では、固定1往復だけの診断媒体で能力由来計算から表示/HP・資源確定までをnative実行した。汎用能力adapterや通常配布用の常設実装は未完成。過去の別engine案は比較履歴として残すが、並行開発は行わない。

**完成物はPS1で動くことを必須とする（2026-10-11決定）。** PS1以外の実行環境を必須とする案は対象外。[最新の戦闘移植範囲](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md)を先に参照し、[方式比較の履歴](analysis/sfc-ps1-rules/integration/IMPLEMENTATION_COST_AND_GATES.md)とは区別する。

この方向性と、最終的なエンジン構成・移植方式の技術的成立は分ける。改造・成長構造・地形・戦闘計算・命中当否の一部差分は実データと限定実行で確認した。ゲーム全体の差分や移植工数は未検証。

以下はこれまで比較した基盤・素材候補の記録。現在進めるのは1のPS1単品版のマップ・配置を維持する戦闘移植であり、2・3を並行開発する方針ではない。

1. **PS1単品版『第3次』を基盤にする（第一候補）**
   - マップ・配置を維持し、既存の表示・演出と状態更新へSFC戦闘仕様を接続する条件を検証する。
   - キャラ・機体・武器、成長・改造・地形適応・精神等の計算依存を分ける。

2. **F/F完結編を基盤にする代替案**
   - FのUI・操作感・プレゼンテーションを基盤にできるかを検討する。
   - 第3次に必要なシナリオ、マップ、ユニット、アセットの移植条件を調べる。
   - 単品版ベースとの比較で必要性が認められた場合に検討する。

3. **その他の再構成方式**
   - PS1上で動作することを条件に、各作品の解析結果次第でより適切な構成が見つかれば検討する。

完成形の要件と、実装上どのROMを土台にするかは分離して考える。

## 最初の調査（履歴）

最初にPS1リバースエンジニアリングの工具を検証し、その後、以下の作品を比較解析する。

- SFC版『第3次スーパーロボット大戦』
- PS1版『スーパーロボット大戦F / F完結編』
- PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）

最初に明らかにする事項：

- SFC版第3次からPS1単品版第3次へのゲームルール変更
- パラメータ・計算式・成長・改造・精神コマンド等の差分
- シナリオ・マップ・配置の比較は過去成果として保持し、現在の移植作業からは除外する
- PS1単品版第3次とF/F完結編のUI、画面遷移、操作、SE、演出、テンポの差分
- PS1版アセットの構造と再利用可能性
- PS1単品版第3次ベースの実装コストと、必要に応じたFベース代替案との比較

現在はマップ・配置を維持した戦闘移植に絞り、計算依存と限定接続の結果から具体的な実装粒度を決める。

## Private working storage

GitHubに置かないゲームイメージや大容量・中間データは、Google Driveのプロジェクトフォルダ `romhack-srw3-rebuild` をprivate作業領域として使用する。

現在の最小構成：

```text
romhack-srw3-rebuild/
├─ game-images/
├─ extracted/
└─ agent-work/
```

- `game-images/`: 解析対象となるSFC/PS1ゲームイメージと、PS1解析用BIOSの保管場所。
- `extracted/`: ゲームイメージから抽出した音声・画像・実行ファイル・データ・dump等の保管場所。
- `agent-work/`: AIエージェントが解析・変換・比較・検証に使う一時作業領域。恒久的に残すべき解析結果・コード・仕様はGitHubへ戻す。

見た目の変更確認には比較画像を数点、動きには必要に応じた短い動画を優先する。ゲームイメージを毎回再包装せず、操作確認や統合の節目に渡す（2026-10-12本人指定）。画像確認はnative動作検証の代替ではない。今後の作業は冒頭の現行scopeと安全停止の扱いに従う。

### 分割されたPS1ゲームイメージ

接続ツールから大容量ファイルを扱えるようにするため、PS1ゲームイメージはCHDをZIP化したうえで約100 MiB単位に分割して `game-images/` に置く。

現在の対象：

- `Dai-3-Ji Super Robot Taisen (JP).zip.001` ～ `.004`
- `Super Robot Taisen F (JP).zip.001` ～ `.004`
- `Super Robot Taisen F Kanketsuhen (JP).zip.001` ～ `.004`

利用時は同一basenameの各partを番号順に結合して元のZIPを復元し、その後展開してCHDを取得する。分割partは原本そのものではなく、AIエージェントや接続ツールから扱うための搬送形式として扱う。

SFC版『第3次』は容量が小さいため通常のZIPのまま保管する。

必要になった時点で、生成物用 `generated/` や参考資料用 `reference/` を追加する。フォルダ構成は実際の運用に合わせて拡張し、不要な先行細分化はしない。

## 追加のUI要件

本人指定の4項目を [UI要件記録](requirements/UI_NOTES.md) にまとめた。

- 新規開始直後・第1話前の世界情勢説明: ナレーション除外、全文スキップ、文字送り早送り。本文/BGMを保つ。
- 各話タイトル: 独立画面/読み上げを除外し、ブリーフィング後のマップ上に表示する。左上英語block除外と短fadeは本人受入れ済みで、索引cacheとのnative統合を代表1遷移で確認した。F/SFC風中央日本語の別配置は採用しておらず、SFCの回転map登場は採用しない。本文・分岐・配置を保つ。
- 顔・会話枠: まずブリーフィングの枠をF準拠にし、可能な範囲で他画面にも適用。顔や台詞の変更ではない。
- 戦闘アニメ省略: 開始決定時の□を候補にし、既存機能との競合を確認する。計算・乱数・消費・報酬・eventの同値を保つ。

[限定比較の結果と再現入口](analysis/ps1-ui/INDEX.md)。既存テロップskip、両版第1話のタイトル順、枠map/tile/CLUTの差、代表反撃確認での□単押しを確認した。4機能の実装は未完了で、全話/全画面/全戦闘の互換性合格ではない。[冒頭テロップの最小runtime試作](analysis/ps1-ui/opening-telop/prototype-minimal/README.md)では、対象音声caseの6byte変更と既存skipを5対で確認した。STARTまたは○で既存全文skipが成立し、新しいskip処理は不要。表示state・BGM制御・終了処理・最初の第1話導入会話への復帰が一致した。続く[R1保持中の早送りruntime試作](analysis/ps1-ui/opening-telop/fastforward-prototype/README.md)は8run・5比較で、本文5ブロックの表示順、解除後の通常速度、START/○優先、正常終端を限定確認した。この段階はdebuggerによる最大2回更新の試作だった。後続の[開始テロップnative実装](analysis/ps1-ui/opening-telop/native-fastforward/README.md)では同じ境界を既存callback内416 bytesへ移し、5条件と変更discからの自然起動1本を確認した。R1保持で約2倍、解除で通常、START/○で全文skip。追加RAMなし、本文の全5,495更新の共通列と正常終端を照合済み。開始テロップのみの限定試作で、SFC戦闘・武器除外・他UIはこのimageへ未組込。実機・他emulator・全話・音響試聴は未確認。

[会話枠の共有・寿命・容量検査](analysis/ps1-ui/frames/lifetime-check/REPORT_ja.md)と[独立監査](analysis/ps1-ui/frames/lifetime-review/REPORT_ja.md)を追加した。同indexのtile置換は他の全70 resource entryへ影響し、共通paletteも通常転送される。[固定配置の容量検査](analysis/ps1-ui/frames/asset-capacity/REPORT_ja.md)では元atlas recordに417〜418 bytes収まらず、bank8以上には別map経路の制約がある。これらは常設配置案を絞る根拠で、全画面の枠移植完了を意味しない。

[会話枠の限定表示試作](analysis/ps1-ui/frames/runtime-prototype/REPORT_ja.md)では、1場面の上下F風枠・顔交代・close後120framesを確認した。[独立監査](analysis/ps1-ui/frames/runtime-review/REPORT_ja.md)は顔/文字/枠外差0と、全対象captureのF外周一致を検証した。これは条件付きRAM注入で、配布済みの冒頭テロップimageには未組込。[元UI領域の再配置案](analysis/ps1-ui/frames/repack-assessment/REPORT_ja.md)は元fontと非対象mapを保ち67bytes余るが、自然loader実行と全画面の所有関係は別検証とする。

[枠native限定試作](analysis/ps1-ui/frames/native-prototype/REPORT_ja.md)と[独立監査](analysis/ps1-ui/frames/native-review/REPORT_ja.md)では、再配置した媒体からRAM注入なしで自然起動し、代表上下会話close後120framesまで確認した。119標本画面がRAM試作と一致し、原版の顔・文字色画素も保持した。枠のみの別候補で、冒頭テロップとの統合・全画面・menu原版比較は未確認。

[導入テロップ＋F風会話枠の統合試遊候補](analysis/ps1-ui/integrated/opening-frames/REPORT_ja.md)を1回自然起動し、R1保持/解除・START優先・ナレーション除外から代表上下会話まで確認した。[独立監査](analysis/ps1-ui/integrated/opening-frames-review/REPORT_ja.md)でも会話以降111標本画面の一致を確認。各話タイトル・□戦闘skip・戦闘移植・武器改造除外はこの媒体へ未組込。全話/全画面/実機、CHD直接起動は未確認で、BIN起動とCHDからの全byte復元一致までの限定試遊版である。

[第1話タイトルのマップ重畳RAM試作](analysis/ps1-ui/episode-title/map-overlay-prototype/REPORT_ja.md)を原版と1回ずつ比較し、独立背景だけの省略、マップ描画維持、専用voice要求除外の8byte案を確認した。[独立監査](analysis/ps1-ui/episode-title/map-overlay-review/REPORT_ja.md)でも配置25件と開始event境界のstateを照合。これはsnapshotへの限定注入で、配布済み媒体への組込みではない。全文可視の標本は30frames離れた2点にあり、内部signalからcleanupまでの2framesを全文の可読時間と解釈しない。F原処理の180更新待ちを使う後続native候補の結果は次段落を参照する。

[各話タイトルのnative限定統合](analysis/ps1-ui/episode-title/native-map-overlay/REPORT_ja.md)と[独立監査](analysis/ps1-ui/episode-title/native-map-overlay-review/REPORT_ja.md)で、既存導入／F風枠版から9 payload bytesだけを変更し、第1話の自然起動1回を確認した。タイトルはmap上に表示し専用voice要求を除外、Fと同じ待ち値180を第3次consumerで実測。25配置・開始event・対象unit/stateを保ってmap setupまで進む。確認用の無音短動画と比較PNGを非公開Driveへ保存済み。全話・実機・Fと同じ可読時間・他parityの全frame検査は未確認で、今回はゲームimageを再納品していない。

2026-10-12の本人確認では、最初のmap重畳titleは英語表示を再検討することになった。この初案の時点ではタイトルの採用は未決だった。その後、左上の英語2行だけを除き、短fadeを改善した確認動画を本人が受け入れた。その後の日本語・待ち・状態接続の保全と同一媒体へのnative統合は、下記の限定1遷移で確認した。SFCの回転map表示は採用しない。

左上英語blockだけを除く[最小RAM比較](analysis/ps1-ui/episode-title/japanese-only-prototype/REPORT_ja.md)と[独立監査](analysis/ps1-ui/episode-title/japanese-only-review/REPORT_ja.md)で、日本語の位置・字体・180更新待ちを保った。英語3spriteの寸法6byteだけを変更し、212標本の英語帯外画素、既存semantic event、25配置・開始event・map復帰を照合した。初回は表示後の正規資産解放を監視guardが異常扱いして停止し、所有寿命に合わせた修正後1起動で正常終了した。計2起動であり、英語除去の常設媒体や全話の合格ではない。 確認用の実描画PNGを非公開Driveへ保存した。本人追加指定の音付き連続動画は別単位で収録し、先行無音映像を音声検証の根拠にはしない。

[実音付き連続確認](analysis/ps1-ui/episode-title/japanese-title-audio/REPORT_ja.md)を追加1起動で収録し、ブリーフィング会話から日本語title、map上の両軍unit表示まで約55秒を確認した。[読み取り監査](analysis/ps1-ui/episode-title/japanese-title-audio-review/REPORT_ja.md)では1643実captureのPTSと同一実行PCMを照合、映像54.93秒／音声54.92秒、内部cut・後付け音楽なし。完成動画を非公開Driveへ保存して全byteを読み戻した。英語除去は6byte RAM候補で常設未完、末尾は既存版同値のcamera移動中、実機遅延や全話の合格ではない。

[暗転計測](analysis/ps1-ui/episode-title/fade-timing/MEASUREMENT_ja.md)で全画面減光4回・完全黒3区間を確認し、[長黒の読取分類](analysis/ps1-ui/episode-title/black-wait-control/REPORT_ja.md)では同期読込・展開・描画準備を同定した。削れる固定待ちの根拠は得ていない。[短fade3箇所のRAM候補](analysis/ps1-ui/episode-title/fade-control/REPORT_ja.md)を追加1起動で試し、palette準備と配置・eventを保って再暗転を除いた。[独立監査](analysis/ps1-ui/episode-title/fade-control-review/REPORT_ja.md)と[実音動画監査](analysis/ps1-ui/episode-title/fade-video-review/REPORT_ja.md)を通過し、約55秒の確認動画を非公開Driveへ保存・全byte readbackした。初回ロードの黒約6.4秒は残る。本人は短fade改善を受け入れ、次に読込み待ちの改善検討を指定した。候補は常設未完で、45更新の短縮は後続入力待ちに吸収され、動画全体は短くなっていない。

[長loadの1回読取計測](analysis/ps1-ui/episode-title/load-boundary-capture/REPORT_ja.md)と[独立監査](analysis/ps1-ui/episode-title/load-boundary-review/REPORT_ja.md)で、黒に対応する377VSyncのVM区間は14read・93sector、decoder12回は観測guest cyclesの約3.1%と確認した。黒後の音待ち162VSync・120sectorは別集計。[技術候補比較](analysis/ps1-ui/episode-title/load-options/CANDIDATE_COMPARISON_ja.md)と[非同期索引の照合](analysis/ps1-ui/episode-title/load-options/ASYNC_INDEX_READS_ja.md)では、EFFECT189で取得する先頭索引sectorを179/180/181でも再取得すると判明。この読取計測時点では索引保持を次候補とし、保持先・寿命・失効条件とA/Bは未検証だった。この時点の原本/native/saveは不変、新RAM書込み0。後続の明示予約A/Bは別段落に示す。実機秒への外挿はしない。

[索引の寿命・既存owner調査](analysis/ps1-ui/episode-title/index-cache-lifetime/REPORT_ja.md)を受け、[64Bの明示予約と局所cache A/B](analysis/ps1-ui/episode-title/index-cache-prototype/REPORT_ja.md)を実施した。[独立照合](analysis/ps1-ui/episode-title/index-cache-review/FINAL_REVIEW_ja.md)でも、黒に対応するload区間は377→329VSync、CD要求14→11回・93→90sectorとなり、後段の音待ち162VSyncは同じだった。payload・12展開出力277,353B・BGM・VM順・25配置・4境界の主要状態7,656Bは一致。起動時の監視条件による停止2回も保持し、成功A/Bと合わせて計4起動。途中の入力位相差と全RAM675〜1,524Bの差は残り、未説明部分を安全とは認定しない。この段階はhost-script依存の限定成立だった。nativeの処理コスト・常設配置は後続結果を参照し、実機での短縮秒数は引き続き未確認。原媒体・本人saveは不変。

[残るRAM差の分類](analysis/ps1-ui/episode-title/index-cache-differences/REPORT_ja.md)では、全差分を保持したまま、主成分を消費済みGPU software queue、音声内部状態、clock、palette循環と同定した。未分類は0〜15Bだが、音声・stackの影響とrandom/frame由来値の下流用途も未解決であり、これを未解決全量や安全保証と扱わない。[native接続計画](analysis/ps1-ui/episode-title/index-cache-native-plan/REPORT_ja.md)はglobal tableを書かないlocal-pointer adapterと2KiB明示予約に絞った。400B一時carrierでは現在案が収まらず、EXEの1sector拡張とSYSTEM.CNFのみの再配置が次の検査候補。計画段階では媒体生成・native実行0、全scene保証なし。

### 英語除外・短fade・索引cacheを同一媒体へnative統合

同じ第1話への自然起動で、採用済みの日本語titleと短fadeを索引cacheと統合した。ホスト側の表示・cache書込みは0。従来のcache＋runtime表示を対照として、連続1,603/1,603観測画像（日本語titleの205枚を含む）と7境界の全画面RGB、VM/BGM順、25配置、4境界のゲーム状態7,656 B、12件277,353 Bの展開結果が一致した。英語15要素は1,503回の描画判定で描画0、通常終端まで通過した。

追加RAMは400 B、既存cacheの2,048 Bとheap終端を保持。媒体長・ISO配置は変えず、対照との差はEXE330 Bとjob命令2 B（修正済みEDC/ECCを含むraw5セクタ）。日本語titleの180更新を維持した。統合後も主な暗転読込329更新、観測窓491更新で、従来native cacheと同じ更新数。前段のcache有無A/Bで377→329更新（48更新、約12.7%減）を実測したが、統合でさらに48更新減った意味ではなく、実機秒数の保証でもない。

全RAMは一致せず、今回対照との差296〜635 Bを全て計数した。意図したcode/命令差に加え、heap5〜346 B・その他7〜10 Bの影響は未証明。実音声のPCMもsample完全同値・聴感同値を主張しない。実機・他話・reset/reload・helper内部IRQは未検証。原媒体/本人saveは不変で、配布用ゲームimageの再包装は行わない。

**2026-10-13 録画訂正:** 旧動画の10ms粒度PCM時刻による不均等なコマ間隔を確認。[新規の全VSync収録・実音声の訂正版](analysis/ps1-ui/episode-title/recording-correction/README.md)は原版／改造版の取得あり・なし4起動で負荷を比較し、3365／3205枚を欠落なく等間隔に表示した。音声速度は変更せず、約33msの短期同期残差と約1.5%のwall遅延は明示する。演出確認用で、実機性能の合格ではない。

訂正版の映像は2026-10-13に本人が「とても良い」と肯定した。演出・音楽・滑らかさの確認は受入れ済み。実機性能やsample-exact同期の保証とは分ける。

[統合実装・限定照合・動画検証](analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)、[前段cache単独A/Bと失敗経緯](analysis/ps1-ui/episode-title/index-cache-native/REPORT_ja.md)、[前段の全RAM差と限界](analysis/ps1-ui/episode-title/index-cache-native-differences/REPORT_ja.md)。repoには自作code・集約・hashのみを保存し、原binaryや詳細frame/call記録は含めない。

## リポジトリ上の扱い

市販ゲームのROM、ディスクイメージ、BIOS、その他権利者のゲームデータそのものはリポジトリに保存しない。解析結果、ツール、パッチ、ドキュメント等を管理対象とする。

## PS1ツール検証

自作の小さなPS-X EXE・ディスクで工具を検証し、提供された3本のディスクを読取専用で同定した。

- [検証の入口と再現手順](validation/ps1-tools/INDEX.md)
- [工具・実素材同定の結果と既知の制限](validation/ps1-tools/REPORT.md)
- [製品番号・原本hash・ディスク構成](validation/ps1-tools/real-inputs/README.md)

Ghidraによる静的整理、PCSX-Redux/OpenBIOSによる命令実行、GDBによる観測、disc工具による読取・再構築を分けて確かめる。擬似Cの出力だけをPS1の実行仕様として扱わず、load delay・GTE・ディスク再構築・デバッガのアドレス表現で見つかった差も記録する。

工具の成立確認は、単品版ベースでSFCのゲーム内容を再現できることや、移植工数まで証明するものではない。工具検証に続き、下記の限定的なゲームロジック比較を開始した。

## SFC版とPS1単品版のルール比較

実データの能力・成長・改造構造と、地形・戦闘core・命中当否の処理を追跡した。独立エミュレータによる小routine照合と、静的解析・自作modelを区別している。

- [現在の戦闘移植範囲・依存項目・未決点](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md)
- [戦闘能力入力の確定対応・技術未確認・次の有限作業](analysis/sfc-ps1-rules/integration/COMBAT_INPUT_WORKLIST.md)
- [アムロ／ガンダム／先頭3武器の入力資料](analysis/sfc-ps1-rules/integration/amuro-input/README.md): 保存済み64項目と10未確認・未決欄を出典付きで整理。新解析・ゲーム実行なし。
- [L8戦闘の純計算fixture](analysis/sfc-ps1-rules/integration/amuro-pure-fixture/README.md): 準備→core→最終補正、保存18 core/77最終ケースの再照合。新規host23 tests、原CPU/ゲーム実行なし。
- [HP表示と1回確定のshadow契約](analysis/sfc-ps1-rules/integration/shadow-handoff/README.md): 純計算結果から表示/HP確定を分離し、未知値・二重適用・古いstateを拒否。host33 tests、実PS1出力は未確認のため拒否。
- [アムロ／ガンダム／3武器の宇宙適応表](analysis/sfc-ps1-rules/integration/amuro-space-table/README.md): 正本の固定12値をread-only再抽出。SFC合成100%、PS1合成120%、選択武器は両版100%。旧人工L8の100入力と数値一致、host24 tests。自然環境・live接続は未確認。
- [3武器の分類role・使用資格・消費field](analysis/sfc-ps1-rules/integration/amuro-weapon-fields/README.md): 既知固定15値を確認。攻撃operandと環境参照先を区別し、資格/消費の未確定値はnull。host22 tests、次に必要な消費consumer調査を特定。
- [正EN武器の自然1往復](analysis/sfc-ps1-rules/ps1/positive-en-handoff/README.md): 冷凍ビームEN5の通常攻撃・反撃で175→170を1回、追加writer170→170、helper EN抑止を確認。commit1、6 store対一致、map復帰。先の撃墜runはHP監視未成立として分離。SFC採用・native接続は未完。
- [固定actorと資源writerのhost shadow契約](analysis/sfc-ps1-rules/integration/resource-shadow/README.md): 旧EN0/弾数8→7と、冷凍ビームEN5の観測2 profileを固定して表示・HP/資源確定を分離。対象違い・古い状態・二重確定・未知profileを拒否するhost-only契約。EN5の後続global選択は未観測で、初期選択だけを許可。native出力不可、原版の観測値は採用仕様と別。
- [自然戦闘のactor・slot・弾数/EN確定](analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md): GM/ハヤトの反撃1往復で弾数8→7を1回、EN同値store4回を確認。map復帰前のactor再利用を検出し、終了した戦闘の対象固定が必要。SFC資源移植の完了ではない。
- [PS1の3武器の弾数経路と統合判定](analysis/sfc-ps1-rules/integration/ps1-ammo-chain/README.md): 基本弾数0／10／5、装備groupの管理先、0拒否とbyte減算を確認。SFCとの差・helper EN抑止を固定し、HP-onlyの自然資源commitは未解禁。host26 tests。
- live ID/levelからSFC準備値を生成する[限定adapter](analysis/sfc-ps1-rules/integration/live-stat-adapter/README.md)は、2機体・2pilot・2武器の宇宙/L1〜4でhost比較が成立し、旧325/357を再現した。19 tests（通常/-O）、224算術条件・61拒否条件・5caller対象外500条件・全関数81条件を確認。ただしcode/data2336Bは元1652Bを684B超え、native起動・媒体生成は0。容量不成立はこの案の結果であり、移植一般の不可能性とは扱わない。

- 続く[分散guard＋係数LUT案](analysis/sfc-ps1-rules/integration/distributed-live-stat-adapter/README.md)は2328Bで、1652B枠を676B超えた。通常/-O各19 tests、whole-host797件（通常796＋raw変更の負対照1）、既知5caller fallback500件を確認。早期判定後にhelperがraw levelを変える負対照では古い判定が残り、callee-saveだけではメモリ不変を保証しない。将来のnative診断にはbuilder後再照合・不一致停止が必要。この案もnative/媒体生成0で、同じ圧縮はここで打ち切る。通常damage用code/dataの明示所有拡張は次の紙上検討事項で、容量・配置の成立は未証明。

- [明示所有・配置分割の紙上案](analysis/sfc-ps1-rules/integration/exe-ownership-plan/README.md)では、全2336 Bを現UI予約へ追加すると既知copyと1400 B重なることを確認した。guardと表だけを分離する紙上予算は元関数1540 B／外部820 B（予約832 B）。既知copyまで104 B残る算術条件で、他ownerの安全証明ではない。再assembly・5caller host比較を次の有限gateとし、媒体LBA依存未確認のためnative/媒体生成は保留。

- [配置分割の再assembly・host gate](analysis/sfc-ps1-rules/integration/split-live-stat-adapter/README.md)は、元関数1540/1652 B、外部guard/table820/832 Bで成立した。通常/-O各20 tests、全関数797件（SFC229/fallback568）、既知5caller対象外500件を確認。builder中のlevel2→5変更は今回はpost-builder guardで拒否し、元336へ戻る。RA/SP・helper順・全storeを保つ有限host結果で、owner寿命・搬入・媒体LBAは未成立。native/媒体生成0のまま保持する。

- [通常startup所有・disc搬入の有限確認](analysis/sfc-ps1-rules/integration/standalone-owner-plan/README.md)から、次は戦闘adapterだけの別診断媒体を優先する。元heap先頭832 Bの明示予約と既存BOOT+1sector／SYSTEM.CNFだけの移設契約を使い、Z_SMAPを動かさない。UI/cache統合版への追加は広い再配置が必要なため後続。新住所の再assembly・搬入・owner寿命は次gateで、今回新媒体/nativeは0。

- [単体live能力adapterのassembly・host gate](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/README.md)は元heap先頭8015D974へ移し、元関数1540/1652 B・外部820/832 B、新住所の797条件と325/357が成立した。起動copyは実寸76 B、208 words、FlushCache1回、SP/RA復元をhost照合。通常/-O各38 testsと原版transport再照合が合格。これはhost段階の記録で、当時は監視未実装・新媒体/native 0。後続の実行結果は次項へ。

- [単体媒体の搬入・監視・有限実行](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/native-gate/README.md)は、全媒体独立照合とowner/runner正負試験後に1回だけcoldboot。起動copy208語・FlushCache・clear・heap帰還、先頭3境界画像一致まで成立した。frame11876の未対応GPU→RAM DMAで停止し、戦闘actual/SFC/result/commitは全0。入力44件は固定計画の正確なprefix、原入力等79hash不変。予約領域の衝突を検出したわけではなく、一戦接続は未成立。再開せず公式GPU/DMA契約による実extent取得の計画へ進む。この記述は当時の停止段階。後続は次項を参照。

[GPU FIFO読取APIの最小追加と検証](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/gpu-readback-getter/README.md)では、公式同commitの3file・6行だけを追加し、元396・無変更control・getterで各26条件/旧6 API/installが一致した。getterは残量を消費せず取得でき、危険な範囲は開始命令前に停止。ゲーム再開0・媒体変更0の段階で、既存CH2監視の1枝への反映と同一coldboot一戦を次条件とする。
- [追加1交戦後の通常save/card load]( analysis/sfc-ps1-rules/integration/gm-one-exchange-save-load/README.md): 固定native診断の続きに元fallbackの1交戦（335/330、commit1）だけを通し、通常save→snapshotなしcold起動を起点にしたcard load→map cursor操作を確認。保存前後はGM HP240/EN80/弾数6、元敵443/96、追加敵470/94が一致。追加交戦後の実値であり、575/443のまま保存した試験ではない。単一processを無snapshotで通したという意味でもない。
- [GM診断後の通常保存への到達確認](analysis/sfc-ps1-rules/integration/gm-postbattle-save-load/README.md): 戦闘後snapshot/cardを保全して300 frames進めたところ、次の敵の反撃選択へ到達。新actual/commitは0、固定HP575/443・EN80/91・弾数7とcardsは不変。通常save/cold loadは未到達。当時の停止記録を保存成功には扱わない。その後、追加1交戦を元fallbackで通す限定継続は上記の続編で確認。
- [固定GM一往復のnative接続](analysis/sfc-ps1-rules/integration/gm-native-diagnostic/README.md): 別名媒体の新規起動から固定1往復を実行し、SFC由来係数×実気力で325/357を本体計算。表示HP900→575／800→443、元HP writer各1回・commit1回、EN91/80維持、弾数8→7一回とmap帰還を確認。外部結果注入なし。命中/予測等はPS1に残る配布不可の診断版で、汎用移植は未完了。戦闘後の通常保存は上記の追加1交戦後の続編を参照。
- [固定GM一往復の診断コード・静的/host gate](analysis/sfc-ps1-rules/integration/gm-diagnostic-gate/README.md): 元通常damage関数1652B内に1644B＋padding8Bで収まり、実差分1211B。39 testsと全関数host287件で、対象2方向は336→325／326→357、対象外285件は元値一致。元fallback・stack/helper契約を有限に照合。原版コピーの固定新規入力だけで試す配布不可の診断候補で、能力・地形等は観測側条件。当時未実施だったゲーム/native実行と実observer配線は上記の続編で確認。
- [GM一往復の接続入力](analysis/sfc-ps1-rules/integration/gm-native-inputs/README.md)と[通常damage内の最小設計](analysis/sfc-ps1-rules/integration/gm-native-design/README.md): 実弾数8→7とSFC局所規則を照合し、actual callerの固定2方向だけ能力由来係数＋実気力を計算する案を整理。命中/criticalは算術前に確定済み。予測・当否・資源writerは元PS1を維持する段階で、この時点では完成nativeコード・容量・ABIは未確認だった。後続の診断gateは上記を参照。14 host tests、ゲーム新実行なし。
- [通常一戦候補の入力・資格gate](analysis/sfc-ps1-rules/integration/run46-profile-gate/README.md)と[既存算術域の部品寸法](analysis/sfc-ps1-rules/integration/inplace-battle-gate/README.md): 冷凍ビームは同定したSFC対象区分と不適合で候補から除外。252/157は資格を省いた算術診断。既存core208B＋final116Bはguard等の前で324Bとなり、312B内の完成接続は未成立。GMの既存往復を条件付き次候補とし、PS1上の移植一般の不可能とは判定しない。新ゲーム実行なし。
- [自然SFC入力と冷凍ビーム対象拒否](analysis/sfc-ps1-rules/integration/freeze-natural-selection/README.md): 実list6枠・現在EN200・対象候補0→carry set→拒否bitを観測。stock/受動hookが同一出力。未行動PS1現在EN180と時点を合わせ、最大ENは未確定。戦闘実行/native接続なし。
- [冷凍ビームの対象候補判定](analysis/sfc-ps1-rules/integration/freeze-selection/README.md): callee0098C7の通常枝を限定同定。距離上限1と候補maskを静的確認。当時未観測だった自然SFC EN/list所属は上の続編で確認。原境界の採用・native接続は未確定。
- [第1話のマジンガーvariant・資格・防御EN条件](analysis/sfc-ps1-rules/integration/mazinger-scene-conditions/README.md): 初期配置はSFC機体36/甲児45/冷凍slot4と確認。両方向で既知防御EN20の必須bitは0。当時の資格確認は資源sliceとlocal gateまで。callee0098C7は上の続編で確認、自然入力は未観測。新起動/native接続なし。
- [同名マジンガーZ／冷凍ビームの基本EN接続](analysis/sfc-ps1-rules/integration/mazinger-base-en/README.md): SFC武器34・同名機体36/37の実装備から共通EN5を確認。PS1由来before175からEN-only host分岐で1回170。全般variant・自然総消費未確認、UNKNOWN/追加効果/二重適用を拒否、native未接続。
- [SFC防御EN20の発動・所有者・順序境界](analysis/sfc-ps1-rules/integration/sfc-en-surcharge/README.md): 命中後の条件付きdamage無効化と被攻撃側の追加20を同定。完全entryの条件付き5/25と人工21を区別。実script順・自然総消費は未確定、baseENと防御ENを混同しない。
- [SFC正EN武器1件の静的連鎖](analysis/sfc-ps1-rules/integration/sfc-positive-en/README.md): ハンドビームID323・基本EN5、実装備group8を確認。局所不足判定→OR準備→byte減算の条件付きfixture。PS1自然EN5例との幅・飽和差を比較し、自然全資格・追加消費順・採用仕様は未確定。
- [SFCの3武器の弾数・EN消費経路](analysis/sfc-ps1-rules/integration/sfc-resource-chain/README.md): サーベルは弾数groupで迂回、ライフル10／バルカン5を1減算。基本EN0と総消費を区別し、SFCの0飽和を確認。host27 tests、自然戦闘と全使用資格は未確認。
- [PS1武器EN寄与から現在ENへの経路](analysis/sfc-ps1-rules/integration/ps1-en-chain/README.md): record+0Dのu16→effective武器→descriptor加算→現在EN減算を確認。3武器のbase寄与は0、総消費/使用可否は未完成。host21 tests、原CPU実行なし。
- [方式候補・未決事項・判断に必要な比較の履歴](analysis/sfc-ps1-rules/integration/IMPLEMENTATION_COST_AND_GATES.md)
- [確認済みの差分と根拠](analysis/sfc-ps1-rules/REPORT.md)
- [解析コード・実行結果・再現入口](analysis/sfc-ps1-rules/INDEX.md)
- [ガンダム・アムロ・武器の対応と、反撃AI/改造flagの境界](analysis/sfc-ps1-rules/integration/NAME_AND_BOUNDARY_REPORT.md)
- [防御/回避の選択核と命中値の表現差](analysis/sfc-ps1-rules/integration/COMBAT_BOUNDARY_REPORT.md)
- [限定戦闘移植: SFC damage coreのPS1実行と共有consumer](analysis/sfc-ps1-rules/integration/combat-port/REPORT.md)
- [最終damageとlive能力変換: 原命令照合・MIPS候補・武器改造除外](analysis/sfc-ps1-rules/integration/combat-boundary/REPORT.md)
- [武器改造の除外境界と購入/VM復帰の限定実行](analysis/sfc-ps1-rules/integration/weapon-upgrade/REPORT.md)
- [通常戦闘1回の結果・表示・実HP handoff](analysis/sfc-ps1-rules/ps1/battle-handoff/REPORT.md)
- [第1場面の配置・event・ID参照と変換単位](analysis/sfc-ps1-rules/integration/FIRST_SCENARIO_REPORT.md)
- [第1話の自然起動・使い捨てcard保存復帰と状態寿命](analysis/sfc-ps1-rules/ps1/phase-trace/REPORT.md)

改造段階・費用・成長の表現・地形係数・整数丸め・当否制御に差があり、基本能力の数値を差し替えるだけではSFCの戦闘仕様を維持できない。同一IDによる機体対応や、PS1の仕様を正解とした変更は行っていない。ゲーム本体・BIOS・セーブを含めず、原本は変更していない。



### □戦闘省略: 最終反撃行へ一回入力を接続

[限定runtime試作](analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md)で、同じ反撃開始行の○は従来演出・変更書込み0、□単押しは一回だけ省略要求を受け、map帰還時に残留なしを確認した。○2,379更新／□986更新。8回の乱数呼出列、結果、HP/EN、主要状態7,656 B、音声管理36 B、原commit1回が一致した。持越し□保持と□＋上の各120更新は未受理で、計算・commit・変更書込み0だった。

4runのhost試作であり、native常設・player側prompt・特殊戦闘は未確認。全RAM差31,263 Bと既存時間由来の将来seed差は保持し、補正しない。[前段の処理境界とcall訂正](analysis/ps1-ui/battle-skip/boundary-prototype/REPORT_ja.md)、[原版の時間由来reseed](analysis/ps1-ui/battle-skip/random-contract/REPORT.md)を根拠とする。通常○の最終2 MiBは前段原版と一致し、□の前段candidateに対する追加差は入力repeat counter2 Bだけだった。全SPUや全戦闘の同値保証ではない。

### □skip native化: 再配置後の読取り診断で保留

[新配置媒体](analysis/ps1-ui/battle-skip/native-build/shifted-layout/public/README_ja.md)は原BOOT・素材を保ち、旧版との差3sectorで生成・監査した。[実行診断](analysis/ps1-ui/battle-skip/native-build/shifted-runtime/REPORT_ja.md)では、最初のmap前に背景画像列の次header候補とhelper先頭が一致し、原処理が4 B読もうとする地点で停止した。書込み衝突とは区別し、読取りの安全性・新配置の採用は未認定。101入力pinは不変。

残る戻り分岐・caller継続の解析が環境側の内容審査で中断したため、同解析と後続実行は保留。native通常／□戦闘比較は未成立で、未知Readを許可して先へ進めていない。完了済みsource・集約のみ保存した。約6.974 guest秒の起動増があるwrapperは製品搬入に不採用のまま。


## 2026-10-13: GPU読戻し対応後の連続起動検証

[限定再試行の記録](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/gpu-readback-replay/README.md)では、読取専用FIFO APIを使う監視へ更新し、前回停止したGPU→RAM転送を4回通過した。連続coldbootは第5境界・frame13,800で、右上34×22領域内264 pixelsの画像差により停止。領域外全画素と既知9状態範囲207,096 bytesは一致したが、live能力計算・戦闘確定には未到達。旧区間snapshot継続とのアニメ位相差に整合する推定であり、原因確定ではない。次の検査は当該境界だけの領域内差を記録し、領域外と9状態の一致を要求する計画。任意の画像差を許容せず、所有権・戦闘guardは維持する。


続く[第5境界だけの限定比較](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/bounded-visual-route/README.md)はframe13,800を通過したが、第6境界frame14,400で同じ右上領域内280 pixelsの差により停止した。両境界の既知9状態は一致し、戦闘は依然未到達。完全画像一致を算術実証の必須条件としていた検査を見直し、全画像差を記録しつつ、既存42境界の9状態一致と戦闘実行点の意味条件を必須にする一貫した次案へ進む。画像差が正常との認定やnative成功ではない。


[42境界の状態比較版](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/state-route-replay/README.md)は第4境界frame12,000で停止。画面一致・8範囲一致に対し、広いmain_pool採取範囲だけ60 bytesが異なった。戦闘は未到達。全領域一致を一戦の意味条件と同一視せず、広いpool/save bufferは観測し、既知のactor・能力・資源・制御と厳格な実行点へ検査目的を戻す。60 bytesの用途や全ゲーム安全は未確認のまま保持する。


[段階別field比較版](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/semantic-route-replay/README.md)は過去の画像・pool停止点を通過し、第13境界まで進んだ。frame20,744で自作owner監視の累積MDEC epoch2回上限により停止、戦闘は未到達。ゲーム不良・所有領域衝突の観測ではない。既知の2定数table/各128B uploadを毎回全条件で検査し、根拠のない累積上限だけを回数記録へ変える次の限定修正を行う。decode・未知転送を許可する変更ではない。



[累積MDEC上限の修正検証](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/mdec-epoch-replay/README.md)では既知2表の第3回初期化を通過したが、frame21,791でLua監視がstack overflowを返して停止した。第13境界まで・戦闘未到達。転送毎の全条件は維持し、原本等2,929対象hashは不変。停止RAM/registerの受動取得は成功したが、ログ1採番と最終summaryが欠けた不完全な記録として保持する。guest stack破損やゲーム不具合と認定せず、自作監視単体の長期イベント試験で原因を切り分ける。


[監視単体の限定切分けと安全停止](analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter/observer-diagnosis-stop/README.md)：自作イベント列30,000件はLua5.4/同build LuaJITで例外を再現せず、修正は未成立。続く実Redux内wrapper確認の担当が2026-10-13 18:21:01 UTCに内容審査で終了した。起動/結果は確認できず、同解析とこれに依存するlive adapter再試行を停止。既成結果と限界を保持し、別経路で同試験を再開しない。
