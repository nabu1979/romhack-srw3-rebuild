# 実音付き連続動画の読み取り監査

元の連続capture・同一実行のPCM・完成MP4を別checkerで照合した。ゲームの追加起動はない。通常Pythonと `python -O` の結果はbyte一致。

- 9000～12284VSyncの実capture 1643枚が2VSync間隔で欠番なし。各元画素ファイルのhashを再確認した。
- 完成MP4の全1643画面のPTSは、採取時PCM offsetから求めた時刻と一致した。最後の同一画面1枚の反復は末尾保持のためで、区間内cutや補間ではない。
- 音声素材は、このゲーム実行の完全PCMファイルから切り出した連続範囲とbyte一致した。完成AACをPCMへ復号し、元PCMとの全体相関0.998752、3標本区間も0.9979以上。別音楽や録音fixtureの音を使っていない。
- 映像54.93秒・音声54.92秒、終端差10ms。AAC stereo 44,100 Hz。AAC末尾のpadding 812 samplesを開示し、音声波形の完全byte一致とはしない。
- ゲーム側の既存validatorも通常／最適化の両方で再実行し、保存済み結果とbyte一致した。6byte RAM候補、25配置、開始event、map setupまでの限定確認である。

表示・音の時間はSDL出力clockへ合わせたもので、guest内部の音声queue遅延や実機の遅延を測ったものではない。非zero波形と同一音源を検査したが、音質の主観評価は行っていない。

完成動画の開始会話、日本語title、ユニット群を目視した。末尾は既存版でも同じcamera移動中であり、静止した操作可能画面までの検証ではない。本人の見た目採用・英語除去の媒体常設・全話合格は未決のまま。

再現: `audit_audio_video.py --run PRIVATE_CAPTURE_DIRECTORY --output NEW_REPORT_JSON`。private入力と元動画は含めず、自作checker・数値/hash・本報告だけを保存する。
