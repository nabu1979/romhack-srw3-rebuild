# 回復方向の数値表示（v24）

2026-10-24。[v23](../numeric-modifier-v23/README.md) に、no-link ordinary pairの原回復結果を追加する。

## 限定契約

exact recovery flags **402/403/406/407**、元damage正かつrecipientの現在HP未満だけを受理する。両側回復も可能。他側が通常減算ならflags2/3/6/7かつ正・非致死を要求する。single、linked、zero、lethal、modifier／guardとの組合せは新契約へ含めない。元publicationと計算値は変更しない。

元MAP `9795C` はresult.damageを読み、通常の負値entryに対し回復側 `9799C→A5C20/A5C4C` は正値を渡す。数字133Aは絶対値の桁を使い正側B5／負側B6を選び、同じgauge15B1が正deltaを扱う。既存metadata範囲にB5が含まれる。

Displayにrecovery maskを追加し、そのsideのentryだけ `+damage` とする。未指定は従来どおり `-damage`。符号付きentryを毎tick照合し、lease終了時に元entry・poolを復元する。maskは表示対象の部分集合、2side、非zero、suppressed impactなしを要求する。元HP・資源・結果を書かない。

表示するのは**元の要求量**で、空きHP量に縮めない。元commit `95A18..95A30` とgauge `66890..668C4` がそれぞれclampする。host側のmaxHP再計算やmin(room)は追加しない。producerも既存HP clamp／lethal判定を通るため、この版はno8・damage<HPの狭い境界を保持する。

## 確認

- O2 context45件成功：全4flag、両側回復、旧経路、raw不変、zero/lethal/unknown/linked/single拒否。
- focused Display試験成功：mask1/2/3の正負entry、side順、退役・pool／entry復元、HP不変、符号改変fatal、mask不正拒否、旧default負値。
- bridgeとpresentationは同じ新headerで再compileする専用recipe。旧Display objectは流用しない。
- bridge／presentationの2TU隔離build完了、旧1266対象不変。既知の通常pairで数字2root→pool/metadata復元→元commit1→MAP左右操作→exit0を確認した。新ABIの回帰であり、**実回復結果の画面・元commit対照ではない**。
- 現入力のpresent unitは回復側master能力bitが無く、通常slot変更だけでは回復へ到達しない。長期探索やmaster/result改変はせず、回復経路はsource/host確認までとする。host合成状態をゲームsaveへ入れていない。
- 最初の1frame入力直後releaseは受付されず、後の8frame □が1回受理された。quit返答busyと実exit0を分けて記録。既存source_reject等は非zero、全counter0とはしていない。詳細は[RUNTIME_SUMMARY](RUNTIME_SUMMARY.json)。
- 固定v17 ARM成果、実機・音の未確認境界は変更しない。
