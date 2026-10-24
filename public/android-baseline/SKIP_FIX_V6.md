# Android v6 — 自軍側撤退処理の深さ認証修正

## 確認された原因

v5端末ログでは、初回skipは数字/HP表示・pool/metadata復元・元commit・outer完了まで成立。2回目も□受付・元計算・省略分岐受理まで成立したが、表示前のB9撤退callback認証で拒否された。その後の□受付不能は未完了tokenを安全側で保持した結果で、通常戦闘を挟むことが起点ではない。

失敗mask `4000c180` は敵側の絶対深さ/stack位置を前提にした検査だけを示す。実際は既知の自軍側profile（base1/call3）で、共有処理の戻り位置・原source認証は成立していた。元callback helperは現在のVM深さに対してpushするもので、敵側固定深さを要求しない。

## 修正

[限定v28契約](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-b9-relative-v28/README.md)で、自軍base1・敵軍base6だけを対象に、callback/台詞/pop/joinの位置をbase相対へ統一した。BindingとMachineの専用台詞roleを同じ条件に合わせる。命令span・owner/token・prefix・有限A/B段階・原commit一回性・未完了失敗時lockは保持する。任意深さの許可や無条件unlockは行わない。

同じfocused試験は旧v27で自軍A pushが失敗、新版で自軍/敵軍の有限鎖・重要な不正条件の拒否が成功。これはhost試験と端末ログに基づく修正であり、修正APKの端末成功確認ではない。

## 速度・音声と画像の別問題

v5の289観測窓ではvblank callback中央値59.955/s（最小57.845/s、起動時最大223.294/s）、通常software Present中央値59.919/s。Present未実行の窓を実画面0FPSとみなさない。音声underrunは全窓0。overflow増加は7窓で、開始2窓が累計の73%、終盤4窓は約60callback/Present毎秒を保ち音声device再列挙と近接した。因果・可聴障害は未確定。本人は今回音声の遅れを感じなかったと報告しており、今回速度・音声処理は変更しない。

ゲッターの攻撃選択画面の乱れは本人報告として保持するが、スクリーンショットなし・未再現。ログに該当画面のprimitive/VRAM状態はなく、pool/metadata復元成功だけで描画全体の正常性は証明できない。2回目の表示前B9拒否との同一原因を推測せず、今回は描画変更を行わない。受入れ済みnearest整数表示を保持する。

raw端末ログ・ゲーム入力はprivate保持、repoは自作sourceと集約のみ。カイの精神変更はskip不具合修正確認後で、まだ着手しない。

## 保存結果

v6署名APKの構造/署名/ABI/16KiB配置/CRCを確認し、承認済みprivate agent-workへ旧版を残して保存・全byte読戻し一致を確認した。元v5と27assets/Java DEXは同一、音声/画像処理も不変更。詳細hashはBUILD_STATUS.jsonに記録。端末上の修正成功は未確認であり、ゲッター選択画面の乱れを修正済みとはしない。
