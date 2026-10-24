#!/usr/bin/env python3
"""Make a private SDL2.32.4 Java build copy with the scoped API33+ USB receiver fix.
No download or third-party vendoring into authored source. Original tree is untouched.
"""
import argparse, hashlib, json, shutil
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args(); source = a.source.resolve(); output = a.output.resolve()
    if output.exists(): raise RuntimeError('Fresh private output required')
    target = source / 'org/libsdl/app/HIDDeviceManager.java'
    if sha(target) != '7f16fa997af31b70dabf136f5d6430f8f00437bfb0a6bc2457e9046e2fe34325':
        raise RuntimeError('Expected exact official SDL2.32.4 Java input')
    original = target.read_text()
    old = '        mContext.registerReceiver(mUsbBroadcast, filter);'
    new = '''        if (Build.VERSION.SDK_INT >= 33) {
            // Includes an app-private USB permission action, not system-only broadcasts.
            mContext.registerReceiver(mUsbBroadcast, filter, Context.RECEIVER_NOT_EXPORTED);
        } else {
            mContext.registerReceiver(mUsbBroadcast, filter);
        }'''
    if original.count(old) != 1: raise RuntimeError('USB receiver anchor changed')
    # Existing API33+ permission PendingIntent is already restricted to this package.
    if 'intent.setPackage(mContext.getPackageName());' not in original:
        raise RuntimeError('USB permission intent must remain app-targeted')
    before = {str(p.relative_to(source)): sha(p) for p in source.rglob('*.java')}
    shutil.copytree(source, output)
    patched = output / target.relative_to(source)
    patched.write_text(original.replace(old, new))
    if patched.read_text().replace(new, old) != original: raise RuntimeError('Inverse patch mismatch')
    if before != {str(p.relative_to(source)): sha(p) for p in source.rglob('*.java')}:
        raise RuntimeError('Original source changed')
    result = {'schema': 'sdl-java-usb-receiver-api33-fix-v1', 'original_unchanged': True,
              'inverse_patch_equal': True, 'changes': 'only USB dynamic receiver export flags, API33+; old API and Bluetooth unchanged',
              'original_java_sha256': before,
              'patched_java_sha256': {str(p.relative_to(output)): sha(p) for p in output.rglob('*.java')},
              'device_execution_verified': False}
    (output / 'PATCH_RECEIPT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
if __name__ == '__main__': main()
