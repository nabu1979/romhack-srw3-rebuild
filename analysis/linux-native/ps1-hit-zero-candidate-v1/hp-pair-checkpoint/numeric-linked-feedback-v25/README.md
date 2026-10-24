# linked miss／zeroのfeedback分離（v25）

2026-10-24。[v24](../numeric-recovery-v24/README.md) のno-link機能を保ったまま、認証済みreferenced recipientのordinary pairへmissとhit-zeroを加える。

## 表示位置とHP適用先を混同しない

- exact miss flags0/1＋damage0：原 `89/09` のhit gateがimpactを飛ばす。表示maskから除外し、両missは従来のmask0経路でDisplay／SE／metadataを開始しない。元postlude／commitは省略しない。
- exact hit flags2/3/6/7：damageは0以上かつcalc／final双方HP未満。正値はfinal recipientの数字／gaugeを表示する。
- hit-zero：原 `979A0..979A8` が元opponent actorをentryへ渡し、`65464` がactorからeffect座標を得る。従ってzero16BFをfinal HP recipientへ移動しない。feedback actor/rawは**original opponent**、HP適用recipientは引き続きfinalとして別保持する。zeroにはHP gauge／0数字を出さない。

原計算receipt、両selected slotのnonrecovery source条件、original／calc／final rowとrawのsnapshot、alias拒否、両対象HP正を維持する。referenced lethal／recovery／特殊／単側への拡大はしない。生結果・flags・HPを書換えない。

bridgeのSide生成だけをfeedback accessorへ接続する。既存Displayのside index／mask処理とzero SEの同receipt・一側一回proofは変更しない。v24 Display header／objectをそのまま共有し、bridgeだけ再compileする。

## 確認状況

- O2 focused host42件成功：片／両miss mask、linked zeroのoriginal位置とfinal recipient区別、正値final位置、両zero、消費row変異、source方向guard、未知分類拒否。
- host合成状態のみ。link／bit4／結果をゲームsaveへ書込んだ成功例ではない。
- **bridge1TUの隔離build完了、旧1301対象不変。新linked実ゲーム試験は未実施。** 元rootと音要求の再利用を、実描画・可聴音の確認と混同しない。
- 固定v17 ARM成果は変更しない。
