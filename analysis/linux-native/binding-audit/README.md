# UI入力の静的binding確認（2026-10-18）

新規の読み取り専用スクリプト。ゲームを実行せず、既存の停止したobserver・adapterを起動せず、入力EXEと今回生成したdispatchの形だけを照合する。原本・RAM・保存・生成コードを書き換えない。

主入力BOOTのSHA-256は既存square候補manifestのexpected_base_boot_sha256と一致し、5か所のexpected-original 2命令も一致した。ただしこれは旧候補を再実行してよいという判定ではなく、Linux向けの別設計でアドレスを取り違えないための情報である。元命令の一致はライフタイム・レジスタ・結果・時間の整合を証明しない。

今回のAOTでは800D5660はfunc_800D5638内の継続点、8006A7ACは独立dispatchにない。旧hook位置をそのままfunction-entry pluginに渡しても同じ呼出境界にならない。8006A72C、8009510C、800957A8は独立関数入口として存在するが、後二者が純計算・HP単独writerという意味ではない。

psxrecompのinstruction pluginは命令を完全照合し、レジスタ/dataの限定変更はできるがPC変更・関数終了・guest再入を許さない。function-entry/filterは原関数全体を完結させるなら全副作用の供給責任がある。nativeとdirty-RAM双方の契約、restoreでのhost状態reset、対象promptとbattleの同一性、通常計算と表示省略の分離が接続前のgateとなる。

実行方法: python3 audit_ui_bindings.py <private boot EXE> <private generated dispatch C>

出力result.jsonはhash、照合bool、アドレスと関数名のみ。ゲーム本体や生成Cは保存しない。BOOT不一致・対象命令不一致はexit1、header/範囲不正は例外で停止する。

根拠:
- analysis/ps1-ui/battle-skip/native-build/core/candidate-manifest.json（既存の静的資料のみ参照）
- psxrecomp53a057f/runtime/include/mod_plugins.h
- psxrecomp53a057f/recompiler/src/code_generator.cpp（mod_function_entry_funcsはfunc.start_addrで照合）

SFC側の既存原版根拠については、対象関数全域・caller・overlayのUI入力同一性確認が別途必要。ここで5か所だけ照合した結果を全SFC経路へ拡張しない。
