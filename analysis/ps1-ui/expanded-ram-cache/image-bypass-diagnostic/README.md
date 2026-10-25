# Image-only bypass diagnostic

最新 music chunk cache 版の **画像resident経路だけ**を外す比較版の生成recipe。
修正・症状解消を主張する版ではない。元CHD・元core・旧版は保持する。

- Robot/face の load/draw 4 callsite、normalizer redirect 5 callsite の計9 patchを除去。
- 残り22 patch・64 KiB core全bytes・init entryは完全同一。
- 音楽2読込＋成功時capture、allocator 5 observer、shared poolとskipは維持。
- 元画像loader/normalizerへ戻る。未使用の画像code/metadata初期化は残す。
- 旧音楽direct pointer・SDK・copy・open・close・poll変更は再導入しない。

`build_image_bypass.py --source <private latest chunk core directory> --boot <original BOOT> --out <fresh private directory>`

固定core hash・全元命令preimage・patch集合・入力不変・出力readbackを検証する。
このrecipeは媒体を生成せず、配布・アップロードもしない。ゲーム由来core/BOOTはGit対象外。

## 診断前の有限確認

本人から、unit status画面の2回目以降の極端な遅延・誤表示、その後の敵phase切替停止が報告された。
この報告時点では戦闘自体を試した成功証拠はない。音楽の成功も仮定しない。

既存ISO readerで私的に読んだ P_ROBOT 1 record と P_FACE 1 record について、原54538 decoderと7375C normalizerを既存MIPS命令モデルで比較した。
Robotは最終core・原6F434 callerを含む cold→stage0 hit→draw で転送要求と画素bytesが一致。
Faceは原normalizer・最終cloneでcold/hitと不存在選択→fallback0を比較し一致（原face caller全体は未実行）。
Faceの実recordはsubimage 1個なので、有効なnonzero選択を実素材で確認したとはしない。
別のsynthetic PX/256色例も一致した。

**症状はこのモデルでは未再現。** GPU/DMA、実DrawSync、BIOS memcpy本体、ゲームの非同期スケジュールはstub/未実行である。
モデル一致を実画面・実速度・音声の成功に繰り上げない。比較版の実動結果待ち。
私的素材・record offset・画素body・元命令列はこの記録へ含めない。

## 媒体と配布

比較CHD（347,581,003 bytes、SHA256 `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`）の媒体整合確認を完了し、同じ非公開Driveへ4分割保存しました。全byte再取得・仮想再結合ZIP CRC・展開CHD hash一致を確認。元CHD・配布ZIP・sourceは保持し、承認済みの旧4版の一時再抽出BINだけを整理しました。Drive上の旧版は削除していません。比較版を症状解消済みとはせず、ここで追加実装を停止し本人の実動結果を待ちます。


**現在の本人確認基準：** 画像residentだけ原処理へ戻し音楽chunk保持を残したCHD SHA256 `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170` について、「確認した範囲では正常に動作した」との報告を得ました。この媒体/core/manifestを不変の現行基準として保持します。確認した個別場面・音声・速度・全campaignの成功は報告から推定しません。追加画像経路または他機能との相互作用を問題範囲として絞る証拠であり、精密な原因の確定ではありません。次は元lowRAM配置・decode・normalizer・drawを保持した画像raw読込cacheの実現性を提案として確認するだけで、新build/配布・normalized高RAM直接消費の再導入は行いません。
