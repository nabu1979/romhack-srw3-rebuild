# 限定候補の再利用と自然継続の回帰

本人の「音はあとで」「続けて」に従い、音の追加確認はせず、既存候補7ec44e1d7ed855e33d632b020eca3433f5f065a70dd61d988ba42c2514af50d1の通常操作による回帰を行った。binary・admission・元計算・control.pyは変更していない。結果を書換えて成功させていない。運用source/binary不変更のため元のO2/ASan/UBSan全suiteは今回は再実行せず、新しい検証scriptの構文検査と下記実行比較を行った。

## 同processでのepochを跨ぐ再利用
run116/117はHP10/HP11それぞれ、独立したimmutable入力を同じprocessで□→正常MAP→通常左右操作→同入力reload→○→MAP/左右→reload→□→MAP/左右と進めた。全6戦正常終了、両process exit0。各□でpool snapshot/metadata復元各1回、source identityのepoch3/receipt1/calculation1からepoch5/receipt2/calculation2への再armを確認。通常○は候補counterを増やさず、結果とMAP復帰で別に確認した。

- HP10:主0/反撃446、通常○と2回の□のfinal/continued全記録actor・資源・EXP/金銭・immutable結果が一致。
- HP11:主1/反撃446、資源・raw robot/pilot/ammo・結果一致。最初の□finalだけactor1 offset3が11、○は9でactors:false。通常左右操作後の同段階では全3回とも9となり一致。差を消したり、全final一致とはしない。以前のHP11比較falseもそのまま残す。
- presentation scratch result+4は○と□で異なる。immutable flags/damageと区別する。

これはloadによるepoch変更を跨ぐ再利用であり、自然連戦の証拠ではない。初回run114はharnessがログ名をtask_pool_restoredと誤記し、実際のtask_pool_snapshot_restoredを見落として停止した。runtime自体は正常復元・commit1・exit0。期待ログ名だけ訂正して新しいrun116/117で再実行した。run114を全試験成功扱いしない。

## reloadなしの自然継続
run118は同じ制御HP10から最初の0/446戦□を実行し、MAPへ復帰後、通常方向キーでMAPカーソルを空きマスへ移動、通常メニューからフェイズ終了。自然に次の敵58→味方8の反応メニューへ進み、防御を選択して□を入力した。入力/結果/旗を直接変更せず、最初のload以外にloadなし。

元計算はmiss flags32/damage0、反撃なしを生成。この未対応分類は通常アニメへfallbackし、次の敵59→味方8の反応メニューへ到達した。timeline_changeは1のまま、confirmed/calculation/commit_completeが1→2。新しい機体/武器へのzero対応成功とは呼ばず、同epochで次の戦闘を安全に受け付け、未対応時に元経路へ戻した証拠とする。

runtime exit0。終端ではinteractive harnessとlauncherの二重quitにより後者がConnectionRefusedを出した。ゲーム継続不良とは別の終了処理問題であり、記録から除外しない。次の戦闘は確定せず止めた。

## 対照と保存範囲
自然到達の2戦目確定前snapshot（SHA256 0f11b425549d04970230865c50af516a963eb98ccd0536c94a9758acda3021aa）を原本のまま別processへコピーし、通常○/候補□を比較した（run119/120、両exit0）。両方ともmiss flags32/damage0・反撃なし、敵59→味方8の次反応メニューに到達し、記録したactor/raw robot/pilot/ammo・HP/EN・資金/EXP・結果・VMの全項目が一致した。□ではoriginal_branch_fallback1回、pool/metadata表示処理は開始せず。結果はNATURAL_FALLBACK_RESULT.jsonに記録。この比較のloadはrun118のreloadなし証拠と分離する。

repoに保存するのは自作検証script・集約metrics/hash・本記録のみ。PST/RAM/原ゲームdata/実行ファイルを含めない。最新binaryはlocal、Drive復元ZIPは旧checkpointのまま。音は今回未確認。本採用・全戦闘/RNG/全描画の同等性は未証明。異なるzero条件への追加適用は元計算・metadata・所有権の具体的根拠なしに行わない。
