# 単体 live 能力 adapter: 搬入・監視・一戦接続

2026-10-13。通常 EXE の明示所有設計を、原版から別名生成した戦闘専用の診断媒体で検査する。対象は保存済みの GM と敵の一往復だけ。UI / タイトル / cache の統合媒体とは別で、製品用の任意状態保証・配布版ではない。

## 結果の読み方

**起動搬入は成立したが、frame 11,876 の未対応 GPU→RAM DMA で停止した。固定一戦は未到達。** copy 208 words・FlushCache 1 回・clear 512 words・heap 帰還と先頭 3 境界の実画像一致まで確認した。actual / SFC result / commit は全 0。原入力等 79 ファイルの hash は不変で、既存 224 入力中の実行 44 入力は正確な prefix だった。

停止は CH2、PC 80106804、MADR 001C0000、BCR 03500010、CHCR 候補 01000200。予約領域への衝突やゲーム破損を示したものではない。BCR が示す要求量だけでは実転送範囲を確定できないため、予定した未対応条件で止め、再開していない。

最終結果は `validation.json` に記録した。媒体、監視 API、host 契約、実ゲーム実行は別々の gate であり、テスト件数をゲーム全体の対応率に換算しない。原版の当否・乱数・予測・資源更新処理を保持した限定 damage 接続である。

## 媒体と所有

- 元の damage 関数の 1652 B 枠には 1540 B、正式に heap から除外した 832 B には code 780 B・能力表 40 B・padding 12 B を置く。
- BOOT を 1 sector 延長し、同 sector に載せた 76 B の起動処理が 208 words を予約先へコピーする。既存 FlushCache を呼び、SP/RA を戻して元の起動処理へ進む。元の clear が載せ替え元を消去し、heap は予約先の直後から開始する。
- BOOT の直後にあった SYSTEM.CNF 61 B は検証済みの固定 sector へ移す。他の 23 ISO 項目、Z_SMAP の LBA、全 track/pregap/audio は不変。
- 全 246,255 sectors を独立比較し、変更は 8 sectors / 3,311 raw bytes。元 EXE 部分の変更は 1,350 B、追加は 2,048 B。EDC/P/Q は別実装で再計算して確認した。
- この静的整合は、全場面の直接 LBA 参照や実行時の所有寿命を証明するものではない。

## 監視と停止

owner の 832 B 全域に CPU Read / Write / Exec watch を置く。3 segments × 4 RAM mirrors を正規化し、raw address も保持する。所有期間は bootstrap 入口直前から同一固定一戦の map 復帰まで。コピーの全 load/store、命令・順序・値、FlushCache 復帰、clear、heap、初回使用、commit、map で全 bytes を照合する。

全 7 CHCR に CPU 書込前 hook を置き、許可した DMA の全範囲を転送前に検査する。GPU linked list は header と payload を全走査する。GPU→RAM、MDEC decode/DMA1、PIO5、未知 mode、遅延 start、wrap/overflow 等は停止。MDEC0 は既得の 2 定数表 upload に限る。未知の読取りを調べるため停止中の TIM/parser/skip 解析へ進むことはしない。

実 Redux の自作 fixture で、CHCR の SW 前 pause は転送を開始させないことを確認した。一方、DMA 内 callback の pause 後も bulk 転送が完了する対照を得たため、DMA 内通知を事前阻止の根拠には使わない。API は CPU の architectural access 予定を観測するもので、全 physical bus / cache-line / host 代行アクセスの保証ではない。

## 再生と条件

保存済み 49 区間・224 入力・36,900 VSync を、snapshot 再開なしの単一 coldboot process に連結した。RAM/register 書換え、結果注入、入力の成功向け調整は行わない。既存の戦闘・資源・表示 gate と owner gate を併用し、対象外状態は停止する。

42 箇所の画像完全一致は、今回の経路を厳しく確認するための診断条件である。起動読込み等の自然な timing 差でも不一致になり得るため、その失敗だけからゲーム破損や移植方式の不可能性を断定しない。

成功 DMA のログだけを、各転送の判定後に mode / channel / epoch / stage 別へ集約する。全検査は毎回行い、不成立直前の情報は個別に保持する。集約上限は各境界 256 group、49 境界。ログ上限 100,000 行 / 64 MiB、実行上限 3,000 秒で、未知条件や監視失敗を成功に読み替えない。

## 保存物と再現条件

`media/` は自作の生成・独立照合・負対照、`owner/` は自作監視とその試験、`battle/` は同一入力再生と戦闘/資源監視、`review/` はログを独立に照合する自作コードである。実行時に抽出する原命令、定数表、媒体、RAM、card、snapshot、詳細ログ、画像は Git に含めない。集約と hash は `validation.json` に保持する。

今回の正確な source を保存しており、再現には正本 hash が一致する本人提供入力と、既承認の Redux396 / OpenBIOS、および従来の固定一戦の入力・参照画像が必要。private 実行記録はこの検査の証拠として保持している。独立検査の 204 条件を再実行し、時刻以外の集約一致を確認した。独立 verifier は assertions が有効な通常 Python 専用で、-O 起動を明示拒否する。保存した source だけでゲーム試験が完了するとはしない。

元の作業 layout を再構成する場合、repository を `repo-candidate/`、提供入力を `private/inputs/` に置き、各 source directory をそれぞれ `private/phase76-standalone-media/`、`private/phase76-owner-observer/`、`private/phase76-continuous-battle/` へコピーする。`review/` は `private/phase76-independent-run-review/` へ置く。生成 manifest は private 側だけに置く。既存出力は上書きできない。

host/API component の凍結 receipt と private identity を照合した後でのみ実ゲームを起動する。runner は正確な freeze に対応する承認ファイルと明示 execute 引数を要求し、同 prepared directory の再実行を拒否する。このファイル要件は誤起動防止用で、本人から得ている権限の代わりではない。

原入力・本人 save は変更せず、使い捨て card だけを使う。SFC の観測境界を、そのまま採用仕様や不具合再現の目的へ変えない。全 level / 全機体、予測・当否の移植、UI 統合、save/load の新版再検証はこの単位の対象外。

## この停止記録の限界

全 owner bytes の最後の比較は frame 1032 の heap 帰還時。停止時の全 RAM / register dump は取得していない。CHCR 前停止の根拠は実ゲームの hook 順序と breakpoint 記録、および別の自作実行 fixture であり、停止後 CHCR を実ゲームから直接再読した証拠ではない。成功 DMA は 39,780 件、register 通知は 48,161 件で、32 行の確定集約と stop 内の 10 group が一致した。唯一の未許可 start は停止原因の転送だった。

中央 logger が owner-access の direction field を event kind で上書きしていた。今回のコピーは stage / PC / address / width と owner state で独立照合でき、監視判定自体は変わらないが、方向の raw log 表現にはこの制限がある。

次は公式 GPU/DMA 実装と既存状態だけで実 extent を取得できるかの計画を立てる段階。未確認の transfer を予約先から離れているという推測で許可しない。TIM/asset/caller の解析や実行再開はこの保存単位に含めない。
