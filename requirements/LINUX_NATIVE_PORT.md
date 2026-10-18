# Linuxネイティブ版の要件と方式検証

## 成果物と優先順位

- **最終成果物:** PortMaster対応Linux携帯ゲーム機で、メニューから直接起動できる『第3次スーパーロボット大戦』調整版。複数端末・CFWを対象とし、aarch64を優先、32bit ARMは成立性を別途評価する。特定端末への対応は実測後に宣言する。
- **中間検証基盤:** Linux x86-64で再コンパイル・起動・ゲーム状態の照合を先行する。これを中止・破棄せず、携帯機版へ移すための開発基盤とする。x86-64のみの成功では最終完成としない。Windows版やPS1実機向け版は必須ではない。
- **原素材:** PS1単品版『第3次』（SLPS-02530）のゲーム実装・シナリオ・マップ・配置・演出を基盤とする。『F／F完結編』はUI・演出の比較対象。SFC版は戦闘・育成設計の正本。
- **ネイティブ動作の意味:** ゲーム本体のCPUコードをLinux向けに静的再コンパイルして実行する方式を第一候補とする。PS1のGPU・SPU・CD-ROM・DMA・GTE・BIOS等に相当する機能を互換ランタイムで扱うことは許容するが、既存の汎用PS1エミュレーターを起動するだけの成果物は目標に含めない。未変換コードのインタープリター実行が残る場合は、その範囲を測定・開示し、完全ネイティブ達成と呼ばない。
- **保全・配布:** 原ゲーム・BIOS・抽出アセット・個人セーブをrepoへ追加しない。原本と本人セーブを改変せず、変換済みプログラムの配布可否と必要なゲームデータの準備手順は権利条件を確認して判断する。

## 再コンパイル主対象（2026-10-18本人指定）

- Google Driveの既存非公開フォルダ [UI統合成果](https://drive.google.com/drive/folders/1mjj6F28widdM55wI1l_3lDpgJW2uImFR) にある `SRW3_UI_20261013.zip.001`〜`.004` を主入力とする。無改造版は比較・障害切り分け用の原本として保全する。
- 展開対象: `SRW3_UI_20261013.chd`、347,569,213 bytes、SHA-256 `f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97`。
- 復元UI統合BIN: 579,191,760 bytes、SHA-256 `fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f`。MODE2/2352＋AUDIOの2トラックと音声pregap 150 sectorsを保持する。
- 同フォルダのREADMEとSHA256SUMSに対して各分割、展開CHD、可能になった段階で復元BINを検証する。READMEの過去の検証記述と今回実測を区別する。
- このUI入力には導入テロップ改善、F風会話枠、マップ上日本語タイトル、指定英語表示・専用音声の除外、短fade・索引cacheが収録される。戦闘skip、SFC戦闘仕様、武器改造除外は未収録で、Linux側の後続実装対象。
- 最初の主要目標は、このUI統合入力からLinuxで第1話操作画面・戦闘・新規セーブ／cold起動ロードまで到達すること。原版の先行移植だけで代替しない。改造部分の変換不一致は原版との比較で切り分ける。

## ゲーム仕様

1. **PS1版で維持する部分:** 基本シナリオ、マップ、配置、イベント、会話、既存グラフィック・音楽を原則維持。Fシリーズのゲームルールへ置換しない。
2. **SFC版から採る部分:** パイロット・機体・武器能力、レベルと成長、地形適応、命中・当否、ダメージ、反撃方針、機体改造の項目・段数・費用・効果等、戦闘と育成の整合に必要な依存処理。精神・特殊能力、気力、乱数、資源消費・経験値・資金等も関連する範囲で検証する。単なる数表の移植では完了とみなさない。
3. **武器改造を除外:** 敵味方双方の武器改造について、メニュー／購入／費用／能力加算／予測／AI／表示／保存・読込などの経路から効果を取り除く。機体改造は別の機能として維持する。既存セーブ内の改造値に関する扱いは明示的な互換方針を決める。
4. **採否の考え方:** SFCのゲームデザインを再現し、原実装の不具合は忠実複製しない。不具合か設計上の挙動か根拠のないものを勝手に修正せず、[仕様採否原則](RECONSTRUCTION_PRINCIPLES.md)に従う。独自の難易度変更は自動採用しない。
5. **既定のUI・演出変更:** 導入テロップR1早送りと指定ナレーション除外、既存全文スキップ、F風会話枠、各話の日本語題字表示・余分な暗転と読込抑制、□単押しによる当該戦闘だけのアニメーション省略。[UIの詳細](UI_NOTES.md)を参照。
6. **状態と保存:** 各戦闘でのHP・EN・弾数・SP・気力・経験値・資金、乱数状態、イベント・ターン・マップ状態を意図せず変えない。計算・表示・commitの所有者を分離し、二重適用を防ぐ。既存セーブは保全し、Linuxでの読込・書込互換は独立して検証する。

### 2026-10-18の追加確定（本人 message1792319171.591119）

本人は、未確定だった射程等について「SFCのゲーム性を保持するなら、それらもSFC準拠にしないとね」と指定した。**武器の射程・EN/弾数・属性/使用制限、登場時レベル、移動・行動制約もSFC準拠を採用方針とする。** キャラクター/機体の能力・成長・地形適応、SFC基本武器威力、敵味方の武器改造全除外と合わせて整合させる。

PS1のシナリオ・マップ・配置を維持するため、PS1固有の登場人物/機体/武器や配置への対応がない場合は、近似値・削除・PS1値維持を勝手に選ばない。対応資料を調べ、具体的な差分と影響が残った場合だけ相談する。**SFC準拠の方針は決定済みであり、個々の対応・実装・検証が完了したという意味ではない。** 射程だけでなく最小/最大範囲、移動後可否、地形/属性条件、使用資格、消費と保存・表示・AIを照合する。

以下の履歴で「射程/移動/行動制約/初期levelを自動変更しない・未決」とした箇所は、この追加決定以前の状態として保持する。これらを現行方針の未決扱いへ戻さない。

## PortMaster向けの追加条件

- 配布はPortMaster形式の起動スクリプトとタイトルフォルダを基本とし、ゲームデータは同梱せず、初回の適法なデータ指定・配置程度で起動できるようにする。公開カタログへの登録は別判断で、形式対応だけから登録済みと呼ばない。
- 利用者にコンパイラや開発環境の構築を求めない。開発側で本体・既知overlayを事前ビルドする案を推奨するが、同梱TinyCC等による自動処理まで禁止した要件ではない。後者はaarch64対応、初回負荷、書込み場所、依存・ライセンスを実測して採否を判断する。
- 未変換経路は範囲・頻度・実機負荷を測り、interpreter fallbackを完全ネイティブ扱いしない。x86-64のoverlayバイナリ/cacheをARMへ流用せず、入力hash・CPU ABI・runtime/codegen版で分離する。
- 解像度・縦横比を保った表示、文字の判読性、描画API、メモリ容量、音声、CFWのSDL/ライブラリ差を検証する。Vulkanやdesktop OpenGLが常に使える前提を置かない。描画経路は実機で選定し、SDL2候補とsoftware描画の性能も評価する。
- 十字キー、決定・取消・START・肩ボタン、□単押しskip、アナログ付き／なしの端末を対象にする。ゲームパッドだけで新規開始から終了・保存まで完結でき、保持・連打・切断・再接続で誤入力しないことを確認する。
- 配布バイナリと書込み可能なセーブ・設定・cache・ゲームデータを分離し、通常更新でセーブ・設定を置換しない。失敗時の旧版復帰、設定移行、空容量不足、初回データ欠落・不一致を扱う。
- 実機受入れ表は端末・SoC・CPU ABI・CFW/版・画面・描画API・メモリ・入力・到達範囲を記録する。複数端末/CFWの代表条件を通るまで「PortMaster全対応」としない。32bit ARMはpointer/ABI、compiler、メモリ・性能・依存をaarch64と別に判定する。

## 方式候補と私的試作の選定

- [RetroPortingToolKit/psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp): PS1向け静的再コンパイル／Linux向けランタイムの第一調査候補。ディスクからロードするコード（overlay）と未変換コード、BIOS・GPU・SPU・CD・セーブへの対応を対象タイトルで評価する。
- [PS1Recomp/ps1-recomp](https://github.com/PS1Recomp/ps1-recomp): MIPS→C++、Linux向け実行環境、Ghidra連携の比較候補。対象タイトルの実行互換は未確認。
- 選定基準は、SLPS-02530での起動・マップ・戦闘・セーブの到達性、コード変換範囲、変更関数のフック容易性、再現性、ライセンス。外部プロジェクトのREADMEにある他作品の実績を『第3次』の動作証明としない。

## 段階的な成立判定

| 段階 | 検証対象 | 通過条件 |
|---|---|---|
| 0. 基盤評価 | 候補のLinuxビルド・ライセンス・変換対象・overlay/BIOS/音声/映像 | 自作または公開の試験入力でツール動作と制限を記録。実ゲーム成功とは区別 |
| 1. UI統合版の移植 | ハッシュを照合したSRW3_UI_20261013.chd／復元BIN・CUE | Linuxネイティブ候補でタイトル→第1話操作マップに到達し、既存UI改善、入力・描画・音声・代表戦闘と新規セーブ／cold起動ロードを確認 |
| 2. SFC仕様の独立照合 | 原SFC観測と既存fixture、能力・成長・機体改造・武器改造除外・戦闘式 | 同一条件の期待結果と境界、例外を明示し、採用仕様と原挙動の差を判定 |
| 3. 統合戦闘 | PS1側UI/演出とSFC仕様の計算・状態管理 | 代表攻撃／反撃で命中・ダメージ・資源更新・表示・確定が一回ずつ整合し、マップ復帰とセーブ／ロードが成立 |
| 4. UI・skip統合 | 導入テロップ、会話枠、各話タイトル、□省略 | 通常／省略で採用戦闘結果・副作用・乱数状態が不意に変化せず、特殊ケースと入力持越しを回帰確認 |
| 5. 動作範囲拡大 | 複数話・イベント・特殊戦闘・Linuxビルド | 到達範囲と未対応箇所を明示し、再現可能なビルドを確立 |
| 6. aarch64移植 | 本体・overlay・依存のARM向け事前buildとruntime | 正しいABIを確認し、実機で描画・音声・入力・第1話戦闘・save/loadを検証。利用者側の開発環境構築を不要にする |
| 7. PortMaster配布受入れ | 複数端末/CFW、画面/API/メモリ差、更新保持 | メニュー直接起動、初回データ設定、padのみの操作、更新後save/設定保持を代表機で検証。32bit ARMは別評価 |

**現状（2026-10-18）:** psxrecomp `53a057f548cd1f93f1b4d8300caaeded72f4160d` を私的試作の基盤として選定し、UI統合CHDと復元BINのSHA-256を照合した。x86-64 Debug/SDL2/software GPU/OpenBIOS構成でタイトル、第1話操作、代表攻撃・反撃、ゲーム内中断セーブ、新プロセスの「コンティニュー」復帰まで実行確認した。音声実聴・実コントローラー・全描画一致は未検証であり、段階1の全受入れ通過ではない。chapter-clear用「ロード」は今回の中断セーブとは別経路で未検証。native overlay cacheは未登録で、dirty RAM/overlayのinterpreter fallbackが残る。完全AOTとは呼ばない。

- 実行条件・入力hash・画面hash・fallback数値・未検証項目は[一巡検証](../analysis/linux-native/X86_RECOMPILE_20261018.md)に記録した。保存済みPS1参考画像との共通マップ外周は5bit RGBで一致したが、フレーム全体の原版A/B照合ではない。
- [SFC独立算術](../analysis/linux-native/sfc-core/README.md)を新規C++17で実装。保存済み観測21 core／74 finalと合成境界を用い、O0・O2・ASan/UBSan各2,692,072 checksを通した。これはprepared入力と歴史的ordinary-finalの参考計算で、ゲーム接続・RNG・能力準備・武器改造除外の完成ではない。未決の原挙動を製品方針へ自動採用しない。
- [□リクエストの独立状態機械](../analysis/linux-native/battle-skip-policy/README.md)は単押し・対象戦闘・入力持越し・一回消費を検証した。ゲーム内のアニメ省略経路は未接続。
- 次はLinux側の入力準備／結果所有権／省略境界の契約を確定し、通常と変更時の結果・副作用を対にして検証する。以前の安全停止したRedux/live adapterを再実行することで代替しない。
- aarch64版の本体・runtimeをリンクし、公式Debian QEMU user-mode上でcold起動→タイトル→中断セーブのコンティニュー→第1話操作を確認した。別のコピー済み開発savestateからの戦闘回帰では攻撃・反撃・次敵prompt復帰を確認し、GM900→564・敵800→474がx86版の観測値と一致した。[ARM cold continue](../analysis/linux-native/aarch64-cold-continue-validation.json)、[ARM戦闘](../analysis/linux-native/aarch64-battle-validation.json)。物理ARMでの速度・表示・音声・pad確認ではない。現在ELFはGLIBC_2.38を要求し、PortMaster配布ABIとして未成立。
- [PortMaster骨格](../analysis/linux-native/portmaster-package/README.md)は自作host mock34テストで初回設定・更新時save/settings/cache保持・archive検証・途中失敗後再適用を確認した。実ゲームbinaryは同梱せず、CHD選択だけの導入と実メニュー起動は未完成。更新はfile単位atomicで、全体transactionではない。
- [Linux caller契約](../analysis/linux-native/linux-caller-contract/README.md)で静的CPS引数・継続entry・2callerの前後条件を区別した。SFC計算・skipのゲーム接続は未完成。PortMaster実機、複数CFW、32bit ARM、ライセンス出典を含む配布受入れは未通過。

- [SFC入力の実データ連鎖](../analysis/linux-native/sfc-fixed-exchange/README.md)で、所有するSFC入力のSHA-256を照合して能力成長・機体値・base-only武器・準備算術を連結した。別途承認された新Linuxの一度限りの入力確認は完了し、その診断は除去した。
- [固定1戦のcore限定接続](../analysis/linux-native/sfc-core-trial/README.md)はopt-in試作としてx86-64とaarch64（QEMU user-mode）で同じ固定状態から攻撃・反撃・マップ復帰・次promptまで検証した。PS1側の命中・critical・最終補正・commitを保持した段階であり、全SFC戦闘仕様の完成ではない。既定buildへは有効化しない。

### 2026-10-18 11:00 UTC の追加検証

- [無改造版との起動描画比較](../analysis/linux-native/stock-render-comparison/REPORT.md): 別入力・別buildで原版とUI統合版が判読可能なタイトルへ到達。落ち着いたcopyright画面は320×230の73,600 RGB pixelsが一致した。途中の文字欠けは表示遷移と整合し、恒久的描画不具合とは確定しない。厳密なemulated-frame同期や全場面一致は未検証。
- [明示状態SFC当否・critical kernel](../analysis/linux-native/sfc-resolution-kernel/README.md)、[portable RNG codec](../analysis/linux-native/sfc-rng-wire/README.md)、[reset算術](../analysis/linux-native/sfc-seed-contract/CPP_IMPLEMENTATION.md)を独立C++で実装し、nativeおよびaarch64/QEMUで検証した。ゲーム本体へは未接続。既存PS1乱数を混在させてSFC準拠成功とは扱わない。
- [保存ライフサイクル](../analysis/linux-native/sfc-seed-contract/save-lifecycle.md): 調べた原SFCの通常slot／中断save payloadは乱数ring・pointerを含まず、そのload wrapperは現在bootの乱数列を保持する。普通のロードでslotごとのringへ巻き戻す設計を採らない。全機械savestate／rewindの正確復元とnext-boot seed永続化は別契約として[状態保存設計](../analysis/linux-native/sfc-state-persistence/README.md)に記録した。
- [SFC反撃設定](../analysis/linux-native/counter-policy-decision/README.md)は全体4方針で、静的起動経路の初期値は1「積極的にいけ!」。PS1の毎戦闘手動選択とのUI整合は本人へ確認中。手動選択の削除や製品既定の変更を先行しない。
- [特殊効果とscenario入力](../analysis/linux-native/sfc-special-defense/README.md)、[SFC所有結果のnative接続設計](../analysis/linux-native/sfc-owned-result-plan.md)で、先行PS1特殊処理より前の両方向一括admission、結果公開、失敗時混在禁止を具体化した。設計成立と実ゲーム接続成功は別であり、現時点の実行成果は上記core限定試作まで。

## 既存研究の引継ぎと停止条件

- [現行の戦闘範囲と研究履歴](../analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md)、[SFC/PS1ルール差分](../analysis/sfc-ps1-rules/REPORT.md)、[PS1 UI・演出索引](../analysis/ps1-ui/INDEX.md)、[既存PS1工具検証](../validation/ps1-tools/REPORT.md)を再利用する。
- 2026-10-13に一時的に外したSFC仕様・武器改造除外は、達成不能という技術的結論ではなく、その時点の作業範囲の縮小だった。**現行要件では復活**している。
- 以前のPS1媒体再配置での不明な読取り・環境側安全停止、および別試験の停止結果は解除されていない。今回はLinux向け方式の設計・評価という別の検討であり、停止した同一解析を別経路から再実行したり、既存の安全判定を回避したりしない。
- 各段階で事実、未確認、仮説、実装完了、採用判断を分ける。未成立の工程を「完成」と記録しない。
