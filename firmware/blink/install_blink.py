"""Install the reviewed image once on a blank PocketLab R1 using macOS hidapi."""
from transport import Rom,ensure,BASE,XPI,NOR_CFG
from pathlib import Path
from hashlib import sha256
from datetime import datetime
import sys
reviewed='5ad085412365792e0e1e6a0773dd9aab4dbd7e01c00789afe03354b1fc23f73b'
root=Path(__file__).resolve().parent
def stamp(*args):
    print(datetime.now().isoformat(timespec='seconds'),*args,flush=True)
def readall(rom):
    return b''.join(rom.read(i,0x4000) for i in range(0,0x100000,0x4000))
def main():
    blob=(root/'blink.bin').read_bytes()
    ensure(len(blob)==16384 and sha256(blob).hexdigest()==reviewed and blob[1024:1036]==NOR_CFG,'image mismatch')
    original=b'\xff'*1048576
    with Rom() as rom:
        stamp('HPMICRO Boot ROM Open 34b7:0007')
        reply=rom.query(0)
        ensure(reply[:8]==bytes.fromhex('0105020000000000'),'ROM did not confirm version')
        rom.config()
        before=readall(rom)
        stamp('SiP XPI0 group 2, before SHA256',sha256(before).hexdigest())
        ensure(before==original,'device differs from backup, refusing')
        ensure(sys.argv[1:]==['--program-blank'],'Need --program-blank')
        stamp('Writing 0x80000400 through 0x80003fff')
        rom._write(BASE+0x400,XPI,blob[0x400:])
        stamp('ROM write accepted, reading back 1 MiB')
        image=readall(rom)
        (root/'latest-readback.bin').write_bytes(image)
        expected=blob+before[len(blob):]
        bad=[i for i,(a,b) in enumerate(zip(image,expected)) if a!=b]
        stamp('Readback',len(image),'bytes. Mismatches',len(bad),'first', [hex(i) for i in bad[:8]])
        stamp('Readback image SHA256',sha256(image[:len(blob)]).hexdigest())
        stamp('Full flash SHA256',sha256(image).hexdigest())
        ensure(image==expected,'Readback failed')
        stamp('PASS. Full read-back matches. No reset issued.')
if __name__=='__main__':main()
