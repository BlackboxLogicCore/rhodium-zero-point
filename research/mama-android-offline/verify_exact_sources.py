"""CI check: byte-exact SHA-256 mirror of nine original owner files.
Python standard library is used only by CI, never by the Android runtime.
"""
import base64
import hashlib
import json
from pathlib import Path

root = Path(__file__).parent / "app/src/main/assets"
entries = json.loads((root / "source-inventory.json").read_text(encoding="utf-8"))["files"]
assert len(entries) == 9, f"Expected exactly 9 owner files, got {len(entries)}"
for entry in entries:
    raw = base64.b64decode((root / entry["asset"]).read_text(encoding="ascii").strip(), validate=True)
    actual = hashlib.sha256(raw).hexdigest().upper()
    assert len(raw) == entry["bytes"], f"Byte length mismatch: {entry['path']}"
    assert actual == entry["sha256"].upper(), f"SHA-256 mismatch: {entry['path']}"
    print(f"PASS {entry['path']} ({len(raw)} bytes)")
manifest = (Path(__file__).parent / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
assert 'android.permission.INTERNET' not in manifest, "Offline APK cannot request INTERNET"
assert 'allowBackup="false"' in manifest
gradle = (Path(__file__).parent / "app/build.gradle").read_text(encoding="utf-8")
assert "de.rhodiumgermany.mamamobile.v2" in gradle, "Do not overwrite V1 evidence"
print("PASS 9/9 owner-source integrity; manifest offline and V1 kept independent")
