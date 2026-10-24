# ARM64 v17 固定版のビルド記録

自作の構成・監査レシピと集約結果のみ。ゲーム由来生成C、ROM、PST、カード、実行ファイル、入力別hash一覧は含めない。実ゲームの連続戦闘・保存・Continueの結果は別のruntime記録を参照する。ここだけで全戦闘・実機・音声の成功は意味しない。

## 結果

- 固定x86 v17 snapshotをAArch64用に全471TU fresh compile。既存x86 objectは使わない。
- 構成入力3150／出力318の全hashを私的領域で照合。全文manifestは非掲載。
- 7 callback symbolが各1個、依存closure11件、RPATHなし。旧116成果物hash不変。
- QEMU focused O2はcontext28／Binding1318件成功。全suiteの再実行ではない。
- 最初のbuildは本人の順序変更でexit130中断、objectを保全。後の版固定指示に従い同sourceで再開しexit0。中断をbuild不具合や成功と混同しない。

## 復元配置と前提

このディレクトリをそのまま実行するレシピではない。元の私的layoutへ戻してから使用する。

- prepare.py／CMakeLists.txt／native-target.cmake／configure.sh／audit_*.py／finalize_build.py／test_focused.sh → `private/arm64-v17-preparation/`
- env-current.sh／prepare_sdl_current.sh → `private/arm64-v4-tooling/`
- 元工具と固定manifestは[既承認工具](../../arm64-v4-20261021/tooling/)を再利用。264packageの同版・同hash、署名index照合、専用展開を維持。OS installやbinfmt変更はしない。
- 別途、検証済みprivate/project-x86-v4（生成C・PREPARATION）、private/primary-lethal-impact-v17-build（最終source snapshot・BUILD・元binary）、固定framework＋software patch＋overlay、libchdr、許可済み私的テスト入力が必要。checkpoint単独では再構築できない。
- prepare.pyは元x86 v17のexact binary SHAを必須とする。別環境でSHAが変わった場合は停止し、再監査する。黙って固定値を交換しない。
- `audit_elf.py --owner` は旧v4経路であり今回使用しない。今回の対象はinternal candidateのみ。

## 手順

元工具restore署名・hash照合 → prepare_roots → prepare_sdl_current → stage_sdl → prepare → configure（compile graph audit）→ `cmake --build build/arm64-v17 --parallel 2` → focused tests → finalize_build。finalize_buildには私的protected-before.jsonが必要（旧artifact hash snapshotを事前保存）。今回の全private snapshotやゲーム由来詳細hashは転載しない。

新規source/版/依存を足さず、fresh出力を使う。既存buildの中断再開は同sourceのNinja buildで行う。追加実装を混ぜる場合は別versionにする。QEMUは明示的起動であり実機互換性の保証ではない。
