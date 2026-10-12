# 第3次・冒頭テロップ用 private 差分候補

このファイル群は、本人所有の固定原本から、検証対象の v3 試作 BIN を作るためのものです。
現時点では配布候補の準備段階で、ゲーム実行・正常 boot の合格や配布許可をこの package は主張しません。

## 必要な入力

- 元の `srw3.bin`：579191760 bytes
- 元 BIN の SHA-256：`e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7`
- 元の `srw3.cue`：SHA-256 `461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0`
- `srw3-native-telop-v3.patch.json`：9362 bytes、SHA-256 `bd979ea9e23cedea336f8f33375afa7271ab5b5f141f418888068aedbc3ab699`
- 既存の Python 3

ROM/BIN 全体、BIOS、save、元 CUE は同梱しません。差分 JSON は117個の昇順・非重複 span の新 byte 計893個だけです。旧 byte は含みません。JSONの改行・字下げも含め hash 固定なので、編集せず使用します。

## 適用

新しい出力フォルダーを指定してください。フォルダーの親だけをあらかじめ用意し、出力フォルダー自体は作成しません。

    python3 apply_patch.py --source-bin "/path/to/srw3.bin" --source-cue "/path/to/srw3.cue" --patch "srw3-native-telop-v3.patch.json" --output-dir "/path/to/fresh-output"

Windowsの既存Pythonでは、通常 `python3` の部分を `py -3` または `python` に読み替えます。script は追加の Python package や外部実行ファイルを使用しません。Windows実機での実行確認は行っていません。

成功時の出力は `srw3.bin`、`srw3.cue`、`application-receipt.json` です。CUEは元ファイルと byte 完全一致で、隣の `srw3.bin` を参照します。元ファイルは read-only で開き、前後の hash を照合します。

出力 BIN の SHA-256 は `9e0205243a6fc54beafe5a08969b74739d1bd82ee8b484de7b566532a2151a1d`、サイズは579191760 bytesです。適用済み BIN の再適用、逆適用、異なる原本、改変差分、長さ違い、重複・範囲外 span、既存出力、symlink/alias は拒否します。

途中のI/Oエラーで出力フォルダーが残る場合があります。成功した `application-receipt.json` がない出力は使用しないでください。再試行には別の新しい出力フォルダーを指定します。元ファイルの上書き・修復・自動削除は行いません。

## 検証と保管

実原本からこの差分を適用して、検証済み v3 BIN の579191760 bytes全体と完全一致を確認しました。元 BIN と CUE は不変です。13個の合成テストを通常実行と `-O` の両方で通過しています。

変更は既知の3sectorの限定payloadとEDC/ECCのみです。Track 1長232605frames、audio INDEX 00=232605、INDEX 01=232755、pregap/CDDAその他全byteを保持します。媒体のEDC/ECC・ISO抽出の検証は上位の媒体検証記録を参照します。

`private/` の生byte入りJSON・再生BIN・配布候補ZIPは、公開repo用allowlistとは別です。repo候補は自作script/tests/docsと数値hash証跡のみ。外部へのアップロードや配布は行っていません。先に完了した媒体packageの11fileは凍結保持しています。
