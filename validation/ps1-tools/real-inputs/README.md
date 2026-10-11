# 提供されたPS1ディスク3本の構造・整合性確認

検証日: 2026-10-11 UTC。分割ZIPを .001 → .002 → .003 → .004 の順で作業コピーへ連結し、ZIP CRCとCHD内部hashを確認しました。提供原本は変更していません。ゲームの実行や互換性調査は行っていません。

## 確認できた結果

### Dai-3-Ji Super Robot Taisen (JP)

- SYSTEM.CNFの起動対象: SLPS_025.30 → 製品番号 SLPS-02530
- ISO volume ID: SLPS_02530（起動対象の製品番号と一致）
- CHD v5: 347,355,189 bytes。Raw SHA1 / Overall SHA1の両検証PASS。
- トラック: 1: MODE2_RAW, 232,605 frames, pregap 0 frames; 2: AUDIO, 13,650 frames, pregap 150 frames
- 起動EXE: PS-X EXE magic有効、1,230,848 bytes、entry 0x80054274、load 0x80010000。宣言payload長とファイル長が整合。
- CHD SHA256: c874fbbfb73fe34e5b7a9a2d1a24d4bc0d52b8e84265f24cf0932ef0849bc019
- 起動EXE SHA256: c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7

### Super Robot Taisen F (JP)

- SYSTEM.CNFの起動対象: SLPS_017.27 → 製品番号 SLPS-01727
- ISO volume ID: SLPS_01727（起動対象の製品番号と一致）
- CHD v5: 327,228,438 bytes。Raw SHA1 / Overall SHA1の両検証PASS。
- トラック: 1: MODE2_RAW, 214,414 frames, pregap 0 frames; 2: AUDIO, 13,650 frames, pregap 150 frames
- 起動EXE: PS-X EXE magic有効、1,269,760 bytes、entry 0x800530e4、load 0x80010000。宣言payload長とファイル長が整合。
- CHD SHA256: 4ec1cda36f4ae69394ca8e6a54ac759737bc059dd4d3432524afdc7caeda2937
- 起動EXE SHA256: 8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d

### Super Robot Taisen F Kanketsuhen (JP)

- SYSTEM.CNFの起動対象: SLPS_019.24 → 製品番号 SLPS-01924
- ISO volume ID: SLPS_01924（起動対象の製品番号と一致）
- CHD v5: 340,291,923 bytes。Raw SHA1 / Overall SHA1の両検証PASS。
- トラック: 1: MODE2_RAW, 223,500 frames, pregap 0 frames; 2: AUDIO, 13,650 frames, pregap 150 frames
- 起動EXE: PS-X EXE magic有効、1,277,952 bytes、entry 0x80055998、load 0x80010000。宣言payload長とファイル長が整合。
- CHD SHA256: 64d755b4c39e3a1bc5263d335d87a00c9392adb69f77bd53be19c66364fac4ec
- 起動EXE SHA256: 94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc

## 同定の根拠と限界

- 機種はISOのPLAYSTATION識別子と起動ファイルのPS-X EXE headerで裏付けています。製品番号はファイル名だけの推測ではなく、SYSTEM.CNFが指定する起動対象とISO volume IDの一致によります。
- 上記タイトル名は提供素材のラベルです。単品版・Complete Box収録版などの発売形態や細かなrevisionは、製品番号と公式catalogの照合を別途行う必要があります。timestampや提供ファイル名だけでは断定していません。
- ZIP CRCとCHD内部hashの成功は提供コピー内の整合性確認です。外部の既知良品dumpとの一致や実ゲーム互換性を証明しません。
- 各分割片のbytes/SHA256、結合ZIPのSHA256、ZIP内CHDのCRC32、CHD内部SHA1、展開BINのSHA256、track/index構成、boot関連hashはdisc-inventory.jsonに記録しています。
- 公開候補にはゲーム・BIOS・EXEのbytes、SYSTEM.CNF全文、CUE全文、全directory一覧、Drive ID、private URL、個人の絶対パスを含めていません。

## 工具

- chdman 0.276（Debian公式mame-tools 0.276+dfsg.1-1+deb13u1）
- ISO9660 boot metadataはread-onlyの小さな自作readerで確認しました。
- 工具の公式配布元: https://packages.debian.org/trixie/mame-tools

## ローカル素材からの再検証

同梱の scripts/inspect_disc_boot.py はISO9660の限定readerです。scripts/validate_local_disc.py は取得済み4片を入力順で連結し、ZIP CRC、chdman info/verify、track構成、SYSTEM.CNF、起動EXEのheader/hashを再確認します。Driveなどの取得処理、認証情報、固定された個人パスは含みません。

実行例（パスは利用者のローカルファイルへ置き換えてください）:

```sh
PYTHONDONTWRITEBYTECODE=1 python scripts/validate_local_disc.py \
  --parts disc.zip.001 disc.zip.002 disc.zip.003 disc.zip.004 \
  --chdman /path/to/chdman \
  --output /path/to/new-private-workdir \
  --label supplied-disc
```

Python 3とchdmanが必要です。--outputは新規または空のディレクトリを指定してください。入力片は読取専用で扱い、既存出力は上書きしません。作業ディレクトリにはCHD・BIN・起動EXEなどの私的コピーができます。公開する場合は、その下のpublic/の内容だけを確認して使用してください。labelには個人情報を入れないでください。

このportable検証器は自作の2トラックfixtureで再実行し、ZIP CRC・CHD verify・boot EXE hash一致を確認済みです。
