# PS1ツール検証: 読む順番

- **最新結果: [REPORT.md](REPORT.md)**。工具、Ghidra live trace、提供された3 CHDの形式・製品番号を合わせた結論
- [STAGE2.md](STAGE2.md): PSX loader / PCSX-Redux / OpenBIOS / GDB / disc toolsの初回測定の詳細
- [bridge-stage2/README.md](bridge-stage2/README.md): Ghidra live traceの標準経路と限定adapterの違い
- [real-inputs/README.md](real-inputs/README.md): 分割ZIPからの実素材同定。初回の256MiB取得上限は分割入力で解消
- `evidence/current-validation.json`: fixture・実素材・限定bridgeを合わせた最新の集約結果
- `evidence/stage2-validation.json`: 初回fixture測定の集約結果。後続の実素材・bridgeとは分けて保存
- `evidence/stage2-tool-provenance.json`: 導入・実行した固定版、公式URL、実物hash
- `disc-stage2/README.md`: ディスク再構築の552-byte差、CHD上限、GDB API差の詳細
- `README.md`: 追加導入前の第1段階の履歴。そこでの「未導入・エミュレータ未照合」は当時の状態

配布物は自作コード、結果、hash、文書のみ。ツール本体・ゲーム・BIOS・SDKは含まない。自作PS-X EXEもPythonから再生成する。

## 最小再現手順

検証済み構成はDebian 13 x86_64。必要ツールの取得・実行許可を得た環境でのみ再現する。自動install scriptは提供しない。

1. provenanceの版を用意。Stage 2の `run_headless.py` はGhidra/JDKを `GHIDRA_HOME` / `JAVA_HOME` で指定可能。PSX extensionはGhidraが使用するtask内 `config/<user>-ghidra/ghidra_12.1.4_PUBLIC/Extensions` に配置。Redux AppImageの展開先は `redux/squashfs-root`。disc toolsの構成は `disc-stage2/scripts/chdman` / `gdb-multiarch` を参照
2. `python generate_fixture.py`、`python generate_gte_fixture.py` で自作fixtureを生成
3. `GHIDRA_HOME` と `JAVA_HOME` を設定し、`run_probe.py` で標準MIPSを検証。PSX language / loaderのheadless引数は `evidence/psx_semantics-run.json` / `psx_map3-run.json` を参照し、現在のパスを使って `run_headless.py` を実行
4. `python run_redux.py`、`python run_redux_gte.py rtps`、`python run_redux_gte.py nclip_positive`、`python run_redux_gte.py nclip_negative`
5. `python disc-stage2/scripts/validate_fixture.py`、`python disc-stage2/scripts/run_gdb_probe.py`。GDB結果が既存の場合は取り違え防止で停止するため、既存の結果を別名へ保存してから実行
6. `python validate_stage2.py` で初回fixture結果を検査。実素材・bridgeの結果が揃った状態では `python validate_current_results.py` で同一traceの保存/再openなども検査する。これらは既存記録の整合性検査で、外部工具の新規実行ではない。Ghidraのload-delay/GTEと既定disc再構築は意図的にfalseのまま報告

成果一式は1回の測定記録であり、新環境の実行を証明するものではない。再実行時は出力を別名保管し、古い結果JSONを今回の成功と取り違えないこと。
