"""Mac/HPM Boot ROM. Program only the reviewed Blink -> self-test transition or its exact inverse."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime
import sys
from transport import Rom,ensure,BASE,XPI,NOR_CFG
root=Path(__file__).resolve().parents[1]
ev=root/'evidence'
def digest(b):return sha256(b).hexdigest()
def targets():
    before=(root.parent/'blink/blink.bin').read_bytes().ljust(0x100000,b'\xff')
    image=(root/'selftest.bin').read_bytes()
    ensure(len(before)==0x100000 and digest(before)=='8748105a1c6251167bb47d6a3716f3df60f89b26efd4f09fa7fdc8c73a5bcb41','unexpected Blink image')
    ensure(len(image)==0x8000 and digest(image)=='f0efe0ca54d2a69f71f083e8c7f6831bd777d5fbb777102ef81b9de278fab3d9','unexpected self-test image')
    ensure(before[:1024]==image[:1024]==b'\xff'*1024 and before[1024:1036]==image[1024:1036]==NOR_CFG,'prefix mismatch')
    return before,image+before[len(image):]
def stamp(*args):
    print(datetime.now().isoformat(timespec='seconds'),*args,flush=True)
def readall(rom):
    return b''.join(rom.read(i,0x4000) for i in range(0,0x100000,0x4000))
def check(actual,expected):
    bad=[i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b]
    stamp('Readback',len(actual),'bytes. Mismatches',len(bad),'first', [hex(i) for i in bad[:8]])
    stamp('Image SHA256',digest(actual[:0x8000]))
    stamp('Full flash SHA256',digest(actual))
    ensure(actual==expected,'Readback failed')
def main():
    old,new=targets()
    if sys.argv[1:]==['--offline']:
        log=(ev/'flash.txt').read_text()
        ensure('before SHA256 '+digest(old) in log,'unexpected original digest')
        ensure('Full flash SHA256 '+digest(new) in log,'unexpected programmed digest')
        stamp('PASS. Expected images match the archived before/after digests.')
        return
    ensure(sys.argv[1:] in (['--from-blink'],['--restore-blink']),'Specify --offline, --from-blink or --restore-blink')
    if sys.argv[1]=='--restore-blink': old,new=new,old
    capture=ev/('readback-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.bin')
    with Rom() as rom:
        stamp('HPMICRO Boot ROM Open 34b7:0007')
        ensure(rom.query(0)[:8]==bytes.fromhex('0105020000000000'),'Unexpected ROM reply')
        rom.config()
        before=readall(rom)
        stamp('SiP XPI0 group 2, before SHA256',digest(before))
        ensure(before==old,'Live contents differ from required snapshot, stopped before programming')
        stamp('Writing 0x80000400 through 0x80007fff',sys.argv[1])
        rom._write(BASE+0x400,XPI,new[0x400:0x8000])
        stamp('ROM write accepted, reading back 1 MiB')
        actual=readall(rom)
        with capture.open('xb') as f: f.write(actual)
        stamp('Snapshot',capture.name)
        check(actual,new)
        stamp('PASS. No reset issued.')
if __name__=='__main__':main()
