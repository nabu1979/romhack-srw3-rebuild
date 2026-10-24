# カイ・シデンのLv1精神変更

PS1のゲームシステムと本人確認済みCHD skip版を維持し、カイのLv1「根性」をLv1「偵察」へ置き換える。別の精神・習得Lv・人物・能力・バランスは変更しない。元CHDと確認済み版を保持し、別版へ出力する。

## 元データとの対応

現UI版のname consumerと既検証文字コードからカイをpilot159として一意に同定し、master recordを共有する別pilotがないことを確認した。精神builder `800B43F4–800B4494` はrecord+0x17以降のID/条件2byte列を読み、条件100未満では「現在Lv >= 条件Lv」でIDを有効化する。表示consumer `8009A334–8009A3D8` は同IDをFC名前tokenへ接続する。原字体をprivateで限定目視し、根性=1／偵察=30を照合した。画像・原表はGitへ保存しない。

`patch.py` は既存prologue6更新版の正確なBOOT SHAを要求し、file offset `0x1A5F7`（RAM `80029DF7`、pilot159 record+0x1B）のIDだけ `01→1E` に変更する。隣接するLv条件 `01` と他の全byteを保持する。別版・二重適用・Lv改変等は拒否する。結果全SHAも固定照合する。

## 最小確認

```sh
python -B analysis/ps1-ui/kai-spirit/test_patch.py "$OWNED_ORIGINAL_UI_BOOT"
```

一箇所差分、同Lv、他byte一致、4種の異なる入力の拒否、原入力不変を確認した。これは原精神ID表示／習得の静的根拠とpatch確認であり、カイの実ゲームUIは本人確認待ち。

媒体は旧skip coreを変更せず、prologue変換後にこの1byte変換を行い、起動wrapperの対象BOOT SHA／CRCを新値で厳密再生成する。元heap・MAP_EFF・track・skipフックは維持する。新しい起動速度最適化をこの版へ同梱しない。配布物の完成・整合結果は別媒体集約に記録する。
