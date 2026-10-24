# v4 — ゲームから初期画面へ戻る導線（APK生成・保存済み）

2026-10-24。本人はv2でAndroid起動と初期の□省略を確認した一方、途中の□受付不能・FPS低下と、初期画面へ戻れずF7案内だけがある問題を報告した。ログ保存を案内する前にゲームから初期画面へ戻る経路を確認しなかったのは、こちらの手順ミスだった。

## 変更範囲

- 未配布v3の限定再受付修正・nearest整数表示・ログ診断を引き継ぐ。□受付不能／FPS低下の解消は未確認。
- Androidのsystem Back／右上⋮でゲーム外メニューを開き、「再開」「初期画面へ戻る」「ログ保存」を扱う。ゲーム用仮想パッドは作らず、メニューだけタッチ可能とする。
- 初期画面へ戻る操作は未保存進行が失われることを確認する。これはゲーム内保存やsavestateの自動作成ではない。
- GameActivityを専用`:game`プロセスへ分離する。同一processでnative mainを再入させず、既存SDL終了経路（nativeSendQuit→ゲーム側shutdown／カードflush→通常exit）を使う。Launcher側は旧game processが残る間の再PlayとCHD置換を防ぐ。プロセス強制killは行わない。
- Androidのsavestateパネルは`F7 MENU`を`MENU`へ変更し、デスクトップ専用KEYS行を隠す。既存の方向・ロード・保存・戻るのパッド案内は残す。

## 現在の証拠と限界

nativeメニュー1TUのコンパイル・ELF監査、Java API35コンパイル、共有navigation gateの18確認が成功。v4署名APK（versionCode4、65,559,529 bytes）を生成し、署名・CRC・16KiB配置・専用processのmanifestを確認した。27件のassetsはv3と同一。本人承認後に旧版を保持してprivate agent-workへ保存し、全bytes再取得一致を確認した。端末での戻る→再Play成功は未確認。詳細は`BUILD_STATUS.json`。

既存nativeのカードflushは書込みを試みるが成功をUIへ返さないため、終了操作を保存成功保証とは説明しない。ゲーム内保存完了を待ち、未保存の進行は失われる。SDK/Javaのコンパイル成功は実ライフサイクル成功の代わりではない。

起動前のlibrary/JNIエラーでnative mainへ到達せず閉じた場合も、SDLのsuper.onDestroy（quit／join／nativeQuit）完了後に専用processを通常終了する実装とした。古いnative globalを再利用せず、cached processが再Play gateを閉じ続けることを避ける設計だが、この失敗経路を含む端末実動は未確認。ログは本人がSAFで保存する操作だけで外へ出し、自動送信しない。

今回の修正・必要確認・保存を完了して停止した。スキップ後の次改修やPortMaster再調整へ進まない。

保存ファイル名：`agent-work / SRW3_Android_v25_v4_menu_20261024.apk`。SHA256 `180a68c567d6543cd055db3e940ca4e9726569710fd125d0faa3c848b8a310ca`。署名はv2と同一で、更新インストール用。共有設定は変更していない。
