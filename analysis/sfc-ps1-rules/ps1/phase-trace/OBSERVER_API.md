# PCSX-Redux observer API: bounded source evidence

対象: build 396 / commit `9272f4405b38affe1cf0a866691f43e628cb4a99`。
既に取得済みの公式ソースだけを整理した補助資料。ここではゲーム起動・API 実行をしていない。
正確な行範囲・Git blob SHA・主張の対応は [sources.json](sources.json)。

## Write observer の範囲と時点

| 経路 | 検査した通知 | 読める値・限界 |
|---|---|---|
| CPU store / debug interpreter | 次の命令の EA を解釈して Write check | store 前。callback 内の RAM は旧値。callback 自体は store の成功証明ではない |
| CD-ROM DMA 3 → RAM | 転送後に debug 設定条件付き Write check | 転送後の RAM。cause は `DMA channel 3 write` |
| GPU DMA 2 / VRAM → RAM | 転送後に debug 設定条件付き Write check | 転送後の RAM。address/width は転送先頭と転送バイト数 |
| GPU DMA 2 / RAM → VRAM | RAM Read check | RAM Write observer では VRAM 更新を記録できない |
| Save-state restore | RAM を direct-copy する commit | 検査した RAM restore 経路に Write check はない。完了イベント後に再読する |
| Host `MemoryAsFile` write | RAM / scratchpad へ direct-copy | writeBlock 自体に Write check はない。呼出し側が別途通知する場合はある |

根拠:
- CPU: [src/core/psxinterpreter.cc:1705–1709](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/psxinterpreter.cc#L1705-L1709) → [src/core/debug.cc:116–151](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc#L116-L151) → [src/core/debug.cc:207–227](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.cc#L207-L227)。
- DMA 共通: [src/core/debug.h:43–51](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.h#L43-L51)。代表呼出し: [src/core/cdrom.cc:715–730](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/cdrom.cc#L715-L730), [src/core/gpu.cc:392–406](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/gpu.cc#L392-L406), [src/core/gpu.cc:416–430](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/gpu.cc#L416-L430)。
- Restore: [src/core/sstate.cc:44–49](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/sstate.cc#L44-L49), [src/core/sstate.h:45–45](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/sstate.h#L45), [src/core/sstate.cc:401–418](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/sstate.cc#L401-L418) → [src/support/protobuf.h:479–482](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/support/protobuf.h#L479-L482) → [src/support/protobuf.h:342–345](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/support/protobuf.h#L342-L345)。
- Host write: [src/core/psxmem.cc:866–898](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/psxmem.cc#L866-L898)。

**「記録なし = メモリ変更なし」と判定しない。** Debug を有効にし、cause・転送範囲・PC・固定監視位置の値を別々に残す。
DMA の PC はその時点の CPU 状態であり、RAM を書いた store 命令の PC と解釈しない。
CPU pre-store と DMA post-transfer の値を同じ before/after 列へ無条件に混ぜない。
これは代表経路の確認であり、全 DMA・全 CPU backend の網羅監査ではない。

## 最小 Lua 呼出し例

以下は設定済み環境で使う API 例であり、ゲーム操作の実行結果ではない。

```lua
-- Controller: dot 呼出し。button はビットマスクでなく定数の番号。
local pad = PCSX.SIO0.slots[1].pads[1]
local B = PCSX.CONSTS.PAD.BUTTON
pad.setOverride(B.START)       -- press
-- 必要な frame 数を待ってから:
pad.clearOverride(B.START)     -- release

-- Lua 名は GPU::Vsync。GPU::VSync は一致しない。
observerVsync = PCSX.Events.createEventListener('GPU::Vsync', function()
    -- frame count / bounded polling
end)

-- 返された breakpoint / listener は参照を保持する。
-- custom callback は自動 pause しない。false は breakpoint を削除する。
function observeWord(watchedAddress)
    return PCSX.addBreakpoint(watchedAddress, 'Write', 4, 'phase trace',
        function(address, width, cause)
            local pc = PCSX.getRegisters().pc
            local value = PCSX.getMemoryAsFile():readU32At(watchedAddress)
            -- address/width/cause/pc/value を有限ログへ記録する。
            -- DMA の address は watchedAddress と一致するとは限らない。
            return true
        end)
end
-- observerWrite = observeWord(監視する語の数値アドレス)
-- observerWrite:disable(); observerWrite:enable(); observerWrite:remove()
```

根拠: [src/core/pad.cc:1438–1475](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pad.cc#L1438-L1475), [src/core/pad.cc:1493–1501](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pad.cc#L1493-L1501), [src/core/pad.cc:1521–1554](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pad.cc#L1521-L1554),
[src/core/eventslua.cc:169–209](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/eventslua.cc#L169-L209), [src/core/pcsxffi.lua:123–171](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxffi.lua#L123-L171)。
Pad は接続済み設定が前提。START=3、CIRCLE=13、CROSS=14。

## Capture / snapshot

```lua
local ss = PCSX.GPU.takeScreenShot()
local pixels = tostring(ss.data)
local width, height, bpp = ss.width, ss.height, ss.bpp
local vramBytes = tostring(PCSX.GPU.getVRAM())

-- Snapshot はゲームの memory-card save とは別物。
-- 一時 Slice を保持して復帰する例。ディスクへ保存する場合は新規 private file のみ。
privateSnapshot = PCSX.createSaveState()
observerLoaded = PCSX.Events.createEventListener(
    'ExecutionFlow::SaveStateLoaded', function()
        -- ここで監視領域を再読し、復帰後の値 / hash を記録する。
    end)
-- 復帰が必要なときだけ:
-- PCSX.loadSaveState(privateSnapshot)
-- File からなら:
-- PCSX.loadSaveState(Support.File.open('new-session.sstate', 'READ'))
```

Screenshot は PNG でなく raw pixels。software GPU では bpp=0 が 16-bit、bpp=1 が 24-bit、
display region の packed bytes。幅・高さが 0 なら有効フレームの証拠にしない。
[src/core/pcsxffi.lua:217–227](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxffi.lua#L217-L227), [src/core/gpu.h:190–195](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/gpu.h#L190-L195), [src/gpu/soft/gpu.cc:656–687](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/gpu/soft/gpu.cc#L656-L687), [src/lua/fileffimeta.lua:20–22](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/lua/fileffimeta.lua#L20-L22)。

`loadSaveState` の引数は Slice / File であり path string ではない。
CPU Execute 内からの load は延期され得るため、呼出し直後を復帰完了とみなさず
`ExecutionFlow::SaveStateLoaded` 後に読む。
[src/core/pcsxffi.lua:254–268](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxffi.lua#L254-L268), [src/core/pcsxlua.cc:135–140](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxlua.cc#L135-L140), [src/core/sstate.cc:460–479](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/sstate.cc#L460-L479)。

この資料は API の根拠のみ。自然 boot 到達、scenario 切替、game save/load の成功を意味しない。
