"""Offline verification only. No USB or board is needed."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
base=Path(__file__).resolve().parent
before=b'\xff'*1048576
log=(base/'evidence/flash.log').read_text()
assert 'before SHA256 '+sha256(before).hexdigest() in log
after=(base/'blink.bin').read_bytes().ljust(len(before),b'\xff')
assert 'Full flash SHA256 '+sha256(after).hexdigest() in log
image=(base/'blink.bin').read_bytes()
assert len(before)==len(after)==1048576 and before==b'\xff'*1048576
assert len(image)==0x4000 and sha256(image).hexdigest()=='5ad085412365792e0e1e6a0773dd9aab4dbd7e01c00789afe03354b1fc23f73b'
assert after==image+before[len(image):]
assert unpack_from('<I',after,0x1028)==(0x80003000,)
print('PASS: expected image digest matches the archived full readback digest.')
