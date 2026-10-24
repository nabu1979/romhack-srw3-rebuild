# Android 起動修正 v2

本人実測：v1 APKはインストール・対応CHD取込まで成功、プレイ操作で終了。今回の根因は端末ログ未取得で確定していない。

## 確認した欠陥と修正

- host mainがSDL所有argv[0]を一時std::string bufferへ上書きし、SDL_main終了後のSDL_freeと所有権が衝突。ローカルpointer vectorへ置換し、SDL元配列を保持。
- Java absolute pathとnative realpathの文字列一致を要求し、正当なAndroid private path別名を拒否し得た。canonical rootを使用。JNI準備を未catchのSDLMain.getArgumentsからSDL既存例外処理内のloadLibrariesへ移動。
- SDL2 USB receiverの非system actionにAPI33+ export flagを追加。元native側がJava例外をclearするため、この不適合単独を今回強制終了原因とはしていない。
- private起動logを最大1MiBに限定し、存在時だけ「起動ログを保存」で本人選択先へ出力。自動送信なし。abort/kill直前の未drain部分は失われ得るため、空logだけでnative未到達とは判定しない。

API35 Java compile、native2TU build/link、ABI/16KiB alignment、argv所有権とログ上限focused試験、署名/CRC/全asset一致を確認。Android実動での修正成功はまだ未確認。ゲーム計算・skip分類・CHD・セーブは変更なし。

versionCode2 / 0.2-android-v25-launchfix。同じ署名証明書なので通常の更新インストール対象。アンインストールせず更新する。旧v1を保存し、immutable companionsは全bytes不変なので既存CHD・セーブを保持する。

ファイル `SRW3_Android_v25_v2_launchfix_20261024.apk`、65,551,337 bytes、SHA256 `eea481a287f662240180ee39cb6ea96f9c53bb1a72906d11a8935524ac728b51`。初回Drive保存は承認確認で拒否・未実行。本人の明示承認後、同じprivate agent-workへ1回再試行して保存成功、全bytes再取得一致を確認。旧版は保持。

## CHDは別問題として扱う

既存chdman verifyはRaw/Overall SHA1とも成功。2track・ISO BOOT・PS-X EXE entryを確認し、runtime生成元EXEと一致。圧縮破損や実行ファイル欠落は見つからないが、一般PS1エミュレータ互換の実証ではない。SYSTEM.CNFのcdrom:後のbackslash2文字は互換候補に留まり、原版との比較資料がないため導入時期・原因を断定しない。CHDは変更していない。本人が一般PS1エミュレータでの起動は不要と指定したため、この調査は終了。Android起動修正だけを継続。

## 本人からの動作報告

2026-10-24、v2案内後に本人が「動作した。少し試してみる」と報告。Android起動成功の本人報告として記録する。原因を個別に切り分けた証明や、戦闘・パッド・保存/Continue・長時間安定性の確認完了へ拡張しない。追加実装・ビルド・試験は再開せず、次機能は停止したまま。
