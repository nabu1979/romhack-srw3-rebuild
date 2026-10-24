# Android v7: 武器メニュー描画修正と継続診断

## 変更

- skip数字描画の古いquad形式が共有背景sprite領域に残る不具合を修正。正規window生成時に、今回のskip後の対象bufferだけ固定形式・座標を元initializerと同じ値へ再構築する。色・UV・CLUT・OTリンク・VRAMは巻き戻さない。
- □再受付について、直近dispatchとボタンcallbackのprompt・menu・provenance条件を区別してログへ記録する。許可条件やlockを緩めない。
- 低頻度の処理時間をguest間wall、software表示準備/upload、Present待ち、pacer待ちに分けて記録する。全CPU使用率の測定ではない。

## 確認と限界

同入力・同元戦闘結果の2skip→武器menuで、旧版の緑帯/背景欠落が解消した。全4背景領域の4480packetが正常形式・座標、11actor等の比較値は旧skipと一致、通常対照とは表示scratchのみ異なる。元commit/completed各2・pool/metadata復元各2・正常終了を確認。これはx86での代表実行で、Android端末での確認ではない。

Android NDKの統合build・ELF/依存・16KiB alignment・同鍵署名・ZIP CRC・梱包内容照合を完了。v6からJava DEXと27 assetsは同一。CHD・セーブ・秘密鍵は含まない。nearest整数表示、音声アルゴリズム、ゲーム速度・計算は変更しない。

**途中の□再受付不能は未解消で診断を追加した段階。音声改善も未確認。** 異常quadの描画負荷が同時の音切れに関係する可能性はあるが、端末上で因果・改善を確認したとはしない。既に汚染済みのPSTを別timelineで直接loadする修復は対象外（アプリの通常カードContinueとは別）。カイ変更は未着手。

## 出力

`SRW3_Android_v25_v7_menu_repair_20261024.apk`、65,567,721 bytes。SHA256 `a9b744feff81669e13ea234ebb432aec86cfc994e30a12b0bbb88599767e27f7`。versionCode7、Android8/API26以上・arm64-v8a。同一署名の更新用APK。既存アプリをアンインストールするとアプリ専用saveが削除されるため、上書き更新する。

本人承認後、既存private agent-workへ旧版を残して保存した。Driveから全bytes再取得し、ローカルAPKと完全一致・SHA256一致・全37member CRC正常・既存非共有設定維持を確認。取得済みID/URLはprivate receiptにのみ保持する。

詳細：[v6所見](V6_FOLLOWUP.md) ／ [背景修復源・集約](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-window-template-repair-v30/README.md) ／ [統合build](native/BUILD_SUMMARY.json)。
