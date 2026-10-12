# 第1話 native・マップ上タイトル：独立監査

## 判定

限定範囲で合格。既存の導入変更＋F風枠のnative版を土台にした候補を、1回の自然cold bootの凍結済み記録から監査した。マップ上の題字、タイトル専用音声commandの除去、180-update待ち、配置と開始イベント、最初のmap setup後の停止を確認。監査側のゲーム起動は0回。既存8B RAM試作の成果も変更していない。

## ディスクと自然ロード

- 全246,255 sectorを独立比較。変更はLBA230044、230342、232431だけ。payloadはEXEの8バイト＋THIRD/MAP_EFF.BINの1バイトだけで、他sector・他file・ISO metadata/extent・header/subheader・paddingは不変。
- 独立CRCとReed–Solomon syndromeで、変更3 sectorの元版／候補それぞれのEDC・ECC P/Qを再検証。
- MAP_EFFは53,889バイトのraw file。offset1AC5の102→180だけを変更。EXE header・長さを保持。
- 元の416-byte導入callback、全71 decoded UI map、90,112-byte raw font、既存owned span、導入SCEを保持。
- BIOS resetからの起動を観測。ディスクから自然ロードされたEXE payload全1,228,800バイト、MAP_EFF全53,889バイト、導入scene block全10,880バイトを実ファイルと比較。RAM/PC/GPR注入、snapshot復元、外部EXE起動はない。
- 実行sourceと全保護入力の実行前後・現在hashが一致した。

## タイトルからmap setupまで

- 180を読みcounter179を格納した10302Fから、179回の実際の減算を経て10482Fで再開。差は180 VSync。Fの待ちoperandをThirdのconsumerで確認した値であり、Fと全文読取時間が同じという意味ではない。
- 専用command0D017001は0回。chapter開始80010C00以後の他12 audio commandと呼出元順序、post-title BGM play/volume引数は旧8B試作と一致。共有queueのidle条件も成立。可聴波形は検証していない。
- 95個のタイトルjob node列、signal14→15→子cleanup4→0→VM returnを保持。
- 生成16＋既存9件のunit ID・slot・値・前値・VM引数PCが一致。25件すべてdelay-slot storeと直後の800A5C20 callee入口で反映を照合。
- title return10562F、開始イベントcall10852F→return12272F、最初の84/00 setup12283F→1 VSync後12284Fで停止。host CIRCLE override解除後のゲーム側pressed/held標本も0。84/00を固有のハードウェア入力許可flagとは扱わない。

## 題字の実画面

全212標本を2 VSync間隔で記録。map bit、overlay0/1無効、map CLUT0..15の512バイト不変を照合した。

+240/+300/+330Fで明瞭な全文を目視確認。動く船だけの矩形 x30..109・y95..194 を除く全pixelは、10361〜10493Fの67連続標本で明瞭な全文の基準画像と完全一致した。標本の幅は132 VSync。全題字pixelは比較対象に含まれる。10359Fには右端の出現演出の残片があり、後の標本ではfadeが進む。

これは2 VSync刻みの標本比較であり、非標本frame／もう一方のparityは未検査。全frameでちらつきなしとは保証しない。間の全frame、正確な最初／最後の可読frame、実機秒数、主観的に十分な読取時間を保証しない。signal14からcleanup開始までの2Fを題字の全可視時間とは扱わない。既存private動画は実標本の無音再生であり、音声確認資料ではない。

## 既存導入・枠とRAM比較の境界

導入callbackは2387回、logical updateは2447回。callback/cleanup区間と他の関連event計14,928件は以前のintegrated runと全field一致。cleanup後の8831〜9094Fには後続入力・VM/CD進行・PC/cycleなどのframe_state差を別記し、opening全trace一致とはしていない。nativeのatlas load6回、UI map decode27回（1つの共有record、template4/5）を観測。static71 map保存とruntime全71 map実行を混同しない。11400Fの実画面でも既存F風枠と本文を確認した。

旧8B試作と同じ意味のイベントcall／return／setup／停止で比較すると、8019A218..8019C000の7,656バイトは完全一致。旧44,004-byte pool全域の差は各地点6バイトで、801922D6..801922E0の2バイト刻みの既存導入SCE redirect（+5）に一致する。このため元試作の「44,004バイト無条件一致」をnativeへ流用しない。

全RAMの差は順に74,465／77,573／77,635／77,553バイト。既存native変更、時間、作業bufferなどを一括してtimer差とは断定せず、検証した範囲以外の同一性を主張しない。

## 検証範囲

17試験はpure byte-policy3件＋private recorded14件。通常／-Oとも17/17、audit JSONもbyte一致。範囲外byte、欠落natural job、注入、counter欠落、誤った待ち時間、音声復活、配置／event return欠落、停止位置違い、map off、source変更、opening退行、sector破損を拒否する。

CPU fixture件数には加算しない。1話・1入力schedule・1cold bootの確認であり、全話、cancel/skip、save/load、実機互換性は未検証。公開用は自己作成code/report、hash、限定factsだけ。ゲームbytes・RAM・画面・動画はprivateのまま。
