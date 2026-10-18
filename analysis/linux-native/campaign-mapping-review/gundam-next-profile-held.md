# New-actor candidate held behind the smaller GM action

2026-10-18。現在の優先候補は `../gm-saber-counter-candidate/README.md`。これは新actor対応ではない。

新actorとして最も進んでいる候補は、exact PS1 scene1 / robot1 / pilot181 / weapon1 / slot0 → SFC scenario0 / unit39 / pilot3 / weapon52 / slot0。既存 `scene1-actor-mapping` と `scene1-source-adapter` が、認証した両版sourceから能力/成長/装甲/限界/武器baseまでを接続する。

サーベルを先に選ぶ理由は、非管理ammo・基本EN0・属性0040により、rifle56のfinite ammo/beam効果、vulcan362のfinite ammo lifecycleを同時に追加せずに済むため。名称が同じGM/Dra-Cの51とは別recordである。

残るもの:

1. 同sceneで実際に戦う相手のexact PS1→SFC tupleと両方向のsource。既存scene9 Dra-Cを任意に移さない。
2. 実actor/slot/選択action、SFC使用資格・対象環境・current morale/HP/EN/status、terrain/sizeのbinding。synthetic mirror opponent、terrain100、morale100、status0を実状態へ代用しない。
3. 実level/経験値、機体stage/partsのSFC意味と所有。初期Amuro L8は既知だが、全battleをL8に固定しない。
4. 新actorのresult/原descriptor/resource/cleanup契約とnonlethal上限。既存fixed tuple guardを外すだけでは対応しない。

151/10の全域alias解決やPS1旧7能力への逆変換は、exact181のsource選択を妨げない。一方、未知相手や地形の欠落は実一戦を妨げる。SFC初期rosterの登録経路は初期化writerを変更する時の別条件で、条件付きsource lookupそのものの前提ではない。

Bright/Kaiは武器・source契約がさらに未閉鎖。Mazingerは初期SFC36が確認済みだがsceneだけでは後続variant37を排除できず、freeze34には対象maskによる拒否実例もある。そのため、現在の最小実ゲーム候補としてGundamより先にしない。

本資料は自作分析のみ。新ゲーム実行・観測・原本変更・GitHub書込み・新license付与は0。
