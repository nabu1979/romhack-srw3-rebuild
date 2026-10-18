#!/usr/bin/env python3
"""Verify the approved UI port input without executing game or external code."""
import argparse, hashlib, json, pathlib, struct, zipfile
EXPECTED = {
"SRW3_UI_20261013.zip.001": "6a5b05e9f80e60df80d561931ad6eb740f15f4e561ad6accc5d46ed342a07920",
"SRW3_UI_20261013.zip.002": "a6573e1e784f7efa8d0b877b3220cf01cc7a0af551a7a8ae36c8bff8b9ce4fdc",
"SRW3_UI_20261013.zip.003": "63acbba8577c0993672228ff71957561a8cec5cdb287c89c432d0f18a3f4643c",
"SRW3_UI_20261013.zip.004": "267a87b6c26af6453e93427a25322bb9dd0b028a57ad4bb9eace2fc42ac47caa",
"SRW3_UI_20261013.chd": "f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97",
"SRW3_UI_20261013_README.txt": "5bf80727e8c5c386fd05cab8249b4040419427ee78247dd8707152ec0f1a08c3",
}
def check(path, expected):
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != expected:
        raise ValueError("Hash mismatch: " + path.name)
    return {"name": path.name, "bytes": path.stat().st_size, "sha256": digest}
def main():
    p = argparse.ArgumentParser()
    p.add_argument("parts", type=pathlib.Path)
    p.add_argument("extracted", type=pathlib.Path)
    p.add_argument("--bin", type=pathlib.Path)
    a = p.parse_args()
    result = {"files": [check((a.parts if ".zip." in n else a.extracted)/n,h) for n,h in EXPECTED.items()]}
    with (a.extracted/"SRW3_UI_20261013.chd").open("rb") as f:
        header = f.read(124)
    if header[:8] != b"MComprHD" or struct.unpack(">II", header[8:16]) != (124,5):
        raise ValueError("Not the expected CHD v5 header")
    result["chd_header"] = dict(zip(("logical_bytes","map_offset","metadata_offset","hunk_bytes","unit_bytes"),struct.unpack(">QQQII",header[32:64])))
    result["bin_verification"] = check(a.bin,"fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f") if a.bin else "not performed"
    result["does_not_verify"] = ["CHD internal compressed blocks", "Linux boot", "gameplay"]
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__ == "__main__":
    main()
