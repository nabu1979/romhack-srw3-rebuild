# 最終skip v25 ARM64ビルド／owner版

自作レシピと集約監査のみ。元ゲーム生成C、ROM、PST、カード、個別入力・actor・state hash、実行ファイルは含めない。runtime戦闘・保存・Continueは別の最終記録を参照する。全戦闘・実機・音の保証ではない。

## 固定元と再利用

- 最終sourceは `skip-final-v25`（Git c9cbeea48c4839496930c4bca6259089808f479a）。x86 final binary SHA `c76268ab2cf3eabcd2e1486e4cc12c7ba7c05f26f27516fdce3a80169147d87d` と ordinary_slot.h `944f90105f9171111e1d84176ca4b6fd01c374690796c800cac3ebe5654e6c79` を確認。
- [既存ARM v17](../../arm64-v17-20261024/preparation/README.md) の471TU fresh buildを保持し、Ninja実依存から変更header利用者がbridge／presentationの2objectのみであることを確認。2TUを同じ最終snapshotでARM再compileし、それ以外のAArch64 link inputを保全。x86 objectは使用しない。
- 旧v17 binary SHAを固定し、元source／flag構成監査、実link inputのarchitecture、依存・symbol・全保持hashを検証する。依存検出が空でも成功扱いしない。
- owner版は同最終ARMのmainだけからdebug_server_initとhost_sampler_startの2callを除去。逆変換が元sourceに一致、他link objects不変。

## 私的復元先

4本のPythonを `private/arm64-v25-preparation/` へ戻して使う。checkpoint直下では実行しない。別途、検証済みprivate/skip-final-v25-build/candidateとBUILD、元x86 binary、ARM17 buildとcompile_commands/Ninja依存/object、private/project-arm64-v17、旧framework/software/overlays、承認済みtoolchain/targetが必要。単独repo cloneだけで実行できるという主張ではない。

工具は[既承認固定版](../../arm64-v4-20261021/tooling/)を再利用し、新版・新packageを導入しない。source snapshot取得は自作元コードと既存保存manifestを照合する。旧binary exactSHAが再構築環境で変わった場合は再監査が必要で、固定値を黙って交換しない。

## 手順と保存

`env-current.sh` をsourceし、`build_candidate.py --root <復元root> --build-reviewed --source-build private/skip-final-v25-build --expected-source-sha c76268ab2cf3eabcd2e1486e4cc12c7ba7c05f26f27516fdce3a80169147d87d` → `audit_elf.py`。最終sourceへの実行許可が前提で、フラグ自体は承認を代替しない。

検証版は `build/arm64-v25/`。ownerは `build_owner.py --diagnostic-sha256 <検証版SHA>` → `audit_elf.py --owner` → `owner_smoke.py`。ownerは `private/arm64-v25-owner-build/`。全てfresh出力を要求し旧版を上書きしない。

検証版初回run256は隣接bios不足で起動失敗・guest入力なしとして保持した。bios/assets/psx_executionの5 companionを元v17からhash照合複写し、レシピにも同手順を反映。この補正でbinary再buildはしていない。

owner smokeはQEMU起動後scheduler到達から45秒以上、指定port接続不可・所有TCP listenerなし・LISTENING logなしを観測、SIGTERM後returncode0。通常controller終了やtitle画像到達の証明ではない。controller／音／実機はこの試験で検証していない。
