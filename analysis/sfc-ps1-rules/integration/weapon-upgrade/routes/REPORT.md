# 武器改造のmenu・支払い・段階更新・表示: 限定静的経路

2026-10-11。PS1単品第3次、SLPS02530。原EXE SHA-256は `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。ゲーム原本・ROM・save・RAMは変更していない。自作解析source、hash、住所、少量の命令anchor、選択数値のみを保存する。

## 結果

**武器専用の局所経路は同定できた。** 選択slot → 可否 → 表示が算出する費用cache → 資金比較 → 支払いと段階更新が、機体改造とは別のA9 subcommandで接続する。ただしトップmenuのラベル/ボタンからの自然到達、全caller、全save経路、実画面は検証していない。除外patchは作っていない。

特に `0x800A9ADC` の購入commitは、**自身では資金不足・上限を再確認せず、費用cacheを先に引き落とす。** menuだけ隠す、costを0にする、武器stage getterを0にする、という単独変更では購入と同期副作用を除外できない。

## 1. 機体とは分けられるdispatch境界

大VMのopcode `A9` は `0x8011DEAC` → `0x800A5D84`。ここで `0x8005290C` の48-entry tableをstackへコピーし、引数byteのsubcommandで呼ぶ。

|A9 subcommand|pointer slot|handler|用途|
|---|---|---|---|
|1B|80052978|800A99A0|menu listの選択結果を武器slotへ変換|
|1C|8005297C|800A9A08|威力・段階cap・特殊候補の可否|
|1D|80052980|800A9AA8|所持資金と費用cacheの比較|
|1E|80052984|800A9ADC|費用引落し・stage加算・関連rowへの同期|
|06|80052924|800A7E60|機体改造の支払い/commit。保持すべき負対照|
|07|80052928|800A868C|機体5項目の段階入力。保持すべき負対照|
|08|8005292C|800A8AA0|機体改造の資金判定。保持すべき負対照|

`gp=0x8013BCF0`。選択robot rowはgp+24D=`8013BF3D`、選択武器slotはgp+251=`8013BF41`。listのpage/行からlist entryを選び、そのu16>>1をslotとして保存するのがA99A0。これは武器IDそのものではない。

費用cache gp+244=`8013BF34` は他用途にも使われる。機体capはgp+24F=`8013BF3F`、武器capはgp+250=`8013BF40`。両capは同じstate flag68で5/10になる。**共通flag、GP領域、currency field、共通builderを一括で無効化してはいけない。**

## 2. 費用判定と支払い

武器cost pointer `80033D7C` → `80033E98`。武器record+8のlow nibbleをtypeにして、`base + 22*type + 2*current_stage` のu16を10倍する。増分tableの20-byte strideとは違い、**costは11個のu16、22-byte stride**。

選択数値はtype1だけ: stage0の次購入4,000、stage3の次購入8,000、stage9の次購入60,000、特殊entry10は90,000。これを全武器・常時購入可という意味にはしない。

通常表示 `800AE944` の `800AEC84` がgp+244へ費用を保存する。特殊表示 `800AED20` の `800AEDD0` はentry10の費用を同じcacheへ保存する。`800A9AA8` はstate pointer `[8013BD3C]` の `u16(+16) | u8(+18)<<16` とcacheをunsigned比較し、足りれば5001、不足なら5003を返す。

購入 `800A9ADC` は以下の順:

1. `800A9B4C` で所持金からcacheを引く。
2. `800A9B5C` / `800A9B64` でstate+16とstate+18へ保存。state+18のword上位24bitは保持する。資金は24bitへ戻るため、前段を無視して不足状態で直接呼べばwrapする。これを独自に改善したモデルにはしていない。
3. builderを呼び、`800A9B74` のstage getterから旧stageを取得。
4. `800A9BC8` / `800A9BF8` で選択nibbleを旧stage+1へ更新。
5. builder再生成と一時robot ID調整/復元、その後、特定のrobot分類/ID条件で別rowの同武器nibbleへ同期する。同期storeは `800A9D74` と `800A9E30`。分類のゲーム内名称は未同定。

したがって、除外するcommit境界は最初の費用引落し**より前**に必要。後ろのstage storeだけを止めると資金損失、減算だけを止めると無料改造/同期が残る。これは接続要件であり、具体的なpatch命令や戻り先の安全性を承認したものではない。

機体の負対照は `800A7E60`。こちらは `800A83BC` の5項目cost累積を呼び、別table pointer `80033D74`→`80033DE4`を使う。同じcurrency fieldへ独立に減算するので、通貨側の一括無効化では機体まで壊れる。

## 3. 可否とstage11特殊枝

`800A9A08` は選択武器effective powerが9999以上なら5005。9999未満ならstageとcapを比較し、stage<capなら5001。stage==cap==10の場合だけ `800B8888` の代替slot候補を調べ、FF以外なら5003、なければ5005。

stage11は単なる加算上限の先ではなく、代替武器候補を使うmenu枝を持つ。特殊表示 `800AED20` はraw nibbleへ11を一時設定し、builderとB8888を呼ぶ。その後の通常経路はraw nibbleと一時IDを復元する。ただしB8888==FFなら `800AEE94` から復元blockより後へ早期returnする枝があるため、あらゆる人工入力でpreviewが無副作用だとは主張しない。

**コード枝があることと、この版で購入できる対象があることは別。** この調査では特殊対象の存在を証明していない。別consumer調査で原robot tableのflags80 entryが0件だった情報とも両立する。script/custom listは別gate。

## 4. 関連表示はpreviewとしてraw workへ一時書込みする

renderer tableの基点は `8015C640`。`800A5E04`内のcallback初期化:

- selector58 → table slot `8015C7A0` → `800AE944`。登録store `800A62B4`
- selector59 → table slot `8015C7A4` → `800AED20`。登録store `800A62C0`

LUI800B + signed E944 は**800AE944**であって800BE944ではない。table基点もLUI8016 + signed C640 = **8015C640**。過去のsigned-low取り違えを負対照にした。

通常rendererの処理:

- stage getterを `800AE9D4` で呼び、現在stageとcapに応じて2種類のglyph pairを繰り返す。段階indicatorの静的producer。
- raw byteを保存し、上限未満なら選択nibbleをstage+1へ一時更新（store `800AEADC`）。
- builderで次段階のeffective値をstack側に作る（call `800AEB14`）。一時IDを戻しraw byteを `800AEB50` で復元。
- 武器名、現在power、次段階power、所持金、価格を文字/数値rendererへ渡す。現在/次powerの主callは `800AEB8C` / `800AEBC4`、価格は `800AEC9C`。

除外対象はこの改造専用preview/段階/価格表示であり、通常status画面の武器名・base威力等を全削除する根拠ではない。表示callbackを残すだけでも一時stage書込みは走る。

## 5. 原scriptの局所接続

以下は原EXEの選択operandとVMの相対分岐算術を照合した局所接続。全opcodeの汎用decoderやトップmenuからの自然traceではなく、未知opcodeを勝手に長さ1として読み飛ばしていない。

- `800141E4`: A9/1B → `800141E6`: A9/1C。
- 1C=5001の相対分岐は `800141EE`、そこでの局所call `80014200` は通常dialog `80014266` へ。
- 1C=5003は `80014206`、局所call `80014218` は特殊dialog `80014300` へ。
- 通常renderer53/selector58は `80014266` と `80014276`。
- 通常資金判定A9/1Dは `800142AE`。5001→`800142C7` の短い制御列の後、commit A9/1Eは `800142D3`。続く可否判定 `800142D5` の5001は通常dialog `80014266`へ戻る。
- 特殊renderer53/selector59は `80014300` と `80014310`。
- 特殊資金判定A9/1Dは `80014348`。5001→`8001434E` の短い制御列の後、同じcommit A9/1Eは `80014354`。

確認・キャンセル・カーソルの全UI制御とメニュー文字は未解読。上記アドレスを単に削除した場合のレイアウト/選択インデックス調整も未検証。

## 6. handlerの戻り値と既存非購入出口

購入handlerは正常終了で `6001` を返す。VMのreturn class6は現在引数pointerからlow12bitぶん進むので、この場合はA9のsubcommand1byteを消費し、次のscript opcodeへ進む。

- 単純な `jr ra` だけではv0が未定で、VMが未定のreturn codeを解釈する。安全とはいえない。
- `5003` は汎用の「取消」ではない。return class5は現在引数pointer+3の2bytesを相対分岐operandとして読む。commit命令位置にはそのためのbranch tableがないので、安全な拒否にはならない。
- 明示的 `6001` の無操作returnなら支払い/storeは止まるが、既存scriptは「成功後」の枝へ進む。取消やmenu整合性まで保証しない。

既存の非購入出口は同定できた。通常dialogの選択dispatch `51/02` at `800142A8` は選択値0なら5001→`800142AE`（資金判定）、選択値1なら5003→`800142EA`（非購入）へ進む。後者は `800142F0` のjumpでcleanup `800142F3`へ向かい、最終的に `800142FF` のopcode08でdialogから戻る。

入力dispatch `51/01` at `80014283` も入力mask40に対する5004で `8001428C`へ進み、`80014292` のjumpから同じcleanupへ入る。購入前に抜ける意味で取消系の枝と確認できるが、物理コントローラのボタン名は照合していない。

この既存cleanupを再利用する案は、VM call stack・引数pointer・表示状態・呼出元をそろえる必要がある。**ここへのredirectも実行未検証で、確定した安全patch命令や戻り先ではない。** 機体menu等へ影響しない最小境界は武器専用A9/1Eの引落し前に置けるが、UI退出の設計・実行確認を残す。

## 7. 除外時の接続条件

1. weapon固有menu入口を消す際、通常/特殊dialogの両方を対象にする。トップmenu入口と自然遷移は次の限定確認事項。
2. A9/1Eの武器commitを引落し前で到達不能または安全な拒否へ導く。別経路/残存scriptが呼んでも資金・stage・同期対象rowが変わらないことを検証。
3. renderer58/59を改造関連表示から外し、previewの一時stage変更も起こらないことを検証。
4. 機体A9/06・07・08、機体cost table、共有currency/builder、flag68を保持。機体購入は同じcurrencyを使う正対照として残す。
5. 既存saveのraw nibbleを削除しなくてもよい。reader側で無効化する設計と、購入UI排除を分けて検証する。row全体や共有wordの無差別zero化は不可。正しく武器専用9bytesだけを対象にする場合は機体fieldを壊さない。原本保持と互換方針のもと、reader側での除外と作業コピー上の正規化を比較する。
6. stage0/3/10/11、資金不足/丁度/十分、通常/特殊script、通常/キャンセル/再選択、関連row同期、機体購入、save/loadを実装後の回帰対象にする。今回の静的/人工model合格を自然実機合格へ言い換えない。

## 再現・試験

`inspect_routes.py --exe <private boot.exe> --helper <existing ps1/scripts/mips_scan.py> --out evidence.json` は原hashと54 anchorを照合し、元入力が変わっていないことを最後にも確認する。出力に原script/全EXE/assetを含めない。

`PS1_EXE=<private boot.exe> python -B -m unittest -v test_routes` と `python -B -O -m unittest -v test_routes` は各14 tests合格。

内訳: 全18slot×256 packed byte×5段階の23,040人工更新で機体field/隣nibble/他byte保持、24bit資金の保持/wrap、signed-low負対照、全54 anchorの1bit破損拒否、異hash拒否、cost stride20という誤りをtype1の4,000対90,000で検出。これらは自作model/静的抽出の試験で、原PS1命令をCPUで実行した結果ではない。

出力保全: 入力読取前と保存直前に同一入力・既存file・通常symlink・壊れsymlinkを拒否し、保存はexclusive create。人工sentinelと書込み競合を使う負対照で元file不変を確認した。実原EXEを上書き試験には使わない。再生成は必ず新規の出力名を指定する。
