# 描画タスク初期化の限定修正結果

## 現在の結果
同じ制御入力を使ったHP10/HP11それぞれの通常○・候補□、計4実行（run108–111）が終了0。候補は **7ec44e1d7ed855e33d632b020eca3433f5f065a70dd61d988ba42c2514af50d1**。HP10は主0/反撃446、HP11は主1/反撃446、flags3/3を元計算が生成。□では0側の命中エフェクト、正側の数字とHPゲージを表示し、以前の縦のテクスチャ柱がない実合成画像を確認した。これは当該2入力・限定pairの結果であり、全描画/全シナリオへの一般化ではない。

## 原因と修正
開始前のinactiveタスクpoolに、以前の用途のbyte+31=117が残っていた。元renderer8005C7E0はこのsigned byteを縦クリップ量として使うため、高さ16のゲージの上端YとUVが117ずれた。run102のFT4実データはY211→110、V85→240（正常隣接Y94→110,V224→240）で、画像の柱と対応する。

候補のempty/exclusive lease開始時に、観測済pool8018661C/count64だけを全2560bytes退避し、元8005EE90のbyte-transformを再現する。flags&0x200、scale256、+28/+30保持。他の値を一律に捏造する処理ではない。source/alias/owner/epoch/ptrcount、未使用行の全byte不変、foreign task拒否を維持し、全owned taskの退役とqueue空を確認した後だけ元snapshotへ完全復元する。side間の再初期化なし。結果/HP/資金/EXP/乱数/敵配置への修正なし。新allocation hookなし。

初版run104と診断run107は退役検査で安全側に停止した。元FF終端80061C0CはEE90後に+25=1を設定するため、初期化形だけを要求する検査は過剰だった。独立レビュー後、観測済owned-live→inactiveのときだけreset形またはreset+25=1形を認め、実rowをstableへ凍結するよう修正。handler60bytesとtableentryもpin。未使用/退役後の25変更は0↔1でも拒否し、2..255も拒否する。失敗試行は成功扱いしない。

## 検証
- 元resetとの全65536flag値・256bytepatternのbyte単位比較、+28/+30保持、clip117初期化/原値復元。
- alias、source/table変更、foreign active/inactive変更、未所有25=0→1、退役後25=1→0/2、epoch変更、外側canary、拒否時無書込み・成功時全pool復元。
- O2/UBSan/ASan+UBSanの全suite成功。旧admission716800ケース、pair拒否1746群、sound拒否708群も維持。独立postpatchレビュー済み。
- 元binary778f332a…、以前の候補61cc5545…、control.py5dd661bc…は変更なし。既存buildから3objectのみ差替えた別binary。
- run109：102ticks、pool復元1回、metadata復元1回、commit_complete最終1。zero音要求/元allocator通過1回。
- run111：166ticks、両側数字、pool復元1回、metadata復元1回、commit_complete最終1。zero音要求0回。
- 両□ともMAPへ戻り、その後の通常Right入力を実行して画像/状態を保存した。host秒数は負荷とcaptureで変動するため性能値にしない。

## 状態比較と残る制約
HP10の比較はactorsを含む全記録項目一致。HP11は **actors:false** を保持する。差はactor1の8019A22Bのみ通常0B/□09、既知の点滅bit差。HP/EN/level/EXP/kills/morale/robot/pilot/ammo、資金/集計/行動資源、flagsとdamageは一致。他のcampaign state・将来RNG・全ケース同等性は未証明。過去run098–101では両入力actors:falseだった事実も変更しない。

音声はダミー出力環境のため、元SE要求の経路・回数の証拠と実際に聞こえる音を区別する。lower open成功・可聴確認は未保証。既存背景描画全般の完全性も保証しない。候補は隔離試験段階で、productionへ昇格していない。

## 保存範囲
repoには自作source/tests・ハッシュ・限定比較JSON・本報告のみ。PST/RAM/ROM/assets/生成game C/binaryは含めない。Driveの既存ZIPは更新しておらず、最新sourceとは異なる過去checkpoint。

依頼済み比較画像は同じ `agent-work / SRW3_描画確認_20261021` に修正後3枚を追加、元PNGとの読戻しbyte一致確認済み。run109実composed frame002/014/020、非連続抽出・加工なし。以前の修正前画像を保持。
