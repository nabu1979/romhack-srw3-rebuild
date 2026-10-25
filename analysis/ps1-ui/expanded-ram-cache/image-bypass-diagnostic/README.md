# Accepted completed CHD — original image path

最新 music chunk cache 版の **画像resident経路だけ**を外す比較版の生成recipe。
生成時は原因切分け用でしたが、本人の限定正常・戦闘skip成功報告を受け、2026-10-25に同一媒体を完成成果として固定しました。ファイル名は変更しません。全campaign検証を意味しません。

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
モデル一致を実画面・実速度・音声の成功に繰り上げない。後に本人が確認範囲での正常と戦闘skip成功を報告し、この媒体を完成としました。
私的素材・record offset・画素body・元命令列はこの記録へ含めない。

## 媒体と配布

比較CHD（347,581,003 bytes、SHA256 `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`）の媒体整合確認を完了し、同じ非公開Driveへ4分割保存しました。全byte再取得・仮想再結合ZIP CRC・展開CHD hash一致を確認。元CHD・配布ZIP・sourceは保持し、承認済みの旧4版の一時再抽出BINだけを整理しました。その後の別承認によるDrive整理では旧配布物13件の削除を確認し、5件は拒否により残存・停止しました。完成版4partは不変更です（[現在の配布整理状況](../../../../DISTRIBUTION_STATUS.md)）。比較版を症状解消済みとはせず、この媒体を完成固定し、追加作業を停止します。


## 完成固定

本人確認済みの同一CHDと既存4partを完成成果として保持します。新たな画像cache・EX・別runtime作業は行いません。以前の診断結果と失敗版の研究は保存しますが、現在の残作業ではありません。
