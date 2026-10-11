# PS1 pilot level: 内部値とUIの数字表示

## 結論

**PS1単品版では、raw pilot+2 → effective pilot+2 → ステータスUIへ渡すlevel → 十進数字に±1の補正はない。** 内部値1は「1」、2は「2」と出力される。

今回は既存のdebug labelだけでなく、実ゲームUI consumerから数字formatter・glyph変換・UI出力bufferまで接続した。原routineによる12境界caseは全一致。画面全体の起動やlevelup処理は実行していない。

## 1. 原consumer

既存のcounter-policy成果で、raw/effectiveのdebug `level=%2d`、builder `800B3E90` のraw+2→effective+2無補正copy（load `800B3F30`、store `800B3F38`）を確認済み。

今回のUI側では2か所が同じ値を使う。

| UI function | levelを読む命令 | 数字表示call |
|---|---|---|
| 80098FCC | 800992E4: `[8013BD30]+2` をunsigned byteとして読む | 800992E8 → 80071C40 |
| 80099C9C | 80099FD0: 同上 | 80099FD4 → 80071C40 |

両方とも引数は `a0=0, a1=0, a2=effective_pilot.level`。前後の無補正load/call計6命令はbyte同一。第一UIの近傍 `8009936C–80099378` は同じpilot構造のIDをpilot-name token F100へ変換して既知の名前表示consumerへ渡すため、debug専用出力とは区別できる。

### ゲームUIの登録とラベル

初期化 `80087324..80087350` は上記2関数を `8015C640` のindex1/4へ登録する。dispatcher `8006B8E8..8006B910` がVM引数byteをindexにして呼ぶ。

両UIは `80071720` を通じtemplate1/8を描画対象に選ぶ。それぞれ `80035241` / `800354C6` へ自己相対解決され、`800352AA` / `80035503` に「レベル」ラベル（DB C8 DA）がある。読みは既存name-mappingで原fontを視認済みのレ/ベ/ルに基づく。今回、F8 placeholderの画面座標・順番までを完全decodeしたとは扱わない。

## 2. 数字になるまで

- `80071C40` のflags=0経路は、数値a2を変えず `8013BD6C` のformat `%ld` とともに `8010A820` へ渡す。
- decimal formatterは元値nから `q=floor(n/10)`、digit=`n-10q+0x30` を作る。0は「0」。数値を1増減する処理はない。
- `80072DDC` のstyle0はdigitを `(c-0x30)*1+0x30` へ変換するため恒等。
- `80072ACC` はdigit byteを `gp+1E4` が指すUI ringへコピーする。ここにあるpointerの+1は出力位置の更新で、levelの+1ではない。

[renderer-evidence.json](renderer-evidence.json) と [check_renderer.py](scripts/check_renderer.py) に原instruction/table gateを収録。十進変換とdigit mappingの自作モデルはunsigned byte全256値を照合した。これはCPU実測256件という意味ではない。

## 3. 原命令の限定実行

原UI consumerの6命令（`800992D8..800992EF`、もう一方の `80099FC4..80099FDB` とbyte同一）を私有fixtureの `80168004` へcopyし、原 `80071C40` 以下をそのまま実行した。

- 元sliceの1個のJALはsource/copyとも同じ上位segmentにあり、絶対target `80071C40` は変わらない。relative branchやPC相対data参照はない。
- 自作adapterはslice前にreturn addressをs7へ保存し、slice後にs7へ戻るだけ。原formatterはs7を保存・復元する。原JALのreturnはcopy直後のadapterへ帰る。
- 元payloadはbyte単位で不変。原formatter・decimal loop・glyph mapping・ring writerのpatch/stubはない。
- synthetic effective pilotの+2へ12値を設定。入力、guard、ring pointer、digit count、出力digitsを観測した。

値は0、1、2、9、10、49、50、98、99、100、254、255。**12/12でdigitsがその値の十進表記と一致**。0や100以上のcaseはbyte境界試験であり、ゲーム内での有効level範囲や到達可能性を主張しない。

初回成功は0.87秒、217716KiB。OpenBIOSと承認済Redux interpreterを使用。retail entry・画面全体・経験値・levelup処理・セーブは未実行/未使用。[保存結果](runtime/results/runtime.json) は [verify_runtime.py](scripts/verify_runtime.py) で独立再計算できる。

## 4. 比較への意味と限界

成長計算へ渡すPS1 levelと表示levelを合わせる際、ここに「表示だけ+1」という補正を追加する必要はない。既存のlevelを使った成長解析は、そのまま表示levelの数値として読める。

ただし今回新たに検証したのはUI数字consumer側。経験値からlevelを書き換える全経路、最大level、能力表示の丸め、実際のscreen layout/描画完了は対象外。SFCとの成長stepの差は各版の成長routine証拠と別に照合する。

## 再現・公開範囲

```sh
python scripts/check_renderer.py BOOT.EXE --output renderer-replay.json
python scripts/verify_runtime.py runtime/results
```

runtimeの3sourceを空のローカル作業folderへcopyし、所持する原EXEと既存承認済Reduxを使う。

```sh
python build_probe.py BOOT.EXE private
python run_probe.py --redux-root /path/to/approved/redux/squashfs-root
```

公開はpublication_manifest.jsonのallowlistのみ。自作source、少量の数値・住所・hash・結果を含む。抽出EXE、私有fixture、decompile、逆アセンブル全文、font/画像、emulatorの作業folderは含めない。原本と旧成果は変更しない。
