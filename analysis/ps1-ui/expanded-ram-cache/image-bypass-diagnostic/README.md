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
