# v6実機追加報告の限定整理

3戦は表示・pool/metadata復元・元commit・outer完了を記録。後の7件の□拒否はphase8（完了済み次prompt待ち）/locked1/token_failure none。v5の表示前B9拒否とは異なり、未完了tokenの取消失敗ではない。

本人は武器選択中にも□、命中率を確認できる開始画面でも□を押したと説明。現logは共用入力関数からの拒否を出し、各行の画面を区別しない。7行すべてを戦闘開始・またはすべてを武器menuと分類しない。本人確認により実開始画面での問題は有効な不具合報告として扱う。

今回音声遅延の本人報告あり。284観測窓の終盤242–269でunderrun累計0→46425（実装は欠損出力sample数、約1.05秒相当）、fill17–64ms、補正−0.5%。callback/Presentとも51.3–59台/s、overflow不増。この回は供給不足と整合、前回overflow/noaudibledelay観察で否定しない。CPU/描画/Present/pacer区分は現logに無く、ハードウェア能力やbuffer目標を原因と断定しない。

実画像は文字が読める一方、武器menu枠/背景へMAPや緑帯が混線。nearest拡大ぼけの問題ではない。metadata leaseはpixelsをuploadせずread-only、palette shadow対象は保存範囲内、slot resolverもread-only。復元ログだけでVRAM/GPU正常を保証しない。既存fixtureで通常UIの同段階を最小対照する。

rawlog/画像/PSTはprivateのみ。Kai未着手。診断はguard/lock/原計算/速度/音程/nearest設定を変えず、原因が判明するまでは無条件unlockしない。

## ローカル対照

v28同binary・同入力の2戦で、元outcome/actor/資源/金/EXP/VMを保持した通常○対照を取得。skip後のweaponmenuは緑の縦列と背景欠け、通常○後は正常。結果scratchの差は保持。両exit0。画像/PSTはprivateに置き、同fixtureでのskip経路依存を確認したに留める。原因となる描画stateは調査中で、修正済みとはしない。文字canvas/descriptor/paletteと対応VRAMは両者一致、pool clip/scaleも一致し、背景primitive/texture側を調べる。

## 観測専用の準備

[入力診断v29](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-prompt-diagnostics-v29/README.md)は直近dispatchと□callback現在値を区別し、provenance/正規prompt/menu失敗条件を記録する。guard・lock・ゲーム状態は変更しない。4種類のplayer/enemy継続と途中menu□→正規prompt/releaseのfocused確認を含む。

低頻度の[4区分timing](native/PHASE_TIMING_CHECKS.json)を隔離実装・単独compileした。guest間のwall elapsed、software表示準備/upload、Present待ち、pacer待ちを分離し、CPU使用率や全wall100%とは扱わない。現v6にまだ統合しておらず、新APKも未生成。buffer増大・音程/速度変更・nearest変更は行わない。
