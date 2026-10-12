# 第1話・左上英語だけを消すRAM比較の独立監査

## 判定

限定範囲で合格。既存native版と同じ媒体を使い、group2のsprite13／22／24の幅・高さだけを0にした6バイトのRAM試作を確認した。左上の「Scenario: 1」「THE OMEN」が消え、右側の元の日本語、その登場・退場演出、180更新の待ち、後続配置と開始イベントを保っている。採用判断やnative媒体への反映は今回の対象外。

監査者はゲームを起動していない。producerの起動は合計2回。初回は表示確認後、監視条件が解放済みresourceにも適用されて10553Fで停止した。修正後の2回目は12284Fまで正常終了した。初回のソースと失敗記録は保持している。

## 画面の比較

- 全212標本を2 VSync間隔で既存nativeの同frameと直接比較した。今回はframeと記録stateが実際に一致していることも検査した。
- 差分の全包含矩形は半開区間 [8,5,320,51)。上64行以外の全pixelは全標本で完全一致。横方向に飛ぶ英語の残像があるため、静止位置の幅だけに比較対象を限定していない。
- 右側日本語の主表示領域 x160..319／y112..207 は全212標本で一致。さらに+132F以降の146標本は右半面の全高が完全一致し、上端を通る「暗雲」の縦残像も比較対象に入っている。
- +180Fの途中演出、+240／300／330Fの全文、+390Fの退場後を実画面で確認した。日本語の位置変更や再描画はしていない。
- タイトル前、復帰、開始eventのcall／return、map setup、最終の計7境界画像も全画面一致。先行共有用の初回+300F PNGは、正常終了した2回目の+300F captureと全画面pixel一致。
- map palette512バイト、title palette96バイトは全212標本で既存nativeと一致。

標本間のframe、もう一方のparity、実機上の秒数や主観的な読みやすさは未検証。

## 変更とresource寿命

65定義・910バイトのbefore／afterを独立比較し、差は指定した6バイトのみ。元の幅16／80／112と高さ24を0にし、他定義・palette値・日本語resourceは変更していない。2回の試行で同じbefore／afterを確認した。

自然ロードされたEXE payload全体とMAP_EFF全体は既存nativeおよび実ファイルと完全一致。現在の媒体・EXE・job・scenario・実行sourceのhashも実行時記録と照合した。PC/GPR変更、snapshot復元、外部EXE起動、媒体書換えはない。

初回の停止は、root FF10534F、元VM局所return10551Fの後にresource領域が再利用されたため。失敗時のgroup2はfirst=FFFF／count=0で、既存nativeのtitle-returnと同じ解放済み状態だった。修正版はroot動作中の全定義一致guardを残し、10553Fの解放markerを別eventとして記録した。単にguardを全部外したものではない。

## 同期・配置・event・音声

既存nativeの730件について、kind・frame・VM/job位置・signal・記録state・配置値などのsemantic fieldが一致した。追加はpatch、root終了、resource解放の監視event3件だけ。

- operand180、counter179、179回の減算を確認。10302Fから10482Fまで180 VSync。
- signal14→15→cleanup4→0→元VM復帰を維持。title return10562F。
- 生成16＋既存9件の配置slot・値・前値・VM引数が一致し、25件ともdelay-slot store後のcallee入口で実反映を検査。
- 開始event call10852F→return12272F、最初のmap setup12283F→次VSync12284Fで正常停止。hostの○override解除後、ゲーム側pressed／heldも0。
- 全48 sound commandの列と呼出元、BGM play／volume引数は既存nativeと一致。専用title voice commandは既存nativeと同じ0回。共有queue idle条件とvoice handler戻り値6001も保持。
- 導入event streamは全バイト一致。callback2387回、logical update2447回。
- title return／event call／event return／setup／最終の5地点で、unit・raw・stateの7,656バイトが完全一致。全RAMは一致せず、差は順に30／30／2／2／2バイト。

音声についてはcommand経路の検証まで。今回の確認動画は無音であり、波形・聴感の確認結果ではない。音付き録画は別作業の範囲。

## 検証と境界

独立auditは通常Python／-Oとも合格し、出力JSONはバイト一致。小規模synthetic試験10件も両方で合格した。想定外の定義変更、幅の消し残し、誤palette、日本語／map pixelの変更、counter欠落、待ち時間変更を拒否する。

1つの第1話RAM案・1入力schedule・計2起動の記録だけを対象とする。全話、skip／cancel全経路、save/load、実機互換性は保証しない。公開対象は自己作成source、限定facts、hash、reportのみ。媒体、RAM、画面、動画はprivateに保持し、repo／Driveには書き込んでいない。
