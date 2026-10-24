# v6実機追加報告の限定整理

3戦は表示・pool/metadata復元・元commit・outer完了を記録。後の7件の□拒否はphase8（完了済み次prompt待ち）/locked1/token_failure none。v5の表示前B9拒否とは異なり、未完了tokenの取消失敗ではない。

本人は武器選択中にも□、命中率を確認できる開始画面でも□を押したと説明。現logは共用入力関数からの拒否を出し、各行の画面を区別しない。7行すべてを戦闘開始・またはすべてを武器menuと分類しない。本人確認により実開始画面での問題は有効な不具合報告として扱う。

今回音声遅延の本人報告あり。284観測窓の終盤242–269でunderrun累計0→46425（実装は欠損出力sample数、約1.05秒相当）、fill17–64ms、補正−0.5%。callback/Presentとも51.3–59台/s、overflow不増。この回は供給不足と整合、前回overflow/noaudibledelay観察で否定しない。CPU/描画/Present/pacer区分は現logに無く、ハードウェア能力やbuffer目標を原因と断定しない。

実画像は文字が読める一方、武器menu枠/背景へMAPや緑帯が混線。nearest拡大ぼけの問題ではない。metadata leaseはpixelsをuploadせずread-only、palette shadow対象は保存範囲内、slot resolverもread-only。復元ログだけでVRAM/GPU正常を保証しない。既存fixtureで通常UIの同段階を最小対照する。

rawlog/画像/PSTはprivateのみ。Kai未着手。診断はguard/lock/原計算/速度/音程/nearest設定を変えず、原因が判明するまでは無条件unlockしない。

## ローカル対照

v28同binary・同入力の2戦で、元outcome/actor/資源/金/EXP/VMを保持した通常○対照を取得。skip後のweaponmenuは緑の縦列と背景欠け、通常○後は正常。結果scratchの差は保持。両exit0。画像/PSTはprivateに置き、同fixtureでのskip経路依存を確認したに留める。文字canvas/descriptor/paletteと対応VRAMは両者一致し、pool clip/scaleも一致する。続く限定primitive traceで、skip数字用の古いFT4形式が共有背景sprite領域に残り、後の元menu更新が形式・座標を再初期化しないまま再利用することを確認した。通常対照はspriteのままだが、異常側は古いquadが別texture pageを選び、後続背景も誤ったpageを読む。

最初に検討したwindow dirty bitは別のoverlay領域を初期化するため撤回した。実際の背景領域の元initializerを確認し、当該skip後・正規背景builder時だけ固定template部分を復旧する[v30修正](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-window-template-repair-v30/README.md)を実装した。新規同入力の2skip→武器menuで背景・枠が正常化し、全4領域のsprite形式/座標を確認。旧skipと全比較値一致、通常対照との差は表示scratchのみで、元結果・資源・commit/completed2を保持しexit0。これはローカル実行の修復確認であり、Android端末改善は未確認。異常quadは本来の小spriteより大きい描画範囲を持つため音声供給不足と共通の負荷原因になり得るが、端末上の因果や改善は未測定。音声アルゴリズムを推測で変更しない。

## 観測専用の準備

[入力診断v29](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-prompt-diagnostics-v29/README.md)は直近dispatchと□callback現在値を区別し、provenance/正規prompt/menu失敗条件を記録する。guard・lock・ゲーム状態は変更しない。4種類のplayer/enemy継続と途中menu□→正規prompt/releaseのfocused確認を含む。

低頻度の[4区分timing](native/PHASE_TIMING_CHECKS.json)を隔離実装・単独compileした。guest間のwall elapsed、software表示準備/upload、Present待ち、pacer待ちを分離し、CPU使用率や全wall100%とは扱わない。現v6にまだ統合しておらず、新APKも未生成。buffer増大・音程/速度変更・nearest変更は行わない。
