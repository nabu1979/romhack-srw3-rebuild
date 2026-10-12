# 第3次・第1話タイトルの描画資産境界

## 結論

最小の試作案は、元 main script `80010C77` の `81/12/96` だけを同長の相対分岐で飛ばし、マップ表示 bit0 を保持すること。元のタイトル glyph、話数・話名選択、位置・拡大率、子 job、完了同期は残す。F のフォントやデータを移植しない。

この調査は元 EXE と既存 run03/04/05 snapshot の読取だけ。改造後の動的合格を意味しない。単に map bit0 を保持した場合の描画順による覆い隠しは未実測であり、背景 loader を残しても必ず失敗するとは断定しない。独立背景のロード・有効化を明示的に外す方が今回の対象を限定できる。

## 独立背景は文字 job と別

- `81/12 → 800A578C` は file ID17 `EFFECT.BIN` の index151 を `80076CCC` でロードする。
- `800A5804` は VRAM source `(448,0,64 words,256 rows)` を destination `(704,256)` へ移す。
- `801579F8` を基点、stride `0x12C` とする screen slots 0/1 を有効化する。元 title snapshot では `(x,y,w,h)=(0,-8,256,240)` と `(256,-8,64,240)`。tpage `85/9B`、OT12、横320を占める。
- enable は byte `80157B23` / `80157C4F` の bit0。consumer `80075088` が毎描画時に検査する。glyph job の中にある全面塗りつぶしと誤認して子 job を削除しない。
- run03 は全36 slots 無効、run04 title は0/1だけ有効、run05 は再び全 slots 無効。復帰 `80/02/3F → 80086D70` の clear (`80086DFC`) は固定領域の enable flag を消す処理で、この背景 loader の生成物への必須 pointer dereference ではない。候補開始時に slots0/1 が無効であることを必須 gate とする。

## 元の文字・palette・座標を保持できる根拠

- 文字は resource group2 の65個の sprite 定義。選択・導入側の `81/0D`、`7B/02`、`7C/00` を背景 call と一緒に飛ばさない。
- consumer `8005C71C` は `80109850` を使って POLY_FT4（GP0 基本 code `2C`）を作り、texture/CLUT と必要な半透明 flags を設定する。新フォント描画の導入は不要。
- title atlas の tpage は `08..0B`：4bpp、VRAM x512..767、y0側。map の実描画 page は `801504BC/BE` の `1D/1C`：4bpp、x832/768、y256側。map page は描画末尾で設定されるもので、後置の復元 drawenv の page0 と混同しない。今回の glyph 領域と map 領域は重ならない。
- title の resource palette index は0..2。実 object には base256と263（残像側）があり、CLUT候補は y496、x0/16/32/112/128/144。map bank0..15は y480、x0..240。両者は別領域。
- `801C1ADD` 側の cleanup は `FA/02 → 80061C60 → 8005F954` の palette 補間。対象は index1000/1010/1020、各16色。`801C1BBC` の E0 copyも index1020、16色。局所書込の合計範囲は RAM `8019E000..8019E060`。map palette `8019C000..8019C200` を黒くする処理ではない。
- `70/46` / `70/47` は全体の fade 処理として別に存在し、C000側からE000側へ色を計算する。文字 cleanup の FA/02 と一括で除去しない。
- object flag bit4 が立つ位置は3-bit固定小数点、拡大率の等倍は `0x100`。title snapshot の対象 object は等倍。map overlay化だけのための座標・scale変更は不要。

## 試作時の必須観測

1. skip直前の overlay0/1 enable=0。title中も0、map bit0=1。
2. map palette `8019C000..8019C200` の title前・中・後の hash と、map画素の選択領域を比較する。正当な fade がある期間は別に記録する。
3. 元 title の話数・話名、文字の出現・消去、job完了・元VM復帰を確認する。
4. 固定 count/番地はこの原版・第1話に限る。別話、skip、save/loadへの一般化はしない。

## 既存 F の保持時間の小範囲比較

元 F の root job `801C18CB` は `B4`、180-update delay。`8005EF9C..EFB0` が `<BF` の命令を delay−1 として object+19 に保存し、`8005B578..B58C` が減算する。既存 run10 final（run08 f450と同一画素）では root `801862E8` の次PC=`801C18CC`、残りdelay=100。従って実際にこのholdへ到達した証拠がある。cleanup子jobの生成は `801C18CC`、run08 f601でsignal0待ちを抜ける。

第3次には既に `801C1AC5` の `66`（102 updates）がsignal14の前にある。音声を除いた後の signal14→cleanup の差だけを「文字が読める全時間」として扱わない。最小の保持時間調整候補は、この1-byte delayを180へ増やすこと（+78 updates）。ただし第3次の子glyphの登場演出と root delay は重なるため、Fと同じroot値にしても「完成文字の可読時間が厳密に同じ」とは証明できない。その主張には完成glyph境界の動的観測が不足している。frame/updateを実機秒へ換算しない。

## 180-update候補を元媒体へ保存する境界

`THIRD/MAP_EFF.BIN`（file ID22、ISO LBA232428、53,889B、SHA256 `cdd3edd8bf77dcc9f434c1ed4063081bfdf0a5b6ca928b1b4c288f1ff3fbd538`）を元 raw disc から読み、title snapshot の `801C0000..801CD281` と全53,889Bが一致することを確認した。差0。archive recordや圧縮再構築を経ない raw 全ファイルとの対応である。

`801C1AC5` はこのファイルの offset `0x1AC5`。102→180は1-byte・同長で保存できる。対象は sector LBA232431 の user payload offset709 (`0x2C5`)、raw disc offset `0x2095A6AD`。raw CDへ反映する際は、そのsectorのEDC/ECC再計算が必要。EXEの変更分と合わせた「論理payload9B」を、そのまま「raw disc全体の差9B」と呼ばない。

`81/1B/2 → 800A59E0` は file22をRAM `801C0000` へread queue登録する。`81/1B/0` はVRAM cache `(918,0,106 words,256 rows)` をStoreImageで同RAMへ戻す。そのため保存時にはRAMだけでなく元ファイルの対応byteを編集する必要がある。本調査自身は候補ファイル/discを作成・実行していない。

## 再現と公開境界

`inspect_render_assets.py --exe ORIGINAL_EXE --replay EXISTING_REPLAY_ROOT --output NEW_JSON`

`inspect_f_hold.py --exe ORIGINAL_F_EXE --snapshot EXISTING_RUN10_SNAPSHOT --events EXISTING_RUN08_EVENTS --output NEW_JSON`

`inspect_native_delay.py --disc ORIGINAL_RAW_BIN --inventory EXISTING_ISO_INVENTORY --exe ORIGINAL_EXE --snapshot EXISTING_RUN04_SNAPSHOT --output NEW_JSON`

通常と `python -O` で実入力解析を行い、同一出力を確認する。新 output path のみ許し、版 hash、snapshot code、consumer、geometry、palette span を明示 gate で検証する。原 gamebytes、RAM dump、画像、広範囲逆アセンブルは公開候補へ含めない。本 folder の公開候補は自作source・数値/hash evidence・本報告のみ。
